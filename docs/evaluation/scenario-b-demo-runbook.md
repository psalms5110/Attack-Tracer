# Scenario B v0.5 — 최종 발표 및 시연 실행서

> 2026-12-06: [최신 중간점검](../history/project-status-2026-12-06.md) 및 [v0.7 사용자 가이드](../integration-guide.md)를 우선 확인한다. 실제 전체 Scenario B가 미완료이면 합성 Local Demo를 명시하고 별도의 제한 실측을 구분하여 발표한다. 최종 승인 SHA 및 리허설 결과는 별도 기록한다.


2026-11-28 KST · Phase 07-J · 팀 검토용 / 리허설 미실행

기능 기준은 #158 `de23033532d7cc07fbfc69c6f267936d110c4190`, 최신 main 대상 통합 후보는 [#159](https://github.com/psalms5110/2026-fall-semester-capstone/pull/159) `113b4389719fd15e7976d8b82191d0123e8fe7bd` (3 workflows / 6 jobs success). 실행 문서는 [#160](https://github.com/psalms5110/2026-fall-semester-capstone/pull/160) `92fad5d97d446f6f21718ebee9500b2558e7295c`; 조회 시 [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. 새 문서의 CI 및 팀 승인 별도. 실제 전체 Run·독립 Ground Truth·승인된 시연 DB 미확보. 시연을 위한 공격 실행, DB 쓰기, AWS 변경, 배포를 이 문서가 수행하지 않는다.

## 1. 시연 목표 및 데이터 유형

목표: 서로 다른 센서 관측을 공통 Event로 정규화하고, 탐지·검토된 상관관계·Incident 후보·저장된 관계 그래프를 일관된 참조로 연결하는 과정과, 근거가 부족하면 완전한 후보 생성을 보류하는 정책을 설명한다.

| 시연 유형 | 자료 | 허용되는 설명 |
| --- | --- | --- |
| Sample UI (Mode A) | Frontend 기본 Mock, DB 불필요 | UI 레이아웃, 목록, Sample 상세; 실제 분석 결과 아님 |
| Offline synthetic (Mode B) | 기존 RAW/Mapping 회귀 fixture | 입력·재실행·완전/부분 후보 정책; DB 미접속 |
| Integrated synthetic (Mode C) | 기존 CI의 실제 격리 PG/API/Chromium | 동일 합성 후보의 저장/조회/그래프 자동 검증; 실제 공격 결과 아님 |
| Field partial | 11/19 Recon-Web, 11/26 별개 정상 probe 기록 | 해당 실제 관측 범위만; 서로 결합 금지 |
| Field complete (Mode D) | 같은 실제 Run + 독립 검토/labels + 승인 DB | 모든 Gate 통과 후에만 실측 전체 시연; 현재 미확보 |

CI 종료 후 해당 서버 주소는 열리지 않으며 저장된 screenshot/video artifact는 제공되지 않는다. Mode A만으로 Local Incident/Attack Path의 실제 그래프를 볼 수 없다. 완전한 live 화면 시연은 별도 승인된 시연용 DB에 synthetic 또는 real 데이터를 적법하게 준비한 뒤 리허설해야 한다. CI-only seed의 guard를 우회하지 않는다. 현재는 A/B + C 검증 로그 + 실제 부분 결과를 기본 대체 시연으로 준비한다.

## 2. 발표 순서 (10분 제안, 실제 발표 시간 미확정)

| 구간 | 화면 / 자료 | 설명 및 확인 기준 |
| --- | --- | --- |
| 00:00–01:00 | 문제와 목표 | 단일 센서 로그로는 전체 사건을 설명하기 어렵다; Lab과 플랫폼 분리 |
| 01:00–02:00 | [기술 설계](../scenario-b-technical-design.md) | Nginx/Suricata/auditd → Common Event → DET-001~004 → Correlation → Incident → DB/API/UI |
| 02:00–03:00 | Sample Dashboard / Event | Sample Data 명시, 목록/상세, 실제 데이터 자동 대체 없음 |
| 03:00–04:30 | Offline synthetic tests / RAW 검증 근거 | 세 출처 정규화, review_required, candidate_preview, replay와 partial rejection |
| 04:30–07:00 | 승인된 Local 화면 또는 기존 C CI 검증 로그 | 동일 ID의 7 Events/4 Detections/3 Reasons; Timeline·Attack Path·metadata; 화면 미준비 시 로그로만 설명 |
| 07:00–08:00 | 실제 부분 검증 기록 | 11/19 동일 Recon-Web와 11/26 정상 probe를 별개로 소개 |
| 08:00–09:00 | 성능 비교 및 한계 | 같은 runner paired median, 정확한 SQL cursor 횟수, 실제 정확도/운영 SLA 미측정 |
| 09:00–10:00 | 결론 및 남은 작업 | 독립 witness, 실제 단일 Run, 평가, 최종 인수/승인 |

