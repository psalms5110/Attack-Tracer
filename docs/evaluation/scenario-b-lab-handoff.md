# Scenario B — 실측 자료 인수 및 평가 실행 절차

기준일: 2026-11-25 KST. [PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107), head `09911f46b7ce867048fea41f14908e46e0661068`. 구현 후보 #106 기반. 실제 실험이나 승인 기록이 아닌 실행 준비 문서이다.

## 2026-11-26 현장 검증 실행서

[현장 검증 실행서](scenario-b-field-runbook.md)를 사용하여 AWS 센서 확인, Run 인수, 독립 검토, 실제 평가 및 시연 순서를 단계별로 수행한다. 서버 점검은 아직 수행되지 않았다. 합성 CI와 실제 관측을 구분한다.

## 2026-11-26 후속 인수 절차

[RAW intake preflight](scenario-b-lab-intake-preflight.md)를 현재 후보의 초기 점검으로 사용한다. 기존 Recon-Web preflight 및 아래 역사적 절차를 보존한다. 실제 팀 승인 기준과 최신 CI를 확인하고, 신규 RAW prepare/analyze와 평가/저장 절차는 RC 체크리스트를 따른다. 실제 원본 및 독립 레이블은 미확보.

## 1. 자료 인수 전 확인

팀이 승인한 격리 Lab에서만 진행한다. 원본/검토 자료와 결과는 Git 외부의 접근 제한 디렉터리에 보관한다. 기존 합성 CSV auditd-events.log를 실제 RAW auditd로 취급하지 않는다. 별개 Run을 이어 붙이지 않는다. 실제 수집·검토가 불가능하면 partial/inconclusive로 기록한다.

| 자료 | 담당 | 확인/기록 필드 |
| --- | --- | --- |
| Run 기록 | Lab | opaque Run ID, 승인 범위, 시작/종료 UTC, 센서/구획, 원본 보존 위치(비공개), 시계 검증, 원본 해시 |
| Nginx/Suricata/auditd 원본 | Lab | 세 원본 export, source_id 구분, 관측 누락/수집 범위, RAW auditd ABI/exe/success/euid/host, 원본 참조 |
| Service identity/endpoint | Lab + Detection | 실제 서비스 UID/host/source_id, 내부/외부 tuple 및 센서 방향/NAT 확인 |
| Web–Host / Host–Outbound 연결 검토 | Lab + Detection | 요청-프로세스 및 프로세스-소켓-Flow 대응 근거, 모호한 후보 포함, 독립 검토자 |
| 정답 판정표 | Lab + Detection | 엔진 결과 보기 전에 정의한 평가 단위/예상 레이블, 관측 가능성, 검토 근거 |
| 실행 기록 | Detection | exact commit, rule/version, 정책 시간창, 입력/결과 해시, 실행 시각/종료코드, 실패/제외 사유 |

위 표의 각 항목을 실제 자료에 대응하여 채운다. 빈 양식은 승인도 증거도 아니다.

## 2. 권장 비공개 작업 폴더

```text
private-run/
  raw/                 # 승인된 원본, 변경 금지
  normalized/          # CLI JSONL 결과
  reviewed/            # review.json, 원본 대응 검토표
  labels/              # 독립 정답과 판정 기회
  reports/             # preview 및 평가 결과
```

Git repo 밖에서만 관리한다. 원본/리뷰/판정표에는 민감한 정보가 있을 수 있다.

## 3. 실제 실행 (승인된 Linux Lab/분석 PC)

최신 팀 승인 기준 브랜치를 확인한다. 현재 #106은 통합 후보, #107은 평가 후속 Draft이며 main에 구현되지 않았다. 필요한 Backend 및 Detection dev requirements 설치는 격리 가상환경에서 수행한다. 다음 명령의 환경변수는 실제 검토된 경로와 ID를 먼저 지정해야 한다. 실행 전 모든 변수를 확인한다. 아래는 실행 예시이며 실제 수행하지 않았다.

