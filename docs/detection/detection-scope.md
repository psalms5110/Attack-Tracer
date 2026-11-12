# Detection 범위와 Scenario B 분석 계획 (초안)

Status: Phase 1 범위 초안 유지 / DET-002 WEB-001 정제본 검증 완료 / DET-001 TCP Flow 다중 포트 후보 규칙 및 합성 테스트 코드 작성(실측 미검증). 전체 Phase 및 정량 성능 평가는 미완료.

## 목표

Backend가 정규화한 Common Event에서 관측된 근거를 바탕으로 의심 활동을 판단한다.
각 Detection은 `event_ids`로 원본 관측 정보를 가리키며, 공격 시도와 침해 성공을 구별한다.
Correlation은 별도 단계이며 서로 다른 실험의 사건을 억지로 하나로 합치지 않는다.

## 데이터 소스와 관찰 가능 범위

| Scenario B 단계 | 필요한 실제 증거 | 첫 구현 범위 | 현재 제약 |
| --- | --- | --- | --- |
| Network Recon | Suricata flow, 포트·시간·출발지·목적지 | DET-001: 기본 60초 이내 4개 이상 서로 다른 TCP 목적지 포트(합성 테스트 단계) | 임계값 초기값이며 실제 RECON-001 Flow·정상 트래픽 평가 전; 공격 확정 불가 |
| Web Attack Attempt | Nginx/Suricata HTTP method·path·query | **DET-002: DVWA SQLi GET `id` 작은따옴표** | SQLi 일반 탐지 아님; POST 본문은 기본 Nginx Access Log에 없음 |
| Suspicious Host Activity | auditd 실제 프로세스·사용자·시간, 컨테이너 관련성 | 보류 | `whoami` 호스트 감사만으로 DVWA 실행을 입증할 수 없음 |
| Outbound Network Event | Suricata HTTP/flow, 프로세스/선행 행위 근거 | 보류 | Outbound 자체는 유출이나 악성 행위의 증거가 아님 |

## Phase 1·2 합의가 필요한 사항

1. Lab: WEB-001의 비공개 정제 Nginx/Suricata 후보 자료로 DET-002 동작을 검증했음. 공개용 샘플 승인과 요청별 최종 Ground Truth는 추가 검토가 필요함.
2. Backend: Common Event의 `http.url_path`와 `event_id` 일관성 확인, Result Repository로 Detection 저장할 인계 인터페이스 합의.
3. Frontend: `assessment=suspicious_activity`, `severity=low`, `confidence=null`, `event_ids`와 안전한 `matched_fields` 표시 확인.
4. Detection: BASE-001 정상 로그뿐 아니라 NOISE 및 다양한 비공격 작은따옴표 입력을 대상으로 오탐 평가.

## 우선순위

첫 단계에서는 하나의 작은 규칙을 끝까지 검증한다. WEB-001 정제 실제 로그에서
GET 의심 요청을 각 소스별로 1건씩 탐지했으며, 두 소스에 대한 Correlation 후보 1건을 생성했다.
BASE-001 18건과 추가 NOISE·비공격 특수문자 입력의 정량 평가 및 최종 Ground Truth 검증은
별도로 진행한다. Port Scan 후보 규칙 DET-001의 60초/4포트 초기값을 구현했으나 RECON-001 정제 Flow에서의 실측 검증과 정상 트래픽 평가가 남아 있다. Host 근거 및 다단계 Correlation은 검증 가능한 Event 관계가 확보된 후 구현한다.

위 우선순위는 구현 범위의 초안이며 Phase 1 전체 검토 완료를 의미하지 않는다.