발표 시간은 팀/교수 요구에 맞춰 조정한다. 사용 가능한 시연 환경이 결정되기 전 실제 화면이나 실측이 확보됐다고 표시하지 않는다.

## 3. 리허설 사전 준비

- 정확한 승인 SHA, private repo 접근, Node 24/Python 3.11 및 lockfile, 실행 환경 확인. [재현 가이드](../history/reproduction-guide.md) 기준을 따른다.
- Sample 화면은 별도 개발 서버의 loopback 포트에서만 시작한다. 공유 PC에 DB 비밀값/실제 로그/토큰을 복사하지 않는다.
- Local 화면은 Backend 담당자의 별도 격리 DB 및 schema/migration/복구 승인, 준비된 fixture의 expected Incident ID 및 종류가 있어야 한다. 실제 자료를 올리기 전에 비공개 검토한다.
- 발표 전 A/B 실행 성공 여부 및 C의 exact workflow success를 확인하고, 실제 화면을 캡처할 경우 개인정보/ID/비밀값/로그를 검토한다. 검증 기록에 존재하지 않는 캡처를 만들어 실측 화면으로 제시하지 않는다.
- 실측 시연 D는 [Field runbook](scenario-b-field-runbook.md)의 승인 및 독립 증거 Gate를 먼저 만족해야 한다. 실제 실험 미완료이면 A/B/C로 전환한다.

## 4. 발표 중 안전한 실행 (DB 없는 경로)

A의 전체 준비/실행은 재현 가이드 3–4절을 따른다. 화면에서 Sample Data, Events, Detections, Incidents 메뉴, Sample 상세의 링크 및 빈 상태를 확인한다. 승인된 Local API가 없으면 Load local API/Load local results를 사용하지 않는다.

B의 프로젝트 루트/전용 venv 준비는 재현 가이드 5절을 따른다. 전체 테스트 대신 발표에서 사용할 좁은 회귀 경로를 아래에 명시한다. 이 명령은 기존 테스트 클래스/메서드에서 추출한 제안으로, 이 명령 조합 자체를 로컬에서 실행한 것은 아니다. DB 환경변수를 제거한 전용 shell에서 실행한다.

```bash
PYTHONPATH=backend:detection-correlation:detection-correlation/tests \
python -m unittest -v \
  test_scenario_b_raw_workflow.ScenarioBRawWorkflowTests.test_three_source_full_candidate_and_exact_workflow \
  test_mapping_workflow_cli.MappingWorkflowCLITests.test_offline_chain_replay_plan_private_no_overwrite \
  test_mapping_workflow_cli.MappingWorkflowCLITests.test_partial_analysis_and_replay_not_storage
```

예상: 3 tests OK. 첫 테스트는 RAW 3-source, 8 normalized Events, 합성 Detection 출력 5건(DET-002 두 관측 포함), Incident Event membership 7 및 `candidate_preview`를 검사한다. 두 번째는 synthetic mapping의 analyze/replay/plan을 검사하고 engine 생성 호출이 없는지 확인하며 0600/no-overwrite를 검증한다. 세 번째는 reviewed Web–Host 연결 누락 시 analyze/replay exit 5, plan exit 2 및 `no_complete_candidate`를 검사한다. 결과는 assertion 기반 pass/fail이며 CLI 내부 JSON 전체를 출력하는 데모가 아니다. 실제 review/approval을 생성하거나 외부 공격을 하지 않는다. 실패하면 그대로 기록하고 기존 CI 증거를 사용한다.

## 5. 동일 합성 후보의 검증값

각 행은 서로 다른 fixture 또는 모드다. 행의 수치를 더하거나 같은 Incident로 합치지 않는다.

| fixture | 전체 normalized Events | 탐지 출력 | Incident 내 Events / Detections / Reasons | 의미 |
| --- | ---: | ---: | --- | --- |
| RAW three-source | 8 | 5 | 7 / 4 / 3 | DET-002 양쪽 센서 관측을 포함한 검증; 저장 membership 별도 |
| same-process mapping | 8 | 4 | 7 / 4 / 3 | 합성 same-process 독립 witness 계약 |
| direct-child mapping | 9 | 4 | 7 / 4 / 3 | 합성 부모–자식 lineage와 child 연결 |
| incomplete mapping | 해당 fixture에 따름 | 부분 결과 | complete Incident 없음 | reviewed link 누락 → plan 거부 |

