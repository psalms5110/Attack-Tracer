# Development Log — 2026-11-23 Local Incident·Event 상세 및 Evidence 보안 경계

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-23 (KST, 관련 PR 생성일 기준) |
| Work Area | Shared Integration · Frontend / Backend |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #76](https://github.com/psalms5110/2026-fall-semester-capstone/pull/76), [PR #79](https://github.com/psalms5110/2026-fall-semester-capstone/pull/79), [PR #80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80), [PR #81](https://github.com/psalms5110/2026-fall-semester-capstone/pull/81), [PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

Mock 화면과 실제 로컬 조회를 구별하며 Incident/Timeline/Attack Path/Event 참조를 안전하게 표시하고 Evidence 응답 노출 위험을 완화한다.

## 3. Work Performed

- #76: 명시적인 Local Incident 상세 모드, 읽기 전용 조회, Timeline 탭, 오류 및 Retry, ID/시간/참조 검증.
- #79: 저장된 Attack Path를 선택 시 조회하고 Observed/Inferred, Reason/Event 참조를 표시. 자유 입력 label/relation은 화면 상태에 전달하지 않으며 404와 503을 분리한다.
- #80: Local Event 상세와 클릭 시 Evidence 메타데이터 표시. UI가 원문을 표시하지 않아도 HTTP 응답에는 정제 원본/참조가 포함될 수 있다는 경계 확인.
- #81: #75~80의 통합 preflight, 중복 라우팅·Header·Events E2E 변경 조정. 각 PR을 승인한 릴리스가 아니라 동시 적합성 검토용이다.
- #82: 서버 metadata-only Endpoint와 raw Evidence fail-closed 토큰 검증, no-store 및 인증 전 Repository 조회 방지. Frontend가 metadata 응답의 허용 필드만 받도록 수정.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #76](https://github.com/psalms5110/2026-fall-semester-capstone/pull/76) | `dc41091` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45140814462) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45140814474) |
| [PR #79](https://github.com/psalms5110/2026-fall-semester-capstone/pull/79) | `5c1f265` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45152575159) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45152575142) |
| [PR #80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80) | `c6f4c81` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45161632378) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45161632214) |
| [PR #81](https://github.com/psalms5110/2026-fall-semester-capstone/pull/81) | `1f81fc0` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45163445702) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45163445698) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45163445853) |
| [PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) | `2b39703` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45170874694) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45170874560) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45170874588) |

## 5. Deliverables

- [docs/technical/2026-11-23/merge-review-and-demo-checklist.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/c6f4c81c5e25accd94e4cbc8d416033d7f197b18/docs/progress/2026-11-23/merge-review-and-demo-checklist.md)
- [PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82)의 변경 파일 및 API 계약

## 6. Issues & Limitations

공유 토큰은 사용자별 RBAC, 객체별 인가, 감사, HTTPS의 대체물이 아니다. #82는 #81 기반 별도 Draft이며 #95 전체 브라우저 검증에 포함되지 않았다. 실제 원본 증거와 운영 배포는 미검증이다.

## 7. Next Steps & Dependencies

최신 통합 브랜치에 안전한 metadata 및 접근 정책을 재적용하고 회귀 테스트한다. #76/#79/#80/#81의 중복 변경을 검토한다.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
