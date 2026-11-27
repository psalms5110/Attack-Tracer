# Phase 07-G4 — Incident detail and Timeline batch reads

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

## Verification

Frozen #157 Incident detail SQL in test-only reference and old per-ID full Event adapter. Keep previous page benchmark legacy Incident detail reference frozen (otherwise old query count expectations drift). Same DB comparison of raw Incident object, exact four-column projections, HTTP bytes/status/cache policy for detail, Timeline and Path. 20 paired samples per operation per population 1/8/32, alternated order, descriptive P95; check exact SQL counts and whole ten-table snapshot unchanged. Real DB 1001-ID probe with one existing and 1000 missing synthetic IDs verifies two chunks and no false membership, empty input no queries. No large reason fixture yet. Missing Incident 404 compared; existing missing Event and fractional UTC tests retained, two new injected API tests for one batch call, mismatched reference and ordering. Legacy adapter shares current sorting and response model, not independent complete route oracle. Actual new CI and paired times pending. No production SLA, network latency, concurrent mutation, AWS/shared DB/main change.
