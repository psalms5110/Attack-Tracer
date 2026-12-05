# Detection Event / Rule Catalog v0.1 (draft)

## DET-001 — Suricata TCP Destination Port Fan-out (초기 후보)

| 항목 | 내용 |
| --- | --- |
| 구현 상태 | 독립 CLI 및 합성 테스트 코드 작성; 실제 RECON-001 자료 검증 미수행 |
| 입력 | Common Event v0.1.0의 Suricata `network/flow` + `source_fields.proto=TCP` |
| 조건 | 같은 수집 구획(`raw_ref.source_id`)·출발지·목적지에서 기본 60초 이내 4개 이상의 서로 다른 목적지 포트; flow_id 중복 제외 |
| Detection | `detection_type=network_recon`, `assessment=suspicious_activity`, `severity=low`, `confidence=null` |
| 근거 | `event_ids`는 실제 참여 Flow 이벤트만 연결; IP·원본 네트워크 값은 Detection 출력에서 제외 |
| 한계 | 정규화된 Flow 관측 시각과 스캔 시작 시각은 다를 수 있음. 정상 관리 점검도 유사한 패턴을 만들 수 있음. 임계값 검증·실제 로그 평가 및 다른 공격 단계와의 연계는 미완료 |

구체적인 조건, Phase 5~6 인계 제한 및 실행 방법은 [DET-001 규칙 설명](recon-det001.md)에서 관리한다.

## DET-002 — DVWA SQLi Query Indicator

v0.6 Phase 03 후보는 비문자열 source_type 및 원문 요청 대상의 ASCII 제어문자/공백(0x00–0x20, 0x7F)을 집계에서 제외한다. URL 파서의 자동 문자 제거를 탐지 근거로 삼지 않는다. 퍼센트 인코딩된 데이터의 기존 1회 디코딩, 경로 및 파라미터 조건은 유지한다. [개발 기록](../technical/2026-11-28/v06-det002-input-boundary.md).

| 항목 | 내용 |
| --- | --- |
| 구현 상태 | MVP 구현; WEB-001 실제 비공개 정제 로그에서 동작 검증 (NOISE 평가·Ground Truth 확정 대기) |
| 입력 | Common Event v0.1.0 (`nginx` 또는 `suricata`) |
| 조건 | `event_category=web`, `event_action=http_request`, `http.method=GET`, 경로 `/vulnerabilities/sqli/`, URL 디코딩 1회 후 `id` 값에 `'` 포함 |
| 결과 | `detection_type=web_attack_attempt`, `assessment=suspicious_activity` |
| Severity | `low` (소규모 Lab 테스트용 초기 정책; 근거·평가에 따라 재검토) |
| Confidence | `null` (보정된 수치 없음) |
| Evidence | 단일 `event_ids=[event_id]`; 해당 Event의 `raw_ref`는 Backend에서 추적 |
| 이유 | DVWA 실습 경로의 `id` 값에 SQL 구문에 영향을 줄 수 있는 인용부호가 존재함 |
| 출력 보호 | URL 전체, 쿼리 값, Cookie, Token, 원본 요청은 `matched_fields`에 복사하지 않음 |
| Window / Threshold | 단일 Event 규칙이므로 시간 Window 없음. 지정 경로 + 파라미터 + 문자 조건 모두 충족해야 함 |
| 중복 처리 | 동일 Rule/version/Event ID → 동일 Detection ID. DB 중복 저장 정책은 Backend와 합의 필요 |

### 기대하는 판정

- `GET /vulnerabilities/sqli/?id=1&Submit=Submit` → 탐지 없음
- `GET /vulnerabilities/sqli/?id=1%27&Submit=Submit` → 탐지 1건
- `GET /vulnerabilities/sqli/` → 탐지 없음
- `POST /vulnerabilities/exec/` → 이 규칙에서 탐지하지 않음 (POST body 부재)

### 알려진 한계 / 오탐·미탐

- `'`가 포함된 일반적인 입력도 의심으로 판정될 수 있다(오탐 가능).
- 단일 인용부호를 포함하지 않는 SQLi, 다른 파라미터·경로, 이중 인코딩, POST body 기반 공격은 놓친다(미탐 가능).
- Nginx와 Suricata가 같은 HTTP 요청을 각각 Event로 기록하면 Detection도 두 건 발생할 수 있다. 사건으로 결합하려면 추가 상관분석 근거가 필요하다.
- `200` 응답은 공격 성공을 의미하지 않는다. SQL 문법 오류 화면도 침해 성공의 증거가 아니다.
- 실제 WEB-001의 비공개 정제 로그 6건에서 소스별 DET-002 1건씩 탐지했으나, 최종 요청별 Ground Truth와 다양한 NOISE·음성 데이터가 부족하므로 Precision/Recall/F1 등 일반화된 성능 수치를 산정하지 않는다.

## 후속 후보 (Draft 초기 구현 및 검토)

| 후보 | 입력 | 고려할 조건 | 주의점 |
| --- | --- | --- | --- |
| DET-003 — Suspicious Host Activity | auditd | 검토된 서비스 EUID의 성공한 지정 셸 실행 | [설계](host-det003.md), #87/#96 합성 CI; 실측 미검증·미병합 |
| DET-004 — Outbound Network Activity | Suricata flow | 검토된 센서 구획 및 정확한 내부 출발지·관심 목적지·프로토콜·포트 | [설계](outbound-det004.md), #88 합성 CI; 연결 성공·유출 증거 아님·미병합 |

### 후속 평가

`docs/roles/detection-correlation-guide.md` Phase 4 기준에 따라 WEB-001 정제본의 최종
Ground Truth를 확인하고 BASE-001, NOISE, 비공격 특수문자 입력의 TP/FP/FN/TN 및 오탐
사례를 기록한다. 현재까지의 실측 결과는 [2026-11-04 검증 기록](../progress/2026-11-04/detection-correlation-det002-web001-validation.md)을 참고한다.

DET-003과 DET-004는 현재 main의 운영 Rule 목록에 자동 추가된 것이 아니다. #89/#90의 검토 기반 연결은 [Web-Host](../correlation/web-host-evidence-gate.md), [Host-Outbound](../correlation/host-outbound-evidence-gate.md) 참조. 원본 증거와 실제 정상/Noise Ground Truth의 평가가 남아 있다.
