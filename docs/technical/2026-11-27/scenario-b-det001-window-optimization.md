# Development Log — 2026-11-27 안정화 Phase 07-F: DET-001 window bound

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Performance |
| Task | 안정화 Phase 07-F: DET-001 window bound |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #152](https://github.com/psalms5110/2026-fall-semester-capstone/pull/152) · [`6c8357a`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6c8357ac75566f9d3c639e58267c9a4dccd97cb9) |
| Base | `test/scenario-b-stage-performance-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

DET-001의 불가능한 window 시작 위치를 건너뛰어 밀집 음성 입력의 비용을 줄인다.

## 3. Work Performed

two-pointer로 port/flow 개수의 필요조건을 계산하고 원래 greedy 선택을 유지한다. 600 seeded 차등 비교 및 paired 측정을 추가했다.

2026-11-27 KST. #151 exact head 5dea121 CI Detection and PG/API/Chromium completed/success. Baseline from [Detection job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46005812602/job/140528554134) PERF_BASELINE, Linux x86_64 Python 3.11.18 2 logical CPUs, 3 samples and one warmup, medians ms.

| Events | Dense single port | Dense four ports | Isolated groups |
| ---: | ---: | ---: | ---: |
| 128 | 2.492 | 1.707 | 1.446 |
| 512 | 23.987 | 6.335 | 5.429 |
| 2048 | 332.606 | 24.495 | 21.088 |

At 2048, complete benign-noise analysis 454.468 ms, individual DET-001 1.043 ms, DET-002 1.761 ms, DET-003 1.401 ms, DET-004 2.022 ms, correlation gates 5.397 ms (overlapping, not additive). Recon-Web competition 1/16/64 each side: 0.282/3.025/15.108 ms. Fixed RAW prepare / mapping preview / analyze: same-process 4.256/6.319/30.505 ms, child 4.430/7.108/31.391 ms. No RSS, tail latency, DB/API timing or actual Lab measurements.

### Design and equivalence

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

### CI and paired measurement follow-up — #152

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

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 46008643423](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46008643423) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46008643404](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46008643404) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Differential and paired verification

Frozen #151 function in test-only reference_det001.py retains original validation/grouping/greedy search, shares unchanged production parse/ID helpers; not an independent parser oracle. Compare entire output (including detection IDs, event ordering, matched_fields, fixed detected_at) and input nonmutation, reversed order, tied times, exact inclusive boundary, invalid inputs, distinct-set counterexamples and 600 seeded randomized cases. Existing full workflow/DB/Chromium regression remains.

Paired same-run benchmark alternates execution order, 1 warmup each and 3 measured samples each, exact equality outside timings, 128/512/2048 records across previous three workloads and globally diverse but separated windows. No timing thresholds; medians and raw samples aggregate PERF_PAIRED. Speedup = T_ref/T_opt, reduction = 100(1-T_opt/T_ref). Compare same-run values instead of claiming cross-run improvement. New CI and paired measured values pending. No other correlation optimization, actual field test, AWS, shared DB or main change.

## 5. Deliverables

- [PR #152 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/152/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

필요조건은 충분조건이 아니며 양성 workload의 사전 계산 비용이 증가할 수 있다.

## 7. Next Steps & Dependencies

bound를 lazy하게 계산하는 방법과 Correlation 병목을 검토한다.

## 8. References

- [PR #152 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/152)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6c8357ac75566f9d3c639e58267c9a4dccd97cb9)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-det001-window-optimization.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

