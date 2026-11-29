# 단일 Run 증거 범위 사전 검사 (Evidence Scope Preflight)

## 목적과 상태

`detection_engine/run_preflight.py`는 Lab 담당자가 별도로 검토한 **하나의 Run Manifest**와 정규화된 Common Event / Detection Result를 입력받아, 필수 증거가 로드되었는지 및 탐지 결과가 다른 Run의 Event를 혼합하는지 확인한다. 이후 기존 `correlate_recon_web()`를 실행해 현재 입력에서 생성 가능한 Recon→Web 후보 건수를 요약한다.

이 도구의 `status=structural_preflight_only`는 **입력 구조 검사를 통과했다는 의미만** 가진다. Manifest에 기록된 `identity_mapping_checked=true`와 `clock_alignment_checked=true`는 외부 검토자의 주장이고, 코드가 실제 원본·실험 시각·익명화 매핑·Run 진위를 인증하지 않는다.

## 입력

- `--events`: Backend Common Event v0.1.0 JSONL. 실험의 Flow/HTTP Event가 포함되어야 하며, 범위 밖의 다른 Run Event가 함께 있어도 된다.
- `--detections`: DET-001/DET-002 Detection Result JSONL. Event ID 참조는 유효해야 한다. 두 Event 집합 사이를 넘나드는 탐지는 오류다.
- `--verified-run`: 아래 구조의 JSON 객체 하나. 실제로 팀원이 검토한 비공개 근거를 가리키는 `verification_ref`가 필요하다. 이 참조 경로나 민감 원본을 Git에 커밋하면 안 된다.

```json
{
  "schema_version": "0.1.0",
  "run_id": "SYNTHETIC-DEMO-ONLY",
  "verification_ref": "PRIVATE-LAB-REVIEW-REFERENCE",
  "event_ids": ["evt_recon_1", "evt_recon_2", "evt_recon_3", "evt_recon_4", "evt_web_1"],
  "identity_mapping_checked": true,
  "clock_alignment_checked": true
}
```

위 값은 예시이지 실제 Lab에서 검증한 Run이 아니다. 실행 전에 저장소의 별개 RECON-001/WEB-001/OUTBOUND-001 실험 자료를 하나의 Run이라고 합치면 안 된다.

## 검증 범위

1. Manifest의 버전·필드·Event ID 고유성·필수 검토 플래그 및 참조 형식 확인
2. Manifest에 명시한 모든 Event ID가 제공된 정규화 Event 집합에 존재하는지 검사
3. 승인된 Event의 Schema Version, UTC Timestamp, `raw_ref.source_id`, `raw_ref.record_locator` 확인
4. DET-001/DET-002의 Event ID가 승인 범위를 일부만 가리키면 혼합 Run으로 거부
5. 범위 밖 Event/Detection은 이 Run의 관계 판단에서 배제하고, 기존 Recon→Web 검증 게이트를 재사용
6. Run 명칭·검증 문서 경로·Raw Log·IP·URI를 출력하지 않고 건수와 Reason ID만 표시

`recon_web_candidate_count=0`은 필수 조건을 만족하는 연결 후보가 없다는 뜻이지 도구가 고장 났다는 의미가 아니다. 값이 1 이상이어도 관계는 `inferred` 후보로 남으며 공격 인과관계나 성공을 입증하지 않는다. 한 Run에 속한 모든 Event가 실제로 전달되었다는 판단은 Manifest와 비공개 원본을 확인한 담당자의 책임이다.

## 실행 (개인 비공개 자료)

프로젝트 루트에서 기존 Backend 출력 및 Detection 결과를 준비한 후:

```bash
umask 077
PYTHONPATH=detection-correlation python3 -m detection_engine.run_preflight \
  --events "/PRIVATE/PATH/common-events.jsonl" \
  --detections "/PRIVATE/PATH/detections.jsonl" \
  --verified-run "/PRIVATE/PATH/reviewed-run.json"
```

성공 시 stdout에는 `status=structural_preflight_only`, `manifest_event_count`, `supported_in_scope_detection_count`, `recon_web_candidate_count`, `external_run_review_verified_by_code=false` 등이 JSON으로 표시된다. 실패 시 원본 데이터나 경로 대신 일반적인 오류 종류만 stderr로 출력한다. 구체적 원인을 확인하려면 승인된 로컬 환경에서 코드와 자료를 점검해야 한다.

## 테스트

```bash
PYTHONPATH=detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_run_preflight.py' -v
```

테스트는 **합성 Event/Detection/Manifest**를 사용한다. 실제 AWS 실험을 실행하거나 PostgreSQL/Frontend/Backend의 코드·데이터를 변경하지 않는다.

## 다음 연계 작업

