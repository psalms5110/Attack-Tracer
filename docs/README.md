# Attack Tracer — Documentation

현행 사용·설계·검증 문서와 개발 기록을 구분하는 문서 진입점이다. 현재 시스템을 이해하려면 아래 문서부터 읽는다.

## Start here

| Document | Purpose |
| --- | --- |
| [Project Overview](project-overview.md) | 문제 정의, 시스템 구성 및 전체 분석 흐름 |
| [Project Scope](project-scope.md) | 구현 범위와 보안 경계 |
| [User Guide](../USER_GUIDE.md) | 화면 사용법 및 결과 해석 |
| [Integration Guide](integration-guide.md) | 독립 환경의 설치·실행·통합 검증 |
| [Technical Design](scenario-b-technical-design.md) | 탐지·상관분석·Witness·저장 및 API의 설계 |
| [Validation & Limitations](validation.md) | 확인된 결과, 합성/실측 구분과 후속 검증 |

## Technical reference

| Area | Entry point |
| --- | --- |
| Detection | [Rule catalog](detection/event-catalog.md), [Detection scope](detection/detection-scope.md) |
| Correlation | [Correlation model](correlation/correlation-model.md), [Incident reconstruction](correlation/incident-reconstruction.md) |
| Data | [Normalization](data/normalization.md), [Database schema](data/database-schema.md) |
| API & schemas | [Specifications](specs/README.md) |
| Frontend | [Screen flow](frontend/screen-flow.md), [UI naming](frontend/ui-naming.md) |
| Lab | [Lab README](../lab/README.md), [Infrastructure validation](infrastructure/aws-lab-server-validation.md) |
| Evaluation | [Detection & Correlation Evaluation](evaluation/detection-correlation-evaluation.md), [Field Runbook](evaluation/scenario-b-field-runbook.md) |
| Evidence | [Source recovery](evidence/WEB-001-source-recovery.md) |

## Development history

- [Progress](progress/README.md): 날짜·작성자별 개발 이력.
- [Technical Records](technical/README.md): 구현·실험·오류 분석의 상세 근거.
- [Historical Records](history/README.md): 날짜별 상태 보고, 이전 버전 가이드, 검토 후보, 초기 협업·개발 계획.
- [Role-specific records](roles/): 개발 당시 담당 영역별 지침과 기록.

과거 계획 및 검토 후보는 당시의 기록이며 현재 실행·승인·검증의 기준이 아니다.

## Maintenance

현행 상태는 Validation 문서 하나에서 갱신한다. 같은 주제의 날짜별 상태 보고서를 최상위에 반복 생성하지 않는다. 변경 결과는 Progress, 상세 근거는 Technical Records에 기록한다. 과거 PR·CI 링크는 원본 비공개 저장소의 역사적 자료일 수 있다. 합성 검증과 실제 실측을 구분하고 민감정보 원문 및 인증정보는 문서에 포함하지 않는다.
