# Phase 7 — HTTP 관측 및 Recon→Web Incident 후보 통합 (검토안)

## 1. 목적과 범위

[Detection / Correlation 역할 가이드](../roles/detection-correlation-guide.md]()의 Phase 6~7에 따라, 서로 다른 관계를 나타내는 두 검증 경로를 하나의 `Incident v0.1.0` 후보로 구성할 수 있는지 검토한다.

- `candidate_same_http_request`: Nginx와 Suricata가 동일 HTTP 요청을 관측했을 가능성 (기존 [PR #33](https://github.com/psalms5110/2026-fall-semester-capstone/pull/33]()).
- `candidate_recon_precedes_web`: TCP 목적지 포트 Fan-out이 발생한 뒤 동일 출발지/목적지에서 Web 의심 요청이 발생한 관계 후보 (기존 [PR #35](https://github.com/psalms5110/2026-fall-semester-capstone/pull/35]()).
- 두 관계 모두 `inferred`이며 공격 성공·인과관계 확정·동일 실행 범위의 독립적 증명을 의미하지 않는다.

이 브랜치는 병합 전 **통합 검토 전용**이다. 기존 PR #30/#33과 #34~37의 코드를 2-parent Preview Commit으로 가져왔고, `main` 및 원본 PR을 변경하지 않았다. 신규 `detection_engine/incident_integration.py`는 Incident **후보 객체만 구성**하고 저장·업데이트·API 응답·Attack Path를 생성하지 않는다.

## 2. 입력과 데이터 관계

```text
Suricata TCP Flow ── DET-001 ──┐
                               ├─ candidate_recon_precedes_web
Suricata HTTP ───── DET-002 ───┘             │
          │                                  │
          └── candidate_same_http_request ──┤  (선택적 추가 관계)
                     ▲                       │
Nginx HTTP ───── DET-002                      │
          │                                  ▼
          └── Verified Run 범위 검사 → Incident Candidate v0.1.0
                                     + 미영속화 Reason Provenance
```

선행 데이터 조건:

1. `correlate_recon_web()`에서 허용한 DET-001/DET-002 후보여야 한다. 외부 Lab 검토자가 승인한 **동일 Run의 원본·익명화 매핑·센서 시계 정보**가 필요하며, `verified_run`에 True를 적는 행위 자체는 증명이 아니다.
2. 선택적으로 추가하는 동일 HTTP 요청 후보는 `reconstruct_http_candidate()`로 재검증한다. 이 후보에 포함된 Suricata Event·DET-002는 위 Recon→Web 후보의 Web Event·Detection과 **동일한 ID**여야 한다.
3. Nginx Event도 같은 Verified Run에 포함돼야 하며 `raw_ref.source_id`, `raw_ref.record_locator`가 비어 있으면 안 된다.
4. 해당 Run의 모든 DET-002 관측을 대상으로 Nginx↔Suricata 1:1 대응을 다시 검사한다. 비슷한 시각·동일 HTTP URL로 인한 다대일 후보가 있으면 결합을 거부한다.
5. Candidate와 Detection의 참조는 실제 Event ID를 따라야 하고, HTTP 후보의 DET-002는 원본 정규화 Event에서 다시 탐지됐을 때 규칙·ID·매칭 필드·Severity·Assessment가 같아야 한다.

## 3. Incident 생성 정책

| 입력 유형 | Incident Event | Detection | Correlation Reason |
| --- | ---: | ---: | ---: |
| Recon→Web 관계만 | 최소 5건: Recon Flow 4 + Suricata HTTP 1 | 2건: DET-001 + DET-002 | 1건: `candidate_recon_precedes_web` |
| 위 관계 + 같은 HTTP 요청의 Nginx 복수 관측 | 최소 6건: Flow 4 + Suricata HTTP 1 + Nginx HTTP 1 | 3건: DET-001 + Suricata DET-002 + Nginx DET-002 | 2건: 위 관계 + `candidate_same_http_request` |

출력은 `{"incident": ..., "unpersisted_provenance_record": ...}` 형태다.

- `incident`: 기존 Backend `Incident v0.1.0`의 필수 필드만 사용한다. `status=candidate`, `severity=null`, `confidence=null`이고 Event 관측 UTC 시각의 최솟값/최댓값으로 `start_time/end_time`을 정한다.
- `reason_id` 및 `incident_id`: 입력 ID와 Rule Version의 해시 기반 결정적 식별자다. Event 입력 순서를 바꿔도 같은 결과가 나오도록 정렬한다.
- `correlation_reasons`: 각 Reason은 `reason_id`, `description`, `event_ids` 세 필드만 사용하고 설명에는 `[inferred]`를 남긴다. 같은 Suricata Event는 중복 저장하지 않는다.
- `unpersisted_provenance_record`: Recon→Web Reason의 구조적 `evidence_kind`, `relation_type`, `matching_criteria` 등을 보존하기 위한 **메모리 내 Record**. HTTP 동일 요청 Reason의 구조적 상세 메타데이터는 여기서 영속화하지 않는다.
- 기존 HTTP 전용 Incident 후보(`reconstruct_http_candidate`)와 새 통합 후보는 **별개 객체**다. 동일 Event에 대한 후보 중복 생성·대체·업데이트·DB 저장 정책은 아직 정하지 않았다.

## 4. 검증 범위 및 경계 사례

신규 `tests/test_incident_integration.py`는 합성 데이터로 다음 내용을 검사하도록 작성됐다.

- 두 관계를 결합해 6개 Event/3개 Detection/2개 Reason을 구성하는지
- HTTP 후보 없이 Recon→Web 후보만 생성되는지
- 같은 Suricata HTTP Event·DET-002를 중복하지 않는지
- Nginx Event가 Verified Run에 없거나 Raw Evidence 참조가 없으면 연결하지 않는지
- 같은 HTTP 요청으로 오인할 수 있는 Nginx Event 2건이 생겨 매칭이 모호해지면 거부하는지
- DET-002 필드 변조·다른 Suricata Event·다른 출발지/목적지의 결합을 거부하는지
- Event·Detection 입력 순서가 달라도 결과가 동일한지
- Incident가 공식 JSON Schema에 맞는지(완전 체크아웃에서 재검증 필요)

### 테스트 결과의 적용 한계

부분 체크아웃에서 기존 Phase 6/7의 66개 테스트가 `OK (skipped=1)`이었고, 로컬에서 통합 기능의 8개 스모크 검사를 통과했다. 스모크 검사는 현지에 재구성한 PR #33 인계/Incident 의존 모듈을 이용한 검증이므로, **GitHub 통합 브랜치의 정확한 전체 코드·18개 신규 테스트와 Backend JSON Schema가 모두 검증됐다는 뜻은 아니다**. 추가로 PR #33의 주요 의존 함수를 현지에 재구성한 부분 체크아웃에서 신규 18건을 포함한 84개 합성 단위 테스트를 실행하여 `OK (skipped=1)`를 확인했다. 공식 Incident JSON Schema에 대한 구조 검사는 통과했지만, 해당 재구성 코드가 GitHub PR #33의 바이트 동일한 파일은 아니므로 **원격 통합 브랜치의 정확한 전체 소스에 대한 회귀 검증은 아직 `Not Tested`**다.

## 5. 다음 단계 / 협업 조건

1. [PR #30](https://github.com/psalms5110/2026-fall-semester-capstone/pull/30]()·[PR #33](https://github.com/psalms5110/2026-fall-semester-capstone/pull/33](), [PR #34](https://github.com/psalms5110/2026-fall-semester-capstone/pull/34]()~[PR #37](https://github.com/psalms5110/2026-fall-semester-capstone/pull/37]()의 Review/테스트/병합 순서를 따로 정한다. 통합 Preview Commit을 검증 없이 main에 병합하지 않는다.
2. 전체 저장소 체크아웃에서 `python3 -m unittest discover -s detection-correlation/tests -v` 및 공식 Incident JSON Schema·Backend Validator 검증을 실행한다.
3. Lab에서 검증 가능한 **한 번의 통합 실행**에 대한 TCP Flow·HTTP·auditd·Outbound 기록과 원본 해시/Run Ground Truth를 확보한다. 서로 다른 RECON-001과 WEB-001은 현재 묶지 않는다.
4. Backend와 Incident 중복·승격·수정 정책 및 Reason Provenance 영속화 구조를 합의한다. `metadata.create_all()`은 기존 테이블의 스키마 변경을 수행하지 않으므로 별도 마이그레이션 계획이 필요하다.
5. 통합 검증 이후에만 Timeline/Attack Path와 Frontend Evidence Drill-down을 확장한다. Host 및 Outbound의 인과관계는 아직 구현·검증하지 않았다.

## 6. 관련 자료

- [Phase 7 기존 HTTP 후보](incident-reconstruction.md]()
- [Phase 5 Correlation Model](correlation-model.md]()
- [Recon→Web 증거 게이트](recon-web-evidence-gate.md]()
- [Recon→Web Reason Handoff](recon-web-handoff.md]()
- [Incident 공식 계약](../specs/incident-model.md]()
- [Detection 역할 가이드](../roles/detection-correlation-guide.md]()
