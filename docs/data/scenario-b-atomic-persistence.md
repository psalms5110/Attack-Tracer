# Scenario B Atomic Persistence — Draft

Status: [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102), head `83585d9d9ac841167e324c8cf0aceb5c1ec4a100`, based on #101. CI snapshot: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. Not merged into main.

## Purpose and boundaries

A new complete reviewed Run is eligible for insert-only persistence. The caller explicitly supplies an authorized PostgreSQL Engine, original normalized Events, external review and offline report. No environment lookup, schema creation, automatic write CLI or API. No real-world incident confirmation or authentication of the external review.

## Interface

`detection_engine.scenario_b_persistence.persist_new_scenario_b(engine, *, events, review, report)`

The operation regenerates the offline report using the report's UTC detection creation timestamp, compares it with the supplied report, and refuses incomplete or different reports. This comparison verifies the generated projection; it does not authenticate every original source or replace the independent review. Caller must retain the original reviewed inputs and output privately.

The existing Repository public save interfaces remain; internal connection-aware inserts reuse their validation and membership logic. A single PostgreSQL connection explicitly sets READ COMMITTED before beginning its transaction. It inserts Events, Detections and memberships, Incident and memberships, scoped Reasons and memberships, then Attack Path. The caller receives a receipt only after the transaction commits.

```mermaid
flowchart TD
    A["Reviewed Events + review + offline report"] --> B["Replay and compare"]
    B --> C["Single PostgreSQL transaction"]
    C --> D["Events + Detections"]
    D --> E["Incident + Reasons + memberships"]
    E --> F["Attack Path"]
    F --> G["Commit and receipt"]
    C -. "any exception" .-> H["Rollback"]
    D -.-> H
    E -.-> H
    F -.-> H
```

## Tables and failure policy

| Table | Stored data |
| --- | --- |
| events | normalized Events |
| detections | Detection Results |
| detection_events | Detection → Event |
| incidents | complete candidate |
| incident_events | Incident → Event |
| incident_detections | Incident → Detection |
| correlation_reasons | incident-scoped Reason |
| correlation_reason_events | Reason → Event |
| incident_attack_paths | nodes / edges |

Any existing Event, Detection, Incident or Reason ID conflicts rather than being overwritten or reused. No promotion of an existing partial candidate. No automatic retry; caller reviews conflicts and uncertain connection/commit outcomes. Existing public save behavior remains independent. PostgreSQL transactional guarantees apply only to the database writes, not external file operations.

Canonical preview and unpersisted binding remain private external artifacts. No provenance table/migration or evidence authentication is included. The application does not certify that all collected raw evidence was supplied.

## Validation plan

The disposable PostgreSQL integration test regenerates the same synthetic eight-Event/five-Detection report. It rejects modified or incomplete reports without inserts; forces an actual duplicate Attack Path primary key after the first graph insert on a shared transaction; checks rollback across all nine tables and API 404; retries explicitly in the test, checks receipt, persisted counts and API readback; rejects duplicate Run and verifies prior rows unchanged. It exercises an AUTOCOMMIT-configured engine with the explicit isolation override. Only IDs confirmed unused before the test are cleaned up, and only on the existing isolated CI fixture.

Existing schema and public Repository regression tests remain. This is authored verification, not a claim of new CI success. Actual normalized Lab inputs, shared-record reuse, durable provenance, security authorization and live evaluation remain pending.

## CI regression and correction (2026-11-25)

#102 최초 head `83585d9`의 Detection 단위 테스트 427개는 통과했으나 Repository 회귀에서 기존 잘못된 Incident 입력을 DB 연결 전에 거부하는 동작이 깨졌다 ([실패 기록](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888)). 최초 PG/API job은 성공했으며 새 원자적 저장·rollback 테스트를 포함했다 ([실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651)). 수정 head `6f65f95`에서는 입력 준비/검증과 connection-bound INSERT를 분리하여 공개 save의 사전 검증을 복구하고 2개 회귀 테스트를 추가했다. 변경 범위 8개 파일 (+382/-128). 수정 head CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580): pending; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600): in_progress. 기능 미병합.

The public save methods prepare and validate input before acquiring a connection; private transaction-aware methods use the same preparation and insertion helpers. The original single-transaction test remains unchanged. A failed commit or connection ambiguity is not a guarantee of a safe automatic retry; inspect the database before retrying.

## 후속 Provenance 저장 확장

#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합. #102의 9개 테이블·미영속화 정책은 당시 구현이다. #103의 10개 테이블 계약은 [별도 기술 문서](scenario-b-provenance-persistence.md)를 따른다.
