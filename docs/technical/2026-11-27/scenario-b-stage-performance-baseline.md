# Development Log — 2026-11-27 안정화 Phase 07-E: synthetic stage/density baseline

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Performance |
| Task | 안정화 Phase 07-E: synthetic stage/density baseline |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #151](https://github.com/psalms5110/2026-fall-semester-capstone/pull/151) · [`5dea121`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/5dea121909c9b032b0074b32a63892a27508744b) |
| Base | `docs/scenario-b-technical-design-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

단일 합성 fixture보다 다양한 입력 밀도 및 단계별 실행 비용을 측정할 기준을 마련한다.

## 3. Work Performed

밀집 단일/다중 포트, 경쟁 Recon-Web, 구획별 입력, RAW 및 두 mapping 실행 비용을 구분한다. 각 조건에서 정확한 출력 확인과 반복 시간을 기록한다.

2026-11-27 KST. #150 documentation-only head 8925953; no separate workflow runs observed. #149 functional baseline CI 3/3 passed. This task adds measurement only; no production detector/correlation optimization.

### Workloads and hypotheses

```mermaid
flowchart TD
  A[Deterministic fabricated inputs] --> B[Dense single-port TCP]
  A --> C[Four-port fanout / partitioned single port]
  A --> D[Competing Recon-Web candidates]
  A --> E[Complete candidate with benign noise]
  A --> F[Fixed same-process and child RAW fixtures]
  B --> G[Existing detector]
  C --> G
  D --> H[Existing correlation gate]
  E --> I[Individual rules / gates / analysis]
  F --> J[RAW prepare / mapping preview / mapping analyze]
  G --> K[Exact expected output check and timing]
  H --> K
  I --> K
  J --> K
```

| Workload | Input | Expected result |
| --- | --- | --- |
| Dense single port | one group, same timestamp, unique flows, one port | zero detections; full suffix scan for each start |
| Dense four ports | one group, same timestamp, cyclic ports, unique flows | floor(n/4) detections with exact groups of four |
| Partitioned single port | one source group per four records | zero detections; bounded group size |
| Recon-Web competition | k disjoint four-flow detections and k web observations with same endpoints and compatible time | k² eligible pairs; one emitted only at k=1, otherwise zero |
| Complete candidate | fixed eight-event fixture + benign HTTP/UDP noise | 5 detections, 8 Incident members, 4 Reasons |
| Mapping fixture | existing private synthetic same-process / direct-child raw fixtures | 8/9 normalized Events, complete candidate, exact CLI wrapper |

For the dense single-port case, the inner loop visits exactly

$$
V(n)=\sum_{i=1}^{n}i=\frac{n(n+1)}{2}.
$$

This is a derivation for that constructed workload, not instrumented counts. In contrast, partitioned groups of at most four bound the visits by a linear multiple. Recon-Web checks k² pairs in the competing workload and retains the eligible matches before ambiguity filtering. These are hypotheses for optimization; do not change the selection order, IDs or fail-closed policy to gain speed.

### Measurement contract

Reuse existing _measure: perf_counter_ns wall time, GC before each sample, fixture setup and result comparisons outside timed intervals. Exact output equality for every warmup/sample, separate optional tracemalloc peak (Python-tracked allocations, not RSS). Report samples/min/median/max and inputs per second. Three samples per CI size are illustrative, not adequate tail estimates; no P95 or SLA claims. Stages overlap (analysis includes rules, gates, schema validation and repeated replay; mapping includes raw file reads and parsing) and must not be added. Mapping sizes are fixed; no mapping scalability claim. Input rate uses normalized Event count even for fixed raw operations; raw byte count is reported separately.

CI sizes 128/512/2048 flows, 1/16/64 candidates per side, three repeats and one warmup. Complete candidate uses largest flow size with benign noise (not dense TCP). Hard caps three sizes, 2048 flows, 128 pairs per side, 5 repeats, 1 warmup; no resource guarantee. Optional memory tracing off in CI baseline to avoid quadratic tracing cost. Existing benchmark smoke retained. Only aggregate output prefixed PERF_BASELINE=; no private IDs, review or raw content. Actual runner resources vary, compare exact same runner/configuration before making speed claims.

```bash
PYTHONPATH=backend:detection-correlation python detection-correlation/tests/benchmark_scenario_b_stages.py --flow-sizes 128 512 2048 --pair-sizes 1 16 64 --repeats 3 --warmups 1 --mapping
```

Three test functions verify deterministic unique fixtures, expected results, complete mapping both modes, output privacy and bounds. Mapping fixture uses temporary synthetic private workspace and cleans it; no actual DB or network. CI prints aggregate measurements; new CI and timing results pending at creation. DB/API performance, reliable P95, RSS, high-density full pipeline scaling and actual Lab workloads remain separate follow-up. No production code, team DB, AWS or main changes.

### CI measurement follow-up — #151

Exact head `5dea121909c9b032b0074b32a63892a27508744b`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46005812602) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46005812666) completed/success. Actual PERF_BASELINE medians are recorded in [Phase 07-F](scenario-b-det001-window-optimization.md). No real Lab performance claim.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 46005812602](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46005812602) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46005812666](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46005812666) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #151 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/151/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

세 표본으로 P95나 운영 SLA를 산정하지 않는다. 실제 Lab 및 DB/API 지연도 별도다.

## 7. Next Steps & Dependencies

측정된 DET-001 및 Recon-Web 병목을 대상으로 paired 최적화를 진행한다.

## 8. References

- [PR #151 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/151)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/5dea121909c9b032b0074b32a63892a27508744b)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-stage-performance-baseline.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

