# Stabilization Phase 07-F2 — indexed Recon-Web eligibility

2026-11-27 KST. #152 exact head 6c8357a CI 2/2 success; see [DET-001 paired measurements](scenario-b-det001-window-optimization.md). The 2048 dense-negative workload improved 18.795x while dense-positive regressed 15.46% in time; retain both results. Recon-Web at #152 had 1/16/64 candidates per side with median 0.286/3.251/15.599 ms. Validation and detector replay contribute to these times; no claim that pair enumeration alone dominates.

## Design

After unchanged Event/Detection indexes, manifest and individual detector replay, partition validated candidates by directed canonical (src,dst) endpoints exactly as the previous match predicate. Do not add a source_id equality constraint. Sort Web times in each group. For Recon r, compute inclusive eligible interval [l_r,h_r) by binary searches using original total_seconds comparison, without constructing rounded/overflowing datetime upper bound.

$$
l_r=\operatorname{lowerBound}(W,t_r),\quad
h_r=\operatorname{upperBound}(\Delta t,\tau),\quad
d_r=h_r-l_r.
$$

For every nonempty range, including ambiguous recon ranges, increment difference[l] and decrement difference[h]. Prefix sum gives Web degree d_w.

$$
d_w(j)=\sum_{q=0}^{j}D_q,\qquad
\operatorname{emit}(r,j)\iff d_r=1\land d_w(j)=1.
$$

```mermaid
flowchart TD
  A[Original validation and detector replay] --> B[Partition exact directed endpoints]
  B --> C[Sort Web observation times]
  C --> D[Binary search inclusive interval per Recon]
  D --> E[Range additions for all eligible intervals]
  D --> F[Retain Recon singleton candidates]
  E --> G[Prefix sum Web degrees]
  G --> H{Web degree exactly one}
  F --> H
  H -->|Yes| I[Original Reason fields and sorted ID]
  H -->|No| J[Withhold ambiguous candidate]
```

Matching stage after validation: O(w log w + r log(w+1) + r+w) expected time per group, O(r+w) storage, compared to prior O(rw) pair checks and up to O(rw) materialized eligible pairs. Existing input validation/replay, output sorting, data/reference costs remain additional; small cases may incur overhead. Exact one-to-one semantics, inclusive boundaries, detection/reason IDs, output fields and inferred assessment unchanged. Equal Web timestamps remain separate vertices. All eligible edges contribute to degree even if a Recon has multiple eligible Webs. No causal inference, rule version or schema changes.

## Regression and performance

Frozen #152 full correlation function uses unchanged validation/replay helpers; it is a differential enumeration reference, not independent validation oracle. Five test functions cover ties, both-sided competition, competing non-singleton contribution, fractional time boundary, nginx exclusion, out-of-scope detections, invalid result, 300 seeded randomized cases and input order/mutation. Existing Scenario B full mapping/PG/API/Chromium remain. Paired same-run benchmark 1/16/64/128 per side dense competition and distinct endpoint singleton groups, three samples, alternate order, exact full output equality, no timing thresholds. PERF_RECON_WEB aggregate output only. Actual new CI/measurements pending. No actual Lab, DB/API latency, production throughput, shared DB or main changes.
