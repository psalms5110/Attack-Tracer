# Development Log — 2026-11-27 안정화 Phase 03: Flow interval and report capture scope

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Lab |
| Task | 안정화 Phase 03: Flow interval and report capture scope |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #141](https://github.com/psalms5110/2026-fall-semester-capstone/pull/141) · [`5a98c7a`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/5a98c7a518f586820ba53af72c324ec08860c8bc) |
| Base | `fix/scenario-b-mapping-persistence-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

Flow 관측 구간과 늦게 기록된 보고 시각을 구분해 실제 Run 범위를 보존한다.

## 3. Work Performed

intake schema 1.1에서 Flow 시작·종료를 Run 구간에 포함시키고 명시적 capture-end까지 지연 보고를 허용한다. 기존 Event timestamp와 report-only 경로는 유지한다.

2026-11-27 KST. Parent #140 `331286c`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409022) success, [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409132) in progress at first inspection.

### Problem and policy

Previous intake used normalized report timestamps only. Operator-reported normal outbound probe showed a 65.800035s report delay. This can wrongly reject a fully in-Run Flow if the collector preserves delayed reports. Extract the same existing validated raw Flow interval into shared _flow_interval helper in host_outbound.py; retain _outbound_time return semantics and legacy behavior. No Event timestamp, ID, Reason ID, Timeline, DET-001 or storage change.

Read-only intake summary schema 1.1; optional --capture-end UTC Z (default Run end; must be >= end). The inclusive Run and report capture bounds are independently approved, not auto-inferred or widened. Valid interval must satisfy start <= end <= report and normalized report must equal raw report. Require entire interval inside Run, report <= capture end. A straddling Flow is outside Run; partial/invalid interval is an attention blocker, never report fallback. Legacy absence of start/end retains existing report-only Run check; other Events also use normalized timestamp. Late capture does not permit unrelated HTTP or audit observations after Run. Distinguish invalid interval, outside Run and report outside capture, count admitted delayed reports and interval/legacy basis. No automatic selection, raw unprojected timestamp check, capture completeness or clock alignment proof.

Example (synthetic boundary using observed delay shape): Run ends 12:49:31Z, interval 12:49:30.293091–12:49:30.313763Z, report 12:50:36.113798Z. Default cutoff blocks; separately approved capture end at/after report permits review. No claim of actual same-Run mapping. No arbitrary grace duration prescribed.

Four new synthetic regression methods cover delayed report with/without explicit cutoff, straddling/legacy Flow, malformed intervals, invalid capture bound and non-Flow grace. Existing tests retained. New CI pending; no real Lab/DB writes/main merge. Remaining Flow time semantics for Recon/DET-001/Timeline are separate deliberate compatibility boundaries, not silently changed.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45992714099](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992714099) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45992714173](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992714173) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #141 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/141/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

수집 여유 구간이 판정 구간을 확장하지 않는다. 자동 시각 보정·선택은 하지 않는다.

## 7. Next Steps & Dependencies

실제 수집 종료 조건과 지연 보고를 Lab에서 확인한다.

## 8. References

- [PR #141 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/141)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/5a98c7a518f586820ba53af72c324ec08860c8bc)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-flow-intake-window.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

