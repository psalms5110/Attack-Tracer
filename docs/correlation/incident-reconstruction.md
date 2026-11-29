# Phase 7 — Incident Reconstruction (초기 후보 생성)

## 구현 범위

본 단계는 현재 `DET-002` 기반 Nginx·Suricata의 **동일 HTTP 요청 복수 관측 후보**를 Backend `Incident v0.1.0` 형식의 `status=candidate`로 변환하는 첫 구현이다. `reconstruct_http_candidate()`는 `correlate_det002()`의 단일한 1:1 결과만 허용하며, Correlation을 다시 실행하여 원본 입력과 후보의 일치 여부를 확인한다. 여러 후보를 하나의 사건으로 합치지 않으며 Recon → Web → Host → Outbound의 다단계 Incident Reconstruction이 아니다.

- Event와 Detection 식별자의 존재·중복·참조 관계 검증
- Nginx·Suricata 각 1건의 원본 관측과 각 1건의 DET-002 Detection 요구
- Event `timestamp`로 시작·종료 시각 결정 (`detected_at` 사용 안 함)
- 후보 내용이 현재 Correlation Rule과 다르면 생성 거부
- 재실행 시 동일한 `incident_id` 생성
- `correlation_reasons`는 기존 Backend 계약의 `reason_id`·`description`·`event_ids`만 사용; 설명에 `[inferred]` 명시
- 평가 전까지 `severity=null`, `confidence=null`; `status=candidate` 유지
- DB 저장 및 Attack Path 생성 없음

## 실행

현재 `main`에는 이 단계의 선행 작업인 `detection_engine/handoff.py`가 아직 병합되지 않았다. 해당 모듈이 들어간 브랜치에서만 실행해야 한다.

```bash
cd ~/Projects/2026-fall-semester-capstone
R="$HOME/capstone-private/web001/detection-results"
umask 077
PYTHONPATH=detection-correlation python3 -m detection_engine.incident \
  --events-nginx "$R/events-nginx.jsonl" \
  --events-suricata "$R/events-suricata.jsonl" \
  --detections-nginx "$R/detections-nginx.jsonl" \
  --detections-suricata "$R/detections-suricata.jsonl" \
  --candidates "$R/correlation-candidates.jsonl" \
  > "$HOME/capstone-private/web001/incident-candidates-preview.jsonl"
```

출력은 비공개 로컬 디렉터리에만 보관한다. 이후 사용자가 Kali에서 WEB-001 정제 자료로 후보 1건(`status=candidate`, Event 2, Detection 2, Reason 1, Severity/Confidence `null`)을 생성했다고 보고했고, 해당 브랜치에서 Detection 테스트 `Ran 69 tests / OK` 요약도 공유했다. 원본 Suricata Evidence의 무결성·PostgreSQL 저장·API 조회·연속 Scenario B는 검증되지 않았다. [11월 12일 개발 일지](../progress/2026-11-12/detection-correlation-phase7-incident-candidate-validation.md]()를 참고한다.

## 이후 작업과 제약

1. 원본 WEB-001 Suricata Manifest가 지칭하는 압축 로그는 현재 서버에서 다른 날짜의 레코드로 확인되어 원본 Evidence 추적이 미완료다. 입력 Event의 정규화/식별자 재현성이 곧 원본 증거 무결성을 뜻하지 않는다.
2. Backend의 `correlation_reasons` 구조에는 별도 `evidence_kind` 및 매칭 기준을 저장할 필드가 없어 현재는 `[inferred]` 문자열만 저장한다. Structured `observed/inferred` 및 Attack Path 영속화 규칙은 Backend와 별도 협의해야 한다.
3. Recon→Web Phase 6 코드 및 통합 Preview는 별도 PR로 존재하지만 단일 Run 실측 검증을 마치지 않았다. Phase 7의 Host/Outbound 연결, Phase 8 Scenario B, Phase 9 Noise 검증이 남아 있다. 실제 Event/Detection/Incident DB 저장 및 API 연결은 별도 통합 검증이 필요하다.
4. `candidate`를 침해 성공 또는 확정 Incident로 표시하지 않는다. 여러 관측을 서로 다른 공격 횟수로 중복 계산하지 않는다.

테스트: `python3 -m unittest discover -s detection-correlation/tests -p 'test_incident.py' -v`.


통합 후보의 추가 조건과 별도 실행 범위의 제한은 [Phase 7 Incident 통합 Preview](incident-integration.md]()를 참고한다. 기존 `reconstruct_http_candidate()` 경로는 독립적으로 유지된다.
