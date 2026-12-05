# DET-001 — Suricata TCP Port Fan-out (초기 Recon 후보)

## 1. 목적과 범위

Detection Phase 3~4의 Network Recon 후보 탐지 규칙. Phase 5~6 다단계 Correlation에 필요한 **입력 Detection을 준비하는 작업**이다. 원본 로그/포트 스캔 Ground Truth, Recon→Web 연결, Incident 자동 생성은 별도 검증 대상이다.

- 입력: Backend Common Event v0.1.0 중 `source_type=suricata`, `event_category=network`, `event_action=flow`인 레코드
- 요구 필드: Event ID, UTC 관측 timestamp, `src_ip`, `dst_ip`, `dst_port`, `source_fields.proto=TCP`, `source_fields.flow_id`, `raw_ref.source_id`, `raw_ref.record_locator`
- 기본 규칙: 같은 `raw_ref.source_id` 수집 구획·출발지·목적지에서 **60초 이내 서로 다른 TCP 목적지 포트 4개 이상**, 각각 서로 다른 flow_id로 관측
- 같은 flow_id 또는 같은 목적지 포트를 중복 집계하지 않는다. 순서가 달라져도 결과 식별자는 일관되게 생성한다.
- 결과: `rule_id=DET-001`, `detection_type=network_recon`, `assessment=suspicious_activity`, `severity=low`, `confidence=null`; 실제 근거 Event ID만 연결
- 기본 시간창 60초/4개 포트는 **초기 실습 후보값**이며 충분한 정상 트래픽과 Ground Truth 평가로 조정해야 한다.

## 2. 관측·검증 경계

v0.6 Phase 02 후보는 `raw_ref.record_locator`가 누락되거나 문자열이 아니거나 공백뿐인 Flow를 집계에서 제외한다. Common Event 계약 및 Recon-Web의 추적 가능성 검사와 일치시키는 변경이다. 참조 문자열이 있다는 사실만으로 원본의 존재·진위·수집 완전성이 확인되는 것은 아니다. 신규 회귀 및 CI 상태는 [통합·규칙 안정화 기록](../technical/2026-11-28/v06-main-sync-det001-traceability.md) 참조.

Suricata `flow` 레코드의 `timestamp`는 패킷 최초 시각이 아니라 Flow 종료/보고 시각일 수도 있다. 이 규칙의 시간창은 **정규화된 레코드 시각 간 차이**일 뿐 포트 스캔 실행 시간의 독립적 확증이 아니다.

`raw_ref.source_id`는 한 번에 수집한 자료를 분리하는 구획이다. 같은 `source_id`라는 사실이 실제로 동일한 시험 `run_id` 또는 원본 파일 무결성을 보증하지 않는다. 정제된 `src_ip` 값의 일치 역시 독립적인 클라이언트 식별 증거가 아니다.

4개의 포트 연결이 반드시 공격인 것도 아니다. 관리자의 정상 점검, 자동화 헬스체크, 배포 도구, 네트워크 진단도 같은 현상을 만들 수 있다. 이 규칙은 공격 성공, 침해 성립, 이후 웹 요청과의 인과관계를 단정하지 않는다.

## 3. Phase 5~6 연관분석 인계 기준

Recon Detection과 Web Detection을 단순히 같은 IP 또는 비슷한 시각이라는 이유만으로 연결하지 않는다.

연결 후보를 판단하려면 다음이 필요하다.

1. 검증 가능한 동일 Lab 실행 범위 또는 명시적으로 검증된 cross-run 연결 근거
2. Suricata Recon과 Web 관측에서 출발지·목적지 식별자의 의미 및 익명화 매핑 확인 (Nginx만으로 dst_ip 추정 금지)
3. 이벤트 시간 순서와 센서별 기록 시점의 의미 확인
4. 서로 무관한 정상·잡음 요청과 중복된 관측을 제외하는 조건
5. `evidence_kind=inferred` 유지, Event ID·Detection ID·Reason 설명 및 한계 연결

DET-001 단독 탐지 함수는 다단계 연결을 수행하지 않는다. 별도의 Recon → Web 연관분석 구현이 있더라도 실제 동일 Run의 증거 검토 없이는 이 RECON-001 결과를 WEB-001과 연결할 수 없다. 네트워크·웹·호스트·아웃바운드 각 단계의 실제 Event/Detection과 수집 범위 검증이 선행되어야 한다.

## 4. 실행 및 테스트

프로젝트 루트에서:

