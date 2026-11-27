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

## Verified CI / final three-way comparison — #154

Exact head `463d2cfd2ec752ecabdba813b975113d5e1bb059`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46018220327) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46018220342) success. 608 unit tests and all benchmark steps passed. Job 140570756686, Linux x86_64 Python 3.11.18, 2 logical CPUs, three samples per method. All results equal. Median ms:

| Events | Workload | Original | Eager | Lazy | Reduction vs original % | Reduction vs eager % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 128 | dense_single_port | 2.498 | 1.205 | 1.226 | 50.90 | -1.76 |
| 128 | dense_four_ports | 1.667 | 1.926 | 1.588 | 4.70 | 17.54 |
| 128 | isolated_groups | 1.353 | 1.247 | 1.256 | 7.14 | -0.75 |
| 128 | separated_port_windows | 1.594 | 1.424 | 1.424 | 10.66 | -0.04 |
| 128 | mixed_positive_negative | 1.804 | 1.710 | 1.624 | 9.98 | 5.05 |
| 512 | dense_single_port | 25.656 | 4.723 | 4.764 | 81.43 | -0.87 |
| 512 | dense_four_ports | 6.176 | 7.062 | 6.221 | -0.73 | 11.90 |
| 512 | isolated_groups | 5.216 | 4.793 | 4.877 | 6.49 | -1.76 |
| 512 | separated_port_windows | 10.573 | 5.540 | 5.655 | 46.52 | -2.08 |
| 512 | mixed_positive_negative | 10.749 | 6.241 | 6.112 | 43.14 | 2.07 |
| 2048 | dense_single_port | 360.900 | 18.355 | 18.658 | 94.83 | -1.65 |
| 2048 | dense_four_ports | 24.160 | 27.357 | 23.962 | 0.82 | 12.41 |
| 2048 | isolated_groups | 20.764 | 19.037 | 19.322 | 6.95 | -1.49 |
| 2048 | separated_port_windows | 109.959 | 21.496 | 21.695 | 80.27 | -0.93 |
| 2048 | mixed_positive_negative | 108.341 | 24.584 | 24.070 | 77.78 | 2.09 |

2048 single-port 19.343x original speedup, mixed 4.501x. Dense four-port 2048 improves vs eager 12.41%, vs original 0.82%; 512 is 0.73% slower vs original. Lazy incurs small additional negative-case overhead vs eager. Retain lazy as bounded trade-off, not universal speedup. No P95, RSS or real Lab claim.
