# Stabilization Phase 07-F — DET-001 necessary window bound

2026-11-27 KST. #151 exact head 5dea121 CI Detection and PG/API/Chromium completed/success. Baseline from [Detection job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46005812602/job/140528554134) PERF_BASELINE, Linux x86_64 Python 3.11.18 2 logical CPUs, 3 samples and one warmup, medians ms.

| Events | Dense single port | Dense four ports | Isolated groups |
| ---: | ---: | ---: | ---: |
| 128 | 2.492 | 1.707 | 1.446 |
| 512 | 23.987 | 6.335 | 5.429 |
| 2048 | 332.606 | 24.495 | 21.088 |

At 2048, complete benign-noise analysis 454.468 ms, individual DET-001 1.043 ms, DET-002 1.761 ms, DET-003 1.401 ms, DET-004 2.022 ms, correlation gates 5.397 ms (overlapping, not additive). Recon-Web competition 1/16/64 each side: 0.282/3.025/15.108 ms. Fixed RAW prepare / mapping preview / analyze: same-process 4.256/6.319/30.505 ms, child 4.430/7.108/31.391 ms. No RSS, tail latency, DB/API timing or actual Lab measurements.

## Design and equivalence

For sorted start i define the exact original inclusive window W_i of observations whose timestamp gap from i is <= configured seconds. Let P_i and F_i be the distinct destination ports and normalized flow IDs in W_i, and k be the threshold. For every successful greedy selection S_i:

$$
|S_i|=k\ \Rightarrow\ k\le \min(|P_i|,|F_i|).
$$

Contrapositive permits skipping a start only when either cardinality is below k. The converse is false: the reference greedy order and port/flow conflicts can still prevent success. Do not substitute maximum matching or a new selection order.

```mermaid
flowchart TD
  A[Validate all events and group exactly as before] --> B[Sort by timestamp and ID]
  B --> C[Group cardinality bound]
  C -->|Insufficient| X[All starts ineligible]
  C -->|Possible| D[Two-pointer inclusive window counts]
  D --> E{Both cardinalities >= threshold}
  E -->|No| F[Skip start only]
  E -->|Yes| G[Original greedy selection unchanged]
  G --> H{Success}
  H -->|Yes| I[Original detection ID and fields; advance past last used]
  H -->|No| F
  F --> J[Next start]
```

The upper bound uses Counter and a monotone right pointer, with each record added/removed once; group-wide check and bound O(n) expected time after sorting, O(n) extra memory worst case (eligibility bytearray and counters). Single-port groups skip all greedy scans. Eligible windows still use the original search; worst-case total O(n²) remains possible when sufficient marginal counts but port/flow conflicts prevent greedy success. Positive workloads may incur overhead; measure rather than assert universal speedup. No schema/rule version/ID/threshold/time policy change. Parsing and duplicate-ID validation remain before the bound.

## Differential and paired verification

Frozen #151 function in test-only reference_det001.py retains original validation/grouping/greedy search, shares unchanged production parse/ID helpers; not an independent parser oracle. Compare entire output (including detection IDs, event ordering, matched_fields, fixed detected_at) and input nonmutation, reversed order, tied times, exact inclusive boundary, invalid inputs, distinct-set counterexamples and 600 seeded randomized cases. Existing full workflow/DB/Chromium regression remains.

Paired same-run benchmark alternates execution order, 1 warmup each and 3 measured samples each, exact equality outside timings, 128/512/2048 records across previous three workloads and globally diverse but separated windows. No timing thresholds; medians and raw samples aggregate PERF_PAIRED. Speedup = T_ref/T_opt, reduction = 100(1-T_opt/T_ref). Compare same-run values instead of claiming cross-run improvement. New CI and paired measured values pending. No other correlation optimization, actual field test, AWS, shared DB or main change.

## CI and paired measurement follow-up — #152

Exact head `6c8357ac75566f9d3c639e58267c9a4dccd97cb9`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46008643423) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46008643404) success. Differential tests and paired benchmark step succeeded. PERF_PAIRED from job 140538139759, Linux x86_64 Python 3.11.18, 2 logical CPUs, 3 samples. Medians ms:

| Events | Workload | Reference | Optimized | Reduction % |
| ---: | --- | ---: | ---: | ---: |
|128|dense single port|2.445|1.206|50.66|
|128|dense four ports|1.538|2.318|-50.73|
|128|isolated groups|1.330|1.210|9.04|
|128|separated windows|3.243|2.768|14.66|
|512|dense single port|23.568|4.522|80.81|
|512|dense four ports|5.917|6.698|-13.19|
|512|isolated groups|5.090|4.693|7.79|
|512|separated windows|9.871|5.361|45.69|
|2048|dense single port|336.006|17.877|94.68|
|2048|dense four ports|39.936|46.111|-15.46|
|2048|isolated groups|37.049|29.665|19.93|
|2048|separated windows|99.809|21.204|78.76|

18.795x dense single-port speedup at 2048. Positive four-port case is slower; do not claim universal improvement. Isolated 2048 samples varied substantially. This is paired synthetic timing, not actual Lab throughput or P95. Existing worst-case quadratic path remains. [Next indexed correlation optimization](scenario-b-recon-web-index-optimization.md).
