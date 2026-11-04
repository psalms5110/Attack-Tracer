# Detection 범위와 Scenario B 분석 계획 (초안)

Status: Phase 1 초안 / 담당자 간 검토 필요. 실제 탐지 성과를 주장하지 않는다.

## 목표

Backend가 정규화한 Common Event에서 관측된 근거를 바탕으로 의심 활동을 판단한다.
각 Detection은 `event_ids`로 원본 관측 정보를 가리키며, 공격 시도와 침해 성공을 구별한다.
Correlation은 별도 단계이며 서로 다른 실험의 사건을 억지로 하나로 합치지 않는다.

## 데이터 소스와 관찰 가능 범위

| Scenario B 단계 | 필요한 실제 증거 | 첫 구현 범위 | 현재 제약 |
| --- | --- | --- | --- |
| Network Recon | Suricata flow/alert, 포트·시간·출발지 | 보류 | 정상 연결과 스캔 구분을 위한 시간 창·임계값 미확정 |
| Web Attack Attempt | Nginx/Suricata HTTP method·path·query | **DET-002: DVWA SQLi GET `id` 작은따옴표** | SQLi 일반 탐지 아님; POST 본문은 기본 Nginx Access Log에 없음 |
| Suspicious Host Activity | auditd 실제 프로세스·사용자·시간, 컨테이너 관련성 | 보류 | `whoami` 호스트 감사만으로 DVWA 실행을 입증할 수 없음 |
| Outbound Network Event | Suricata HTTP/flow, 프로세스/선행 행위 근거 | 보류 | Outbound 자체는 유출이나 악성 행위의 증거가 아님 |

## Phase 1·2 합의가 필요한 사항

1. Lab: WEB-001 GET 요청의 공개 가능한 정제 Nginx/Suricata 샘플과 요청별 Ground Truth 확보.
2. Backend: Common Event의 `http.url_path`와 `event_id` 일관성 확인, Result Repository로 Detection 저장할 인계 인터페이스 합의.
3. Frontend: `assessment=suspicious_activity`, `severity=low`, `confidence=null`, `event_ids`와 안전한 `matched_fields` 표시 확인.
4. Detection: BASE-001 정상 로그뿐 아니라 NOISE 및 다양한 비공격 작은따옴표 입력을 대상으로 오탐 평가.

## 우선순위

첫 단계에서는 하나의 작은 규칙을 끝까지 검증한다. WEB-001의 GET 요청이 실제로
해당 입력 형태를 포함할 때 탐지되는지 확인하고, BASE-001 18건에서 오탐이 없는지
확인한다. 그 이후 Port Scan 규칙의 시간 창, Host 근거와 Correlation 설계를 검토한다.

위 우선순위는 구현 범위의 초안이며 Phase 1 전체 검토 완료를 의미하지 않는다.
