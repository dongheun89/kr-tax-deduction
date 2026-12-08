# Changelog

형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/)를 따르고,
버전은 [Semantic Versioning](https://semver.org/lang/ko/)을 따릅니다.

## [Unreleased]

## [0.2.0] - 2026-12-08

### Added

- `classify()` / `report()`: 거래의 `market` 키로 전통시장 사용분(40%)을 표시할 수 있습니다.
  이전에는 거래 목록만으로는 전통시장 공제가 계산되지 않았고 `adjustments` 로만 더할 수 있었습니다.
- 2025년 사용분 규칙(`RULES[2025]`). 기본한도가 자녀 수와 무관한 점만 2026년과 다릅니다.
  이전에는 2025년을 2026년 규칙으로 대체해 계산했습니다.

### Changed

- `report()` 의 연말 예상(`projection`)이 남은 달을 지금까지의 종류별 비중대로 채웁니다.
  이전에는 예상분을 전부 신용카드(15%)로 계산해, 체크카드·대중교통 위주 사용자의 예상 공제액이 낮게 나왔습니다.

## [0.1.0] - 2026-12-07

첫 공개 버전.

### Added

- `deduction()` — 종류별 사용액에서 신용카드 등 소득공제 예상액 계산
  (총급여 25% 최저사용금액 차감 순서, 기본한도·추가한도 반영).
- `classify()` — 거래 한 건의 공제 종류 판정(신용·체크·문화·전통시장·대중교통).
- `report()` — 거래 목록에서 종류별 합계와 연말 예상 공제액.
- `validate_settings()` — 총급여·자녀 수·카드사 구분 입력 검증.
- `rules_for()`, `RULES` — 2026년 사용분 규칙. 없는 연도는 최신 규칙으로 대체하고 알려 줌.
- 타입 힌트(`py.typed`), 런타임 의존성 없음.

[Unreleased]: https://github.com/dongheun89/kr-tax-deduction/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/dongheun89/kr-tax-deduction/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/dongheun89/kr-tax-deduction/releases/tag/v0.1.0
