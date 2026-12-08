# kr-tax-deduction

[![PyPI](https://img.shields.io/pypi/v/kr-tax-deduction.svg)](https://pypi.org/project/kr-tax-deduction/)
[![CI](https://github.com/dongheun89/kr-tax-deduction/actions/workflows/ci.yml/badge.svg)](https://github.com/dongheun89/kr-tax-deduction/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

[English](#english)

연말정산 **신용카드 등 사용금액 소득공제**(조세특례제한법 제126조의2)를 계산하는 작은 Python 패키지입니다.
의존성은 없고 표준 라이브러리만 씁니다.

- 지출 종류별 공제율과 **총급여 25% 최저사용금액** 차감 순서
- **기본한도**(자녀 수)와 **추가한도**(전통시장·대중교통·문화비)
- 총급여 7천만원 초과 시 문화비 공제율 제외
- 거래 목록에서 **공제 종류 판정**(신용·체크·문화·전통시장·대중교통)과 **연말 예상 공제액**
- 입력 검증(총급여·자녀 수·카드사 구분·직접 더할 사용액)

> 실제 공제액은 홈택스 연말정산 간소화 자료로 확인해야 합니다. 이 패키지는 **추정**용입니다.

## 설치

```bash
pip install kr-tax-deduction
```

아직 릴리스되지 않은 최신 `main` 을 쓰려면:

```bash
pip install git+https://github.com/dongheun89/kr-tax-deduction
```

## 빠른 시작

```python
import kr_tax_deduction as tax

# 종류별 사용액만 알 때
result = tax.deduction(
    {"credit": 20_000_000, "debit": 5_000_000, "transit": 1_000_000},
    salary=50_000_000,
    children=0,
)
print(result["deduction"])     # 3025000
print(result["to_threshold"])  # 0
```

```python
# 거래 목록이 있을 때 (연말 예상까지)
from datetime import date

import kr_tax_deduction as tax

settings = tax.validate_settings(
    {"year": 2026, "salary": 40_000_000, "children": 0, "issuer_types": {"우리": "debit"}},
    issuers=["우리", "신한"],
)
rows = [
    {"card": "우리", "merchant": "스타벅스", "amount": 5_000, "used_on": "2026-03-02",
     "category_key": "커피", "payment_kind": "card", "excluded": 0},
]
report = tax.report(rows, settings, year=2026, today=date(2026, 11, 3))
print(report["by_kind"])            # 종류별 사용액
print(report["projection"]["deduction"])  # 연말 예상 공제액
```

## API

| 함수 | 설명 |
|---|---|
| `deduction(spent, salary, children, rules=None)` | 종류별 사용액 → 예상 공제액. `rules` 생략 시 최신 연도 규칙 |
| `classify(row, issuer_types, culture_allowed)` | 거래 한 건의 공제 종류. 대상이 아니면 `None` |
| `report(rows, settings, year, today)` | 거래 목록 → 종류별 합계·자료가 있는 달·연말 예상 |
| `validate_settings(payload, issuers)` | 설정 입력 검증·정규화 |
| `rules_for(year)` | 해당 연도 규칙과 대체 규칙 사용 여부 |
| `RULES`, `KINDS`, `KIND_NAMES` | 연도별 규칙, 공제 종류, 한글 이름 |

### 거래(`row`)가 가져야 하는 키

`card`, `merchant`, `actual_merchant`, `amount`, `used_on`(`YYYY-MM-DD`), `category_key`,
`payment_kind`(`card`·`manual`·`bank`), `excluded`(0/1). `payment_kind="manual"` 은 현금영수증을
받은 경우(`cash_receipt`)만 공제 대상입니다.

전통시장 사용분은 가맹점 이름으로 알 수 없습니다. 카드사 명세나 홈택스 자료에 전통시장 구분이 있으면
거래에 `market=1` 을 넣어 주세요. 그 거래는 40% 공제율(`market`)로 계산합니다. 넣지 않으면
일반 카드 사용액으로 계산합니다.

### 연도별 기준 값

공제율은 2025년·2026년 사용분이 같습니다.

| 종류 | 공제율 |
|---|---|
| 신용카드 | 15% |
| 체크카드·현금영수증 | 30% |
| 도서·공연·영화 등 문화비 (총급여 7천만원 이하) | 30% |
| 전통시장·대중교통 | 40% |

기본한도(총급여 7천만원 이하 / 초과):

| 사용 연도 | 자녀 0명 | 자녀 1명 | 자녀 2명 이상 |
|---|---|---|---|
| 2025 | 300만 / 250만 | 300만 / 250만 | 300만 / 250만 |
| 2026 | 300만 / 250만 | 350만 / 275만 | 400만 / 300만 |

추가한도(두 해 모두): 7천만원 이하 300만, 초과 200만.

`deduction()` 에 `rules` 를 주지 않으면 가장 최근 연도(2026) 규칙을 씁니다. 2025년 사용분은
`rules=tax.rules_for(2025)[0]` 을 넘기거나 `report(..., year=2025, ...)` 를 쓰세요.

## 한계

- 분류는 **가맹점 이름 키워드로 추정**합니다. 문화비는 사업자 등록 여부를 알 수 없고, 전통시장·
  현금영수증·해외 결제는 이름으로 구분하지 못합니다. 전통시장과 현금영수증은 거래의 `market`,
  `cash_receipt` 키로 직접 알려 줄 수 있습니다.
- 국세청·카드사 자료를 직접 받아오지 않습니다. 사용액은 호출하는 쪽에서 준비합니다.
- 세법이 바뀌면 `RULES` 에 새 연도를 추가해야 합니다. 없는 연도는 최신 규칙으로 계산하며
  `report()["fallback_rules"]` 로 알려 줍니다.

## 개발

```bash
uv run --with pytest --with mypy --with ruff -- python -m pytest
uv run --with mypy -- mypy src
uv run --with ruff -- ruff check src tests
```

기여 방법은 [CONTRIBUTING.md](CONTRIBUTING.md), 변경 내역은 [CHANGELOG.md](CHANGELOG.md)를 보세요.

## 라이선스

MIT. [moa](https://github.com/Tira-studying/moa)의 `tax_deduction.py` 에서 분리한 코드입니다.

---

## English

A small, dependency-free Python package that estimates the Korean year-end tax
settlement **income deduction for credit card and similar spending**
(Restriction of Special Taxation Act, Article 126-2).

- Deduction rates per spending kind (credit card, debit card / cash receipt,
  culture, traditional market, public transit) and the order in which the
  **25%-of-salary threshold** is consumed
- **Base limit** (by number of children) and **additional limit**
- Classifies a list of transactions into deduction kinds and projects the
  year-end deduction
- Input validation, full type hints, standard library only

```python
import kr_tax_deduction as tax

result = tax.deduction(
    {"credit": 20_000_000, "debit": 5_000_000, "transit": 1_000_000},
    salary=50_000_000,
    children=0,
)
print(result["deduction"])  # 3025000 (KRW)
```

Rules are included for spending in 2025 and 2026. The result is an **estimate**: the
authoritative figure comes from the National Tax Service (Hometax) year-end
settlement data. Classification relies on merchant-name keywords, so see the
limitations above (Korean) before relying on it.
