"""핵심 계산 규칙 테스트: 문턱 차감 순서, 한도, 분류, 연말 예상, 입력 검증."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

import kr_tax_deduction as tax

RULES = tax.RULES[2026]


def row(**values: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "card": "신한",
        "merchant": "가상상점",
        "actual_merchant": "",
        "amount": 1000,
        "used_on": "2026-03-01",
        "category_key": "식비",
        "payment_kind": "card",
        "excluded": 0,
    }
    return {**base, **values}


def test_threshold_is_taken_from_lowest_rate_first_and_extra_limit_applies() -> None:
    result = tax.deduction({"credit": 20_000_000, "debit": 5_000_000, "transit": 1_000_000}, 50_000_000, 0, RULES)
    # 문턱 1,250만원은 신용카드에서 먼저 뺍니다: 750만×15% + 500만×30% + 100만×40% = 302.5만원
    assert result["threshold"] == 12_500_000
    assert result["gross"] == 3_025_000
    # 기본한도 300만원을 넘는 2.5만원은 대중교통 공제분 안에서 추가한도로 인정합니다.
    assert (result["basic_limit"], result["extra"]) == (3_000_000, 25_000)
    assert result["deduction"] == 3_025_000


def test_children_raise_basic_limit_and_high_salary_moves_culture_to_credit() -> None:
    spent = {"credit": 60_000_000}
    assert tax.deduction(spent, 50_000_000, 0, RULES)["deduction"] == 3_000_000
    assert tax.deduction(spent, 50_000_000, 1, RULES)["deduction"] == 3_500_000
    assert tax.deduction(spent, 50_000_000, 3, RULES)["deduction"] == 4_000_000
    assert tax.deduction(spent, 80_000_000, 0, RULES)["basic_limit"] == 2_500_000
    high = tax.deduction({"culture": 30_000_000}, 80_000_000, 0, RULES)
    assert high["gross"] == int((30_000_000 - 20_000_000) * 0.15)


def test_2025_basic_limit_ignores_children() -> None:
    rules, fallback = tax.rules_for(2025)
    assert fallback is False
    spent = {"credit": 60_000_000}
    # 2025년 사용분: 자녀 수와 무관하게 300만원(총급여 7천만원 초과 250만원).
    for children in (0, 1, 3):
        assert tax.deduction(spent, 50_000_000, children, rules)["deduction"] == 3_000_000
        assert tax.deduction(spent, 80_000_000, children, rules)["basic_limit"] == 2_500_000
    # 공제율과 추가한도는 2026년과 같습니다: 750만×15% + 500만×30% + 100만×40% = 302.5만원
    result = tax.deduction({"credit": 20_000_000, "debit": 5_000_000, "transit": 1_000_000}, 50_000_000, 2, rules)
    assert (result["basic_limit"], result["extra"], result["deduction"]) == (3_000_000, 25_000, 3_025_000)


def test_report_uses_the_rules_of_the_spending_year() -> None:
    settings = {"year": 2025, "salary": 50_000_000, "children": 2, "issuer_types": {}, "adjustments": {}}
    rows = [row(used_on="2025-05-10", amount=60_000_000)]
    result = tax.report(rows, settings, 2025, date(2026, 1, 20))
    assert (result["rules_year"], result["fallback_rules"]) == (2025, False)
    assert result["deduction"] == 3_000_000
    assert tax.report(rows, {**settings, "year": 2026}, 2026, date(2027, 1, 20))["basic_limit"] == 4_000_000


def test_below_threshold_reports_remaining_amount() -> None:
    result = tax.deduction({"credit": 4_000_000}, 40_000_000, 0, RULES)
    assert (result["to_threshold"], result["deduction"]) == (6_000_000, 0)


def test_deduction_uses_latest_rules_by_default() -> None:
    assert tax.deduction({"credit": 20_000_000}, 50_000_000, 0) == tax.deduction(
        {"credit": 20_000_000}, 50_000_000, 0, tax.rules_for(2026)[0]
    )


def test_classification_of_transactions() -> None:
    types = {"우리": "debit", "삼성": "mixed"}

    def classify(**values: Any) -> str | None:
        return tax.classify(row(**values), types, True)

    assert classify() == "credit"
    assert classify(card="우리") == "debit"
    assert classify(card="삼성") == "credit"
    assert classify(merchant="서울교통공사 지하철") == "transit"
    assert classify(merchant="카카오택시 버스터미널점") == "credit"
    assert classify(merchant="CGV 강남") == "culture"
    assert classify(category_key="통신·공과금") is None
    assert classify(merchant="가상아파트 관리비") is None
    assert classify(payment_kind="bank") is None
    assert classify(excluded=1) is None
    assert tax.classify(row(merchant="CGV"), types, False) == "credit"


def test_market_flag_marks_traditional_market_spending() -> None:
    types = {"우리": "debit"}
    # 이름만으로는 전통시장을 알 수 없습니다. 호출하는 쪽이 준 구분만 믿습니다.
    assert tax.classify(row(merchant="가상시장 상회"), types, True) == "credit"
    assert tax.classify(row(merchant="가상시장 상회", market=1), types, True) == "market"
    assert tax.classify(row(card="우리", market=True), types, True) == "market"
    # 제외 대상은 구분이 있어도 공제 대상이 아닙니다.
    assert tax.classify(row(market=1, excluded=1), types, True) is None
    assert tax.classify(row(market=1, merchant="가상시장 상품권"), types, True) is None
    assert tax.classify(row(market=1, payment_kind="manual"), types, True) is None
    assert tax.classify(row(market=1, payment_kind="manual", cash_receipt=1), types, True) == "market"
    settings = {"year": 2026, "salary": 40_000_000, "children": 0, "issuer_types": {}, "adjustments": {}}
    result = tax.report([row(amount=12_000_000, market=1)], settings, 2026, date(2026, 12, 31))
    assert result["by_kind"]["market"] == 12_000_000
    # 문턱 1,000만원을 뺀 200만원 × 40%
    assert result["deduction"] == 800_000


def test_report_adds_adjustments_counts_months_and_projects_year_end() -> None:
    settings = {
        "year": 2026,
        "salary": 40_000_000,
        "children": 0,
        "issuer_types": {},
        "adjustments": {"debit": 2_000_000},
    }
    rows = [
        row(used_on="2026-09-10", amount=1_000_000),
        row(used_on="2026-10-10", amount=3_000_000),
        row(used_on="2025-12-31", amount=9_000_000),
    ]
    result = tax.report(rows, settings, 2026, date(2026, 11, 3))
    assert result["transaction_spent"]["credit"] == 4_000_000
    assert result["by_kind"]["debit"] == 2_000_000
    assert result["months"] == ["2026-09", "2026-10"]
    assert (result["monthly_average"], result["months_left"]) == (2_000_000, 1)
    assert result["projection"]["spent"] == 8_000_000
    assert result["fallback_rules"] is False
    assert tax.report([], settings, 2031, date(2031, 1, 5))["fallback_rules"] is True


def test_projection_keeps_the_mix_of_kinds_seen_so_far() -> None:
    settings = {
        "year": 2026,
        "salary": 40_000_000,
        "children": 0,
        "issuer_types": {"우리": "debit"},
        "adjustments": {"market": 500_000},
    }
    rows = [
        row(card="우리", used_on="2026-05-10", amount=3_000_000),
        row(card="우리", used_on="2026-06-10", amount=3_000_000),
        row(merchant="서울교통공사 지하철", used_on="2026-06-11", amount=200_000),
    ]
    result = tax.report(rows, settings, 2026, date(2026, 6, 30))
    assert (result["monthly_average"], result["months_left"]) == (3_100_000, 6)
    # 남은 6달: 체크 300만×6, 대중교통 10만×6. 직접 더한 금액은 한 번만 셉니다.
    by_kind = result["transaction_spent"]
    assert (by_kind["debit"], by_kind["transit"], by_kind["credit"]) == (6_000_000, 200_000, 0)
    projection = result["projection"]
    assert projection["spent"] == 6_000_000 + 18_000_000 + 200_000 + 600_000 + 500_000
    # 문턱 1,000만원은 체크카드에서 뺍니다: 1,400만×30% + 50만×40% + 80만×40% = 472만원
    assert projection["gross"] == 4_720_000
    assert tax.report([], settings, 2026, date(2026, 6, 30))["projection"]["spent"] == 500_000


def test_settings_validation() -> None:
    good = {
        "year": 2026,
        "salary": 50_000_000,
        "children": 1,
        "issuer_types": {"우리": "debit"},
    }
    assert tax.validate_settings(good, ["우리"])["children"] == 1
    for bad in (
        {**good, "salary": -1},
        {**good, "salary": True},
        {**good, "issuer_types": {"없는카드": "debit"}},
        {**good, "issuer_types": {"우리": "gift"}},
        {**good, "adjustments": {"unknown": 1}},
        {**good, "year": 1999},
    ):
        with pytest.raises(ValueError):
            tax.validate_settings(bad, ["우리"])


def test_amount_rejects_non_integers_and_out_of_range() -> None:
    assert tax.amount(None, "총급여") == 0
    assert tax.amount(5_000_000, "총급여") == 5_000_000
    with pytest.raises(ValueError):
        tax.amount(1.5, "총급여")
    with pytest.raises(ValueError):
        tax.amount(-1, "총급여")
