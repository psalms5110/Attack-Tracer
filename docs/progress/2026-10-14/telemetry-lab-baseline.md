# Development Log — 2026-10-14

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-10-14 |
| Author | L_kkkxn |
| Work Area | Telemetry / Lab |
| Task | BASE-001 — Normal Traffic Baseline Dataset |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | `lab/baseline-dataset` 브랜치 작업 후 `main` 병합 (PR URL 미기록) |

> 담당 영역 기준으로는 Telemetry / Lab 작업이며, 실제 수행자는 위에 표시한 작성자이다. 작성자의 주 담당 역할과는 구별한다.

## 2. Objective

AWS 기반 DVWA 실습 환경에서 정상적인 HTTP 요청을 생성하고, 동일한 행동이 Nginx Access Log와 Suricata EVE JSON에 각각 기록되는지 확인한다.

수집한 데이터를 익명화된 샘플 및 Ground Truth로 정리하여 이후 Parser, Normalization, Detection 오탐 검증, Event Correlation 개발의 초기 테스트 자료로 사용한다.

## 3. Work Performed

1. AWS Lab의 DVWA에 로그인하고 Security Level을 `Low`로 설정했다.
2. Kali Linux 브라우저에서 Home, Instructions, SQL Injection, Command Injection, Home, Logout 순서로 정상적인 사용자 행동을 수행했다. SQL Injection 페이지에는 `id=1`, Command Injection 페이지에는 정상 IP `127.0.0.1`을 입력했다.
3. Nginx의 `/var/log/nginx/access.log`에서 실험 구간에 해당하는 HTTP 요청을 확인했다.
4. Suricata의 `/var/log/suricata/eve.json`에서 `event_type == "http"`, 실험 시간대, 클라이언트 주소를 기준으로 이벤트를 조회했다.
5. 두 로그의 HTTP Method, 요청 경로와 Query String, 응답 코드 및 요청 시각을 비교하여 대응하는 9개 요청을 확인했다.
6. 서버의 `~/baseline-001/`에 실험 구간 샘플을 추출했다. Nginx 세션 ID를 `REDACTED`로 변경하고 클라이언트 및 서버 IP를 문서용 주소로 치환했다.
7. Suricata의 HTTP 이벤트에서도 같은 문서용 IP를 사용하고, Parser의 초기 테스트에 필요한 필드만 선택해 JSONL로 저장했다.
8. 실제 수행한 정상 행동에 `normal` 라벨을 부여한 `ground-truth.csv`를 작성했다.
9. 샘플을 Kali로 복사하고 Git 저장소의 `lab/` 아래 배치했다. 실험 README와 함께 작업 브랜치에서 커밋한 뒤 `main`에 병합하고 로컬 브랜치를 정리했다.

## 4. Verification & Results

- Experiment date: `2026-10-14`
- Observation window: `12:48:02–12:48:54 UTC`
- DVWA Security Level: `Low`
- Client / server in published samples: `192.0.2.10` / `192.0.2.20` (원본 주소가 아닌 문서용 주소)

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Nginx HTTP 요청 추출 | `wc -l`로 샘플 행 수 확인 | Passed — 9건 |
| Suricata HTTP 이벤트 추출 | 시간대 및 Source IP 기준 `jq` 조회 후 `wc -l` 확인 | Passed — 9건 |
| JSONL 형식 확인 | `jq -e .` | Passed |
| Ground Truth 생성 | CSV 행 수 확인 | Passed — 헤더 1줄 + 정상 행동 9건 |
| 로그 소스 간 HTTP 요청 대응 | Method, 경로, Status, 시각 및 네트워크 문맥 비교 | Passed — 대응하는 9건 확인 |
| Git 저장소 통합 | `main...origin/main` 상태 및 문서 존재 여부 확인 | Passed — 병합 후 동기화 확인 |
| 탐지 규칙·실제 공격 알림 검증 | 이번 작업 범위에 포함하지 않음 | Not Tested |
| auditd 기반 Host Activity 확인 | 이번 데이터셋 범위에 포함하지 않음 | Not Tested |

Nginx와 Suricata의 기록 시간은 일부 약 1초 차이가 있었다. 기록 지점과 정밀도가 다르므로, 동일 시각값 자체를 요청 식별자로 간주하지 않는다. HTTP 200 또는 302 응답은 공격 여부를 판별하는 근거가 아니며, 이번 `normal` 라벨은 통제된 실험 행동에 근거한다.

## 5. Deliverables

| Deliverable | Repository path |
| --- | --- |
| Baseline scenario documentation | [`lab/scenarios/baseline/README.md`](../../../lab/scenarios/baseline/README.md) |
| Ground Truth (9 records) | [`lab/scenarios/baseline/ground-truth.csv`](../../../lab/scenarios/baseline/ground-truth.csv) |
| Nginx sanitized sample (9 records) | [`lab/samples/nginx/baseline-001.log`](../../../lab/samples/nginx/baseline-001.log) |
| Suricata selected-field JSONL (9 events) | [`lab/samples/suricata/baseline-001.jsonl`](../../../lab/samples/suricata/baseline-001.jsonl) |

