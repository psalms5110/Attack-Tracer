# Development Log — 2026-11-27 안정화 Phase 04: witness clock consistency

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 안정화 Phase 04: witness clock consistency |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #142](https://github.com/psalms5110/2026-fall-semester-capstone/pull/142) · [`0dd59ae`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0dd59ae6a5cdd91879dc68f65b3d2dc3c7b3683d) |
| Base | `fix/scenario-b-flow-intake-window-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

동일 boot에서 Witness 시계가 불일치할 때 잘못된 연결 후보를 보류한다.

## 3. Work Performed

UTC/monotonic offset spread 100ms, audit/monotonic 250ms의 보수적 경계를 공급된 전체 Witness에 적용하고 creation 관측도 포함한다. 다섯 합성 회귀와 일관된 fixture를 추가했다.

2026-11-27 KST. Parent #141 `5a98c7a`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992714173) success; [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992714099) in progress at initial inspection. #140 exact head both [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409022) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409132) success.

### Change

Previous phase 2 checks per-witness audit UTC proximity (1s), order and 60s candidate windows independently for audit and monotonic clocks. It could accept incompatible elapsed durations. For one supplied boot domain, compute integer wall timestamp nanoseconds at microsecond precision minus monotonic ns for every supported witness. Require max offset minus min offset <= 100ms for witness UTC vs monotonic, and separately <= 250ms for audit UTC vs witness monotonic. This linear-time envelope compares all pairwise elapsed differences, including observations outside the candidate process. A violation withholds all candidates and emits one clock_elapsed_mismatch blocker. Existing per-witness 1s check, identity, membership and candidate windows remain. Phase 5 extends the witness envelope across all creation witnesses and all operation witnesses; a birth mismatch withholds all child candidates. Existing creation identity/order checks remain. No clock adjustment or automatic tolerance widening. Valid input outputs remain unchanged; earlier inconsistent preserved previews fail current replay and must be independently reviewed, never silently rewritten.

100ms/250ms are provisional conservative policy decisions, not measured Lab precision or accuracy guarantees. Real capture must use the same boot clock domain and independently establish clock conversion, acquisition latency, quantization, suspend/time adjustments and cross-sensor alignment. Offset spread cannot detect a constant shift, fabricated timestamps or missing observations. No clock_alignment_verified assertion added. No Common Event, audit parser, Flow timestamp, public schema, database or legacy non-mapping correlation changes.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45993007430](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993007430) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45993007446](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993007446) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification

Five new synthetic regression methods: monotonic elapsed mismatch despite ordering, audit mismatch despite internally consistent witnesses, competing process outside candidate, inclusive tolerance and constant offset, creation witness mismatch. Update synthetic witness fixture to use elapsed audit time plus deterministic nanosecond tie break; direct-child fixture uses a synthetic halfway creation timestamp, removing arbitrary scaling of monotonic values. This is test-only fabricated evidence, never a method to generate real witness values. Existing mapping, bridge and persistence regressions exercise propagation. New CI pending. No real collector, AWS changes, team DB or main merge.

## 5. Deliverables

- [PR #142 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/142/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

임계값은 잠정 정책으로 실제 clock calibration 결과가 아니다.

## 7. Next Steps & Dependencies

현장 시계 및 offset을 실제 관측하고 기준을 검토한다.

## 8. References

- [PR #142 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/142)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0dd59ae6a5cdd91879dc68f65b3d2dc3c7b3683d)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-clock-consistency.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

