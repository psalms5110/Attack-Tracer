# Development Log — 2026-11-28 안정화 Phase 07-G3: batch result pages

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Shared Integration / Performance |
| Task | 안정화 Phase 07-G3: batch result pages |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #157](https://github.com/psalms5110/2026-fall-semester-capstone/pull/157) · [`00ccfd3`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/00ccfd3394ca0c8863eb04000144376b17ce59f3) |
| Base | `test/scenario-b-db-api-performance-20261128` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

Detection/Incident 페이지의 관계 조회 N+1 비용을 줄이고 응답 동등성을 확인한다.

## 3. Work Performed

관계 참조를 batch 처리하고 동일 PostgreSQL에서 기존/신규 SQL 실행 수, 응답 및 paired P50/P95를 비교했다.

2026-11-28 KST. Backend owner review candidate, based on #156 corrected performance job success. Existing detail methods retained as comparison oracle; Timeline, Path, Evidence, Event pages, persistence, schema and public API contracts unchanged.

### Design

Fetch count and ordered parent page in the repository (timestamp DESC, ID ASC as before), then fetch child memberships by page IDs with separate IN queries. Preserve DB ordering of child IDs and reasons, UTC serialization, numeric confidence conversion and existing route sanitizer/response schema. No fallback, no skipped parent rows, no Cartesian product join. Empty page returns total and no child queries. Explicit limit 1–100 and nonnegative offset. Reason IDs may exceed a bounded page size; chunk at 1000 to bound SQL bind parameters. No change to detail queries. Existing READ COMMITTED semantics are not snapshot isolation; concurrent mutation consistency not established.

```mermaid
flowchart TD
  A[Count and ordered parent page] --> B{Page empty}
  B -->|Yes| C[Empty items with total]
  B -->|No| D[Batch Event memberships]
  B -->|No Incident| E[Batch Detection memberships]
  B -->|No Incident| F[Batch Reason rows]
  F --> G[Reason Event memberships in chunks of 1000]
  D --> H[Assemble sorted references by parent ID]
  E --> H
  G --> H
  H --> I[Existing sanitization and response contract]
```

For nonempty Detection page p: original 2+2p, batch 3. Incident page with R total reasons: original 2+4p+R, batch 5+ceil(R/1000); empty pages both 2. Counts refer to SQLAlchemy cursor execution events (not transaction control, driver ping, SQL wall time). At #156 fixture scale, expected 202→3 and 226→6; not measured yet on this head. Child result size remains unbounded by parent limit; memory/large-child latency are separate review topics.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Frontend and Backend API Quality Checks | [Run 46023983107](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023983107) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 46023982932](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023982932) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46023982935](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023982935) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

### Verification

Retain old detail methods and a test-only reference page loader using #156 count/ID/per-detail SQL. Compare exact repository output and HTTP response bytes with unchanged sanitizer and response model on the same disposable PostgreSQL, at populations 1/8/32. Page limits 1/20/100, offset3 limit7 and offset=total empty page. Assert exact cursor counts, no-store, private response guard, full ten-table snapshot unchanged. Main page20/100: 20 measured paired samples, alternate order, warmup each, P95 descriptive only. Boundary probes one sample, no P95. Existing unit and Chromium integration retained. Fake repos updated to new list_page interface, with pagination and invalid limit/offset tests. New CI and paired results pending; no concurrency, network, large-scale, migration, production or independent Lab validation. No main/shared DB/AWS changes. Backend owner approval required.

### Verified paired results — #157

Exact head `00ccfd3394ca0c8863eb04000144376b17ce59f3`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023982932), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023983107), [PG/API/Chromium and benchmark](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023982935) success. [Performance job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023982935/job/140590505829), PostgreSQL 16.16, Python 3.11.18, Linux x86_64, 2 logical CPUs. Exact paired output and SQL counts passed. All 30 comparison cases (ms; boundary probes one sample and no P95):

