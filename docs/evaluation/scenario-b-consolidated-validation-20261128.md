# Scenario B v0.5 — 종합 검증 및 팀 인수 보고서

2026-11-28 KST · Phase 07-H · 검토 제안 (팀 승인 전)

## 1. 검증 기준과 결론

기능 기준 [#158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) `de23033532d7cc07fbfc69c6f267936d110c4190`. main `75a3382ca7e3db9b0001625a2a921ff3a826447d`과 merge-base 일치, 66 commits ahead / 0 behind, 190 changed files (+16872/-255). 변경 분포: Detection 78, Backend 30, Frontend 24, docs 53, workflows 3, lab 1, README 1. 수치는 기능 기준의 비교이며 신규 RC의 문서 diff는 별도이다. 현 단계는 합성 통합 검증 완료 / 실제 현장 검증 및 팀 인수 대기이다. 공식 팀 진행률은 갱신하지 않는다.

## 2. 정확한 기능 기준 CI 근거

| 검증 | 실행 | Job | 상태 |
| --- | --- | --- | --- |
| Detection/Incident contract, unit, benchmarks | [46025422565](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422565) | 140595472631 | success |
| Frontend unit/Lint/Build | [46025422618](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) | 140595472733 | success |
| Backend API/ingestion | [46025422618](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) | 140595473065 | success |
| PostgreSQL/API integration | [46025422564](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564) | 140595473788 | success |
| Chromium with real disposable DB | [46025422564](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564) | 140595850985 | success |
| PostgreSQL/ASGI performance | [46025422564](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564) | 140595473541 | success |

CI runs are associated with exact PR head; PR merge-checkout tests are not proof of future main after further edits. The new review branch adds Markdown only and must be checked separately. No manually executed local suite is claimed by this review.

## 3. 기능 검증 추적표

| 영역 | 확인 범위 | 보류/제약 |
| --- | --- | --- |
| RAW/normalization | 3 source parsers, prepare/intake, Flow interval/report window, audit enriched/partial groups | 실제 source coverage, rotation, capture completeness |
| DET-001–004 | contract/unit, differential exact output, time boundaries, conservative rules | 실제 공격 판정률 및 관측 기회 |
| Correlation | mutual uniqueness, reviewed links, missing/competing candidate withholding | 시간 근접성만으로 인과관계 확정 금지 |
| Witness mapping | synthetic same-process/direct-child, replay binding, tuple/SNAT, lineage, clock checks | operation-time real socket/FD/cookie/lineage/NAT, independent review |
| Persistence | isolated PG new insert, rollback, duplicate reject, migration fixture, readback | 실제 팀 DB schema/restore/privileges, full row audit under concurrent edits |
| API | page/detail/Timeline/Path, metadata-only Evidence, token gate, no-store, batch paired exact response | all preview APIs local only; production identity/RBAC/audit/TLS absent |
| UI | actual API → Chromium, graph identity/direction/strokes/selection, list fallback, missing/error | manual visual/accessibility review, Frontend approval |
| Evaluation | replay-bound predictions and independent label contract, multi-run aggregate implementation | actual labels, sample size, TP/FP/TN/FN and metrics unavailable |

합성 complete fixture shape: same-process 8 normalized Events / 4 Detections, Incident 7 Events / 4 Detections / 3 Reasons; direct-child 9 normalized Events with same Incident counts. 해당 fixture에 한정한다. 별개 실제 benign probe와 Recon-Web 실행은 full Scenario B가 아니다.

## 4. 성능 결과와 해석

| 대상 | 기존 → 개선 P50 | 근거 |
| --- | --- | --- |
| DET-001 2048 dense single-port | 360.90→18.66ms | [#154](../technical/2026-11-27/scenario-b-det001-lazy-bound.md), 19.34x |
| Recon-Web 128×128 dense competition | 27.157→13.592ms | [#153](../technical/2026-11-27/scenario-b-recon-web-index-optimization.md), 49.95% 감소; #154 재측정 45.66% |
| Detection 100 rows | 129.859→16.580ms; 202→3 SQL | [#157](../technical/2026-11-28/scenario-b-batch-page-optimization.md) |
| Incident 32 rows | 106.073→19.169ms; 226→6 SQL | #157 |
| Timeline 7 Events/3 Reasons | 10.452→5.561ms; 14→6 SQL | [#158](../technical/2026-11-28/scenario-b-batch-detail-optimization.md) |
| Incident detail | 5.554→4.970ms; 7→5 SQL | #158 |
| Attack Path | 6.021→5.436ms; 8→6 SQL | #158 |

각 비교는 동일 runner 내 독립 합성 workload. 알고리즘 3 samples, 주 API 20 paired samples, P95 descriptive. 작은/빈 입력 회귀와 CI 실패 이력도 [성능 종합 보고서](scenario-b-synthetic-performance-summary.md)에 보존. Speedups를 곱하거나 전체 처리량/실제 성능으로 일반화하지 않는다. Network/TLS, concurrency, RSS, large children, real Lab throughput 미측정. SQL counts는 SQLAlchemy cursor executions이며 실제 round-trip/commit/driver ping과 다르다.

## 5. 제한적 소스 검토와 잔여 위험

이번 검토는 정확한 head의 Evidence gate/route, mapping persistence/CLI, 기존 field gates 및 실제 CI 작업을 확인한 targeted review이다. 전체 190개 변경 파일의 수동 line-by-line audit가 아니다.

| 위험 | 근거 및 현재 통제 | 승인/대응 조건 |
| --- | --- | --- |
| 공개 노출 | full Evidence만 shared Bearer gate, 나머지 preview route에는 사용자 인증 없음 | 공개 배포 금지; private network / proxy / RBAC / audit / TLS 검토 |
| 민감 정보 | metadata bounded booleans, 그래프 안전 projection, heuristic sanitizer, no-store | arbitrary descriptions/IDs/labels의 비밀값 가능성, manual review 및 최소 접근; no-store는 인증 아님 |
| 증거 신뢰 | mapping replay compares canonical input; external_review_authenticated=false / capture_completeness_verified=false / mapping_evidence_persisted=false | 외부 독립 자료 및 원본 private retention; 자동 승인 금지 |
| DB 안전성 | explicit insert confirmation, replay, loopback destination and database check, atomic rollback | loopback may be tunnel; owner must verify actual destination, backup/restore, migration and privileges; uncertain commit no auto retry |
| 성능/일관성 | bounded page, 1000-ID chunks, fixture snapshot unchanged | READ COMMITTED not repeatable snapshot; child collection size unbounded, large/concurrent workload untested |
| 현장 관측 | 이전 metadata/benign probes and field readiness report | separate approved smoke and operation-time witnesses; no merging unrelated runs |

Source references: [Evidence gate](../../backend/app/api/evidence_access.py), [API routes](../../backend/app/api/routes.py), [Mapping persistence](../../detection-correlation/detection_engine/mapping_persistence_workflow.py), [CLI](../../detection-correlation/detection_engine/mapping_workflow_cli.py), [Field gates](../technical/2026-11-27/scenario-b-witness-field-gates.md), [Lab handoff](../progress/2026-11-27/telemetry-lab-readiness-and-handoff.md). No new exploit tests, security certification or remediation claim.

## 6. 최종 승인 게이트 및 작업 순서

| Gate | 담당 영역 | 완료 판정 기준 | 상태 |
| --- | --- | --- | --- |
| G1 기능 기준 CI | 전체 | exact #158 head 3 workflows/6 jobs success | 완료 (합성) |
| G2 통합 후보 | 전체 | 최신 main 비교, 코드 blob 보존, 신규 RC CI, 충돌/독립 PR 확인 | 후보 준비, 신규 CI/승인 대기 |
| G3 현장 수집 | Telemetry/Lab | 별도 승인된 smoke, process/socket/tuple/NAT/clock evidence 및 scope | 보류 |
| G4 독립 실측 | Detection/Correlation + Lab | 동일 실제 Run, 독립 review/labels, replay 및 평가 기회 확인 | 보류 |
| G5 DB 인수 | Backend | 별도 승인 DB, schema/migration, backup/restore, privilege, readback | 대기 |
| G6 UI 인수 | Frontend | actual graph/list/Timeline manual visual and accessibility check, mock/real distinction | 대기 |
| G7 시연/병합 | 전체 | exact RC approval, actual validation scope documented, release/rollback decision | 대기 |

실제 Run을 확보하기 전에는 [Field runbook](scenario-b-field-runbook.md)의 중단 조건을 유지한다. 실제 label 없는 Precision/Recall/F1/FPR은 N/A로 유지하며 synthetic fixture count를 confusion matrix에 넣지 않는다. 최종 제출이 실측을 요구하면 G3/G4가 충족되어야 한다. 합성만 시연하도록 팀이 결정하더라도 real attack validation complete라고 발표하지 않는다. 운영 배포는 별도 인증 및 환경 승인이 필요하다.

## 7. 팀 인수 의사결정 기록 (빈 양식)

- 검토한 정확한 RC SHA: 미확정
- 담당별 승인 및 검토 일자: 미기록
- 시연 범위(합성/실측): 미합의
- 실제 Run 및 독립 Ground Truth: 미확보
- DB migration/복구 및 운영 접근: 미승인
- main 병합/배포 결정: 미승인

[Release readiness](../history/release-readiness.md) 및 [최종 검토](../history/scenario-b-final-review.md) 참조. 과거 개별 PR은 팀 합의 전 별도 병합/종료하지 않는다. 공식 진척도나 배포 여부를 변경하는 문서가 아니다.

## 8. #159 exact integration candidate verification and reproduction

Exact head `113b4389719fd15e7976d8b82191d0123e8fe7bd`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194739) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194901) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915) all completed/success, all 6 jobs success. #159 adds Markdown only over #158; current code benchmark and CI results remain separate from real Lab. [설치·실행 재현 가이드](../history/reproduction-guide.md) records exact observed dependencies, CI result counts, known three lint warnings, no-DB local commands and CI-only seed boundary. G2 CI verified at #159; team approval remains pending. New guide PR head is separate; no local run or final approval claim.

## 9. Phase 07-J 시연 준비

[최종 시연 실행서](scenario-b-demo-runbook.md)에서 최신 fixture 기준, 제안 발표 순서 및 리허설 체크포인트를 정리했다. #160 exact CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. 기존 #159 전체 CI는 성공 상태 유지. 실제 시연용 DB, 독립 재현, 발표 범위, 실측 및 팀 승인은 미확정. 새 PR은 문서만 추가하며 G3–G7 완료로 표시하지 않는다.
