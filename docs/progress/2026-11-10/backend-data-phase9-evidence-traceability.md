# Development Log — 2026-11-10

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-10 |
| Author | somm3122 |
| Work Area | Backend / Data |
| Task | Phase 9 — Evidence Traceability 개선 및 검증 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | PR #58 / `5deeb62` (merged; main HEAD: `9ee7ba9`) |

## 2. Objective

Incident, Detection, Event, Attack Path 간 참조 관계를 확인하고, Event의 `raw_ref`를 통해 원본 로그의 파일 및 레코드 위치를 추적할 수 있도록 개선한다.

또한 Evidence API가 민감정보를 정제한 데이터를 반환하는지 검증하고, 다음 증거 추적 경로를 테스트한다.

- Incident → Detection / Event → raw_ref → 정제된 Raw Evidence
- Attack Path Edge → Reason + 관련 Event → Evidence

## 3. Work Performed

### 3.1 Record Locator 개선

- Ingestion Pipeline에서 Event ID 생성에 사용하는 식별자와 Evidence 추적용 `record_locator`를 분리했다.
- Event ID는 기존 `source_id + line:<행 번호>` 규칙을 유지하여 기존 ID의 안정성을 고려했다.
- 프로젝트 저장소 내부 로그는 저장소 루트 기준 상대 경로와 행 번호를 사용하도록 변경했다.
  - 예: `lab/samples/nginx/baseline-001.log#L1`
- 프로젝트 외부 로그는 절대 경로 노출을 방지하기 위해 파일명과 행 번호만 기록하도록 변경했다.
  - 예: `web001-nginx.log#L1`
- `source_id`는 기존 입력 소스별 식별 규칙을 유지했다.

### 3.2 Ingestion Pipeline 테스트 보강

- Nginx 및 Suricata 샘플의 `raw_ref.record_locator`가 실제 저장소 내부 원본 파일과 행 번호를 가리키는지 검증했다.
- 원본 로그를 읽어 정제한 결과와 Event의 `raw_event`를 비교하도록 테스트를 추가했다.
- 기존 Event ID 생성 규칙이 유지되는지 검증했다.
- 외부 Nginx 로그에 대해 파일명 기반 locator가 생성되고 절대 경로 및 임시 디렉터리 정보가 노출되지 않는지 검증했다.

### 3.3 API Evidence Traceability 테스트 보강

- Detection과 Incident의 Event 참조 관계를 확인했다.
- Timeline API 응답을 확인했다.
- Attack Path의 `observed`, `inferred` Edge 응답을 각각 검증하도록 테스트 fixture를 구성했다.
- `observed` Edge의 `event_ids`와 `reason_id`를 확인했다.
- `inferred` Edge의 `event_ids`와 `reason_id`를 확인했다.
- Incident의 Correlation Reason과 inferred Edge의 `reason_id`가 일치하는지 확인했다.
- Edge가 참조하는 Event의 Evidence API 응답 및 `raw_ref` 반환을 확인했다.
- Evidence API의 민감정보 마스킹과 존재하지 않는 Event에 대한 404 응답을 확인했다.

### 3.4 관련 코드 및 문서

- `backend/app/ingestion/pipeline.py`
- `backend/tests/test_ingestion_pipeline.py`
- `backend/tests/test_api.py`
- `docs/specs/common-event-schema.md`
- `docs/specs/incident-model.md`
- `docs/specs/api-contract.md`

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 내부 로그 Record Locator | `tests/test_ingestion_pipeline.py` — 실제 파일 및 행 번호 비교 | Passed |
| Nginx 원본 로그 정제 비교 | 원본 로그와 정제된 `raw_event` 비교 | Passed |
| Suricata 원본 로그 정제 비교 | 원본 JSONL 레코드와 정제된 `raw_event` 비교 | Passed |
| Event ID 안정성 | 기존 `line:<행 번호>` 식별 규칙과 생성 결과 비교 | Passed |
| 외부 로그 경로 비노출 | 임시 외부 Nginx 로그의 basename 기반 locator 검증 | Passed |
| Detection / Incident 참조 | `tests/test_api.py` API 응답 검증 | Passed |
| Timeline API | Incident Timeline 응답 검증 | Passed |
| Observed Edge | Event ID 및 null `reason_id` 검증 | Passed |
| Inferred Edge | Event ID 및 Reason 참조 검증 | Passed |
| Reason / Event 연결 | Incident의 Correlation Reason과 Edge의 연결 검증 | Passed |
| Evidence API | Event ID, source_type, raw_ref 반환 검증 | Passed |
| Evidence 민감정보 마스킹 | 정제된 Evidence 응답 및 404 테스트 | Passed |
| API 테스트 | `python -m pytest tests/test_api.py -q` | 7 passed |
| 전체 Backend 테스트 | `python -m pytest -q` | 93 passed, 12 skipped, 28 subtests passed |
| Git 변경사항 검사 | `git diff --check` | Passed |
| PostgreSQL 통합 검증 | PostgreSQL 테스트 환경 미설정으로 실행하지 못함 | Not Tested |
| WEB-001 원본 manifest 연결 | 원본 manifest 및 보존 경로 확인 미완료 | Not Tested |

