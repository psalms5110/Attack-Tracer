# DET-001 — Suricata TCP Port Fan-out (초기 Recon 후보)

## 1. 목적과 범위

Detection Phase 3~4의 Network Recon 후보 탐지 규칙. Phase 5~6 다단계 Correlation에 필요한 **입력 Detection을 준비하는 작업**이다. 원본 로그/포트 스캔 Ground Truth, Recon→Web 연결, Incident 자동 생성은 별도 검증 대상이다.

- 입력: Backend Common Event v0.1.0 중 \`source_type=suricata\`, \`event_category=network\`, \`event_action=flow\`인 레코드
- 요구 필드: Event ID, UTC 관측 timestamp, \`src_ip\`, \`dst_ip\`, \`dst_port\`, \`source_fields.proto=TCP\`, \`source_fields.flow_id\`, \`raw_ref.source_id\`
- 기본 규칙: 같은 \`raw_ref.source_id\` 수집 구획·출발지·목적지에서 **60초 이내 서로 다른 TCP 목적지 포트 4개 이상**, 각각 서로 다른 flow_id로 관측
- 같은 flow_id 또는 같은 목적지 포트를 중복 집계하지 않는다. 순서가 달라져도 결과 식별자는 일관되게 생성한다.
- 결과: \`rule_id=DET-001\`, \`detection_type=network_recon\`, \`assessment=suspicious_activity\`, \`severity=low\`, \`confidence=null\`; 실제 근거 Event ID만 연결
- 기본 시간창 60초/4개 포트는 **초기 실습 후보값**이며 충분한 정상 트래픽과 Ground Truth 평가로 조정해야 한다.

## 2. 관측·검증 경계

Suricata \`flow\` 레코드의 \`timestamp\`는 패킷 최초 시각이 아니라 Flow 종료/보고 시각일 수도 있다. 이 규칙의 시간창은 **정규화된 레코드 시각 간 차이**일 뿐 포트 스캔 실행 시간의 독립적 확증이 아니다.

\`raw_ref.source_id\`는 한 번에 수집한 자료를 분리하는 구획이다. 같은 \`source_id\`라는 사실이 실제로 동일한 시험 \`run_id\` 또는 원본 파일 무결성을 보증하지 않는다. 정제된 \`src_ip\` 값의 일치 역시 독립적인 클라이언트 식별 증거가 아니다.

4개의 포트 연결이 반드시 공격인 것도 아니다. 관리자의 정상 점검, 자동화 헬스체크, 배포 도구, 네트워크 진단도 같은 현상을 만들 수 있다. 이 규칙은 공격 성공, 침해 성립, 이후 웹 요청과의 인과관계를 단정하지 않는다.

## 3. Phase 5~6 연관분석 인계 기준

Recon Detection과 Web Detection을 단순히 같은 IP 또는 비슷한 시각이라는 이유만으로 연결하지 않는다.

연결 후보를 판단하려면 다음이 필요하다.

1. 검증 가능한 동일 Lab 실행 범위 또는 명시적으로 검증된 cross-run 연결 근거
2. Suricata Recon과 Web 관측에서 출발지·목적지 식별자의 의미 및 익명화 매핑 확인 (Nginx만으로 dst_ip 추정 금지)
3. 이벤트 시간 순서와 센서별 기록 시점의 의미 확인
4. 서로 무관한 정상·잡음 요청과 중복된 관측을 제외하는 조건
5. \`evidence_kind=inferred\` 유지, Event ID·Detection ID·Reason 설명 및 한계 연결

현재 코드는 위 다단계 연결을 실행하지 않는다. 네트워크·웹·호스트·아웃바운드 각 단계의 실제 Event/Detection과 수집 범위 검증이 선행되어야 한다.

## 4. 실행 및 테스트

프로젝트 루트에서:

\`\`\`bash
python3 -m unittest discover -s detection-correlation/tests -p 'test_recon.py' -v
\`\`\`

정규화된 Suricata \`flow\` Event 파일을 별도로 보유한 경우에만:

\`\`\`bash
umask 077
PYTHONPATH=detection-correlation python3 -m detection_engine.recon \
  --input "$HOME/capstone-private/recon-001/events-suricata.jsonl" \
  > "$HOME/capstone-private/recon-001/detections-recon.jsonl"
\`\`\`

위 RECON-001 파일 경로는 **준비 이후 사용할 예시**이며 현재 파일 존재나 실제 데이터 테스트 성공을 주장하지 않는다. 민감 Raw Log와 IP·인증정보는 Git에 업로드하지 않는다.

## 5. 현재 검증 상태

- 합성 입력으로 최소 포트 수, 시간창 경계, 흐름 중복, 출발지/목적지/수집 구획 혼합 방지, 정상 HTTP 입력 미탐지, ID 결정성을 검사하는 테스트 코드를 작성했다.
- 실제 RECON-001 원본 또는 정제 Suricata Flow를 대상으로 한 재현 테스트는 **미수행**.
- WEB-001이 다른 시각에 실시된 별도 실험이라는 사실만으로 RECON-001과 연결하지 않는다.
- Phase 4의 정량적인 Precision/Recall/F1 계산 및 Phase 8~9의 통합 평가 미수행.
