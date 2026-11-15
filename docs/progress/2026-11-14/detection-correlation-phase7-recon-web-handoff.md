# Development Log — 2026-11-14

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-14 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Phase 7 — Recon → Web Correlation Reason의 Backend v0.1.0 인계 검증 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #35](https://github.com/psalms5110/2026-fall-semester-capstone/pull/35) (선행), [PR #36](https://github.com/psalms5110/2026-fall-semester-capstone/pull/36) (Draft) |

## 2. Objective

Detection Phase 6에서 생성한 Recon→Web `inferred` 후보를 기존 Incident Reason v0.1.0으로 전달할 때 구조적 Evidence 정보가 누락되는 문제를 명시하고, 실제 탐지·상관분석 근거를 재검증하는 최소 인계 기능을 구현한다. 기존 Backend 스키마를 사전 합의 없이 바꾸지 않는 것을 원칙으로 한다.

## 3. Work Performed

1. `detection_engine/recon_web_handoff.py`에 `prepare_recon_web_handoff()` 추가. 기존 Event·Detection 및 외부 검토된 Run 입력으로 `correlate_recon_web()`를 재실행하고, 후보 모든 필드의 일치 여부와 Incident 멤버 참조를 검증한다.
2. 결과를 기존 Backend의 `reason_id`·`description`·`event_ids`로 이루어진 `backend_reason`과 별도 `unpersisted_provenance`로 구분한다. 후자는 현재 Repository에 저장되지 않으며, `reason_id`로만 대응 관계를 표현한다.
3. `tests/test_recon_web_handoff.py`에 합성 성공/거부 테스트 18개 작성. 실제 `detect_det001()`, `detect_det002()` 및 `correlate_recon_web()`를 통해 후보를 만든 후 인계 함수를 검증했다.
4. `docs/correlation/recon-web-handoff.md`에 공식 계약과 저장되지 않는 필드, Backend 협의가 필요한 후속 정책, 실행 명령·한계를 기록했다.
5. Backend·Frontend·Lab 코드, `docs/specs/`의 공통 계약 파일은 변경하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Phase 7 신규 인계 테스트 | 격리된 Python 실행 환경의 `test_recon_web_handoff.py` | 18개 실행, 17개 통과, 1개 Skip (전체 저장소 스키마 부재) |
| Phase 6 상관분석 + Phase 7 인계 회귀 테스트 | 독립 테스트 루트의 `python -m unittest discover -s detection-correlation/tests -v` (선별된 두 테스트 파일) | **44개 실행, 43개 통과, 1개 Skip** |
| 실제 탐지·상관분석 함수 연결 | 합성 Flow 4건 + HTTP 1건, 실제 DET-001/DET-002/Recon-Web 함수 | Passed (합성 데이터에 한함) |
| Backend Incident JSON Schema / Repository validator | 실제 `docs/specs/schemas/incident.schema.json` 및 Backend 코드가 있는 전체 체크아웃 필요 | Not Tested (격리 환경에서 1개 Skip) |
| 전체 프로젝트 Detection 회귀 테스트 | 이번 브랜치의 전체 체크아웃 미실행 | Not Tested |
| PostgreSQL 영속화 및 API 조회 | Backend 연동 미구현 | Not Tested |
| 실측 RECON-001 → WEB-001 관련성 | 두 실험은 서로 다른 실행이며 검증된 통합 Run 없음 | 연결하지 않음 (정책 준수) |

위 테스트는 가상 데이터를 사용한 함수·계약 검증이다. 실측 정확도, 원본 Evidence 보존, Attack Path 구축 완료를 의미하지 않는다.

## 5. Deliverables

- [Recon → Web Reason 인계 함수](../../../detection-correlation/detection_engine/recon_web_handoff.py)
- [인계 테스트](../../../detection-correlation/tests/test_recon_web_handoff.py)
- [설계·실행·Backend 인계 조건](../../correlation/recon-web-handoff.md)
- [Detection 모듈 안내](../../../detection-correlation/README.md)

## 6. Issues & Limitations