```bash
umask 077
# Project root, active isolated venv; existing restricted directories.
# RUN_DIR is an absolute path outside the Git repository.
# NGINX_SOURCE_ID, SURICATA_SOURCE_ID, AUDITD_SOURCE_ID are distinct reviewed IDs.
# AUDITD_HOST is the reviewed host identifier.
PYTHONPATH=backend:detection-correlation python -m app.ingestion.cli \
  --nginx "${RUN_DIR:?}/raw/nginx.log" \
  --suricata "$RUN_DIR/raw/eve.json" \
  --auditd "$RUN_DIR/raw/audit.log" \
  --nginx-source-id "${NGINX_SOURCE_ID:?}" \
  --suricata-source-id "${SURICATA_SOURCE_ID:?}" \
  --auditd-source-id "${AUDITD_SOURCE_ID:?}" \
  --auditd-host "${AUDITD_HOST:?}" \
  --output-dir "$RUN_DIR/normalized"
```

기존 출력 경로의 파일을 덮어쓰지 않는다. 성공/실패/지원 밖 기록 수 및 세 errors JSONL을 검토한다. 반환코드 0은 모든 원본이 포착됐다는 의미가 아니다. 실제 Run 범위의 Event를 독립적으로 확인한 뒤 reviewed JSONL에 선정된 정확한 Event 집합을 보존한다. 선정/제외 이유와 원본 참조를 기록한다. 필요한 모든 관련 Event를 포함하고 모호 후보를 숨기지 않는다.

review.json 계약:

| Key | 정확한 필드 |
| --- | --- |
| verified_run | schema_version, run_id, verification_ref, event_ids, identity_mapping_checked, clock_alignment_checked |
| identity | source_id, host, euid |
| endpoint | source_id, internal_ip, external_ip, protocol, destination_port |
| web_host_links[] | run_id, web_event_id, host_event_id, review_ref, web_event_sha256, host_event_sha256, request_process_mapping_checked |
| host_outbound_links[] | run_id, host_event_id, outbound_event_id, review_ref, host_event_sha256, outbound_event_sha256, process_socket_mapping_checked, socket_flow_mapping_checked |
| http_candidate | 선택 사항, 기존 DET-002 검증 계약을 충족하는 후보만 제공 |

review flag를 미리 true로 채운 템플릿은 제공하지 않는다. 실제 독립 검토 후에만 설정한다. snapshot digest는 기존 event_fingerprint() 계약으로 계산하고 원본 로그의 진위 인증과 구분한다. [Offline Runner](../correlation/scenario-b-offline-runner.md), [Web–Host](../correlation/web-host-evidence-gate.md), [Host–Outbound](../correlation/host-outbound-evidence-gate.md).

```bash
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_runner \
  --events "$RUN_DIR/reviewed/events-nginx.jsonl" \
  --events "$RUN_DIR/reviewed/events-suricata.jsonl" \
  --events "$RUN_DIR/reviewed/events-auditd.jsonl" \
  --review "$RUN_DIR/reviewed/review.json" \
  --output "$RUN_DIR/reports/scenario-b-preview.json"
```

모든 JSONL의 union과 manifest event_ids가 정확히 일치해야 한다. 후보 없음은 정상 판정 또는 공격 부재를 증명하지 않는다. 개별 Detection 결과는 보존되며 완전 후보가 없는 경우 부분 관계 평가에 필요한 각 게이트 결과는 별도로 실행/기록한다(완전 후보의 부재를 개별 게이트의 음성으로 복제하지 않음). DB 저장은 별도 승인 단계이다.

## 4. 평가 단위 및 판정표

| target | 판정 기회 (실험 전에 확정) | prediction 근거 |
| --- | --- | --- |
| DET-001 | 독립 Run 내 사전 정의된 포트 fan-out 관측 기회 | 해당 기회와 일치하는 DET-001 결과 |
| DET-002 | 동일 요청을 중복 집계하지 않는 검토된 HTTP 관측 기회 | 해당 요청의 DET-002 결과 |
| DET-003 | 검토된 서비스 실행 관측 기회 | 해당 Event의 DET-003 결과 |
| DET-004 | 검토된 endpoint Flow 관측 기회 | 해당 Event의 DET-004 결과 |
| CORR-RECON-WEB | Run 내 사전 지정된 Recon/Web 연결 기회 | 해당 pair의 correlate_recon_web 후보 |
| CORR-WEB-HOST | 사전 지정된 요청/프로세스 연결 기회 | 해당 pair의 Web-Host 게이트 후보 |
| CORR-HOST-OUTBOUND | 사전 지정된 실행/Flow 연결 기회 | 해당 pair의 Host-Outbound 게이트 후보 |
| SCENARIO-B-COMPLETE | 독립적으로 검토된 Run 단위 전체 후보 기회 | 해당 Run의 정확한 공유 anchor 및 complete candidate |

