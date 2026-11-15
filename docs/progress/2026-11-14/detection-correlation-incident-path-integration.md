# Development Log — 2026-11-14

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-14 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Phase 7 — HTTP 1:1 관측 후보와 Recon→Web Incident 후보의 통합 검토 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #38](https://github.com/psalms5110/2026-fall-semester-capstone/pull/38) (Draft; PR #33 및 #37 코드 통합 Preview) |

## 2. Objective

Detection 역할 가이드 Phase 7의 Incident Reconstruction을 위해, 기존 `candidate_same_http_request`와 `candidate_recon_precedes_web`를 구분하여 사용하면서도 검증된 동일 Lab 실행의 경우 한 `Incident v0.1.0` 후보에서 두 Reason을 참조할 수 있도록 한다. 동일 출발지/시간 순서만으로 별도 실험을 묶거나 Host/Outbound 단계의 인과관계를 만들어 내지 않는다.

## 3. Work Performed

1. 기존 [PR #33](https://github.com/psalms5110/2026-fall-semester-capstone/pull/33)의 `handoff.py`, `incident.py`, 단위 테스트와 기술 문서를 [PR #37](https://github.com/psalms5110/2026-fall-semester-capstone/pull/37)의 코드를 기반으로 하는 별도 브랜치에 2-parent 통합 Preview Commit으로 결합했다. `main` 및 선행 PR의 작업 브랜치는 변경하지 않았다.
2. `detection_engine/incident_integration.py`에 `reconstruct_recon_web_incident()`를 작성했다. Verified Run·Event/Detection 참조 확인, 기존 HTTP Incident 후보 함수의 재검증, 동일 Suricata Web Event·DET-002 요구, Run 내 HTTP 1:1 모호성 거부, Reason 및 미영속화 Provenance 연결을 수행한다.
3. `tests/test_incident_integration.py`에 정상/부정/입력 순서/스키마 관련 합성 테스트 18개를 작성했다.
4. `docs/correlation/incident-integration.md`에 데이터 흐름, 관계 조건, 출력 계약, 비교 결과 및 실측 전제·보류 항목을 기록했다.
5. `detection-correlation/README.md`, `docs/progress/README.md`와 기존 Phase 7 설명을 통합 상태에 맞춰 정리했다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 관련 Phase 6~7 유닛 테스트 | 별도 로컬 부분 체크아웃의 `python3 -m unittest discover -s detection-correlation/tests -v` | 66 tests, OK (1 skipped; 공식 Incident Schema 부재) |
| 통합 함수 스모크 테스트 | 로컬에서 재구성한 PR #33 동등 인계/Incident 의존 경로와 기존 Phase 6/7 모듈을 결합한 합성 입력 | 8 checks, Passed (6/3/2 후보, 5/2/1 후보, 결정성, 미승인 Nginx, 모호한 매칭, 탐지 결과 변조, Raw 참조 누락, Run 누락) |
| `test_incident_integration.py` 전체 18개 | GitHub Preview 브랜치 전체 테스트 파일 직접 실행 | Not Tested (전체 Checkout 필요) |
| 공식 Incident Schema / 실제 Backend Validator | 공유 Contract 및 Backend 저장소를 사용한 검증 | Not Tested |
| 실제 RECON-001 → WEB-001 연결 | 두 실험은 별개이며 검증된 단일 Run 정보 없음 | 연결 금지 / Not Tested |
| PostgreSQL 저장·API 조회 | 이번 범위에서 구현하지 않음 | Not Tested |
| Host / Outbound 실제 인과관계 | 관련 독립 Evidence 미확인 | Not Implemented |

별도 8개 스모크 검사와 부분 체크아웃 84개 단위 테스트를 수행했으나, 테스트 대상 PR #33 의존 모듈은 현지에 재구성한 등가 코드다. 원격 GitHub 브랜치의 정확한 전체 소스와 Backend SQLAlchemy Repository를 모두 검증한 결과로 일반화하지 않는다. 코드 통합 구현 및 테스트 작성이 실제 시나리오 재구성의 완료를 의미하지 않는다.

## 5. Deliverables

- [Incident 통합 후보 생성](../../../detection-correlation/detection_engine/incident_integration.py)
- [Incident 통합 후보 테스트](../../../detection-correlation/tests/test_incident_integration.py)
- [Phase 7 통합 기술 문서](../../correlation/incident-integration.md)
- [기존 동일 HTTP 후보 구현](../../../detection-correlation/detection_engine/incident.py)
- [Phase 5~7 Reason Provenance](../../../detection-correlation/detection_engine/reason_provenance.py)
- [통합 브랜치](https://github.com/psalms5110/2026-fall-semester-capstone/tree/feat/detection-incident-path-integration-20261114)

## 6. Issues & Limitations

- Issue: PR #33과 PR #37이 서로 다른 작업 브랜치를 기반으로 하므로 단순한 기능 호출만으로는 두 경로를 테스트할 수 없다.
- Resolution: 기존 파일의 원본 구현을 복사한 2-parent Preview Commit을 만들고, 합성 관계에 대한 최소 결합 함수를 추가했다. 기존 PR 원본 및 공통 계약은 변경하지 않았다.
- Issue: 동일 Suricata HTTP Event가 Recon→Web 및 Nginx↔Suricata 두 Reason에 중복 나타날 수 있다.
- Resolution: Incident 내 Event ID를 유일하게 유지하며, 각 Reason에 해당 Event 참조를 허용한다. 해당 중복 참조는 서로 다른 공격 횟수를 의미하지 않는다.
- Limitation: Run 검토 플래그는 외부 검토자의 진술이지 원본 로그 인증 수단이 아니다. `Incident`는 항상 `candidate` 상태이며 공격 성공을 증명하지 않는다.
- Limitation: `unpersisted_provenance_record`는 Recon→Web Reason 하나의 메모리 내 구조만 보존한다. 기존 HTTP 동일 요청 Reason의 구조적 Provenance 및 모든 Reason의 DB 영속화가 완료된 것은 아니다.
- Limitation: HTTP 전용 Incident와 통합 Incident의 중복 저장·승격·갱신 정책, 백엔드 마이그레이션·API/Frontend 표시 방법은 미합의다.

## 7. Next Steps & Dependencies

1. 통합 브랜치의 신규 테스트 18개와 기존 Detection 전체 회귀 테스트를 정확한 GitHub Check-out에서 실행하고, 공식 Incident Schema 및 Backend Validator를 검사한다.
2. PR #30/#33과 PR #34~37의 종속성·문서 병합 충돌을 검토한 뒤, 선행 PR 리뷰 순서를 합의한다. 통합 Preview 브랜치는 검증 전 `main`에 병합하지 않는다.
3. Lab의 단일 Scenario B 원본 Evidence, Run Ground Truth, 이벤트의 익명화 전후 식별자 및 원본 보존 해시 확보 이후 실측 평가를 진행한다.
4. Backend와 Reason Provenance의 구조적 영속화, Incident 중복 관리·승격 정책 및 최소 권한 조회를 합의한다.
5. Host 및 Outbound 관측을 직접 연결할 수 있는 근거가 검증되기 전에는 새로운 Incident Stage를 생성하지 않는다.

## 8. References

- [Detection / Correlation Guide Phase 5~7](../../roles/detection-correlation-guide.md)
- [Incident v0.1.0 Contract](../../specs/incident-model.md)
- [Incident 통합 설계](../../correlation/incident-integration.md)
- [HTTP 후보 생성 설계](../../correlation/incident-reconstruction.md)
- [Correlation Model](../../correlation/correlation-model.md)
- [Backend DB Schema](../../data/database-schema.md)

---

## 9. 통합 후보 재구성: 호출 순서·검증 기준 (2026-11-16 보강)

### 두 종류의 관계를 합치는 이유

`candidate_same_http_request`는 Nginx/Suricata가 **같은 HTTP 요청을 관측했을 가능성**이고, `candidate_recon_precedes_web`는 단일 Run의 Recon 징후 뒤에 Web 징후가 관측된 **순서 기반 추론**이다. 둘은 서로 다른 Reason이다. `reconstruct_recon_web_incident()`는 동일 Suricata Web Event·DET-002를 요구하고, 현재 Run의 전체 HTTP 관측에서 1:1 매칭을 재검사한 후 하나의 Incident 후보에 Reason을 연결한다.

```text
DET-001 / DET-002 + Common Events
      │
      ├── correlate_recon_web(verified_run=...)
      │          └─ inferred Recon→Web 후보
      └── 검증된 HTTP 1:1 후보 (선택)
                       ↓
             reconstruct_recon_web_incident()
                       ├─ incident (status=candidate)
                       └─ unpersisted_provenance_record
```

### 합성 테스트 명령

```bash
cd ~/Projects/2026-fall-semester-capstone
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_incident_integration.py' -v
python3 docs/specs/scripts/validate_contracts.py
```

첫 검사는 허가되지 않은 Run, 누락된 참조, HTTP 중복·모호성, Detection 재생성 불일치, 입력 순서가 달라졌을 때 출력 결정성 등을 대상으로 한다. 두 번째는 공유 Contract의 파일/예시 일관성 검사다. 어느 것도 AWS 원본을 인증하거나 DB에 Incident를 저장하지 않는다.

### 주요 출력 필드 해석

- `incident.event_ids`: 동일 Suricata Event가 두 Reason에서 참조되어도 Incident 멤버로는 1회만 포함.
- `incident.detection_ids`: 명시된 Detection 멤버, 임의 만들어낸 탐지가 아님.
- `incident.correlation_reasons`: 검증된 연결 후보의 설명·참조를 담음; 실제 공격 성공을 뜻하지 않음.
- `unpersisted_provenance_record`: 메모리에서 검증한 상세 근거이며 현재 DB/API에서는 재조회할 수 없음.

과거 PR #38의 부분 체크아웃 결과와 이후 main의 통합 코드는 같은 실행 시점의 테스트가 아니다. 실제 단일 Run의 Ground Truth 확보, Backend 영속화 정책, Host/Outbound 증거가 갖춰지기 전에는 Attack Path 전체 검증으로 표시하지 않는다.
