# Stabilization Phase 02 — bounded synthetic performance benchmark

2026-11-26 KST / Detection & Correlation. #124 exact head `05077348e52b5514c8cfb8f11f3d00a9767c7bc9`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45676189711) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45676189655) completed/success. main ancestor, 29 ahead/0 behind. No Kali needed.

## Scope

Reuse existing fabricated 8-Event optional HTTP-pair fixture. Add deterministic approximately equal benign Nginx HTTP and unrelated Suricata UDP Flow noise, with unique IDs/raw references and exact manifest membership. Expect 5 detections, 8 Incident members, 4 reasons; fail on candidate loss, noise membership, or output mismatch. This is one complete candidate under increasing nonmatching input, not multi-run throughput, high detection density, production logs or actual Ground Truth. Existing production functions unchanged.

Six independently timed operations: analysis report (includes detection, correlation and storage projection), standalone replay, standalone diagnostics, initial workflow, preserved workflow replay, and reference duplicate replay (reconstructs pre-#124 orchestration with current public replay and diagnostics functions; not historical binary/commit). Operations overlap and must not be summed. Baseline preparation, validation comparisons and GC before each trial are outside timed intervals. Each duration is wall-clock perf_counter_ns; min/median/max and raw samples, input count divided by median elapsed time. Environment reports Python/OS/architecture/logical CPU count. No speed threshold, no database or network, no raw parsing or file I/O measurements. Optional separate tracemalloc trial measures peak Python-tracked allocations during operation, excluding prebuilt inputs and not equivalent to RSS. Timing trials do not enable tracing.

## Run (repository root, existing isolated dev environment)

```bash
PYTHONPATH=backend:detection-correlation python detection-correlation/tests/benchmark_scenario_b.py --sizes 8 64 256 --repeats 3 --warmups 1
```

Optional `--memory` adds a separate traced trial per operation/size. Increase sizes gradually e.g. 1000, then 10000 only if practical. Hard caps 8–10000 Events, five distinct sizes, five repeats, two warmups. Not a deadline or resource guarantee. CI smoke is 8/32, one repeat, no warmup; its timing is illustrative, not statistically robust. For reliable comparisons use same environment and inputs, multiple trials and identical configuration. Save aggregate JSON privately if desired; do not interpret benchmark as real detection performance. No timing threshold in unit tests.

## Validation

Three test methods cover deterministic dataset and unique references, real operations/output and separate memory sample, bounds and CLI aggregate output. Existing Detection workflow adds bounded smoke and prints aggregate JSON. New CI/actual measurement pending at commit. Future work: measure baseline with larger inputs, profile high-density flows separately, then assess optimization; DB/API and RAW parsing benchmark separately with guarded fixtures. No shared DB, Lab, main merge or progress change.

## Initial CI correction

Initial head `3a31542f57343587cf4f98fd76a7c5b0510589f4`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45677021290) failed one of 505 tests (unique raw references: 11 instead of 12); [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45677021209) succeeded. The inherited host and outbound fixtures share a placeholder source ID and locator. Give the benchmark outbound event its own locator and regenerate the synthetic Host–Outbound link fingerprint. Preserve the original tests, production engine and review contract. New CI pending; no measured timing claimed.
