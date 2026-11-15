# Development Log — 2026-11-14

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-14 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Phase 5/7 — Correlation Model 조건 매트릭스 및 Reason Provenance 보존 프로토타입 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | PR #34 → #35 → #36 의존 / [PR #37](https://github.com/psalms5110/2026-fall-semester-capstone/pull/37) (Draft) |

## 2. Objective

기존 `PostgresIncidentRepository`와 `IncidentView`가 저장·반환할 수 없는 `evidence_kind`, `relation_type`, `matching_criteria`, `limitations`을 근거 없이 유실하거나 구조적 영속화가 완료됐다고 주장하지 않으면서, Backend 계약 승인에 필요한 요구사항과 데이터 검증 프로토타입을 준비한다.

Detection 역할 가이드의 Phase 5 산출물(Condition Matrix, Reason, Confidence)을 최신 구현과 맞춰 문서화하고, 공통 계약을 수정하지 않은 상태에서 Phase 7 Handoff의 구조적 결합을 검사한다.

## 3. Work Performed

1. `docs/data/database-schema.md`, `docs/specs/incident-model.md`, `docs/specs/api-contract.md`, `backend/app/repositories/result_repository.py` 및 `backend/app/api/schemas.py`를 검토하여 현재 Reason 3개 필드의 저장 한계를 확인했다.
2. `docs/correlation/correlation-model.md`를 추가해 동일 HTTP 요청, DET-001 Recon 후보, Recon→Web 단계 연결, 미구현 Host/Outbound 관계의 조건 매트릭스를 작성했다. Confidence는 검증 산식이 없어 `null`로 유지하고 Observed/Inferred를 구분한다.
3. `detection_engine/reason_provenance.py`에 `build_reason_provenance_record()`, `verify_reason_provenance_record()` 구현. Phase 7 Handoff의 `backend_reason`과 `unpersisted_provenance`을 허용 목록 기반으로 결합해 `incident_id`와 `reason_id`에 대응시킨다.
4. 반환 Record에는 `backend_reason_sha256`, `record_sha256`을 포함하되 신원 증명·전자서명·실제 원본 무결성 확인 기능이라고 표시하지 않는다.
5. `tests/test_reason_provenance.py`에 성공, ID 중복·불일치, 무허가 필드, 민감정보 누출 시도, 수치 범위, 우발적 변조, 결정성 등 합성 단위 테스트 22개를 작성한다.
6. Backend에 별도의 `correlation_reason_provenance` 테이블을 추가하는 방안을 제안 문서로 작성했다. 이 제안은 **미확정**이며 실제 DB/API/공통 스키마 변경은 수행하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 신규 Reason Provenance 테스트 | 격리된 Python 패키지 소스에서 `python3 -m unittest discover -s detection-correlation/tests -p 'test_reason_provenance.py' -v` | **22개 실행 / OK** |
| Phase 6 및 Phase 7 관련 테스트 재실행 | 격리된 체크아웃 `python3 -m unittest discover -s detection-correlation/tests -v` | **66개 실행 / OK (1 skipped)** |
| 테스트 대상 파일과 GitHub 일치 | 새 구현·테스트 파일 각각의 Git blob SHA 비교 | Passed (일치) |
| 기존 Incident JSON Schema + 실제 Backend Validator | 격리된 체크아웃에 공식 파일 부재 | Not Tested (위 1 skip) |
| 전체 프로젝트 Detection 회귀 테스트 | 모든 기존 테스트가 포함된 완전한 저장소 필요 | Not Tested |
| 실제 RECON-001/WEB-001 단일 Run의 근거 연계 | 단일 Run의 검증된 원본 자료 미확보 | Not Tested |
| PostgreSQL Provenance 테이블 쓰기·읽기 및 FastAPI | 스키마 합의·마이그레이션 미구현 | Not Implemented |

검증에 사용한 데이터는 **가상 Common Event / Detection / Correlation**이다. 실측 Correlation 성능이나 DB 영속화 결과가 아니다.

## 5. Deliverables

- [Provenance Record 생성·검증 함수](../../../detection-correlation/detection_engine/reason_provenance.py)
- [Provenance 검증 테스트](../../../detection-correlation/tests/test_reason_provenance.py)
- [Phase 5 Correlation Model 및 Backend 저장 제안](../../correlation/correlation-model.md)
- [Detection README](../../../detection-correlation/README.md)

## 6. Issues & Limitations

