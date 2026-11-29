# Development Log — 2026-11-28 안정화 Phase 07-G2: disposable DB/API benchmark

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Shared Integration / Performance |
| Task | 안정화 Phase 07-G2: disposable DB/API benchmark |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #156](https://github.com/psalms5110/2026-fall-semester-capstone/pull/156) · [`3f78440`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/3f784409a1e0cabf7b8e4884df048101d88a7599) |
| Base | `feat/scenario-b-attack-path-graph-20261127` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

일회용 PostgreSQL과 ASGI API의 기능별 처리 비용을 비교할 기준을 확보한다.

## 3. Work Performed

합성 규모별 저장·조회 시간과 API 응답·SQL 관측을 분리한다. 원래 결과의 모든 수치와 실험 조건을 유지한다.

2026-11-28 KST. #155 exact head 46df0f1 Quality and PG/API/Chromium passed, including all three live RAW/mapping graph tests. Dedicated new CI service; no team DB, AWS, or production changes.

### Experiment boundary

Use PostgreSQL 16 Alpine, a new loopback CI-only database with empty public schema, environment guards, exact current_database/current_user, disposable credential, statement timeout and job timeout. Schema via existing metadata.create_all, not a migration timing test. No destructive reset. Synthetic same-process mapping fixture with unique namespace per candidate. Grow cumulative population 1, 8, 32 Incidents (8/64/256 Events and 4/32/128 Detections). All ten table deltas and earlier rows checked, independent readback after each commit. Fixture creation is outside measured calls. No real attacks or witness authentication.

```mermaid
flowchart TD
  A[Dedicated empty CI PostgreSQL] --> B[Synthetic reviewed mapping fixture]
  B --> C[Measure actual insert API including replay and commit]
  C --> D[Measure separate verify API including replay and readback]
  D --> E[Check all 10 table deltas / prior rows]
  E --> F[Warm repository reads]
  E --> G[Warm FastAPI TestClient reads]
  F --> H[20 measured calls per operation]
  G --> H
  H --> I[Exact repeat results / read-only full snapshot]
  I --> J[Aggregate timing and SQL counts]
```

### Operations

Five repository reads: Event page20, Event/Detection/Incident detail, stored Path. Thirteen API reads: Event page20/page100/offset100, Detection and Incident page20/page100, Event/Detection/Incident detail, Timeline, Attack Path, Evidence metadata. API uses actual FastAPI application and actual PostgreSQL repositories via in-process ASGI TestClient (no Uvicorn/TCP/browser latency). Count response bytes, status and no-store; check known membership/count/graph and exact repeated body. No full Evidence endpoint. Reads are serial, warm pool, one warmup and 20 samples per operation per population; no concurrent traffic. Offset100 can yield empty page at smaller populations. Repository conversion and ASGI serialization included; response JSON decoding/checks outside timing. Insert/verify include mapping replay, JSON/validation and transaction or readback, not pure SQL duration. Writes accumulate at different populations (1/7/24 samples), no write warmup, no write P95. Sample times include instrumentation.

$$
P_{95}=t_{(\lceil 0.95m\rceil)},\qquad m=20
$$

Nearest-rank P95 is descriptive (19th sorted sample), not a reliable service tail estimate or SLA. Retain raw aggregate samples/min/median/max. SQLAlchemy before_cursor_execute counts executions (executemany counts once), not SQL statements inside driver ping, transaction control, fetch or network round trips. Do not equate count with query wall time. No raw SQL, identifiers, credential, row values printed. Existing snapshot check excludes concurrent edits; database is dedicated and sequential.

### Source-level hypotheses (not measurements)

For returned page size p, Incident reason counts r_i and single Incident event count e:

$$
Q_{\rm events}=2,\quad Q_{\rm detections}=2+2p,\quad
Q_{\rm incidents}=2+\sum_{i=1}^{p}(4+r_i)
$$

$$
Q_{\rm timeline}=4+r+e,\quad Q_{\rm path}=5+r
$$

Derived from current repository and routes: count+page, per-ID detailed lookup, per-reason references. Expected application cursor counts only, subject to actual instrumentation confirmation. Investigate batch loading if measured; do not change contracts, ordering, missing reference handling or security policies in measurement PR.

