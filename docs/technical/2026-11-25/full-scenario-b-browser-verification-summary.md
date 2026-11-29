# Development Log — 2026-11-25 Full Scenario B Chromium 브라우저 검증 및 비교 오류 수정

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST, 관련 PR 생성일 기준) |
| Work Area | Shared Integration · Frontend / Detection |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

실제 DB→FastAPI→Vite→Chromium에서 전체 후보와 부분 후보의 표시 및 시간·증거 참조를 검증한다.

## 3. Work Performed

- #86의 local Incident detail/Timeline/Attack Path 관계 목록을 재사용. 기존 6 Event/3 Detection을 재검증하고 Host/Outbound 2 Event/2 Detection을 추가한다. 전체 후보 8 Event/5 Detection/4 Reason, 9 node/11 edge(Observed 8 / Inferred 3).
- 최초 [통합 실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45422000461)에서 DB/API와 Recon-Web 브라우저 회귀는 성공했으나 full seed의 공유 Detection 비교에서 실패하여 전체 브라우저 단계는 실행되지 않았다.
- 수정 commit 6444614: Producer의 6자리 소수점 UTC와 Repository의 0 소수점 생략 형식 차이를 정규화하되 다른 모든 필드 비교를 유지하고 불일치 필드명만 진단한다.
- 수정 후 실제 전체 후보 데이터 추가 및 Chromium 단계 성공. Timeline 순서, lazy Attack Path 요청, Reason/Event 참조, 부분 후보 재조회, GET only 및 화면 비공개 필드 미노출 검사 통과.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) | `6444614` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638332) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638459) |

## 5. Deliverables

- [docs/technical/2026-11-25/scenario-b-browser-roundtrip.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6444614f31a077df3517b180c6f01eb20555459e/docs/progress/2026-11-25/scenario-b-browser-roundtrip.md) (기존 구현 브랜치의 상세 개발 기록)

## 6. Issues & Limitations

관계 목록을 표시하며 노드 그래프 캔버스는 아니다. 실제 RAW→UI 전체 실행, Evidence drill-down과 #82 보안 통합, 운영 환경 및 실측은 별도다.

## 7. Next Steps & Dependencies

실제 auditd RAW 입력 지원과 기존 수집·분석 파이프라인의 통합 검증.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