Lab 담당자가 실제 단일 Run의 Event·Detection·Raw Ref·Ground Truth를 검증하고 비공개 인계하면, 이 Preflight와 기존 `reconstruct_recon_web_incident()`를 연속 실행해 해당 Run의 Incident 후보를 재생할 수 있다. Host·Outbound Evidence 및 최종 Attack Path 연결은 여전히 미구현·미검증 상태다.

## 2026-11-17 — 다음 실측 Recon → Web Run 인계 준비

### 현재 상태와 재실험이 필요한 이유

- 2026-11-17 WEB-001은 Event 6건 → DET-002 Detection 2건 → HTTP 동일 요청 Incident Candidate 1건의 PostgreSQL·FastAPI·React Timeline 경로가 검증되었다. 이는 *웹 요청의 복수 소스 관측* 검증이지 Recon → Web 단계 연결은 아니다.
- 보유한 RECON-001과 WEB-001은 실험 목적·원본 수집 범위가 다른 별개 Run이다. 두 기록의 시각이 가깝다는 이유로 동일 공격 실행으로 취급하거나, 이들을 합쳐 `verified_run` JSON을 만들어서는 안 된다.
- 현재 Git 저장소에는 실측 단일 Run의 외부 검토가 끝난 Manifest 및 해당 Run의 정규화 Event/Detection 전체가 공유되어 있지 않다. 개인 Kali/AWS 비공개 저장소의 보유 여부·내용은 Git 문서만으로 확인할 수 없다.
- `lab/scenarios/scenario-b/`의 정적 CSV/시뮬레이션 리포트만으로 Suricata 원본 Flow와 HTTP 요청이 동일 공격 시도에서 나왔다는 사실을 확정할 수 없다.

### Lab 측 요청할 단일 Run 최소 인계 항목

| 책임 영역 | 필수 항목 | 확인 기준 |
| --- | --- | --- |
| Lab / Telemetry | 새 단일 통제 실습 Run ID와 시작·종료 시각 및 단계별 수행 기록 | 하나의 일관된 실행 경계; RECON-001·WEB-001 혼합 금지 |
| Lab / Telemetry | 같은 Run에서 보존한 Suricata TCP Flow 최소 4건과 Suricata HTTP 의심 요청 1건 | 수집 파일/원본 레코드 위치·보존본 및 해시·센서 인터페이스 식별 |
| Lab / Telemetry | 출발지·목적지·익명화 전후 매핑의 의미와 센서 시간 동기화 검토 | Nginx에서 누락된 목적지 IP를 추측해서 채우지 않음 |
| Backend / Data | 공통 Event v0.1.0 정규화 JSONL과 `raw_ref.source_id`·`raw_ref.record_locator` | 각 Flow/HTTP Event가 실제 원본 레코드에 역추적 가능 |
| Detection / Correlation | 동일 Run의 DET-001·DET-002 Detection Result JSONL | 재실행한 규칙 결과의 ID·`matched_fields`·참조 Event 일치 |
| 검토 담당자 | `reviewed-run.json` 및 비공개 검토 원본 (`verification_ref`) | Event ID 목록이 실제 확인된 범위만 가리킴; Run·식별자·시계 검토 완료 시에만 승인 |

DET-001은 동일 소스 구획·출발지/목적지의 TCP Flow에서 서로 다른 목적지 포트 및 `flow_id` 4개 이상을 요구한다(기본 60초). DET-002는 Suricata HTTP Event를 대상으로 검증한다. Recon 종료 Flow의 관측 시각부터 Web Event까지 기본 1,800초 이내이며, 이는 규칙상의 임시 시간창이다. 순서·주소·시간창 조건을 만족해도 출력은 `candidate_recon_precedes_web`, `evidence_kind=inferred` 후보다.

### 안전한 처리 순서

1. 기존 WEB-001을 재사용해 단계를 인위적으로 결합하지 않고, Lab에서 승인된 격리 환경에서 새 단일 재현 실행을 구성한다. 실습 원본·Cookie·접속정보·진짜 IP/URI 등은 공개 저장소 밖에서만 보관한다.
2. 해당 Run의 실제 원본 보존·정제·시간/식별자 검토가 완료된 뒤에만 Manifest를 작성한다. `identity_mapping_checked`와 `clock_alignment_checked`는 실제 외부 점검을 수행했을 때만 `true`로 둔다.
3. Backend의 정규화 결과와 Detection의 DET-001/DET-002 결과를 같은 Run의 Event ID로 인계한다. 필요하면 외부 Run의 Event를 함께 보관해도 되지만, Manifest에는 검토된 Event ID만 포함한다.
4. 별도 Kali 비공개 폴더에 세 입력 파일을 보관하고 아래의 기존 읽기 전용 Preflight를 실행한다.

