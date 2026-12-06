"""연말정산 신용카드 등 소득공제 계산기 (조세특례제한법 제126조의2).

주요 함수
    - :func:`deduction` — 종류별 사용액으로 최저사용금액·공제율·한도를 적용한 예상 공제액
    - :func:`classify` — 거래 한 건의 공제 종류(신용·체크·문화·전통시장·대중교통) 판정
    - :func:`report` — 거래 목록 + 설정으로 종류별 합계·자료가 있는 달·연말 예상 공제액
    - :func:`validate_settings` — 총급여·자녀 수·카드사 구분·직접 더할 사용액 검사

주의: 거래 분류는 가맹점 이름으로 추정하고, 전통시장·현금영수증·해외 결제는 구분하지 못합니다.
실제 공제액은 홈택스 연말정산 간소화 자료로 확인해야 합니다.
"""

from __future__ import annotations

from .core import DeductionResult, amount, classify, deduction, key, report, validate_settings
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

__version__ = "0.1.0"

__all__ = [
    "CULTURE_WORDS",
    "DeductionResult",
    "EXCLUDED_CATEGORIES",
    "EXCLUDED_WORDS",
    "ISSUER_TYPES",
    "KIND_NAMES",
    "KINDS",
    "MAX_AMOUNT",
    "RULES",
    "TRANSIT_WORDS",
    "__version__",
    "amount",
    "classify",
    "deduction",
    "key",
    "report",
    "rules_for",
    "validate_settings",
]