전체 테스트 실행 시 Starlette TestClient 관련 Deprecation Warning 1건이 발생했다. 테스트 실패는 아니며 의존성 호환성 점검 항목으로 남긴다.

## 5. Deliverables

- 수정 파일:
  - `backend/app/ingestion/pipeline.py`
  - `backend/tests/test_ingestion_pipeline.py`
  - `backend/tests/test_api.py`
- 테스트 결과:
  - API 테스트: 7 passed
  - 전체 Backend 테스트: 93 passed, 12 skipped, 28 subtests passed
- Git 변경사항 검사: `git diff --check` 오류 없음
- PR / Commit: N/A (아직 커밋하지 않음)

## 6. Issues & Limitations

- Issue: PostgreSQL 통합 테스트를 실행할 환경 변수가 설정되어 있지 않다.
  - Resolution: 미해결. PostgreSQL 테스트 환경 준비 후 별도 검증 필요.
- Issue: 외부 로그의 `record_locator`는 파일명과 행 번호만 포함하므로 원본 파일을 영구적으로 식별하거나 복원하기에는 한계가 있다.
  - Resolution: 절대 경로 노출을 방지하는 현재 규칙을 적용했다. 원본 보존 및 manifest 기반 연결은 추가 검토가 필요하다.
- Issue: WEB-001의 `web001-manifest.csv` 및 원본 로그 보존 경로가 아직 확인되지 않았다.
  - Resolution: 미해결. 원본 파일과 manifest 확인 후 추적 가능성 검증 필요.
- Limitation: API 테스트는 Fake Repository를 주입한 테스트이므로 실제 PostgreSQL에 저장된 Incident, Detection, Event, Attack Path 간 관계의 무결성을 검증한 것은 아니다.
- Limitation: 현재의 내부 로그 추적 테스트는 BASE-001 공유 샘플을 대상으로 한다. 외부 로그의 원본 보존 및 재현성은 별도 검증이 필요하다.
- Limitation: 전체 테스트에서 12개 테스트가 Skip 처리되었으며, PostgreSQL 통합 검증 완료로 간주하지 않는다.

## 7. Next Steps & Dependencies

- PostgreSQL 테스트 환경을 준비하고 Repository 및 API 통합 검증을 수행한다.
- WEB-001 원본 로그와 manifest의 위치 및 연결 관계를 확인한다.
- 외부 로그의 장기 보존을 위해 manifest, 파일 식별자, 해시 등의 증거 추적 방식을 검토한다.
- Evidence 접근 실패 및 마스킹 상태가 API 계약에 맞게 표현되는지 추가 검토한다.
- `docs/specs/README.md`의 미완료 검토 항목을 담당 영역과 협의하여 확인한다.
- Phase 9의 잔여 검증이 완료된 후 전체 테스트를 재실행하고 최종 변경사항을 검토한다.
- Frontend 담당자와 Evidence API 및 Attack Path 응답 구조를 공유한다.

## 8. References

- `docs/specs/common-event-schema.md`
- `docs/specs/incident-model.md`
- `docs/specs/api-contract.md`
- `backend/app/ingestion/pipeline.py`
- `backend/tests/test_ingestion_pipeline.py`
- `backend/tests/test_api.py`
- `docs/progress/TEMPLATE.md`

---

**Phase 9 Status: In Progress**

원본 로그 위치 추적과 API 기반 Evidence 참조 검증을 보강했으며, PostgreSQL 통합 검증 및 외부 로그의 원본 보존 검토는 후속 작업으로 남아 있다.

## Follow-up Verification — 2026-11-16

**Author:** somm3122
**Work Area:** Backend / Data
**Status:** In Progress

### 1. Work Performed

- Extended API response schemas with explicit 404 and 422 error response definitions.
- Added UTC timestamp format validation to API response models.
- Added HTTP summary validation, including the requirement that `http_request` events contain an HTTP object.
- Added duplicate identifier validation for Detection and Incident relationships.
- Extended sensitive-data sanitization to cover additional authentication headers, API key aliases, Bearer tokens, and nested structured data.
- Added Incident time-range validation tests for invalid and equal start/end timestamps.

### 2. Specification Consistency Review