New job PERF_DB_API pending. No latency threshold, production SLA, network/concurrent load, large-scale database, RSS, index tuning, or actual Lab measurement. Existing CI jobs unchanged. Backend owner review required before any production query optimization.

### Initial CI failure and guard correction — #156

Exact initial head `4a5c1d53db011e81775021a92516333dd23957e3`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46022724716) success; [PG/API workflow](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46022724689) failure only in dedicated performance job 140586187858. Existing isolated DB/API and Chromium jobs succeeded. The performance traceback failed in response validation during warmup with `Private benchmark field in API response`; no PERF_DB_API result emitted. No latency or cursor counts are claimed.

Source-level diagnosis: the previous serialized-JSON substring check for `raw_ref` also matches the contract-approved `has_raw_reference` boolean in EvidenceMetadataView (and get_evidence_metadata). This is a reproducible false-positive predicate; original log does not identify operation/population, so not established that it was the sole failure. Fix benchmark only: exact recursive forbidden keys (including private binding/witness keys), continued checks of string values for field-name and synthetic witness markers, exact metadata key set and boolean types, four regression tests before benchmark, static operation/population diagnostics without payloads or IDs. No API schema or redaction policy relaxed; still a limited fixture regression, not a comprehensive disclosure audit. Re-run required. Batch loading is deferred until complete measured baseline and Backend review.

### Corrected baseline measured — #156

Exact head `3f784409a1e0cabf7b8e4884df048101d88a7599`, [performance job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023493578/job/140588823393) success, guard tests success, Quality [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023493586), isolated DB/API job success; full Chromium workflow was still running at the initial check. PERF_DB_API: PostgreSQL 16.16, Python 3.11.18, Linux x86_64 2 logical CPU. All ten-table deltas and repeated output/snapshot assertions passed. All 54 operation medians and descriptive P95 below (ms), SQL cursor range and body bytes where applicable.