| Population | Operation | Returned | Old P50 | Batch P50 | Old P95 | Batch P95 | SQL executions | Reduction % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 1 | detections_limit100_offset0 | 4 | 8.643 | 4.601 | 9.705 | 6.630 | 10→3 | 46.77 |
| 1 | detections_limit1_offset0 | 1 | 6.680 | 4.719 | — | — | 4→3 | 29.36 |
| 1 | detections_limit20_offset0 | 4 | 8.668 | 4.484 | 9.920 | 5.806 | 10→3 | 48.27 |
| 1 | detections_limit20_offset4 | 0 | 3.299 | 3.474 | — | — | 2→2 | -5.29 |
| 1 | detections_limit7_offset3 | 1 | 4.654 | 4.194 | — | — | 4→3 | 9.88 |
| 1 | incidents_limit100_offset0 | 1 | 7.620 | 6.203 | 10.269 | 7.132 | 9→6 | 18.60 |
| 1 | incidents_limit1_offset0 | 1 | 7.444 | 5.388 | — | — | 9→6 | 27.62 |
| 1 | incidents_limit20_offset0 | 1 | 7.200 | 6.347 | 8.151 | 7.218 | 9→6 | 11.85 |
| 1 | incidents_limit20_offset1 | 0 | 3.859 | 4.129 | — | — | 2→2 | -7.01 |
| 1 | incidents_limit7_offset3 | 0 | 4.171 | 3.953 | — | — | 2→2 | 5.23 |
| 8 | detections_limit100_offset0 | 32 | 42.924 | 7.845 | 47.917 | 8.491 | 66→3 | 81.72 |
| 8 | detections_limit1_offset0 | 1 | 6.602 | 6.164 | — | — | 4→3 | 6.64 |
| 8 | detections_limit20_offset0 | 20 | 29.386 | 7.067 | 31.802 | 8.380 | 42→3 | 75.95 |
| 8 | detections_limit20_offset32 | 0 | 3.961 | 4.272 | — | — | 2→2 | -7.85 |
| 8 | detections_limit7_offset3 | 7 | 12.858 | 5.251 | — | — | 16→3 | 59.16 |
| 8 | incidents_limit100_offset0 | 8 | 30.361 | 9.126 | 33.663 | 10.588 | 58→6 | 69.94 |
| 8 | incidents_limit1_offset0 | 1 | 7.779 | 6.401 | — | — | 9→6 | 17.72 |
| 8 | incidents_limit20_offset0 | 8 | 29.920 | 9.147 | 41.966 | 9.966 | 58→6 | 69.43 |
| 8 | incidents_limit20_offset8 | 0 | 4.024 | 4.658 | — | — | 2→2 | -15.77 |
| 8 | incidents_limit7_offset3 | 5 | 20.756 | 7.689 | — | — | 37→6 | 62.95 |
| 32 | detections_limit100_offset0 | 100 | 129.859 | 16.580 | 137.311 | 17.026 | 202→3 | 87.23 |
| 32 | detections_limit1_offset0 | 1 | 7.072 | 6.133 | — | — | 4→3 | 13.28 |
| 32 | detections_limit20_offset0 | 20 | 31.709 | 8.397 | 34.080 | 10.484 | 42→3 | 73.52 |
| 32 | detections_limit20_offset128 | 0 | 4.938 | 5.260 | — | — | 2→2 | -6.52 |
| 32 | detections_limit7_offset3 | 7 | 15.853 | 11.969 | — | — | 16→3 | 24.50 |
| 32 | incidents_limit100_offset0 | 32 | 106.073 | 19.169 | 110.579 | 20.155 | 226→6 | 81.93 |
| 32 | incidents_limit1_offset0 | 1 | 9.084 | 8.312 | — | — | 9→6 | 8.50 |
| 32 | incidents_limit20_offset0 | 20 | 73.688 | 14.854 | 80.049 | 15.960 | 142→6 | 79.84 |
| 32 | incidents_limit20_offset32 | 0 | 7.569 | 4.771 | — | — | 2→2 | 36.96 |
| 32 | incidents_limit7_offset3 | 7 | 28.818 | 10.202 | — | — | 51→6 | 64.60 |

At 32 Incidents, Detection100 129.859→16.580ms, 202→3; Incident32 106.073→19.169ms, 226→6. Empty cases can regress; one-sample boundary times are not stable estimates. No cross-run improvement arithmetic, production SLA or concurrent load claim. Owner approval pending. Follow-up [detail and timeline batch](scenario-b-batch-detail-optimization.md).

## 5. Deliverables

- [PR #157 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/157/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

측정은 일회용 CI DB이며 실제 서비스 지연·동시 변경은 미검증이다.

## 7. Next Steps & Dependencies

상세 Reason·Timeline 쿼리를 개선하고 담당자 검토를 진행한다.

## 8. References

- [PR #157 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/157)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/00ccfd3394ca0c8863eb04000144376b17ce59f3)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/scenario-b-batch-page-optimization.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

