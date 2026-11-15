# Development Log — 2026-11-04

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-04 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | DET-002 Rule MVP 구현 및 WEB-001 실제 로그 검증, Cross-source Correlation 후보 생성 |
| Status | Completed (이번 구현·검증 범위에 한함) |
| Related Issue | N/A |
| Related PR / Commit | [PR #23](https://github.com/psalms5110/2026-fall-semester-capstone/pull/23) · Merge `9a5e5217` |

## 2. Objective

Backend Common Event를 입력받아 제한된 DVWA SQLi 의심 입력을 탐지하는 `DET-002` 규칙을 구현하고, Nginx·Suricata의 개별 Event 및 Detection이 같은 HTTP 요청을 관측했을 가능성을 설명 가능한 Correlation 후보로 출력한다. 합성 테스트와 2026-10-24 WEB-001 실제 실험의 비공개 정제 자료를 사용해 처리 경로를 확인한다. 공격 성공·Incident 확정·일반적인 SQLi 탐지 성능 검증은 범위 밖이다.

## 3. Work Performed

### 3.1 구현 범위 및 설계 결정

- Common Event v0.1.0 기반 `DET-002` 규칙 및 Detection Result v0.1.0 출력 구현.
- 조건: Nginx/Suricata HTTP GET, `/vulnerabilities/sqli/` 경로, `id` 쿼리값에 URL 디코딩 후 작은따옴표가 포함됨.
- 결과는 `assessment=suspicious_activity`, `severity=low`, `confidence=null`로 제한; 원본 URL 쿼리값을 `matched_fields`에 복사하지 않음.
- Nginx·Suricata Detection의 Event 참조, UTC 관측 시각(3초 이내), HTTP 메서드·전체 정제 URI·응답 상태·정제된 출발지 IP 일치 여부로 보수적인 1:1 Correlation 후보를 생성. 후보가 모호하면 연결하지 않음.
- 해당 코드는 [Detection/Correlation 모듈](../../../detection-correlation/)에 반영하고 PR #23을 `main`에 병합.
- WEB-001 실험 시각: `2026-10-24T17:46:12Z ~ 17:48:05Z`. AWS의 압축 보관 로그에서 Nginx 3건·Suricata HTTP 3건을 확인한 뒤, 민감정보를 제거한 비공개 후보 파일을 Kali로 가져와 처리함.
- 원본·정제본·결과 JSONL은 비공개 로컬 공간에서만 관리. 실제 주소, Cookie, 인증정보, 원본 로그를 저장소에 포함하지 않음.

### 3.2 실제 처리 흐름

WEB-001은 2026-10-24의 개별 HTTP 시험이며, 현재 검증은 해당 데이터셋을 대상으로 수행했다. 전체 Scenario B를 하나의 Run으로 재생하거나 새 공격을 생성하는 과정은 포함하지 않는다.

1. AWS에 회전 보관된 Nginx Access Log와 Suricata EVE JSON 중 WEB-001의 3개 HTTP 요청을 추출하고 정제했다. 추출 스크립트 결과는 `PASS: WEB-001 3 Nginx + 3 Suricata HTTP records matched and sanitized`였다.
2. `web001-nginx.log` 3줄, `web001-suricata.jsonl` 3줄, `web001-manifest.csv`(헤더 포함 4줄)를 Kali의 개인 영역으로 전송했다.
3. Backend Ingestion CLI를 사용해 Nginx 3건과 Suricata 3건을 각각 Common Event JSONL로 변환했다. 오류는 두 소스 모두 0건이었다.
4. Detector CLI를 소스별 Common Event에 실행해 SQLi 시험 요청 `id=1%27`에 대해 각각 Detection Result 1건을 생성했다.
5. 두 Event의 `timestamp`, `http.method`, `http.url_path`, `http.status_code`, `src_ip`를 비교했다. 시간 차이는 0.211초였고 모든 비교 항목이 통과했다.
6. Correlation CLI를 두 소스의 Event·Detection JSONL에 실행해 1:1 후보 1건(`evidence_kind=inferred`)을 생성했다.

### 3.3 재현 명령 (비공개 정제본을 보유한 Kali 환경)

아래 명령은 이미 보유한 **정제된 데이터만 읽어** 새 임시 폴더에 결과를 만든다. `$HOME/capstone-private/`는 Git 저장소 밖이며 실제 사용자 환경에서 존재해야 한다. 비공개 자료를 PR에 첨부하지 않는다.

```bash
cd ~/Projects/2026-fall-semester-capstone
umask 077
WEB001_OUT=$(mktemp -d)

PYTHONPATH=backend python3 -m app.ingestion.cli \
  --nginx "$HOME/capstone-private/web001/web001-nginx.log" \
  --suricata "$HOME/capstone-private/web001/web001-suricata.jsonl" \
  --nginx-source-id WEB-001-nginx \
  --suricata-source-id WEB-001-suricata \
  --output-dir "$WEB001_OUT"

PYTHONPATH=detection-correlation python3 -m detection_engine.cli \
  --input "$WEB001_OUT/events-nginx.jsonl" \
  > "$WEB001_OUT/detections-nginx.jsonl"

PYTHONPATH=detection-correlation python3 -m detection_engine.cli \
  --input "$WEB001_OUT/events-suricata.jsonl" \
  > "$WEB001_OUT/detections-suricata.jsonl"

PYTHONPATH=detection-correlation python3 -m detection_engine.correlation \
  --events-nginx "$WEB001_OUT/events-nginx.jsonl" \
  --events-suricata "$WEB001_OUT/events-suricata.jsonl" \
  --detections-nginx "$WEB001_OUT/detections-nginx.jsonl" \
  --detections-suricata "$WEB001_OUT/detections-suricata.jsonl" \
  > "$WEB001_OUT/correlation-candidates.jsonl"

wc -l "$WEB001_OUT"/*.jsonl
```

단순 행 수 합계는 Event 6건 + Detection 2건 + Correlation 후보 1건으로 9줄이다. 값의 의미는 규칙 판정과 후보 관계에 한정되며, HTTP 요청 9회나 독립 공격 2회를 의미하지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 합성 SQLi Event | `synthetic-web-event.json` → `detection_engine.cli` | DET-002 Detection 1건 출력 확인 |
| WEB-001 Nginx 입력 | 정제 Nginx 3줄 → Backend Ingestion CLI | Event 3건, 처리 실패 0건 |
| WEB-001 Suricata 입력 | 정제 EVE JSONL 3줄 → Backend Ingestion CLI | Event 3건, 처리 실패 0건 |
| WEB-001 Nginx DET-002 | Common Event 3건 → Detection CLI | Detection 1건 |
| WEB-001 Suricata DET-002 | Common Event 3건 → Detection CLI | Detection 1건 |
| WEB-001 요청 특성 비교 | 두 탐지 Event의 원본 관측 시각·메서드·URI·상태·IP 비교 | 0.211초 차이, 다섯 항목 PASS |
| Correlation MVP | 두 Event 파일 + 두 Detection 파일 → `detection_engine.correlation` | 후보 1건, Event 2건, Detection 2건, `evidence_kind=inferred` |
| 테스트 전체의 최종 상세 집계 | Kali에서 테스트 실행 보고는 있었으나 전체 콘솔 출력 미보존 | 정확한 최종 통과·건너뜀 건수 미확인 |
| 정밀도/재현율/오탐률 | 요청별 확정 Ground Truth 및 충분한 음성·잡음 표본 필요 | Not Tested |

### 4.1 관측 결과 해석

실제 WEB-001에는 페이지 접근, 정상 `id=1`, 의심 `id=1%27` 요청이 각 로그 소스에 1건씩 있었다. 두 소스에서 생성된 탐지 2건은 *같은 요청에 대한 복수 관측* 후보이지, 별개의 공격 시도 2회를 뜻하지 않는다.

### 4.2 검증 범위와 미검증 영역

- **실제로 확인한 것:** 정제 Nginx·Suricata 자료 6건의 파싱 성공, 소스별 DET-002 1건 출력, 두 탐지 Event의 시간·HTTP 특징 비교 PASS, Correlation 후보 1건의 ID 연결과 `inferred` 표시.
- **기존 실험 관측에 의존하는 것:** WEB-001의 요청이 통제된 DVWA 실습의 일부였다는 실험자 기록과 서버/네트워크 로그 대응 확인.
- **아직 검증하지 않은 것:** 최종 Ground Truth 판정, 충분한 정상·잡음 요청에서의 오탐과 미탐, 장시간/다중사용자 상황의 독립 Correlation 정확도, DB 영속화·프론트엔드 전체 통합.
- **테스트 증적 한계:** 사용자 로컬에서 테스트를 실행했다는 보고는 있으나 전체 unittest 출력과 정확한 Passed/Skipped 집계는 이번 진행 기록에 남지 않았다. 재검증 시 출력과 실행 환경을 기록할 것.

## 5. Deliverables

- `detection-correlation/detection_engine/rules.py` — DET-002
- `detection-correlation/detection_engine/cli.py` — 탐지 CLI
- `detection-correlation/detection_engine/correlation.py` — Correlation 후보 CLI
- `detection-correlation/tests/` — 합성·계약·경계 테스트
- `docs/detection/detection-scope.md`, `event-catalog.md`, `correlation-mvp.md` — 범위·규칙·제약
- PR: [#23](https://github.com/psalms5110/2026-fall-semester-capstone/pull/23) (merged)
- WEB-001 비공개 검증 파일: Kali의 `$HOME/capstone-private/web001/detection-results/`; Git 추적 금지

## 6. Issues & Limitations

- 이번 정제본은 추출 과정에서 실제 로그의 시각·요청 정보·클라이언트 대응관계를 대조한 자료다. 정제된 IP 일치만으로 독립적인 출발지 동일성이나 인과관계를 입증할 수 없다.
- `DET-002`는 DVWA 경로·`id`·작은따옴표에 국한된 초기 휴리스틱이다. 정상 입력의 작은따옴표는 오탐 가능하며, 다른 인코딩·파라미터·POST 본문의 공격은 놓칠 수 있다.
- `severity=low`는 현재 MVP 정책이며 근거 기반 보정이나 성능 검증 결과가 아니다. `confidence=null`은 미산정 상태다.
- WEB-001의 요청별 최종 Ground Truth는 확정하지 않았다. 추출 파일은 정제된 후보 자료이며, 실험자의 기록과 원본 검증이 추가로 필요하다.
- 이번 Correlation은 복수 관측 후보만 생성한다. Recon→Web→Host→Outbound 연결, 실제 Incident 저장, Backend API/Frontend 통합은 검증하지 않았다.
- 3초 Time Window는 초기 설계값이다. 0.211초 한 건의 관측으로 타 환경의 적절성을 단정할 수 없다.

## 7. Next Steps & Dependencies

- BASE-001·NOISE·비공격 특수문자 요청 및 미탐 사례를 이용해 TP/FP/TN/FN과 Rule의 한계를 평가한다. 평가 자료와 라벨이 충분할 때만 Precision/Recall/F1을 계산한다.
- 추출 후보 자료의 최종 Ground Truth 및 공유 범위를 검토하고, 필요하면 추가 실험을 별도 Run ID로 수행한다.
- Correlation의 중복·시간 오차·출발지 식별 정책을 확장하고 Incident Model의 `correlation_reasons` 구조와 Backend 인계 방식을 합의한다.
- Detection/Correlation 결과의 PostgreSQL 저장, API 조회, UI 출력은 후속 통합 테스트에서 확인한다.
- 보안상 원본 로그와 민감정보 정제 전 자료는 GitHub에 업로드하지 않는다.

## 8. References

- [Detection / Correlation 담당 지침서](../../roles/detection-correlation-guide.md)
- [Detection Result Schema](../../specs/detection-result-schema.md)
- [Incident & Correlation Model](../../specs/incident-model.md)
- [WEB-001 기존 Kali 실행 기록](../../../lab/scenarios/kali-validation-2026-10-25/README.md)
- [Correlation MVP 설계](../../detection/correlation-mvp.md)
- [PR #23](https://github.com/psalms5110/2026-fall-semester-capstone/pull/23)

---

## 9. DET-002 결과물 별도 점검 (2026-11-16 보강)

### 3.3절 처리 명령 실행 후, 결과 검증

다음은 이미 보유한 비공개 정제 WEB-001 자료를 처리한 뒤의 결과 파일을 **읽기만** 한다. `WEB001_OUT`은 원래 3.3절에서 만든 임시 출력 경로이며 새 셸에서는 재설정이 필요하다.

```bash
wc -l "$WEB001_OUT"/events-*.jsonl
wc -l "$WEB001_OUT"/detections-*.jsonl
wc -l "$WEB001_OUT"/correlation-candidates.jsonl
jq -e . "$WEB001_OUT"/correlation-candidates.jsonl >/dev/null
```

기록상 기대값은 Event Nginx 3 / Suricata 3, Detection 각 1건, 상관 후보 1건이다. 입력과 출력을 단순 합산해 HTTP 요청 9건이라고 해석하지 않는다. 탐지 2건은 같은 의심 요청을 서로 다른 센서가 관측한 결과일 수 있다.

### 별도의 공개 회귀 검증

```bash
cd ~/Projects/2026-fall-semester-capstone
PYTHONPATH=backend:detection-correlation python3 -m unittest \
  discover -s detection-correlation/tests \
  -p 'test_raw_log_to_incident.py' -v
```

이 테스트는 **익명화 BASE-001 정상 실측 + 합성 SQLi 요청**에 대한 후속 회귀다. 정상 로그만 사용하면 DET-002와 HTTP Incident 후보가 0건이고, 양 소스에 가상 요청 1건씩 추가하면 정규화→탐지→교차 관측 후보→Incident 계약을 검사한다. 중복 레코드로 1:1 조건이 무너지면 후보를 거부해야 한다. 위 실행 예시는 원래 2026-11-04 WEB-001의 Raw Locator 진위나 최종 Ground Truth를 확인해 주지 않는다.

DET-002의 `severity=low`, `confidence=null`과 `evidence_kind=inferred`를 유지하며 작은따옴표 입력의 검출을 '침해 성공'으로 승격하지 않는다. 재검증 시 Event ID·UTC·URI 정규화·IP 치환 일관성과 3초 시간창을 함께 비교한다.