- Issue: 기존 Backend의 `correlation_reasons` 저장/조회 구조에 상세 Correlation 메타데이터 저장란이 없다.
- Resolution: 공식 계약을 유지하고 오프라인 구조적 Record 생성·검증 기능만 구현했다. 별도 테이블·JSONB 스키마·API 정책을 **제안**하지만 확정하거나 반영하지 않았다.
- Limitation: Record의 SHA-256은 우발적 변형을 감지하는 데만 사용한다. 공격자가 Record와 해시를 모두 다시 생성하는 변조, 원본 로그 위조, Verified Run 진위는 검증하지 못한다.
- Limitation: `LIMITATIONS` 및 `matching_criteria`는 현 Recon→Web 규칙의 허용 목록만 통과한다. 일반적인 모든 Reason 종류를 지원하지 않는다.
- Limitation: 별도 RECON-001/WEB-001 실험의 동일 Run 관계를 인정하거나 Scenario B 공격 성공을 확정하지 않는다.
- Limitation: `metadata.create_all()`만으로 기존 PostgreSQL 테이블을 마이그레이션할 수 없다. Repository/API 변경 시 별도 합의·마이그레이션·롤백·통합 테스트가 필요하다.

## 7. Next Steps & Dependencies

1. 선행 PR #34 → #35 → #36의 검증 상태와 병합 순서를 점검한다. 본 작업은 PR #36의 `prepare_recon_web_handoff()`에 의존한다.
2. Backend 담당 영역과 Provenance 보존 범위 및 최소 허용 필드, DB/JSONB 구조, 접근 제어, 예전 Reason의 미상값 표시 정책을 검토한다.
3. 합의된 경우 **별도 변경**에서 정식 Schema/Repository/API와 테스트를 함께 추가한다. 기존 DB에 대한 마이그레이션·롤백을 반드시 검토한다.
4. 전체 체크아웃에서 Detection 회귀 및 Incident Schema·Backend 직접 검증을 완료하고, Lab의 검증된 단일 Run 증거로 추가 평가한다.

## 8. References

- [Detection / Correlation 역할 가이드](../../roles/detection-correlation-guide.md)
- [DB Schema](../../data/database-schema.md)
- [Incident Model v0.1.0](../../specs/incident-model.md)
- [API Contract v0.1.0](../../specs/api-contract.md)
- [Recon-Web Reason Handoff](../../correlation/recon-web-handoff.md)

---

## 9. Reason Provenance 구조·무결성 테스트 (2026-11-16 보강)

### 저장 가능한 Reason과 아직 저장하지 않는 증거

기존 Incident Reason의 저장 가능 구조는 `reason_id`·`description`·`event_ids`이며, 이 프로토타입이 생성한 `reason_version`·`relation_type`·`evidence_kind`·`detection_ids`·`matching_criteria`·`limitations`는 별도의 **비영속화 보조 기록**에 담긴다. `build_reason_provenance_record()`는 `backend_reason_sha256`과 `record_sha256`을 계산하고, `verify_reason_provenance_record()`는 외부에서 제공된 Backend Reason과 연결 정보가 변조됐는지 다시 비교한다.

```text
Incident ID + Handoff
    ├─ backend_reason (현재 Backend 계약 대상)
    └─ unpersisted_provenance (현행 DB에는 저장하지 않음)
          ↓
build_reason_provenance_record()
          ↓
reason_id · incident_id · evidence_kind · matching_criteria
          + backend_reason_sha256 · record_sha256
          ↓
verify_reason_provenance_record(record, backend_reason, incident_id=...)
```

### 직접 재현할 합성 검증

```bash
cd ~/Projects/2026-fall-semester-capstone
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_reason_provenance.py' -v
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -v
```

첫 명령은 Record의 필드 허용 목록·ID 정합성·해시 일관성 등을 검사하고, 두 번째는 의존하는 Correlation/Incident 회귀까지 포함한다. 당시 22건, 통합 66건(1 Skip) 출력은 **과거 격리 환경 결과**다. 현재 main에서의 실제 수는 신규 테스트 병합 여부에 따라 달라질 수 있다.

### 신뢰 한계

SHA-256은 기록 본문이 일치하는지 확인하는 체크섬일 뿐, 공격자가 원본과 해시를 모두 바꿀 수 있다면 진위를 인증하지 않는다. 원본 로그 해시·Lab Run 검토·사용자 권한 관리·PostgreSQL 쓰기/읽기는 구현된 것으로 주장하지 않는다. 제안된 Provenance 테이블을 실제 DB에 추가할 경우 마이그레이션과 API/접근 제어를 새 PR에서 협의해야 한다.