- Compared EventView validation rules with `docs/specs/schemas/event-view.schema.json`.
- Confirmed timestamp format and HTTP summary constraints are aligned with the EventView schema.
- Confirmed duplicate identifier validation matches `uniqueItems: true` in:
  - `docs/specs/schemas/detection-result.schema.json`
  - `docs/specs/schemas/incident.schema.json`
- Confirmed API error response body follows the `ErrorResponse` structure defined in `docs/specs/api-contract.md`.
- No API contract or schema field definitions were changed during this verification.

### 3. Verification Results

| Verification | Result |
|---|---|
| Sanitization tests | 12 passed |
| Incident repository validation tests | 10 passed |
| Result repository integration tests | 4 passed |
| API tests | 7 passed |
| PostgreSQL repository tests | 14 passed |
| Full backend test suite | 121 passed |
| Skipped CI-only PostgreSQL API tests | 6 skipped |
| Subtests | 28 passed |
| `git diff --check` | Passed |

Full backend test command:

`python -m pytest tests/ -q -rs`

Result: **121 passed, 6 skipped, 1 warning, 28 subtests passed.**

The six skipped tests require the isolated PostgreSQL service provided by GitHub Actions. They were not executed locally. One Starlette deprecation warning concerning the use of `httpx` with `starlette.testclient` remains.

### 4. Remaining Issues

- GitHub Actions ephemeral PostgreSQL API integration workflow execution result has not yet been confirmed.
- WEB-001 original log and manifest traceability remain under external verification. The Suricata source date and manifest date discrepancy is unresolved.
- Evidence access control, authentication, and authorization policy require a separate security review. The current API does not implement authentication middleware.
- External raw evidence preservation and reproducibility require further review.

### 5. Current Assessment

Backend API schema validation, evidence sanitization, repository validation, and the full local backend test suite have passed.

Phase 9 remains **In Progress**. Completion requires confirmation of the PostgreSQL CI workflow, WEB-001 evidence traceability, and Evidence access policy review.

## Follow-up Verification ? 2026-11-16 (PR #58)

**Author:** somm3122
**Work Area:** Backend / Data
**Status:** In Progress

### 1. Work Performed

- Extended the ephemeral PostgreSQL to FastAPI integration test fixture.
- Added synthetic Detection, Incident, and Attack Path records to the isolated PostgreSQL test database.
- Added real PostgreSQL API integration tests for:
  - Detection list and detail endpoints.
  - Incident list and detail endpoints.
  - Incident Timeline event relationships and chronological ordering.
  - Attack Path nodes, observed/inferred edges, event references, and correlation reason references.
  - 404 responses for missing Detection and Incident resources.
- Kept the test database safety guard:
  - Requires the designated GitHub Actions environment variables.
  - Refuses to run when the PostgreSQL database is not empty.
  - Uses synthetic test data only.
  - Does not drop tables or delete data during teardown.

### 2. Verification Results

| Verification | Result |
|---|---|
| Python syntax compilation | Passed |
| `git diff --check` | Passed |
| Local full backend test suite | 121 passed |
| Locally skipped CI-only PostgreSQL API tests | 11 skipped |
| Subtests | 28 passed |
| Starlette TestClient deprecation warning | 1 warning |
| GitHub Actions Workflow Run #12 | Completed successfully |
| Ephemeral PostgreSQL to FastAPI integration workflow | Passed |
| Pull Request #58 | Merged |

Local test command:

`python -m pytest tests/ -q -rs`

Result: **121 passed, 11 skipped, 1 warning, 28 subtests passed.**

The 11 CI-only PostgreSQL API tests were intentionally skipped in the local environment. The GitHub Actions workflow subsequently completed successfully using its isolated PostgreSQL service.

### 3. Pull Request and Commit

- PR: [#58 ? test(backend): expand PostgreSQL API integration coverage](https://github.com/psalms5110/2026-fall-semester-capstone/pull/58)
- Test commit: `5deeb62`
- Merged main HEAD: `9ee7ba9`
- Workflow Run: [Ephemeral PostgreSQL to FastAPI Integration #12](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43812271792)
- Local branch synchronized with `origin/main`.
- Working tree clean after merge.

### 4. Updated Assessment

The PostgreSQL-to-FastAPI integration verification is now complete for the covered Detection, Incident, Timeline, and Attack Path API paths.

The previous PostgreSQL integration verification gap has been addressed by the successful isolated GitHub Actions workflow.

The following Phase 9 items remain unresolved:

- WEB-001 original log and manifest traceability. The Suricata source date and manifest date discrepancy still requires confirmation.
- Long-term preservation and reproducibility of external raw evidence.
- Evidence authentication, authorization, and access-control policy review. The current API does not implement authentication middleware.

Phase 9 therefore remains **In Progress**. The successful PR #58 integration workflow does not by itself establish completion of the remaining evidence traceability and access-policy work.