RAW 5 Detection은 보고서 전체의 결과이며 Incident에 귀속되는 4 Detection과 구별한다. 세 완전 fixture의 Chromium 테스트는 동일 저장 Incident ID, Candidate, Not scored, Timeline 7개 Event, Inferred edge 3개와 실제 저장 그래프의 정확한 Node/Edge 집합을 비교한다. Node/Edge 총수는 해당 실행의 expected graph에서 확인하고 과거 optional HTTP pair fixture의 9 Nodes/11 Edges를 복사하지 않는다.

## 6. Local UI 시연 체크포인트 (승인된 DB가 준비된 경우에만)

| 순서 | 실제 UI 동작 | 확인 / 중단 조건 |
| --- | --- | --- |
| 1 | Dashboard의 Sample Data 표시 | 요약 카드/Recent/Relationships가 Mock임을 설명 |
| 2 | Events → Load local API → Apply / Next / Previous | 실제 API 조회 구분; 빈 결과 또는 오류도 그대로 표시 |
| 3 | Local Event 행 → Local Event Detail → Load evidence metadata | metadata-only, raw_ref/로그 원문 미표시; Full Evidence 조회하지 않음 |
| 4 | Dashboard → Local Detection / Incident API Preview → Load local results | 준비된 fixture 종류 및 정확한 Incident ID 확인; 20개 제한된 preview에서 대상이 없으면 승인된 방법으로 찾거나 중단 |
| 5 | 대상 행 → View local detail → Overview | Candidate, Not scored 및 7 Events / 4 Detections / 3 Reasons (지정 synthetic fixture 한정) |
| 6 | Timeline | 7 Event의 ID와 observed_at 순서가 기대값과 동일; 보고 시각을 실제 행위 시각으로 단정하지 않음 |
| 7 | Attack Path → Stored relationship graph | 정확한 저장 관계, Observed 실선 / Inferred 점선 및 방향 화살표, 선택한 관계의 reason_id/Event 참조 |
| 8 | Select relationship / Zoom in / Reset graph | 참조가 동일하고 100→125→100% 동작, 관계 목록 유지 |

Graph의 원형 배치는 시간 순서를 표현하지 않는다. 관계는 추론 후보이며 실제 인과관계의 증명이 아니다. 관련 Event/Detection ID의 모든 직접 이동, live Detection detail, Dashboard 전체 실데이터화는 현행 구현 완료로 시연하지 않는다. 실제 화면 검증 및 캡처는 리허설에서 새로 기록한다.