- Issue: 현재 Incident `correlation_reasons`는 3개 필드만 허용하므로 원래 Correlation의 `evidence_kind`, `relation_type`, `matching_criteria`, `limitations`이 PostgreSQL에 저장되지 않는다.
- Resolution: 공통 계약을 바꾸지 않고 안전한 `backend_reason`만 반환한다. 나머지는 **명시적으로 `unpersisted_provenance`로 반환**하여 손실 위험을 드러냈다. 영속화 해결은 미완료다.
- Limitation: `verified_run`은 외부 검토 진술이므로 true 플래그만으로 Lab 원본의 동일 실행 여부, 시간 동기화 및 익명화 매핑을 증명할 수 없다.
- Limitation: 현재 별개의 PR #30(동일 HTTP 요청 인계)과의 통합 정책은 최종 병합 과정에서 검토해야 한다.
- Limitation: 선행 [PR #34](https://github.com/psalms5110/2026-fall-semester-capstone/pull/34) 및 [PR #35](https://github.com/psalms5110/2026-fall-semester-capstone/pull/35)는 Draft이며 전체 통합 테스트는 하지 않았다.

## 7. Next Steps & Dependencies

1. 선행 PR #34 → #35의 합성·실측 검증 및 병합 정책 검토. 본 PR은 #35에 의존하며 단독으로 `main`에 병합하지 않는다.
2. Backend와 Reason 구조적 보존의 저장·조회 정책을 합의한 뒤 공식 계약·Schema·저장·API·Frontend 변경을 별도 PR에서 함께 검증한다.
3. 실제 단일 Scenario B Run의 검증 가능한 EVE/auditd 샘플을 확보해 Correlation 및 Incident 후보 생성의 오탐·미탐과 Evidence Traceability를 확인한다.
4. 전체 체크아웃에서 신규 테스트 및 Backend Repository/JSON Schema 직접 검증을 다시 수행하고 이 기록을 업데이트한다.

## 8. References

- [Detection 역할 가이드 — Phase 6~7](../../roles/detection-correlation-guide.md)
- [Incident Model v0.1.0](../../specs/incident-model.md)
- [API Contract v0.1.0](../../specs/api-contract.md)
- [Recon-Web Correlation Gate](../../correlation/recon-web-evidence-gate.md)
- [PR #30 — 동일 HTTP 요청 Reason Handoff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/30)

---

## 9. Backend Reason 인계 데이터 계약과 테스트 (2026-11-16 보강)

### 왜 두 개의 구조로 나누는가

`prepare_recon_web_handoff()`는 입력 Correlation을 기존 `correlate_recon_web()`로 **재생성해 동일성을 비교**한다. 성공한 경우에도 Backend Incident v0.1.0의 Reason 필드 3개 이외의 상세 증거를 저장 가능한 값이라고 속이지 않는다.

```text
prepare_recon_web_handoff()
  ├─ backend_reason
  │   ├─ reason_id
  │   ├─ description ("[inferred] " 접두어)
  │   └─ event_ids
  └─ unpersisted_provenance
      ├─ reason_id / reason_version
      ├─ relation_type / evidence_kind
      ├─ detection_ids
      ├─ matching_criteria
      └─ limitations
```

두 번째 구조는 **메모리에서 반환되는 보조 정보**로, Backend 테이블에 실제로 저장되지 않는다. Reason ID의 일치만으로 저장 완료를 인정해서는 안 된다.

### 검사 명령과 필수 반례

```bash
cd ~/Projects/2026-fall-semester-capstone
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_recon_web_handoff.py' -v
```

테스트에는 후보의 Event/Detection 멤버가 Incident 멤버 집합 안에 있는지, 임의 수정된 매칭 기준이 거부되는지, 검증되지 않은 Run이 실제 관계로 승격되지 않는지를 포함한다. 일부 과거 부분 체크아웃에서는 공통 Schema 부재로 Skip됐으므로, 그 기록의 '17 통과+1 Skip'을 전체 저장소 계약 통과와 혼동하지 않는다.

### Backend 변경을 요청하기 전 확인

현재 `backend/app/repositories/result_repository.py`의 Correlation Reason 저장 계약은 ID/설명/Event 연결을 중심으로 한다. 구조적 `evidence_kind`/`matching_criteria`의 영속화는 별도 Schema·마이그레이션·API 정책 승인 대상이다. 이 문서의 예시 코드를 이유로 담당자의 DB 구조를 임의 변경하지 않는다.
