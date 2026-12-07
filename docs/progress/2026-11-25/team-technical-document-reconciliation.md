# Development Log — 2026-11-25 미병합 기술 문서 통합

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Shared Documentation · Detection / Correlation |
| Status | Documentation-only integration |
| Basis | main `8cae673` (#97 문서 병합 직후), 기존 Draft PR #13/#14/#20/#21 및 #75–#96 |

## 1. Objective

이전 작업 PR의 상세 기술 문서 및 변경안이 기본 브랜치에서 보이지 않는 문제를 해결한다. #97에서 작성한 요약 일지는 유지하고, 원본 설계와 검증 상세를 main에서 열람 가능하게 한다.

## 2. Work Performed

- 열린 기존 Draft 25건의 Markdown 변경 파일을 비교하여 새 기술 문서·상세 개발 기록 20개를 보존했다. 초기 #14 README는 현재 Backend README를 덮어쓰지 않고 역사적 문서로 분리했다.
- 원본 PR 및 commit, 당시 상태, 확인한 CI와 후속 변경을 명시했다. 초기 Lab 도구는 실행·검증되지 않은 역사적 문서로 표시했다.
- 루트 및 모듈 README, 규칙 카탈로그, API 계약, Frontend 화면 흐름에 미병합 변경안을 별도 구획으로 정리했다. #77의 Offline 평가 CLI 세부 계약도 포함한다.
- Progress 요약과 복원한 상세 이력을 연결하고 [Technical Document Index](../../history/technical-document-index.md)를 추가했다.

## 3. Verification & Limitations

이번 작업은 Markdown 변경에 한정한다. 코드의 새로운 실행, 통합 CI, 실제 Lab/DB 검증, 역할 재배정 및 기능 PR 병합을 수행하지 않는다. 문서의 실행 예시는 원본 구현 브랜치 기준이며 main에서 바로 실행 가능한 명령으로 보장하지 않는다. 이후 기능 통합 시 현재 계약과 일치하는지 재검토한다.