C 근거: [#159 Chromium job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915/job/140601822436), [RAW/Mapping browser test](../../frontend/e2e/ci-raw-workflow.mjs), [Event test](../../frontend/e2e/ci-events-browser.mjs), [Mapping seed](../../backend/tests/seed_ci_mapping_workflow.py). 위 클릭 흐름은 코드/테스트에서 확인한 것이며 이 문서를 작성하는 동안 직접 클릭한 것이 아니다.

## 7. 실제 데이터에 대한 별도 결과 설명

| 기록 | 확인된 집계 | 제외되는 주장 |
| --- | --- | --- |
| [11/19 단일 Recon-Web](../progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md) | 7 Common Events, DET-001 1 + DET-002 2, inferred 후보 1, Incident 0 | 침해 성공, Host/Outbound 연계, 전체 DB/UI |
| [11/26 정상 센서 probe](../technical/2026-11-26/scenario-b-real-probe-results.md) | 5 files/29 lines → 10 Events, 지원 밖 19, 수집·schema 오류 0; DET-003/004 각 1, DET-001/002 0, Flow 보고 지연 65.800035초 | 독립 Ground Truth, 단일 Run 연계, 악성 판정, Incident/DB |

두 기록은 서로 다른 실행이며 한 사건으로 결합하지 않는다. 정상 probe의 DET-003/004는 규칙 일치이지 공격 성공이 아니다. 독립 판정 기회가 아직 없어 실제 Precision/Recall/F1/FPR은 N/A로 표시한다.

## 8. 성능 시연 자료 (이전 paired 결과)

| 검증 대상 | 이전 P50 → 개선 P50 | 조건 |
| --- | --- | --- |
| DET-001 밀집 단일 포트 | 360.900 → 18.658ms | #154, 2048 Flow, 3 samples |
| Detection page | 129.859 → 16.580ms | #157, 100 records, 20 paired, cursor 202→3 |
| Timeline | 10.452 → 5.561ms | #158, 32 Incident tier/7 Events per selected Incident, 20 paired, cursor 14→6 |

[종합 성능](scenario-b-synthetic-performance-summary.md), [page](../technical/2026-11-28/scenario-b-batch-page-optimization.md), [detail](../technical/2026-11-28/scenario-b-batch-detail-optimization.md). 같은 runner 내 비교이며 절대 운영 성능이 아니다. 작은/빈 입력의 성능 저하도 존재한다. SQL cursor 실행 수는 driver ping/commit을 포함한 실제 왕복 횟수가 아니다. 전체 성능 개선 배수를 합산하거나 곱하지 않는다.

## 9. 발표 설명 예시

“저희 플랫폼은 서로 다른 보안 로그를 공통 이벤트 구조로 정규화하고, 규칙 기반 탐지 결과와 검토된 증거의 연결 관계를 사용해 침해사고 후보를 재구성합니다. 화면에 표시된 Candidate는 침해가 확정됐다는 뜻이 아닙니다. Timeline은 관측 시각을 보여주며 Attack Path의 실선은 관측 근거, 점선은 추론 관계를 구분합니다. 현재 합성 입력에서 동일한 Incident가 실제 PostgreSQL을 거쳐 API와 Chromium에서 동일하게 조회되는 자동 검증을 통과했습니다. 실제 환경에서는 Recon-Web 및 개별 정상 관측까지 확인했으며, 전체 단일 Run과 독립 Ground Truth를 확보하는 실측 검증은 남아 있습니다.”

실제 시연 성공 후에만 그 결과에 맞게 수정한다. 실제 공격의 전 과정, 운영 수준 인증, 실시간 Dashboard 전체 연동을 완료했다고 발표하지 않는다.

## 10. 실패 대응 및 승인 기록

| 상황 | 대체 / 중단 |
| --- | --- |
| Sample 서버 실패 | 재현 가이드의 버전/포트 확인, 사전 검토된 화면 또는 구조 문서로 대체; 캡처가 없으면 없다고 설명 |
| Local API/DB 오류 | 실제 DB/스키마/ID 확인을 담당자에게 요청; 시연 중 migration·권한 확대·공개 포트 금지. C CI 기록으로 대체 |
| 동일 Incident membership/시간/관계 불일치 | 해당 시연 중단, 관찰값 비공개 기록, 성공 주장 금지 |
| Witness/labels 불충분 | 실제 완전 시연 보류, A/B/C + 부분 실제 결과 사용 |
| 삽입 exit 3/4 또는 불확실 commit | 자동 재시도/삭제 금지, DB 담당자와 상태 검증 |
| 발표 시간 단축 | 목표 → UI Sample → 실제 C 근거 → 한계 순서 유지 |

리허설 기록 (미실행): 날짜/실행자 ___ · exact SHA ___ · mode ___ · DB 승인 및 fixture 유형 ___ · expected/actual Incident ID(비공개) ___ · 각 체크포인트 PASS/FAIL/NOT RUN ___ · 근거 위치(비공개) ___ · 실패 대체 방식 ___ · 담당자 승인 ___ . 최종 팀 합의 없이 시연 범위 확정, main 병합, 공개 배포하지 않는다.

## v0.7 후속 시연 기준 — 2026-12-03 KST

위 v0.5 기록과 fixture 수치는 역사적 검증 근거로 보존한다. 최신 공통 v0.7의 독립 합성 [Local Demo](../../demo/README.md)는 AWS·Tailscale·공유 DB 없이 개인 PC Docker에서 실행할 수 있다. 해당 Compose fixture 기준은 Events 8 / Detections 5 / Incidents 1, rule 1/2/1/1, Reason 4, Timeline 8, graph 9/11이다. 위 RAW/mapping fixture의 7/4/3 membership과 혼합하지 않는다. 공통 614acd1의 CI 4개 및 별도 지원 PR의 검증 결과, 아직 필요한 승인과 리허설은 [최종 통합·시연 준비 현황](v07-final-readiness-20261203.md)을 따른다. 실제 동일 Run과 독립 평가가 확보되지 않으면 합성 시연과 제한 실측을 분리한다. 이 갱신은 리허설 수행이나 실제 시연 승인 기록이 아니다.

## 최종 통합 시연 기준 — 2026-12-07 KST

#194와 #183 각각 정확한 head의 CI 5/5 성공, main `439b98b` 병합 완료 및 동일 소스 트리 확인. Kali 최종 합성 Local Demo 기대 결과는 실행자 보고로 확인했다. 개별 화면 캡처/API 원문은 독립 열람하지 않았다. 최신 실행은 [Local Demo](../../demo/README.md) 및 [최종 검증 현황](../validation.md)을 따른다. 실제 전체 Run 및 독립 정량 지표는 미검증이다. 위 리허설 빈 양식은 당시 준비용 기록으로 보존한다.
