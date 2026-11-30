# Development Log — 2026-11-27 안정화 Phase 07-F3: lazy DET-001 bound

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Performance |
| Task | 안정화 Phase 07-F3: lazy DET-001 bound |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #154](https://github.com/psalms5110/2026-fall-semester-capstone/pull/154) · [`463d2cf`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/463d2cfd2ec752ecabdba813b975113d5e1bb059) |
| Base | `perf/scenario-b-recon-web-index-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

DET-001 eager bound의 양성 입력 오버헤드를 줄인다.

## 3. Work Performed

첫 greedy 실패 후 남은 suffix에만 필요조건 bound를 한 번 계산한다. 기존 선택 및 ID를 보존하고 original/eager/lazy 세 구현의 동등성과 비용을 비교했다.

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

### Equivalence

For sorted records and start i, the original selection S_i is unchanged. If n-i<k the remaining suffix cannot contain k selected observations; stop. Until a greedy failure, do not allocate a bound. After first failure at f, advance to f+1 and, if enough rows remain, construct the exact existing eligibility array on that suffix. For every i>=f+1, the window contains only rows at/after i; omitting earlier rows cannot affect its distinct port/flow counts or original greedy order.

$$
S_i^{lazy}=S_i^{original}\quad\text{for every emitted start},
\qquad
|W_i|<k\Rightarrow\text{no detection}.
$$

By induction on each start transition, success advances to the same last-used+1, failure advances one, and only impossible starts can be skipped. This is an argument for the scheduling transformation, not a proof of the detector's security accuracy. Prevalidation and sorting remain unchanged. At most one bound per group; all-success groups have no bound; dense negatives may incur one extra initial scan vs eager. Remaining worst-case O(n²) with distinct port/flow conflict persists; additional memory O(n). No rule/schema/ID/threshold change.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46018220342](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46018220342) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 46018220327](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46018220327) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification and comparison

Existing 600 seeded differential tests now compare original, eager and lazy outputs. Frozen eager reference extracted from #153, shares unchanged parser/bound/ID helpers. Three new tests assert positive groups never build bounds, mixed workload builds exactly one suffix bound after failure, and short groups still validate all records. Existing full workflow and PG/API/Chromium regression retained.

Same-run three-way comparison, 128/512/2048 records, three samples and one warmup, rotate methods through positions, exact output equality. Four existing workloads plus mixed positive prefix/negative middle/positive suffix separated by 61-second boundaries. Mixed fixture count independently checked at multiples of 16. No timing threshold or performance claim before measurement; report both improvement and regressions vs original/eager. PERF_DET001_LAZY aggregate JSON, no DB/API latency or actual Lab. New CI pending. No AWS, shared DB, team UI change or main merge.

### Verified CI / final three-way comparison — #154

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

## 5. Deliverables

- [PR #154 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/154/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

최악 O(n²)과 일부 workload 오버헤드가 남는다. 운영 처리량을 측정한 것은 아니다.

## 7. Next Steps & Dependencies

실험별 측정값과 회귀를 보존하고 전체 파이프라인 성능을 검토한다.

## 8. References

- [PR #154 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/154)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/463d2cfd2ec752ecabdba813b975113d5e1bb059)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-det001-lazy-bound.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

