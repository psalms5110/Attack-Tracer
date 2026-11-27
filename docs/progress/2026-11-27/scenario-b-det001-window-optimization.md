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
