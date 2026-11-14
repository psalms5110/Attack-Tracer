# Cross-source Correlation MVP — WEB-001

## 목적 및 경계

본 구현은 Nginx와 Suricata의 `DET-002` 탐지 결과가 같은 HTTP 요청을 관측했을 **가능성**을 평가한다. Incident 재구성이나 공격 성공 판정이 아니다. `evidence_kind=inferred`를 유지한다.

입력은 Backend가 생성한 Common Event JSONL 2개와 Detection Result JSONL 2개다. 이벤트의 `timestamp`가 관측 시각이고 탐지 결과의 `detected_at`은 매칭 기준이 아니다.

## 최초 매칭 정책 (검토 대상)

- 소스는 서로 달라야 한다(Nginx / Suricata).
- 양쪽 모두 실제 존재하는 Event ID를 참조하는 `DET-002` Detection이어야 한다.
- 관측 UTC 시각 차이가 3초 이하여야 한다(초기 테스트 기준이며 현장 검증 후 조정).
- HTTP method, **전체 정제된 URI**, status code, src_ip가 일치해야 한다.
- 각 Event에 대해 후보가 단 한 개씩 존재할 때만 결과를 생성한다. 중복·애매한 후보는 연결하지 않는다.
- 결과에는 `reason_id`, `description`, `event_ids`, `detection_ids`, `evidence_kind`, 사용한 조건과 한계만 출력한다. 원본 URL·IP를 출력하지 않는다.
- `reason_id`는 두 Event ID와 규칙 버전으로 결정적으로 생성한다. 이 값은 팀 전체 Incident Model의 최종 스키마가 아니라 MVP 내부 식별자다.

## 현재 한계

1. 원본 로그의 실제 IP는 정제 과정에서 문서용 값으로 대체되었다. 따라서 정제된 IP의 일치는 **동일 출발지의 독립적 증명으로 해석하지 않는다**.
2. 비슷한 시각·동일한 URI의 중복 요청은 원본 요청 ID가 없어 확실하게 구별할 수 없다. 후보가 여러 개면 연결하지 않는다.
3. Nginx의 실제 `src_ip`가 Reverse Proxy 또는 로깅 구성에 따라 Suricata와 다를 수 있다. 로그별 출발지 의미를 검증해야 한다.
4. 초기 3초 Window는 실제 WEB-001의 0.211초 차이만으로 일반화할 수 없다. 정상/잡음/다중 사용자 데이터로 평가 후 변경한다.
5. 이 단계는 WEB-001의 *하나의 요청에 대한 복수 관측* 검토이며 Recon → Web → Host → Outbound의 완전한 Incident Correlation이 아니다.
6. 같은 HTTP 요청의 두 관측을 하나의 실제 공격 시도로 셀 수는 있지만, 탐지 결과와 원본 Event는 각각 보존해야 한다.

## 실행 예시 (Kali)

```bash
cd ~/Projects/2026-fall-semester-capstone
RESULT_DIR="$HOME/capstone-private/web001/detection-results"
PYTHONPATH=detection-correlation python3 -m detection_engine.correlation \
  --events-nginx "$RESULT_DIR/events-nginx.jsonl" \
  --events-suricata "$RESULT_DIR/events-suricata.jsonl" \
  --detections-nginx "$RESULT_DIR/detections-nginx.jsonl" \
  --detections-suricata "$RESULT_DIR/detections-suricata.jsonl" \
  > "$RESULT_DIR/correlation-candidates.jsonl"
wc -l "$RESULT_DIR/correlation-candidates.jsonl"

PYTHONPATH=detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_correlation.py' -v
```

WEB-001 정제 실제 로그를 Kali에서 실행한 결과, 후보 1건(연결 Event 2건, Detection 2건, 관측 시간 차이 0.211초, `inferred`)이 출력됐다. 증거와 검증 한계는 [2026-11-04 진행 기록](../progress/2026-11-04/detection-correlation-det002-web001-validation.md)에 남겼다.

## 테스트와 다음 계획

합성 테스트는 매칭·비매칭, 시간 임계값, 중복 ID, 참조 누락, 후보 모호성, CLI 출력 제한을 검증한다. 다음으로 실제 정상/잡음 데이터에서 False Positive를 검토하고, 시각 차이·Reverse Proxy 출발지 주소 의미 및 요청 중복 조건을 재평가한다. 기존 Incident `correlation_reasons` 계약에 맞춘 `prepare_incident_reason()` 어댑터가 [PR #30](https://github.com/psalms5110/2026-fall-semester-capstone/pull/30)에 구현되어 있고, HTTP 동일 요청의 초기 Incident 후보 생성은 [PR #33](https://github.com/psalms5110/2026-fall-semester-capstone/pull/33)에서 검토 중이다. 구조적인 `evidence_kind`와 상세 매칭 근거는 현재 Backend Reason DB 계약으로 영속화되지 않는다. [Phase 7 기술 문서](../correlation/incident-reconstruction.md) 및 [통합 Preview](../correlation/incident-integration.md)를 참고한다.