```bash
python3 -m unittest discover -s detection-correlation/tests -p 'test_recon.py' -v
```

실측 RECON-001 정규화 결과를 Kali 비공개 디렉터리에 보유한 경우, DET-001 후보를 읽기 전용으로 재실행할 수 있다.

```bash
umask 077
PYTHONPATH=detection-correlation python3 -m detection_engine.recon \
  --input "$HOME/capstone-private/recon-001/results/recon-001-common-events.jsonl" \
  --min-ports 4 --window-seconds 60
```

이 명령은 Detection JSON을 표준 출력에 표시할 뿐 기존 보존 파일을 덮어쓰지 않는다. 실제 실험 데이터와 원본 Archive·Source Binding은 GitHub에 게시하지 않는다. 출력은 개인 환경에서만 확인한다.

## 5. 현재 검증 상태 (2026-11-18)

- 합성 입력으로 최소 포트 수, 시간창 경계, Flow 중복, 출발지/목적지/수집 구획 혼합 방지, 정상 HTTP 입력 미탐지, ID 결정성을 검사하는 테스트 코드를 작성했다.
- **실측 RECON-001 단독 검증 완료:** 원본 Archive·Source Binding 6건 대조, Backend Common Event 6건(정규화 오류 0), DET-001 후보 1건(근거 Event 4건, 고유 포트 4개, 관측 간격 5.007054초), 비공개 결과 SHA-256·Event ID·참조 관계 및 DET-001 재실행 검증 PASS. 상세 검증 방법과 제한은 [2026-11-18 개발 기록](../progress/2026-11-18/detection-correlation-recon001-real-evidence-validation.md)에 기술했다.
- 이 결과는 실제 포트 Fan-out **관측에 대한 후보 탐지**이며 공격 성공이나 탐지의 일반화된 정확도를 입증하지 않는다. 원본 Archive의 특정 행 추적에는 정제 Event의 `raw_ref` 외에 별도 비공개 Source Binding이 필요하다.
- RECON-001과 WEB-001은 서로 다른 Run으로 유지하며 임의로 연관분석하지 않는다. RECON-001 PostgreSQL/FastAPI/React 조회, 새로운 동일 Run Recon → Web 증거 검증, Host/Outbound 인과관계는 미검증이다.
- 정상·잡음 Flow 대비 Precision/Recall/F1 및 탐지 임계값 최적화는 수행하지 않았다.


## 6. 단일 Run Recon → Web 실측 입력 검증 (2026-11-19 갱신)

`2026-11-18`까지의 위 `RECON-001` 단독 검증 상태와 별개로, 팀이 통제하는 Kali/AWS/DVWA 실습 환경에서 **새로운 하나의** `RECON-WEB-20261118T092900Z` Run을 수행했다. 이 Run은 Nmap TCP 포트 4개 조사 직후 인증된 DVWA의 SQLi 실습 GET을 전송한 연속 시험이다.

- Suricata 원본 기준점 이후 Flow 중 실제 출발지·목적지 및 검사 시각과 부합한 TCP Flow 5건 확보. 이 중 서로 다른 TCP 목적지 포트·Flow ID 4건이 DET-001 기본 60초 조건을 만족했다.
- Nginx Web 1건, Suricata HTTP 1건을 같은 Run 마커와 UTC로 대조; 두 센서 관측 차이 0.859초.
- 원본 ↔ 정제본 Source Binding 7/7, 정규화 Common Event 7건, DET-001 1건·DET-002 2건 재생성; Event 7/7 및 Detection 3/3 일치.
- 실제 DET-001 지원 Flow 종료 관측 시각 → Suricata Web HTTP 관측 시각 53.999초. Operator 승인 Manifest와 `structural_preflight_only`를 거친 `correlate_recon_web()` 실행 결과 `candidate_recon_precedes_web` / `inferred` 후보 1건.
- 해당 후보는 정상 관리 점검에 대한 오탐률이나 공격 인과관계·SQLi 성공·침해 확정·Incident 생성·Host/Outbound 연결을 입증하지 않는다. 검토는 Lab 담당자 승인이지 제3자 감사가 아니다.

이전 `RECON-001` / `WEB-001` 독립 실험은 이 Run에 병합하지 않았다. 이번 결과의 원본 보존 방식, Source Binding·시각 검토, 실제 CLI 출력 및 남은 미검증 범위는 [2026-11-19 단일 Run 개발 기록](../progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md)을 참조한다.
