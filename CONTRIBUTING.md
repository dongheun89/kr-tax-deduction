# 기여 안내

버그 제보, 세법 개정 반영, 문서 수정 모두 환영합니다.

## 개발 환경

```bash
python -m venv .venv
.venv/bin/pip install -e ".[test]" ruff mypy
.venv/bin/pytest
.venv/bin/ruff check src tests
.venv/bin/mypy
```

PR을 올리면 CI가 Python 3.10–3.13에서 같은 검사를 돌립니다.

## 세법 규칙을 바꿀 때

- 공제율·한도는 `src/kr_tax_deduction/rules.py` 의 `RULES` 에 연도별로 둡니다.
  기존 연도 값을 고치지 말고 새 연도를 추가해 주세요.
- 근거 조문(조세특례제한법 제126조의2 해당 항)이나 국세청 안내 링크를 PR 설명에 적어 주세요.
- 바뀐 값마다 `tests/test_core.py` 에 계산 예시를 하나 이상 추가해 주세요.

## 개인정보

이슈·PR·테스트에 실제 카드 내역, 가맹점 결제 기록, 급여 정보를 올리지 마세요.
재현에는 지어낸 숫자를 써 주세요.

## 릴리스 (메인테이너)

1. `pyproject.toml` 과 `src/kr_tax_deduction/__init__.py` 의 버전, `CHANGELOG.md` 를 갱신합니다.
2. GitHub에서 `vX.Y.Z` 태그로 릴리스를 게시하면 `publish.yml` 이 PyPI에 올립니다.
3. 최초 1회: PyPI → Publishing → *Add a pending publisher* 에서
   owner `dongheun89`, repository `kr-tax-deduction`, workflow `publish.yml`,
   environment `pypi` 로 등록합니다.