기술적인 실험 절차와 데이터 스키마 설명은 [BASE-001 시나리오 README](../../../lab/scenarios/baseline/README.md)를 기준으로 한다. 이 개발 일지에는 실행·검증·병합의 이력을 중심으로 기록한다.

## 6. Issues & Limitations

- 초기 DVWA 설정이 필요했으며, 실험 전 `Low`로 설정했다. Setup 및 설정 과정의 로그는 정상 트래픽 샘플에서 제외했다.
- Nginx Access Log에는 Command Injection 페이지의 HTTP POST 본문이 포함되지 않는다. `127.0.0.1` 입력값은 수행한 실험 절차를 기반으로 Ground Truth에 기재했다.
- Suricata 샘플은 EVE JSON의 전체 필드가 아니라 선택 필드만 추출한 JSONL이다. 완전한 원본 이벤트 구조에 대한 Parser 검증에는 추가 샘플이 필요하다.
- 공유용 Nginx 샘플에서는 세션 ID를 마스킹했으므로 세션 ID 기반 연관 분석을 이 데이터만으로 검증할 수 없다.
- 정상 행동 9건은 소규모 통제 실험에 해당한다. 일반 사용자 트래픽 전체를 대표하거나 탐지 규칙의 오탐률을 통계적으로 평가할 만큼 충분한 데이터가 아니다.
- Nginx와 Suricata에서 동일 요청을 관찰한 것은 검증했지만, 이 결과만으로 공격 탐지 또는 Incident Reconstruction 구현을 완료했다고 볼 수 없다.

## 7. Next Steps & Dependencies

- [ ] Scenario B 첫 단계인 제한된 Network Reconnaissance 실험을 수행하고, 관찰되는 Suricata 이벤트 및 Alert를 확인한다.
- [ ] 정상·Noise·공격 시나리오별 Ground Truth와 로그 샘플을 같은 원칙으로 축적한다.
- [ ] Backend / Data 영역에서 실제 샘플에 기반한 Nginx 및 Suricata Parser와 공통 이벤트 스키마를 설계한다.
- [ ] Detection / Correlation 영역에서 정상 이벤트를 공격으로 오탐하지 않도록 초기 탐지 규칙을 검증한다.
- [ ] 추후 Host Activity 수집을 위해 auditd 규칙과 DVWA 컨테이너의 프로세스 관찰 범위를 별도로 검증한다.

## 8. References

- [Project Overview](../../project-overview.md)
- [AWS Lab Server Validation](../../infrastructure/aws-lab-server-validation.md)
- [BASE-001 Scenario Documentation](../../../lab/scenarios/baseline/README.md)
- [Development Progress Index](../README.md)

---

## 9. 공개 데이터 기준 재현·검증 노트 (2026-11-16 보강)

### 샘플 점검 명령과 기대 결과

아래는 AWS 원본 서버가 아니라 이미 익명화된 저장소 데이터를 읽는 명령이다. 저장소 루트에서 실행하며 서비스 설정이나 DB를 변경하지 않는다.

```bash
cd ~/Projects/2026-fall-semester-capstone
wc -l lab/samples/nginx/baseline-001.log
wc -l lab/samples/suricata/baseline-001.jsonl
wc -l lab/scenarios/baseline/ground-truth.csv
jq -e . lab/samples/suricata/baseline-001.jsonl >/dev/null
```

기존 실험의 기대 행 수는 Nginx 9건, Suricata JSONL 9건, Ground Truth 10줄(헤더 1+행동 9)이다. 개수가 다르면 데이터 파일 변경·인코딩·누락을 먼저 확인한다. `jq -e .` 성공은 JSON 구문 유효성만 뜻하며 동일 요청 9건의 대응 관계까지 인증하지 않는다.

### 교차 소스 비교의 실제 조건

| Nginx | Suricata | 판단 기준 |
| --- | --- | --- |
| HTTP Method 및 URI | `http.http_method`·`http.url` | HTTP 동작 특성이 같고 Query 차이가 설명 가능한가 |
| 응답 Status | `http.status` | 응답 수치 비교, 공격 성립 판단과 분리 |
| Access Log 시각 | EVE `timestamp` | UTC 환산 후 오차를 기록하고 절대 동일값 요구하지 않음 |
| 익명화 Client IP | 익명화 `src_ip` | 같은 비공개 치환 정책에 근거하는지 검토 |

공개 주소 `192.0.2.10`/`192.0.2.20`은 문서용이며 실습 IP가 아니다. Nginx의 POST Body 결측과 마스킹된 Session 값은 원래부터 없던 근거처럼 취급한다. 이번 기록으로 확인된 것은 통제된 정상 요청의 대응 관측까지다. Detection·Incident·Host Trace의 검증은 포함하지 않았다.

후속 [원본→Incident 합성 회귀](../../../detection-correlation/tests/test_raw_log_to_incident.py)는 BASE-001에 **추가한 가짜 SQLi 기록**을 사용하는 별도 검증이므로 이 날짜의 정상 실험 성과로 소급하지 않는다.
