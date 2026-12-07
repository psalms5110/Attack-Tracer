# Scenario B Consolidated Review Candidate

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

기준일: 2026-11-25 KST. 팀 리뷰 요청용이며 병합/배포 승인이 아니다.

## 2026-11-28 — 최신 통합 검토 후보 (현재)

기능 기준 [#158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) `de23033532d7cc07fbfc69c6f267936d110c4190`. main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 포함, ahead 66 / behind 0, 190 files (+16872/-255). 정확한 기능 head CI 3종 및 6개 Job 모두 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422565) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) · [PG/API/Chromium + benchmark](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564). 합성 RAW 및 same-process/direct-child mapping → PostgreSQL → FastAPI → Chromium, 그래프, 탐지·상관·DB/API 성능 비교 검증. 새 단일 검토 브랜치 `release/scenario-b-v05-final-review-20261128`는 이 기능 기준에서 Markdown만 수정/추가한다. 새 PR head의 별도 CI 및 팀 승인 대기. [종합 검증 보고서](../evaluation/scenario-b-consolidated-validation-20261128.md) · [통합 검토 기록](../technical/2026-11-28/scenario-b-final-integration-candidate.md).

이전 #139–158 누적 작업은 개별 병합/종료하지 않는다. #13/#14/#20/#21은 조회 시 모두 open Draft, main과 충돌; 별도 담당자 검토 대상이며 이 후보에 추가 병합하지 않는다. 실제 Witness Collector, 단일 실제 Scenario B, 독립 Ground Truth, 공용 DB migration/복구, 운영 인증·인가·TLS, 최종 시연·병합/배포는 미완료. 실제 실험 없이 합성 시연만 진행할 경우 반드시 합성임을 표시한다.

## 2026-11-27 — 이전 안정화 Release Candidate (역사적 기록)

기능 기준 [#148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) `ee80a5f26bb983b88cf687a9e42ee529128a364f`, main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 포함(ahead 54 / behind 0, 157 files, +15464/-170). 정확한 기능 head의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354), [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) 모두 completed/success. #147 direct-child E2E도 성공. 신규 검토 브랜치 `release/scenario-b-v05-stabilized-20261127`는 위 기준에서 Markdown 문서만 추가/수정하며 기존 코드/SQL/테스트/workflow를 유지한다. #139–148은 누적 이력이며 별도 병합/종료하지 않는다. 최신 main을 다시 확인하고 새 RC head CI 및 팀 승인 후 병합을 결정한다.

[통합 검토 기록 및 승인 Gate](../technical/2026-11-27/scenario-b-stabilized-release-candidate.md). 실제 Witness Collector 및 전체 단일 Scenario B/독립 Ground Truth는 Kali 미사용으로 보류; 별도 과거 probe를 결합하지 않는다. Mapping 증거는 외부 비공개 보존, 기존 경로에 새 정책 강제하지 않음. 운영 사용자 인증/RBAC/audit/TLS 미완료로 폐쇄형 개발 환경만 검토한다. 팀 DB migration/backup/restore 및 실제 배포/병합은 미승인·미수행. #13/#14/#20/#21 독립 Draft PR은 충돌 상태로 담당자 별도 확인 대상이며 이 RC에 독립 변경을 추가 병합하지 않는다.

## 2026-11-27 — 이전 안정화 통합 검토 기준 (#139, 역사적 기록)

`integration/scenario-b-v05-stabilization-20261127`는 #137 `939405b`와 main `75a3382`의 실제 두 부모 merge `bb40da9`를 포함한다. 병합 직전 비교: ahead 43 / behind 2, 139 files; main 독립 변경 2문서, 공통 변경 경로는 progress index 하나. merge 결과 main 대비 ahead 44 / behind 0, 139 files; #137 대비 변경은 Lab 인수 문서와 progress index뿐이다. Lab 문서 blob 동일 검증 완료. 이후 통합 검토 문서만 추가한다. 기능 기준 #135 Detection 및 PG/API/Chromium CI 성공 ([Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790831), [Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790796)); #136–137 문서만 변경. 새 통합 head의 세 CI는 별도 확인해야 한다. [통합·안정화 기록](../technical/2026-11-27/scenario-b-v05-stabilization-integration.md).

이 브랜치를 다음 단일 검토 대상으로 제안한다. 아래 이전 기준과 개별 PR은 역사적 기록이다. 이전 PR의 독립 병합/종료 금지(팀 합의 전). main 직접 병합, 팀 DB migration, 실제 전체 Scenario B 및 eBPF/NAT 수집 미완료. 우선 Mapping evidence→persistence 재검증, Flow 시작/종료·보고 시각의 intake 정책, clock consistency, audit 불완전 기록 처리, 선택적 Mapping CLI를 안정화한다. 신규 기능 범위 확대보다 실제 단일 Run 및 팀 인수 우선.

## 2026-11-26 — 실측 인수 포함 이전 통합 검토 제안 (역사적 기록)

기능 기준 [#122](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122) `eea0b30ab3be5fb4b69583263196d6302753489d`는 main `3d7b2fe` 대비 ahead 27 / behind 0, 106 files (+10385/-148). #121 동일 합성 RAW→Workflow→DB/API→Chromium CI 최종 성공 ([Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914065) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914073)). #122 현재 CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329544) success · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329515) in_progress (조회 시점). 최신 통합 검토 브랜치 `release/scenario-b-v05-lab-20261126`는 #122 위의 문서 변경만 포함한다. 정확한 신규 head CI 및 담당자 승인 필요. 이전 #120은 역사적 기준이며 별도 독립 병합을 제안하지 않는다. [현장 검증 실행서](../evaluation/scenario-b-field-runbook.md). 실제 Lab, Ground Truth, 팀 DB 적용·병합·배포는 미완료.

## 2026-11-26 — 이전 v0.5 단일 Release Candidate (역사적 기록)

기능 기준: [#119](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119) `e9f496e594f47bf4f14fa4ee4353597d3157ff9b`, main `3d7b2fee63600b8c922dcfd960bd5a6f0f25701a` 포함. 비교 결과 ahead 24, behind 0, 변경 93개 (+9598/-141). 기능 기준 CI 3종 최종 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926801) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926942) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926778). 신규 RC는 해당 head 위에 문서만 추가하며 기능·테스트·workflow·SQL blob은 유지한다. RC head의 별도 CI와 팀 검토는 아직 미완료다.

팀 검토 브랜치: `release/scenario-b-v05-20261126`. [RC 인수·실행 체크리스트](scenario-b-v05-release-candidate.md). #114–119는 누적 검토 이력이며 독립 병합을 제안하지 않는다. 과거 #106 및 이전 통합 계획은 아래의 역사적 기록으로 보존한다. 실제 단일 Run, 독립 Ground Truth, 공용 DB migration/배포, 운영 Evidence 인증·인가 및 최종 시연 승인은 미완료다.

## 1. 이전 검토 기준 (#106, 역사적 기록)

최신 단일 팀 검토 후보: [PR #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106) (`a07c7d4`, base `b35dc85`). #99–105의 기능 파일 67개를 #105 head `a5e13a1`와 동일한 blob으로 통합하고 main에서 변경된 Markdown 24개를 보존했다. #105 Quality 및 PostgreSQL/API/Chromium 최종 성공, #104 Detection CI 성공( #105는 test-only 변경으로 별도 Detection 실행 없음). #106 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180672): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180665): success; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180549): success. 기능 main 병합·실측·팀 DB 적용은 미수행. 이전 PR은 독립 병합하지 않고 팀 합의 전까지 기록으로 보존한다. Dashboard 개선은 Frontend 담당자의 별도 작업으로 유지한다.

- Branch: `integration/scenario-b-final-review-20261125`
- Head: `a07c7d46883e54af3a10f3252a27b36f48f9a7b1`
- Merge parents: `b35dc85409161372fcbbb4738b92d4b18f8a8c4f` (main), `a5e13a1b20be1a8708b8da4f477b5b04c0d58214` (#105).
- Three-way common baseline: `cc14cb1d657b768939e2d1ecb0c446b23a00fadb`.
- 67 feature files (+7057/-138), no conflicting paths. All other files match the main snapshot exactly.
- #106 supersedes #99–105 as proposed review target. Earlier drafts #75–96 remain available for component review, not additional independent merges. Historical Lab PR #13/#14/#20/#21 remain outside this consolidation.

## 2. 검토 담당 및 인수 조건

| 담당 영역 | 필수 확인 | 승인 상태 |
| --- | --- | --- |
| Detection / Correlation | DET-001–004, reviewed Run/identity/links, candidate semantics, deterministic replay, Reason/Path contract, unknown confidence | 대기 |
| Backend / Data | 9→10 additive migration, actual schema drift, backup/restore, DB role/grants, transaction/duplicate rollback, metadata projection and access gate | 대기 |
| Frontend / Visualization | 기존 디자인 유지, opt-in API 경로/응답 계약, mock/actual 분리, reference integrity; Dashboard 개선 별도 브랜치에서 협의 | 대기 |
| Telemetry / Lab | 실제 RAW 기록, 동일 Run 및 UTC 정렬, service identity, 요청-프로세스 및 소켓-Flow 검토 근거, 독립 ground truth | 대기 |
| 전체 팀 | 새 CI 성공, 실제 Run 및 평가 결과 검토, 병합 순서 합의 | 대기 |

## 3. 통합 및 검증 순서

1. Confirm the exact current v0.5 RC head and its CI; if main advances compare again before approving. The #106 head below is historical.
2. Review the code in one PR, not seven independently merged stacked PRs. Preserve previous component PRs until agreement.
3. Coordinate Frontend work against this candidate or an explicitly agreed base. This does not include the separately requested new dashboard charts or interactive graph.
4. On authorized disposable database copy, validate actual schema, privileges, backup and restore, migration rollout and private binding retention. Do not apply SQL to shared DB simply because CI passed.
5. Obtain a real reviewed Run from the authorized Lab and execute the documented offline runner against normalized Events. No manually invented mapping, review flag, or ground-truth label. If required evidence is absent, record partial/inconclusive result.
6. Compare real observations with stored candidate, Timeline/Path references and independent labels. Distinguish synthetic regression from real measurement. Follow [Evaluation and Demo Plan](evaluation-and-demo-plan.md).
7. Team agreement before feature merge. Recheck CI/branch state and only then resolve superseded PRs with links to the consolidated review. No deletion or forced branch update.

## 4. 남은 한계

Synthetic full candidate: 8 Events, 5 Detections, 4 Reasons, 9 Nodes, 11 Edges. This is not real attack evidence. Actual full Scenario B, independent labels, review authentication, role-based Evidence authorization, duplicate candidate aggregation policy, deployment and final demonstration still require separate verification. No new logic was introduced by #106, but new CI is required on the combined head.
