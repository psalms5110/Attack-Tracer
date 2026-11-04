# Detection Event / Rule Catalog v0.1 (draft)

## DET-002 — DVWA SQLi Query Indicator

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

## 후속 후보 (설계 전·미구현)

| 후보 | 입력 | 고려할 조건 | 주의점 |
| --- | --- | --- | --- |
| Network Recon | Suricata flow | 일정 시간 동안 여러 포트 연결, 출발지·목적지·프로토콜 | 단일 포트 연결로 공격 확정 불가 |
| Suspicious Host Activity | auditd | 실제 프로세스 실행과 사용자 문맥 | 컨테이너 프로세스와 웹 요청 관계 검증 필요 |
| Outbound Network Event | Suricata flow/http | 선행 활동과 목적지·시간 관련성 | Outbound 자체를 유출로 해석 금지 |

### 후속 평가

`docs/roles/detection-correlation-guide.md` Phase 4 기준에 따라 WEB-001 정제본의 최종
Ground Truth를 확인하고 BASE-001, NOISE, 비공격 특수문자 입력의 TP/FP/FN/TN 및 오탐
사례를 기록한다. 현재까지의 실측 결과는 [2026-11-04 검증 기록](../progress/2026-11-04/detection-correlation-det002-web001-validation.md)을 참고한다.
