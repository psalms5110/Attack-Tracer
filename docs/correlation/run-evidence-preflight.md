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
