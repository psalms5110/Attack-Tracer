# Development Log — 2026-11-27 안정화 Phase 07-F2: indexed Recon-Web

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Performance |
| Task | 안정화 Phase 07-F2: indexed Recon-Web |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #153](https://github.com/psalms5110/2026-fall-semester-capstone/pull/153) · [`f402f9f`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/f402f9f82ea32e0097c4e72c81ee2259a191f57a) |
| Base | `perf/scenario-b-det001-window-bound-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

Recon-Web 후보 쌍의 materialization 비용을 줄이면서 상호 유일성을 유지한다.

## 3. Work Performed

endpoint별 정렬된 시각 배열 및 구간 degree 계산을 적용해 기존 one-to-one 조건과 선택 결과를 보존했다. 고정 참조 구현과 300 seeded 비교를 추가했다.

2026-11-27 KST. #152 exact head 6c8357a CI 2/2 success; see [DET-001 paired measurements](scenario-b-det001-window-optimization.md). The 2048 dense-negative workload improved 18.795x while dense-positive regressed 15.46% in time; retain both results. Recon-Web at #152 had 1/16/64 candidates per side with median 0.286/3.251/15.599 ms. Validation and detector replay contribute to these times; no claim that pair enumeration alone dominates.

### Design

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

### Regression and performance

Frozen #152 full correlation function uses unchanged validation/replay helpers; it is a differential enumeration reference, not independent validation oracle. Five test functions cover ties, both-sided competition, competing non-singleton contribution, fractional time boundary, nginx exclusion, out-of-scope detections, invalid result, 300 seeded randomized cases and input order/mutation. Existing Scenario B full mapping/PG/API/Chromium remain. Paired same-run benchmark 1/16/64/128 per side dense competition and distinct endpoint singleton groups, three samples, alternate order, exact full output equality, no timing thresholds. PERF_RECON_WEB aggregate output only. Actual new CI/measurements pending. No actual Lab, DB/API latency, production throughput, shared DB or main changes.

### Initial CI failure and correction — #153

Exact initial head `36002c3d32c8c2f2c6cfd3c6f93b8751b2239ed2`: [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46011266770) passed. [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46011266734) failed at the paired Recon-Web benchmark with generic ValueError (job 140547075944). The 604-test suite and earlier benchmark steps passed; subsequent Backend Incident/contract steps were skipped. No paired Recon-Web measurement was emitted.

Source-level diagnosis: the partitioned workload generated source addresses 192.0.2.(i+10) with a fixed destination 192.0.2.20. At size >=16 the source .20 equals the destination, which DET-001 intentionally excludes. The benchmark incorrectly expects a detection/unique relation for every endpoint. This explains the expected-count failure without requiring any production policy relaxation; the initial generic exception alone did not identify the exact workload. Correction: shared partitioned fixture using .100 through .227, all distinct and non-self endpoints; exact reference count check separate from indexed equality check; new regression across all four actual benchmark sizes. Original production Recon-Web and DET-001 code unchanged. New CI pending. The initial failure and prior results are preserved, not relabeled as success.

### Corrected CI and paired performance — #153

Exact corrected head `f402f9f82ea32e0097c4e72c81ee2259a191f57a`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46014241409), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46014241713) completed/success. 605 unit tests, both paired benchmarks and remaining Backend/contract checks passed. PERF_RECON_WEB job 140557172997, Linux x86_64 Python 3.11.18, 2 logical CPUs, three samples, one warmup. Medians ms:

| Candidates each | Workload | Reference | Indexed | Reduction % | Emitted |
| ---: | --- | ---: | ---: | ---: | ---: |
|1|dense competing|0.231244|0.250884|-8.49|1|
|1|partitioned unique|0.217434|0.215490|0.89|1|
|16|dense competing|2.027347|1.823714|10.04|0|
|16|partitioned unique|1.899496|1.913567|-0.74|16|
|64|dense competing|10.043236|6.776474|32.53|0|
|64|partitioned unique|7.204812|7.129610|1.04|64|
|128|dense competing|27.157173|13.591766|49.95|0|
|128|partitioned unique|14.892552|14.063107|5.57|128|

At 128 x 128 dense candidates, 1.998x speedup with exact output equality. Small cases may be slower; no tail latency, actual Lab or memory measurements. Pair count is a fixture property, not observed attacks. #153 fixed fixture correction now verified. DET-001 paired remeasurement also confirms positive workload overhead; see [lazy bound follow-up](scenario-b-det001-lazy-bound.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46014241713](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46014241713) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 46014241409](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46014241409) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #153 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/153/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

합성 밀집 후보 측정이며 실제 상관관계 정확도나 운영 성능을 입증하지 않는다.

## 7. Next Steps & Dependencies

DET-001 양성 경로와 다른 병목을 검토한다.

## 8. References

- [PR #153 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/153)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/f402f9f82ea32e0097c4e72c81ee2259a191f57a)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-recon-web-index-optimization.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

