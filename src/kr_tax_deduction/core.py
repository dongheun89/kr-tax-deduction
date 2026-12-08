"""공제 계산 핵심 함수: 거래 분류, 최저사용금액·한도 적용, 연말 예상.

계산 순서(조세특례제한법 제126조의2)
  1. 공제 대상 사용액을 종류별로 나눕니다: 신용카드 15% · 체크카드/현금영수증 30% ·
     도서·공연·영화 등 문화비 30%(총급여 7천만원 이하) · 전통시장·대중교통 40%
  2. 총급여의 25%(최저사용금액)를 공제율이 낮은 것부터 뺍니다: 신용 → 체크·문화 → 전통시장·대중교통
  3. 남은 금액에 공제율을 곱해 합하고, 기본한도(자녀 수에 따라 다름)를 넘으면 전통시장·대중교통·문화비
     공제분 안에서 추가한도까지 더 인정합니다.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from typing import Any, TypedDict

from .rules import (
    CULTURE_WORDS,
    EXCLUDED_CATEGORIES,
    EXCLUDED_WORDS,
    ISSUER_TYPES,
    KIND_NAMES,
    KINDS,
    MAX_AMOUNT,
    RULES,
    TRANSIT_WORDS,
    rules_for,
)


class DeductionResult(TypedDict):
    """예상 공제액 계산 결과."""

    threshold: int  # 최저사용금액(총급여의 25%)
    spent: int  # 공제 대상 사용액 합계
    to_threshold: int  # 최저사용금액까지 남은 금액
    gross: int  # 한도 적용 전 공제액
    basic_limit: int  # 기본한도
    extra: int  # 추가한도로 인정된 금액
    deduction: int  # 최종 예상 공제액


def key(text: object) -> str:
    """가맹점 이름 비교용 키: 공백 제거, NFKC 정규화, 소문자."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(text or ""))).casefold()


def amount(value: object, label: str, high: int = MAX_AMOUNT) -> int:
    """입력 금액을 검사합니다. 빈 값은 0으로 봅니다."""
    if value in (None, ""):
        return 0
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= high:
        raise ValueError(f"{label}은 0 이상의 정수로 입력해 주세요.")
    return value


def validate_settings(payload: Mapping[str, Any], issuers: Sequence[str]) -> dict[str, Any]:
    """총급여·자녀 수·카드사별 신용/체크 구분·직접 더할 사용액 입력을 검사합니다.

    ``issuers`` 는 사용자가 가진 카드사 이름 목록입니다. 반환값은 검사·정규화를 거친 설정입니다.
    """
    if not isinstance(payload, Mapping):
        raise ValueError("설정 값을 확인해 주세요.")
    year = payload.get("year")
    if isinstance(year, bool) or not isinstance(year, int) or not 2020 <= year <= 2100:
        raise ValueError("연도를 확인해 주세요.")
    children = payload.get("children", 0)
    if isinstance(children, bool) or not isinstance(children, int) or not 0 <= children <= 20:
        raise ValueError("자녀 수는 0~20 사이로 입력해 주세요.")
    types = payload.get("issuer_types") or {}
    if not isinstance(types, Mapping) or any(
        name not in issuers or value not in ISSUER_TYPES for name, value in types.items()
    ):
        raise ValueError("카드사별 신용·체크 구분을 확인해 주세요.")
    adjustments = payload.get("adjustments") or {}
    if not isinstance(adjustments, Mapping) or any(name not in KINDS for name in adjustments):
        raise ValueError("직접 더할 사용액 종류를 확인해 주세요.")
    return {
        "year": year,
        "salary": amount(payload.get("salary"), "총급여"),
        "children": children,
        "issuer_types": dict(types),
        "adjustments": {
            name: amount(value, KIND_NAMES[name] + " 사용액") for name, value in adjustments.items() if value
        },
    }


def classify(row: Mapping[str, Any], issuer_types: Mapping[str, str], culture_allowed: bool) -> str | None:
    """거래 한 건의 공제 종류를 정합니다. 공제 대상이 아니면 ``None`` 입니다.

    ``row`` 는 ``card`` · ``merchant`` · ``actual_merchant`` · ``amount`` · ``used_on`` ·
    ``category_key`` · ``payment_kind`` · ``excluded`` 키를 가진 매핑입니다.
    선택 키: ``cash_receipt`` (직접 입력 거래에 현금영수증을 받았는지), ``market`` (전통시장 사용분인지).

    카드사를 '혼합'(신용·체크 함께 사용)으로 두면 공제율이 낮은 신용카드로 보수적으로 계산합니다.
    """
    if row.get("payment_kind") == "bank" or row.get("excluded"):
        return None
    # 직접 입력한 현금·계좌이체는 현금영수증을 받은 것만 공제 대상(체크카드와 같은 30%)입니다.
    if row.get("payment_kind") == "manual" and not row.get("cash_receipt"):
        return None
    if row.get("category_key") in EXCLUDED_CATEGORIES:
        return None
    name = key(row.get("actual_merchant") or row["merchant"])
    if any(word in name for word in map(key, EXCLUDED_WORDS)):
        return None
    # 전통시장은 가맹점 이름으로 알 수 없어, 카드사·홈택스 자료의 구분을 ``market`` 키로 받습니다.
    if row.get("market"):
        return "market"
    if "택시" not in name and any(word in name for word in map(key, TRANSIT_WORDS)):
        return "transit"
    if culture_allowed and any(word in name for word in map(key, CULTURE_WORDS)):
        return "culture"
    if row.get("payment_kind") == "manual" or issuer_types.get(row["card"]) == "debit":
        return "debit"
    return "credit"


