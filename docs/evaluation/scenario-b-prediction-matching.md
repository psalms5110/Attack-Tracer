# Scenario B — 독립 Ground Truth 및 예측 자동 대조

2026-11-25 KST / [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) / head `4c74f7f1d22f07eb8ac508167c4896aa01ff8976` / Draft, #110 기반.

## 1. 목적과 범위

검토된 한 Run에 대해 평가자가 독립적으로 정의한 판정 기회와 정답을 유지하고, 엔진의 예측만 자동 산출한다. 저장된 preview를 입력 Event/review 및 이전에 보존한 신뢰 가능한 receipt로 재실행 검증한다. 개별 Detection 결과와 별도로 세 Correlation 게이트를 다시 실행하므로 전체 후보가 없더라도 개별 관계를 평가할 수 있다. 기존 CSV/JSON 평가 모듈을 교체하지 않는다.

## 2. 입력 계약

검토된 Event JSONL, review.json, scenario-b-preview.json, 기존 replay-receipt.json은 [기존 인수 절차](scenario-b-lab-handoff.md) 및 [receipt 계약](scenario-b-replay-receipt.md)에 따라 비공개로 준비한다.

추가 labels JSON의 정확한 필드:

- schema_version: "1.0" (기회 입력 버전; 평가 report 1.1과 별개)
- dataset_kind: synthetic 또는 lab_reviewed (작성자 주장)
- run_id: 검토된 manifest의 Run ID
- events_sha256: 신뢰 가능한 receipt에 보존된 canonical Event 집합 해시
- cases: 비어 있지 않은 배열

evaluated 행: target, case_id, status, event_ids, reviewer, actual_positive, ground_truth_basis만 허용. status는 evaluated. actual_positive는 JSON boolean. predicted_positive는 입력하지 않는다. reviewer와 ground_truth_basis는 비어 있지 않은 문자열. 정답 및 평가 단위는 엔진 결과를 확인하기 전에 독립적으로 확정하고, 정규화 Event 대응을 검토한다.

excluded 행: target, case_id, status, event_ids, reviewer, reason만 허용. status는 excluded. 원인을 기존 평가 도구의 허용 제외 사유로 기록. 관측 근거가 없으면 빈 event_ids를 허용한다. 비어 있지 않은 event_ids는 지원되는 기회 형식으로 지정. 제외된 행은 혼동행렬에 넣지 않는다.

동일 대상의 case_id 중복 또는 동일한 비어 있지 않은 Event 기회 중복은 거부한다. 다른 대상은 같은 case_id를 사용할 수 있다. 실제 Event ID는 정확한 Run에 포함되어야 한다.

## 3. 자동 매칭 단위

| 대상 | 정확한 기회 키 |
| --- | --- |
| DET-001 | Suricata network flow Event ID 4개 이상의 정확한 집합 |
| DET-002 | nginx 또는 Suricata web/http_request Event ID 1개 |
| DET-003 | auditd host/process_exec Event ID 1개 |
| DET-004 | Suricata network flow Event ID 1개 |
| CORR-RECON-WEB | Recon flow ID들의 실제 출력 순서 + 마지막 Suricata HTTP Event ID |
| CORR-WEB-HOST | Suricata HTTP Event ID → auditd exec Event ID |
| CORR-HOST-OUTBOUND | auditd exec Event ID → Suricata flow Event ID |
| SCENARIO-B-COMPLETE | 정확한 전체 후보 Event membership 집합; Recon과 outbound flow 5개 이상, Suricata HTTP 1개, auditd exec 1개, 선택적 nginx HTTP 1개 |

Detection과 전체 후보의 집합 순서는 무시하지만 Correlation은 방향/출력 순서를 보존한다. DET-002는 요청 단위가 아니라 센서 Event 단위 평가다. 같은 요청의 nginx/Suricata 결과를 실제 공격 두 건으로 해석하거나 요청 단위 지표에 그대로 합산하지 않는다. HTTP pair의 선택 여부도 전체 후보 membership에 영향을 준다. 모든 표본은 실제 관측 가능성과 지원 정책 범위를 외부에서 검토해야 한다. 구조 검사만으로 정상 기회나 실제 양성을 보장하지 않는다.

이 모듈의 exact-match 정책은 누락된 관측, 4개 미만의 Recon 그룹, 잘못된 Event 종류, 애매한/다른 membership을 가진 실세계 판정 단위를 자동으로 평가하지 않는다. 해당 범위의 평가가 필요하면 기존 수동 검토 방식으로 별도 정의한다. 엔진 게이트에 필요한 리뷰 근거를 확보하지 못한 사례는 제외한다. 양성 레이블을 엔진이 만들어 낸 참조에서 역으로 작성하지 않는다.

## 4. 실행

```bash
umask 077
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_prediction \
  --events "${RUN_DIR:?}/reviewed/events-nginx.jsonl" \
  --events "$RUN_DIR/reviewed/events-suricata.jsonl" \
  --events "$RUN_DIR/reviewed/events-auditd.jsonl" \
  --review "$RUN_DIR/reviewed/review.json" \
  --report "$RUN_DIR/reports/scenario-b-preview.json" \
  --receipt "$RUN_DIR/reports/replay-receipt.json" \
  --labels "$RUN_DIR/labels/independent-opportunities.json"
```

실행은 승인된 비공개 분석 환경의 해당 구현 브랜치에서 한다. 실제 자료 없이는 실행 결과를 주장하지 않는다. 성공 시 stdout 집계 JSON, 실패 시 종료코드 2 및 일반 오류. 원본/사례 ID/검토자/레이블 근거를 결과에 출력하지 않는다.

## 5. 출력 및 해석

- evaluation: 기존 1.1 집계 계약과 8개 대상별 TP/FP/TN/FN 및 지표. 대상별 미대응 출력 존재 시 metrics=null.
- prediction_coverage: target별 emitted, unmatched, matched_excluded, all_emitted_accounted_for. 미대응 결과는 자동 FP/TN 처리하지 않는다. 제외된 결과도 별도 확인한다.
- replay_verified=true: 이전 receipt와 현재 재실행이 일치함.
- ground_truth_authenticated=false: 독립 검토 주장과 실제 관측 범위를 인증하지 않음.

coverage가 모두 true라는 사실은 음성 기회의 완전성이나 실제 정답의 신뢰성을 증명하지 않는다. 결과가 없는 대상도 유효 사례가 없으면 metrics=null이다. 모든 기회를 포함한 독립 평가 설계가 필요하며, 제외 건수 및 미대응 예측을 공개한다. 현재 단일 Run 평가이며 다중 Run 결합 지표 자동화는 포함하지 않는다.

## 6. 검증 상태

합성 테스트에 8개 대상, 출력 미대응시 지표 보류, 독립 FP/TN 및 제외, 전체 후보 없이 개별 관계 평가, 입력/중복/범위 위반, CLI를 포함했다. [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515): queued; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548): success. 실제 정답, 실제 성능 수치, 공용 DB 및 Frontend 변경 없음.

## 7. Multi-Run 후속 모듈 (Draft #113)

[PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113)에서 각 Run을 다시 평가하고 혼동행렬을 합산한다. 단일 Run의 기존 출력은 유지한다. [상세 계약](scenario-b-multi-run-evaluation.md). 서로 다른 관측 단위·정책·실험 집합을 같은 평가로 묶을 수 있는지는 외부 검토가 필요하다.