```bash
cd ~/Projects/2026-fall-semester-capstone
umask 077

# 아래 변수는 Lab 외부 검토가 완료된 실제 개인 파일 경로로 설정한다.
# 검토된 단일 Run이 없으면 이 단계는 실행하지 않는다.
PYTHONPATH=detection-correlation python3 -m detection_engine.run_preflight \
  --events "$EVENTS_JSONL" \
  --detections "$DETECTIONS_JSONL" \
  --verified-run "$REVIEWED_RUN_JSON"
```

`EVENTS_JSONL`, `DETECTIONS_JSONL`, `REVIEWED_RUN_JSON`은 검토 후 사용자가 로컬 환경에서 설정할 경로 변수로서 예시 값이나 현재 파일 존재를 의미하지 않는다. 명령은 원본과 DB를 수정하지 않는다.

5. `status=structural_preflight_only` 및 `manifest_event_count`, `supported_in_scope_detection_count`, `recon_web_candidate_count`를 확인한다. 0건이라면 실패로 단정하지 않고 후보가 없는 근거(시계, IP 매핑, Rule 출력, 다중 대응)를 검토한다. 값이 1 이상이어도 `external_run_review_verified_by_code=false`이므로 원본 검토 완료의 증거가 되지는 않는다.
6. 검토된 동일 Run에서만 `reconstruct_recon_web_incident()`로 후보 객체를 생성하고, Backend로 전달하기 전 Event/Detection/Reason 참조·후방 호환성을 점검한다. 저장·조회·React 연동은 별도 검증으로 관리한다.

### 실측 입력이 아직 없는 상태에서 가능한 테스트

```bash
cd ~/Projects/2026-fall-semester-capstone
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_recon_web.py' -v

PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_run_preflight.py' -v
```

위 명령은 합성 단위 테스트다. 통과해도 실제 Lab Run의 증거가 확보되었다는 뜻이 아니다. 실측 Run의 검토·인계 전까지 프로젝트 상태는 **실측 Recon → Web 검증 대기**로 유지한다.


## 2026-11-19 — 실제 단일 Run의 구조 검증 결과 (상태 갱신)

위 `2026-11-17` 절은 당시에 실제 연속 Run이 **아직 준비되지 않았던 상태와 인계 계획**을 기록한 이력이다. 이후 별도 `RECON-WEB-20261118T092900Z` 실험으로 해당 선행 조건 일부가 충족되었다.

실습 담당자가 Kali에서 실제 Run을 생성하고 AWS의 Nginx·Suricata 원본 스냅샷을 보존했다. 실제 Kali/AWS 주소와 문서용 `192.0.2.10` / `192.0.2.20`의 대응, 원본 레코드·정제 레코드 SHA-256 연결 7/7, 두 센서 HTTP 관측 차이 0.859초 및 Recon→Web 관측 간격 53.999초를 검토했다. 이 검토는 **Lab Operator 실행·승인**에 기반하며, 독립적인 제3자 감사가 아니다.

- 정규화 Common Event 7건: Suricata 6건, Nginx 1건; 정규화 오류 0건
- DET-001 1건(지원 TCP Flow 4건) 및 DET-002 2건(동일 Web 요청의 센서별 결과)
- Event 7/7 및 Detection 3/3 재생성·저장 파일 SHA-256 검사 PASS
- `verification/verified-run.json`: 승인된 동일 Run의 Event 7건과 `source-review.json`의 SHA-256 참조를 포함하며 비공개 저장
- `preflight_run_evidence()`: `structural_preflight_only` PASS, `recon_web_candidate_count=1`
- `correlate_recon_web()`: `candidate_recon_precedes_web` / `inferred` 후보 1건
- 해당 실측 Run의 Incident 생성, PostgreSQL·FastAPI·React 저장/조회, Host/Outbound 관계는 **아직 수행·검증하지 않음**

재현용 개인 파일 경로가 유효한 Kali 환경에서는 다음 구조적 검사를 다시 실행할 수 있다.

```bash
RUN_DIR="$HOME/capstone-private/recon-web/RECON-WEB-20261118T092900Z"
PYTHONPATH=detection-correlation python3 -m detection_engine.run_preflight \
  --events "$RUN_DIR/results/recon-web-events.jsonl" \
  --detections "$RUN_DIR/results/recon-web-detections.jsonl" \
  --verified-run "$RUN_DIR/verification/verified-run.json"
```

이 명령은 Manifest의 원본 보존 이력을 인증하지 않는다. `external_run_review_verified_by_code=false`가 의미하듯 외부 검토는 별개로 유지되어야 한다. 원본 경로·이벤트 원문·실제 IP/세션 정보는 Git에 포함하지 않았다.

실제 Lab 절차, 검증 결과표, 당시 오류 및 제한 사항은 [2026-11-19 개발 기록](../progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md]()에 기술했다.
