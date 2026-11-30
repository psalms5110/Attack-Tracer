# Development Log — 2026-11-26 안정화 Phase 02: bounded synthetic benchmark

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 안정화 Phase 02: bounded synthetic benchmark |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #125](https://github.com/psalms5110/2026-fall-semester-capstone/pull/125) · [`6bfe2e0`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6bfe2e057cc39cf92344c659e298a33e4ebc0e6f) |
| Base | `refactor/scenario-b-workflow-replay-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

제한된 합성 Scenario B의 단계별 성능 기준을 확보한다.

## 3. Work Performed

완전 후보와 정상 HTTP/관련 없는 UDP를 결합한 결정적 fixture에서 여섯 분석·replay·workflow 작업을 반복 측정한다. 이전 orchestration을 재구성한 비교 기준과 결과 동등성 및 선택적 메모리 측정을 제공한다.

2026-11-26 KST / Detection & Correlation. #124 exact head `05077348e52b5514c8cfb8f11f3d00a9767c7bc9`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45676189711) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45676189655) completed/success. main ancestor, 29 ahead/0 behind. No Kali needed.

### Scope

Reuse existing fabricated 8-Event optional HTTP-pair fixture. Add deterministic approximately equal benign Nginx HTTP and unrelated Suricata UDP Flow noise, with unique IDs/raw references and exact manifest membership. Expect 5 detections, 8 Incident members, 4 reasons; fail on candidate loss, noise membership, or output mismatch. This is one complete candidate under increasing nonmatching input, not multi-run throughput, high detection density, production logs or actual Ground Truth. Existing production functions unchanged.

Six independently timed operations: analysis report (includes detection, correlation and storage projection), standalone replay, standalone diagnostics, initial workflow, preserved workflow replay, and reference duplicate replay (reconstructs pre-#124 orchestration with current public replay and diagnostics functions; not historical binary/commit). Operations overlap and must not be summed. Baseline preparation, validation comparisons and GC before each trial are outside timed intervals. Each duration is wall-clock perf_counter_ns; min/median/max and raw samples, input count divided by median elapsed time. Environment reports Python/OS/architecture/logical CPU count. No speed threshold, no database or network, no raw parsing or file I/O measurements. Optional separate tracemalloc trial measures peak Python-tracked allocations during operation, excluding prebuilt inputs and not equivalent to RSS. Timing trials do not enable tracing.

### Run (repository root, existing isolated dev environment)

```bash
PYTHONPATH=backend:detection-correlation python detection-correlation/tests/benchmark_scenario_b.py --sizes 8 64 256 --repeats 3 --warmups 1
```

Optional `--memory` adds a separate traced trial per operation/size. Increase sizes gradually e.g. 1000, then 10000 only if practical. Hard caps 8–10000 Events, five distinct sizes, five repeats, two warmups. Not a deadline or resource guarantee. CI smoke is 8/32, one repeat, no warmup; its timing is illustrative, not statistically robust. For reliable comparisons use same environment and inputs, multiple trials and identical configuration. Save aggregate JSON privately if desired; do not interpret benchmark as real detection performance. No timing threshold in unit tests.

### Validation

Three test methods cover deterministic dataset and unique references, real operations/output and separate memory sample, bounds and CLI aggregate output. Existing Detection workflow adds bounded smoke and prints aggregate JSON. New CI/actual measurement pending at commit. Future work: measure baseline with larger inputs, profile high-density flows separately, then assess optimization; DB/API and RAW parsing benchmark separately with guarded fixtures. No shared DB, Lab, main merge or progress change.

### Initial CI correction

Initial head `3a31542f57343587cf4f98fd76a7c5b0510589f4`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45677021290) failed one of 505 tests (unique raw references: 11 instead of 12); [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45677021209) succeeded. The inherited host and outbound fixtures share a placeholder source ID and locator. Give the benchmark outbound event its own locator and regenerate the synthetic Host–Outbound link fingerprint. Preserve the original tests, production engine and review contract. New CI pending; no measured timing claimed.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45690438593](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45690438593) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45690438590](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45690438590) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #125 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/125/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

과거 체크아웃과의 직접 비교나 운영 SLA, 실제 Lab 성능은 아니다.

## 7. Next Steps & Dependencies

입력 밀도와 각 단계의 병목을 별도 측정한다.

## 8. References

- [PR #125 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/125)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6bfe2e057cc39cf92344c659e298a33e4ebc0e6f)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-performance-benchmark.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

