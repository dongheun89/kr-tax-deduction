"""연도별 공제 규칙과 분류용 키워드.

세법이 바뀌면 :data:`RULES` 에 새 연도를 추가합니다. 규칙이 없는 연도는 가장 최근 연도 규칙으로
계산하고, 그 사실을 :func:`rules_for` 가 함께 돌려줍니다.
"""

from __future__ import annotations

from typing import Any, Final

# 조세특례제한법 제126조의2. 연도는 카드를 쓴 해(귀속 연도)입니다.
RULES: Final[dict[int, dict[str, Any]]] = {
    2025: {
        "threshold_rate": 0.25,
        "rates": {"credit": 0.15, "debit": 0.30, "culture": 0.30, "market": 0.40, "transit": 0.40},
        # 2025년 사용분까지는 기본한도가 자녀 수와 무관합니다. 2026년과 같은 모양을 유지하려고 같은 값을 세 번 둡니다.
        "salary_line": 70_000_000,
        "basic_limit": {
            "low": [3_000_000, 3_000_000, 3_000_000],
            "high": [2_500_000, 2_500_000, 2_500_000],
        },
        "extra_limit": {"low": 3_000_000, "high": 2_000_000},
    },
    2026: {
        "threshold_rate": 0.25,
        "rates": {"credit": 0.15, "debit": 0.30, "culture": 0.30, "market": 0.40, "transit": 0.40},
        # 총급여 7천만원 이하 / 초과. 자녀 0명·1명·2명 이상 순서입니다(2026년 사용분부터 자녀 수 반영).
        "salary_line": 70_000_000,
        "basic_limit": {
            "low": [3_000_000, 3_500_000, 4_000_000],
            "high": [2_500_000, 2_750_000, 3_000_000],
        },
        "extra_limit": {"low": 3_000_000, "high": 2_000_000},
    }
}

# 공제 종류. 최저사용금액 차감 순서이기도 합니다(공제율이 낮은 순).
KINDS: Final = ("credit", "debit", "culture", "market", "transit")

KIND_NAMES: Final[dict[str, str]] = {
    "credit": "신용카드",
    "debit": "체크카드·현금영수증",
    "culture": "도서·공연·영화 등",
    "market": "전통시장",
    "transit": "대중교통",
}

# 신용카드 소득공제에서 빠지는 분야입니다(공과금·통신비·관리비, 보험료).
EXCLUDED_CATEGORIES: Final = frozenset({"통신·공과금", "보험·금융"})

# 분야로 걸러지지 않는 제외 결제를 가맹점 이름으로 찾습니다. 이름 일부만 같아도 제외로 봅니다.
EXCLUDED_WORDS: Final = ("관리비", "상품권", "국세", "지방세", "면세점", "하이패스", "도로공사", "통행료")

# 대중교통: 버스·지하철·철도. 택시·항공은 대중교통 공제가 아닙니다.
TRANSIT_WORDS: Final = (
    "지하철",
    "버스",
    "코레일",
    "철도",
    "srt",
    "에스알",
    "티머니",
    "캐시비",
    "레일플러스",
    "도시철도",
    "메트로",
)

# 문화비: 도서·공연·영화·박물관·미술관·체육시설. 공제는 문화비 사업자로 등록된 곳만 인정되므로 추정입니다.
CULTURE_WORDS: Final = (
    "교보문고",
    "영풍문고",
    "예스24",
    "알라딘",
    "서점",
    "cgv",
    "메가박스",
    "롯데시네마",
    "박물관",
    "미술관",
    "티켓",
    "공연",
)

ISSUER_TYPES: Final = ("credit", "debit", "mixed")

MAX_AMOUNT: Final = 10_000_000_000


def rules_for(year: int) -> tuple[dict[str, Any], bool]:
    """해당 연도 규칙과, 그 연도 규칙이 없어 다른 연도 규칙을 쓰는지 여부를 돌려줍니다."""
    if year in RULES:
        return RULES[year], False
    return RULES[max(RULES)], True
