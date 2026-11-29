# Development Log — 2026-11-28 안정화 Phase 07-G4: batch detail and timeline reads

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Shared Integration / Performance |
| Task | 안정화 Phase 07-G4: batch detail and timeline reads |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) · [`de23033`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/de23033532d7cc07fbfc69c6f267936d110c4190) |
| Base | `perf/scenario-b-batch-pages-20261128` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

Incident 상세 Reason 조회와 Timeline의 반복 조회 비용을 줄이되 응답 계약을 보존한다.

## 3. Work Performed

Reason Event 링크 일괄 조회와 Timeline 네 열 projection을 적용하고 같은 DB의 참조 구현과 paired 비교했다.

2026-11-28 KST. #157 exact head 00ccfd3 all three CI workflows success. Backend owner review candidate. Narrow change: batch reason Event references for Incident detail using the same helper as page loading, and fetch only the four Timeline columns (event_id, timestamp, event_action, event_category) by exact Event IDs. No raw_ref/raw_event/source_fields are selected in the Timeline batch SQL. Existing Path route benefits from Incident detail change; keep its existence check and stored graph response unchanged. No schema, writes, detection policy, Evidence endpoint or Frontend change.

```mermaid
flowchart TD
  A[Incident lookup] --> B[Incident Event and Detection memberships]
  A --> C[Sorted Reasons]
  C --> D[Reason Event links in batches of 1000]
  B --> E[Incident detail assembly]
  D --> E
  E --> F[Timeline exact Event IDs]
  F --> G[Four-column projection in batches of 1000]
  G --> H{All references present and match}
  H -->|No| I[Handled integrity error 500]
  H -->|Yes| J[Existing parsed UTC sort + ID]
  E --> K[Existing stored Attack Path lookup]
```

For one existing Incident with r Reasons and e unique Event IDs, the cursor count predictions are:

$$
Q_{\rm detail}^{old}=4+r,\quad Q_{\rm detail}^{new}=4+\lceil r/1000\rceil
$$

$$
Q_{\rm timeline}^{old}=4+r+e,\quad Q_{\rm timeline}^{new}=4+\lceil r/1000\rceil+\lceil e/1000\rceil
$$

Path adds one lookup to detail. Fixture r=3,e=7 gives predicted detail 7→5, Timeline 14→6, Path 8→6. Zero children skip corresponding queries. Query bind counts bounded, total child rows and memory not bounded. No repeatable snapshot guarantee under concurrent updates. UTC conversion and sort, response models, sanitization and no-store unchanged. Missing Incident 404; missing Event 500; additionally reject mismatched Event IDs explicitly rather than trusting returned record. Duplicate query IDs deduplicated only for retrieval; stored membership traversal unchanged.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Frontend and Backend API Quality Checks | [Run 46025422618](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 46025422565](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422565) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46025422564](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

### Verification

Frozen #157 Incident detail SQL in test-only reference and old per-ID full Event adapter. Keep previous page benchmark legacy Incident detail reference frozen (otherwise old query count expectations drift). Same DB comparison of raw Incident object, exact four-column projections, HTTP bytes/status/cache policy for detail, Timeline and Path. 20 paired samples per operation per population 1/8/32, alternated order, descriptive P95; check exact SQL counts and whole ten-table snapshot unchanged. Real DB 1001-ID probe with one existing and 1000 missing synthetic IDs verifies two chunks and no false membership, empty input no queries. No large reason fixture yet. Missing Incident 404 compared; existing missing Event and fractional UTC tests retained, two new injected API tests for one batch call, mismatched reference and ordering. Legacy adapter shares current sorting and response model, not independent complete route oracle. Actual new CI and paired times pending. No production SLA, network latency, concurrent mutation, AWS/shared DB/main change.

### Verified paired results — #158

Exact functional head `de23033532d7cc07fbfc69c6f267936d110c4190`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422565) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) · [PG/API/Chromium + benchmark](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564), all completed/success. Performance job [140595473541](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564/job/140595473541). PostgreSQL 16.16, Python 3.11.18, Linux x86_64, 2 logical CPUs. All existing page comparisons, detail/Timeline/Path paired responses, SQL count, projection, empty and 1001-ID probes, missing Incident and read-only snapshot checks succeeded. Each detail operation has 20 paired samples, P95 nearest-rank descriptive, units ms.

| Population (Incidents) | Operation | Reference P50 | Batch P50 | Reference P95 | Batch P95 | SQL cursor executions | Reduction % |
| ---: | --- | ---: | ---: | ---: | ---: | --- | ---: |
| 1 | attack_path | 7.273 | 6.690 | 7.602 | 7.174 | 8→6 | 8.02 |
| 1 | incident_detail | 6.439 | 5.886 | 6.637 | 6.127 | 7→5 | 8.58 |
| 1 | timeline | 11.297 | 6.302 | 12.403 | 7.270 | 14→6 | 44.21 |
| 8 | attack_path | 6.180 | 5.644 | 7.118 | 6.596 | 8→6 | 8.68 |
| 8 | incident_detail | 5.478 | 4.829 | 5.883 | 5.899 | 7→5 | 11.85 |
| 8 | timeline | 11.278 | 6.193 | 11.530 | 6.654 | 14→6 | 45.09 |
| 32 | attack_path | 6.021 | 5.436 | 6.231 | 5.682 | 8→6 | 9.72 |
| 32 | incident_detail | 5.554 | 4.970 | 6.328 | 5.688 | 7→5 | 10.52 |
| 32 | timeline | 10.452 | 5.561 | 10.933 | 6.314 | 14→6 | 46.79 |

At 32 Incidents, Timeline 10.452→5.561ms (14→6 cursor executions). The actual query-count formula matches the three fixture scales. No independent review of real witnesses, large reason population, concurrent mutation, network/SLA or production claims. Owner approval remains pending.

## 5. Deliverables

- [PR #158 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

대규모 Reason, 동시 변경, 운영 네트워크 지연 및 SLA는 미검증이다.

## 7. Next Steps & Dependencies

Backend 리뷰와 추가 부하 조건을 별도로 검증한다.

## 8. References

- [PR #158 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/de23033532d7cc07fbfc69c6f267936d110c4190)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/scenario-b-batch-detail-optimization.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