| Incidents | Operation | P50 ms | P95 ms | SQL executions | Bytes |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | api_attack_path | 10.421 | 10.779 | 8–8 | 4169 |
| 1 | api_detection_detail | 6.284 | 6.523 | 2–2 | 714 |
| 1 | api_detections_page100 | 14.323 | 14.929 | 10–10 | 3177 |
| 1 | api_detections_page20 | 14.496 | 14.823 | 10–10 | 3176 |
| 1 | api_event_detail | 5.576 | 5.698 | 1–1 | 350 |
| 1 | api_events_offset100 | 6.049 | 6.412 | 2–2 | 46 |
| 1 | api_events_page100 | 6.401 | 6.874 | 2–2 | 2981 |
| 1 | api_events_page20 | 6.633 | 7.071 | 2–2 | 2980 |
| 1 | api_evidence_metadata | 5.516 | 5.819 | 1–1 | 177 |
| 1 | api_incident_detail | 9.630 | 9.855 | 7–7 | 2865 |
| 1 | api_incidents_page100 | 11.236 | 11.642 | 9–9 | 2910 |
| 1 | api_incidents_page20 | 11.520 | 12.795 | 9–9 | 2909 |
| 1 | api_timeline | 18.430 | 18.617 | 14–14 | 1295 |
| 1 | repo_attack_path | 1.896 | 2.404 | 1–1 | — |
| 1 | repo_detection_detail | 2.699 | 2.893 | 2–2 | — |
| 1 | repo_event_detail | 2.024 | 2.323 | 1–1 | — |
| 1 | repo_event_page20 | 2.871 | 2.949 | 2–2 | — |
| 1 | repo_incident_detail | 5.579 | 5.763 | 7–7 | — |
| 8 | api_attack_path | 10.394 | 10.829 | 8–8 | 4169 |
| 8 | api_detection_detail | 6.276 | 7.030 | 2–2 | 1017 |
| 8 | api_detections_page100 | 71.332 | 74.335 | 66–66 | 25109 |
| 8 | api_detections_page20 | 47.065 | 47.813 | 42–42 | 15637 |
| 8 | api_event_detail | 5.430 | 5.685 | 1–1 | 350 |
| 8 | api_events_offset100 | 6.069 | 6.278 | 2–2 | 47 |
| 8 | api_events_page100 | 8.769 | 9.006 | 2–2 | 23541 |
| 8 | api_events_page20 | 7.047 | 8.087 | 2–2 | 7504 |
| 8 | api_evidence_metadata | 5.412 | 5.542 | 1–1 | 177 |
| 8 | api_incident_detail | 9.366 | 9.664 | 7–7 | 2865 |
| 8 | api_incidents_page100 | 47.073 | 47.709 | 58–58 | 22972 |
| 8 | api_incidents_page20 | 47.117 | 48.104 | 58–58 | 22971 |
| 8 | api_timeline | 18.350 | 19.164 | 14–14 | 1295 |
| 8 | repo_attack_path | 1.844 | 2.454 | 1–1 | — |
| 8 | repo_detection_detail | 2.563 | 2.702 | 2–2 | — |
| 8 | repo_event_detail | 1.878 | 2.056 | 1–1 | — |
| 8 | repo_event_page20 | 3.055 | 3.195 | 2–2 | — |
| 8 | repo_incident_detail | 5.465 | 5.632 | 7–7 | — |
| 32 | api_attack_path | 10.512 | 10.957 | 8–8 | 4169 |
| 32 | api_detection_detail | 6.200 | 6.599 | 2–2 | 670 |
| 32 | api_detections_page100 | 209.906 | 215.536 | 202–202 | 79384 |
| 32 | api_detections_page20 | 46.971 | 47.602 | 42–42 | 16591 |
| 32 | api_event_detail | 5.573 | 10.276 | 1–1 | 350 |
| 32 | api_events_offset100 | 7.425 | 7.847 | 2–2 | 7707 |
| 32 | api_events_page100 | 10.295 | 10.670 | 2–2 | 38282 |
| 32 | api_events_page20 | 7.077 | 7.312 | 2–2 | 7165 |
| 32 | api_evidence_metadata | 5.492 | 5.744 | 1–1 | 177 |
| 32 | api_incident_detail | 9.557 | 9.807 | 7–7 | 2865 |
| 32 | api_incidents_page100 | 170.857 | 180.945 | 226–226 | 91757 |
| 32 | api_incidents_page20 | 109.212 | 112.719 | 142–142 | 57364 |
| 32 | api_timeline | 18.820 | 19.245 | 14–14 | 1295 |
| 32 | repo_attack_path | 1.800 | 1.966 | 1–1 | — |
| 32 | repo_detection_detail | 2.475 | 2.790 | 2–2 | — |
| 32 | repo_event_detail | 1.838 | 2.024 | 1–1 | — |
| 32 | repo_event_page20 | 3.109 | 3.315 | 2–2 | — |
| 32 | repo_incident_detail | 5.287 | 5.572 | 7–7 | — |

| Population | Samples | Mapping insert P50 ms | SQL | Readback P50 ms | SQL |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0→1 | 1 | 101.621 | 30–30 | 106.820 | 9–9 |
| 1→8 | 7 | 92.411 | 30–30 | 80.895 | 9–9 |
| 8→32 | 24 | 92.116 | 30–30 | 80.714 | 9–9 |

Insert and readback include replay, not isolated SQL timing. 32 incidents / 128 detections: detection page100 202 executions, 209.906ms; incident page100 returns 32, 226 executions, 170.857ms. Confirms source-level counts. No SLA or network load conclusion. See next [batch-page optimization](scenario-b-batch-page-optimization.md).

### Corrected workflow completion

All three jobs of [#156 corrected PG/API workflow](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023493578) completed successfully, including Chromium. #157 paired page results recorded in [Batch pages](scenario-b-batch-page-optimization.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Frontend and Backend API Quality Checks | [Run 46023493586](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023493586) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46023493578](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46023493578) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #156 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/156/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

운영 SLA, 네트워크 및 공용 DB 처리량은 측정하지 않았다.

## 7. Next Steps & Dependencies

측정된 병목을 paired 최적화 대상으로 선택한다.

## 8. References

- [PR #156 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/156)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/3f784409a1e0cabf7b8e4884df048101d88a7599)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/scenario-b-db-api-performance.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

