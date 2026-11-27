# Stabilization Phase 07-F3 — lazy DET-001 window bound

2026-11-27 KST. #153 corrected head f402f9f all applicable CI passed; 605 unit tests. [Recon-Web paired results](scenario-b-recon-web-index-optimization.md) show 49.95% time reduction at 128 x 128 competing candidates. #153 also repeated the DET-001 comparison (same CI job, not compared across runners).

| 2048 Event workload | Original ms | Eager bound ms | Reduction % |
| --- | ---: | ---: | ---: |
| dense single port | 246.566 | 13.725 | 94.43 |
| dense four ports | 17.684 | 20.185 | -14.14 |
| isolated groups | 15.814 | 14.575 | 7.84 |
| separated port windows | 74.923 | 16.491 | 77.99 |

The eager bound scans every group before even trying a quickly successful greedy selection. New scheduling aims to avoid that cost without altering which Events are selected. No time limit, dropped records or new heuristic classification.

```mermaid
flowchart TD
  A[Validate every Event and group/sort] --> B{Remaining count >= k}
  B -->|No| Z[End group]
  B -->|Yes| C{Cached suffix bound excludes start}
  C -->|Yes| J[Advance one start]
  C -->|No or not built| D[Exact legacy greedy search]
  D -->|Success| E[Emit original detection and advance past last selected]
  D -->|Failure| F[Advance one start]
  F --> G{Enough remaining and no bound yet}
  G -->|Yes| H[Build necessary bound for remaining suffix once]
  G -->|No| B
  H --> B
  E --> B
  J --> B
```

## Equivalence

For sorted records and start i, the original selection S_i is unchanged. If n-i<k the remaining suffix cannot contain k selected observations; stop. Until a greedy failure, do not allocate a bound. After first failure at f, advance to f+1 and, if enough rows remain, construct the exact existing eligibility array on that suffix. For every i>=f+1, the window contains only rows at/after i; omitting earlier rows cannot affect its distinct port/flow counts or original greedy order.

$$
S_i^{lazy}=S_i^{original}\quad\text{for every emitted start},
\qquad
|W_i|<k\Rightarrow\text{no detection}.
$$

By induction on each start transition, success advances to the same last-used+1, failure advances one, and only impossible starts can be skipped. This is an argument for the scheduling transformation, not a proof of the detector's security accuracy. Prevalidation and sorting remain unchanged. At most one bound per group; all-success groups have no bound; dense negatives may incur one extra initial scan vs eager. Remaining worst-case O(n²) with distinct port/flow conflict persists; additional memory O(n). No rule/schema/ID/threshold change.

## Verification and comparison

Existing 600 seeded differential tests now compare original, eager and lazy outputs. Frozen eager reference extracted from #153, shares unchanged parser/bound/ID helpers. Three new tests assert positive groups never build bounds, mixed workload builds exactly one suffix bound after failure, and short groups still validate all records. Existing full workflow and PG/API/Chromium regression retained.

Same-run three-way comparison, 128/512/2048 records, three samples and one warmup, rotate methods through positions, exact output equality. Four existing workloads plus mixed positive prefix/negative middle/positive suffix separated by 61-second boundaries. Mixed fixture count independently checked at multiples of 16. No timing threshold or performance claim before measurement; report both improvement and regressions vs original/eager. PERF_DET001_LAZY aggregate JSON, no DB/API latency or actual Lab. New CI pending. No AWS, shared DB, team UI change or main merge.
