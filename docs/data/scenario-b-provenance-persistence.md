# Scenario B Provenance Persistence — Draft #103

Status: [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103), head `75bab025d60311b01381845739c2da9316da4fee`, based on #102. CI snapshot: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. Feature code not merged; actual migration not applied.

## 1. Purpose and scope

Persist the replay-verified full Scenario B canonical-to-storage Reason binding with the existing Event, Detection, Incident and Attack Path transaction. This is an incident-scoped proposal, not the earlier single-Recon-Web-Reason table proposal. The binding records canonical Recon-Web provenance, Web-Host and Host-Outbound stage records, and canonical/storage Reason IDs and digests. Optional HTTP Reason is represented in the binding mapping; a new HTTP-specific provenance record is not invented.

## 2. Table

| Column | PostgreSQL type | Contract |
| --- | --- | --- |
| incident_id | VARCHAR | PK, FK to incident_attack_paths.incident_id |
| policy | VARCHAR | fixed scenario_b_incident_scoped_reason_v0.1.0 |
| binding_sha256 | VARCHAR(64) | lower-case hexadecimal SHA-256 |
| binding | JSONB | generated binding object |

DB checks enforce a valid policy, digest format, JSON object and agreement between the three identity columns and JSON fields. They do not authenticate or independently verify the evidence. The repository stores the generated binding, not a copy of raw logs or the entire review file. Identifiers and derived evidence remain potentially sensitive; access is restricted to authorized backend processes. No new API or UI exposure.

## 3. Write and readback

`persist_new_scenario_b(engine, *, events, review, report)` replays original reviewed inputs and inserts all ten tables using the same connection and transaction; binding inserted after Attack Path. Any duplicate or error rolls back all writes. Receipt includes provenance_persisted=true only after commit. Offline report itself retains database_written=false because it is an offline artifact; not mutated.

`verify_persisted_scenario_b_binding(engine, *, events, review, report)` regenerates the complete report, reads the private binding by Incident ID and compares it to the generated binding. Rejects missing/modified data even if a modified digest has been recomputed. Existing `verify_loaded_scenario_b_storage` verifies Incident and Path separately; this binding verification alone does not prove current Incident/graph rows are unchanged or provide a single consistent readback snapshot across all tables.

Hashes are integrity aids, not signatures, and the caller still needs original reviewed inputs. No automatic deduplication, overwrite, backfill, partial candidate promotion or Event/Detection reuse is implemented.

## 4. Migration proposal

Fresh disposable DB: SQLAlchemy metadata includes the new table. Existing DB: `backend/migrations/001_scenario_b_reason_bindings.sql` in the implementation branch is a one-time, additive SQL migration proposal. It explicitly creates the table inside a transaction. It is not an automatic migration or a substitute for a team-approved migration tool; the CI fresh-schema test does not establish successful migration of a pre-existing DB.

Before deployment, Backend must agree on schema/role, restricted grants, retention, and review backup/restore, existing data compatibility and migration rollback on a disposable copy. Do not apply to shared or production DB from this task. No automatic backfill; old Incidents may lack a binding. Do not drop a table containing saved provenance to roll back without a backup and approved preservation plan.

## 5. Verification

Extended schema checks and existing isolated PostgreSQL integration test: graph PK failure, binding PK failure after real insert, counts/rollback for all ten tables, successful receipt, stored binding readback, altered binding with recomputed digest rejected, duplicate run rejection, existing Incident/Path API does not expose binding fields. Initial implementation had a literal regex insertion error in the generated source; corrected by inserting only the table declaration from the verified base, and checked the exact diff. The corrected head must pass its own CI.

Actual migration execution, authorized private retrieval/access auditing, existing-record reuse, actual Lab and empirical evaluation remain pending.

## 후속 재사용 정책

#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행. #103은 insert-only였으며 #104에서 명시적으로 별도 재사용 함수를 제공한다. [계약](scenario-b-verified-record-reuse.md).

## 후속 기존 스키마 검증

#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행. [Migration validation](scenario-b-migration-validation.md).