def deduction(
    spent: Mapping[str, int],
    salary: int,
    children: int,
    rules: Mapping[str, Any] | None = None,
) -> DeductionResult:
    """종류별 사용액(``spent``)으로 최저사용금액 차감·공제율·한도를 적용한 예상 공제액을 계산합니다.

    ``rules`` 를 생략하면 가장 최근 연도 규칙(:data:`kr_tax_deduction.rules.RULES`)을 씁니다.
    """
    if rules is None:
        rules = RULES[max(RULES)]
    low = salary <= rules["salary_line"]
    threshold = int(salary * rules["threshold_rate"])
    # 문화비 공제율은 총급여 7천만원 이하만 해당합니다. 초과면 일반 카드 사용액으로 봅니다.
    totals = {kind: int(spent.get(kind, 0)) for kind in KINDS}
    if not low:
        totals["credit"] += totals["culture"]
        totals["culture"] = 0
    remaining = threshold
    after: dict[str, int] = {}
    # 최저사용금액은 공제율이 낮은 사용액부터 뺍니다.
    for kind in KINDS:
        used = min(remaining, max(0, totals[kind]))
        after[kind] = max(0, totals[kind]) - used
        remaining -= used
    portions = {kind: after[kind] * rules["rates"][kind] for kind in KINDS}
    gross = sum(portions.values())
    basic_limit = rules["basic_limit"]["low" if low else "high"][min(children, 2)]
    special = portions["market"] + portions["transit"] + (portions["culture"] if low else 0)
    extra = min(max(0, gross - basic_limit), special, rules["extra_limit"]["low" if low else "high"])
    total_spent = sum(max(0, value) for value in totals.values())
    return {
        "threshold": threshold,
        "spent": total_spent,
        "to_threshold": max(0, threshold - total_spent),
        "gross": int(gross),
        "basic_limit": basic_limit,
        "extra": int(extra),
        "deduction": int(min(gross, basic_limit) + extra),
    }


def report(
    rows: Iterable[Mapping[str, Any]],
    settings: Mapping[str, Any],
    year: int,
    today: date,
) -> dict[str, Any]:
    """올해 거래로 종류별 사용액, 자료가 있는 달, 연말 예상, 예상 공제액을 만듭니다.

    ``settings`` 는 :func:`validate_settings` 가 돌려주는 모양(또는 같은 키를 가진 매핑)입니다.
    연말 예상은 자료가 있는 달의 종류별 평균으로 올해 남은 달을 채웁니다. 이번 달은 진행 중이라
    남은 달에 넣지 않습니다.
    """
    rules, fallback = rules_for(year)
    low = settings["salary"] <= rules["salary_line"]
    prefix = f"{year}-"
    spent = {kind: 0 for kind in KINDS}
    months: set[str] = set()
    for row in rows:
        if not str(row["used_on"]).startswith(prefix):
            continue
        kind = classify(row, settings["issuer_types"], low)
        if kind is None:
            continue
        spent[kind] += int(row["amount"])
        months.add(str(row["used_on"])[:7])
    transaction_spent = dict(spent)
    for kind, value in settings["adjustments"].items():
        spent[kind] += value
    result = deduction(spent, settings["salary"], settings["children"], rules)
    current_month = today.month if today.year == year else (12 if today.year > year else 0)
    left = max(0, 12 - current_month)
    average = int(sum(transaction_spent.values()) / len(months)) if months else 0
    # 남은 달은 지금까지 거래의 종류별 비중대로 채웁니다. 체크카드·대중교통 위주로 쓰는 사람의
    # 예상분을 전부 신용카드(15%)로 보면 예상 공제액이 낮게 나옵니다.
    projected_spent = {
        kind: spent[kind] + (int(transaction_spent[kind] / len(months)) * left if months else 0) for kind in KINDS
    }
    projection = deduction(projected_spent, settings["salary"], settings["children"], rules)
    return {
        "year": year,
        "rules_year": year if not fallback else max(RULES),
        "fallback_rules": fallback,
        "settings": dict(settings),
        "salary_set": settings["salary"] > 0,
        # 종류별 사용액(거래 + 직접 더한 금액). "spent"는 아래 계산 결과의 합계입니다.
        "by_kind": spent,
        "transaction_spent": transaction_spent,
        "months": sorted(months),
        "monthly_average": average,
        "months_left": left,
        "kind_names": KIND_NAMES,
        "rates": rules["rates"],
        **result,
        "projection": projection,
    }