판정 단위와 일치 조건을 레이블링 전에 고정한다. DET-004가 endpoint Flow를 탐지한다는 사실은 C2/유출 확정을 뜻하지 않는다. 결과의 존재만으로 엉뚱한 pair를 TP로 분류하지 않는다. 정확한 예측 매칭과 미매칭 후보 목록은 별도 private 기록으로 보존한다. 평가 표본에는 정상/Noise, 관측 가능하지만 연결되지 않는 사례, 경계 조건 및 독립 Run을 포함한다. 유효한 음성 기회를 사전에 정의하고, 센서 누락/검토 실패를 TN으로 대체하지 않는다.

비공개 판정표(헤더만; 실제 행 작성 필요):

```csv
target,case_id,run_id,opportunity_definition,ground_truth_basis,reviewer,actual_positive,prediction_basis,predicted_positive,status,exclusion_reason,rule_version,policy_ref
```

엔진 결과와 별개인 실제 레이블을 사용한다. 평가 대상이 불명확하거나 관측이 부족하면 excluded로 기록한다. 평가 도구의 JSON에는 원본 참조나 개인 식별자를 넣지 않는다. CSV를 자동 변환하는 기능은 아직 없다.

## 5. 평가 CLI 1.1

기존 1.0은 세 대상만 지원하며 유지한다. 1.1은 여덟 대상의 집계를 반환한다. 다음은 의도적으로 제외된 합성 입력 예시(성과 아님):

```json
{"schema_version":"1.1","dataset_kind":"synthetic","cases":[
  {"target":"DET-003","case_id":"example-01","status":"excluded","reason":"missing_evidence"},
  {"target":"SCENARIO-B-COMPLETE","case_id":"example-02","status":"excluded","reason":"ground_truth_unverified"}
]}
```

실제 유효 레이블을 확보한 evaluated 행에는 target, case_id, status, actual_positive, predicted_positive만 넣는다(두 레이블은 JSON boolean). excluded 행에는 target, case_id, status, reason만 넣는다. 허용 제외 이유는 ground_truth_unverified, run_boundary_unknown, missing_evidence, execution_failed, out_of_scope. 실제 검토 자료에만 dataset_kind=lab_reviewed를 사용한다. 입력은 최대 2 MiB, 중복 키 및 대상 내부 중복 case ID 거부.

```bash
PYTHONPATH=detection-correlation python -m detection_engine.evaluation_report "$RUN_DIR/labels/evaluation.json"
```

출력은 집계 JSON이며 원본/Case ID를 표시하지 않는다. 종료코드 2면 입력 실패. 기록 저장 시 새 파일로 저장하고 기존 결과를 덮어쓰지 않는다. 도구는 정답이나 예측 레이블을 자동 생성하지 않고 provenance_verified_by_tool=false를 반환한다. 분모 0/유효 표본 없음은 null이며 발표에서는 N/A. TP/FP/TN/FN 및 Precision/Recall/F1/FPR/FNR은 대상별로만 보고한다. 전체 대상 합산 정확도는 산출하지 않는다.

## 6. 인수 종료 조건

실측 준비 완료와 실제 평가 완료를 분리한다. 현재 실제 Run, 레이블, 원본 검토 및 성능 수치 미확보. 실험 전에 팀 승인, 자료 인수, 평가 단위 고정, exact commit/정책 고정이 필요하다. 실제 결과가 부분 후보이면 그렇게 기록한다. 합성 CI를 실측 성과로 발표하지 않는다.

## 7. CSV 직접 평가 (후속 Draft #108)

[PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108)의 `detection_engine.evaluation_csv`는 4절의 정확한 13열 헤더로 작성한 판정표를 직접 집계한다. 앞서 설명한 수동 JSON 변환은 #108 사용 시 불필요하다. [빈 CSV 양식](reviewed-evaluation-template.csv)을 Git 외부에 복사한 뒤 실제 검토 결과를 작성한다. 헤더만 있는 파일은 오류이며 평가 결과가 아니다.

```bash
PYTHONPATH=detection-correlation python -m detection_engine.evaluation_csv "$RUN_DIR/labels/reviewed-cases.csv" --dataset-kind lab_reviewed
```

실제 검토된 자료에만 lab_reviewed를 사용한다. 합성 연습은 synthetic. UTF-8 BOM/CRLF 및 CSV 인용 필드 지원, 입력 최대 2 MiB. evaluated 행에는 actual_positive/predicted_positive를 정확히 true 또는 false로 입력하고 ground_truth_basis 및 prediction_basis를 기재한다. excluded 행의 두 레이블은 빈 칸으로 두고 허용된 exclusion_reason을 기록한다. 모든 행의 run_id/opportunity_definition/reviewer/rule_version/policy_ref가 비어 있으면 거부한다(개별 필드가 하나라도 비면 오류). 평가 도구는 검토 내용의 진위를 인증하지 않는다. CLI는 1.1 집계 JSON만 stdout으로 출력하며 오류 시 종료코드 2, 원본 행·개인 식별자·검토 참조를 출력하지 않는다. 이전 JSON CLI는 유지된다. [Lab 자료 재사용 검토](lab-dataset-reuse-review.md).

## 8. 저장된 분석 결과 재실행 검증 (Draft #110)

#108 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) (`b6a680b`, #108 기반)에 저장된 분석 결과 전체의 재실행 비교와 비공개 snapshot receipt 기능을 추가했다. 새 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357370): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357270): in_progress. 원본 로그 진위·외부 검토 인증·실측·공용 DB 적용은 별도이며 수행하지 않았다.

실측 판정표 작성 전에 보존한 Event JSONL, review.json, preview.json을 사용하여 [재실행 검증](scenario-b-replay-receipt.md)을 수행한다. 최초 receipt와 실제 입력 자료는 비공개로 보존한다. 변경된 입력을 사용한 재실행은 별도 버전으로 기록한다. receipt는 독립 Ground Truth 또는 원본 진위 검증을 대신하지 않는다.

## 9. 예측 레이블 자동 대조 (Draft #111)

#110 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) (`4c74f7f`, #110 기반)에 독립 레이블과 재실행 검증된 Event 기회별 예측을 정확히 대조하는 8개 대상 평가 기능을 추가했다. 미대응 출력이 있는 대상의 metrics는 보류한다. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515): queued; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548): success. 실제 Ground Truth·실측·정확도는 미확보.

[예측 대조 계약과 실행법](scenario-b-prediction-matching.md). 기존 수동 JSON/CSV 평가는 유지한다. 별도 독립 사례 정의, Event 참조 및 이전 receipt가 있어야 한다. 자동 대조는 원본 로그 진위·센서 누락·정답의 독립성·전체 평가 기회의 완전성을 보장하지 않는다. 미대응 예측을 숨기거나 전체 Incident 부재를 개별 관계의 음성으로 사용하지 않는다.

## 10. 독립 Run 통합 평가 (Draft #113)

#111 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) (`fcbc8c7`, #111 기반)에 2–100개 독립 Run의 재실행 기반 평가와 대상별 혼동행렬 합산을 추가했다. 중복 Run/Event/raw_ref 및 합성·실측 자료 혼합을 거부하고 미대응 예측이 있는 Run이 포함되면 해당 대상의 합산 metrics를 보류한다. 신규 CI: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949): in_progress. 실제 Lab 자료·정답·실측 성능 미확보.

[Multi-Run 평가 실행 및 bundle 계약](scenario-b-multi-run-evaluation.md). 각 Run은 별도 입력/검토/receipt/정답을 유지한다. 개별 실험의 Event를 연결해 새로운 Incident를 만들지 않는다. 실제 평가 전 공통 평가 단위, 정책, 실험 범위 및 독립성을 합의한다.
