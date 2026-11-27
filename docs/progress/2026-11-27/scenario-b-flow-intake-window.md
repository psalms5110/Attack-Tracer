# Stabilization Phase 03 — Flow interval and report capture window

2026-11-27 KST. Parent #140 `331286c`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409022) success, [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409132) in progress at first inspection.

## Problem and policy

Previous intake used normalized report timestamps only. Operator-reported normal outbound probe showed a 65.800035s report delay. This can wrongly reject a fully in-Run Flow if the collector preserves delayed reports. Extract the same existing validated raw Flow interval into shared _flow_interval helper in host_outbound.py; retain _outbound_time return semantics and legacy behavior. No Event timestamp, ID, Reason ID, Timeline, DET-001 or storage change.

Read-only intake summary schema 1.1; optional --capture-end UTC Z (default Run end; must be >= end). The inclusive Run and report capture bounds are independently approved, not auto-inferred or widened. Valid interval must satisfy start <= end <= report and normalized report must equal raw report. Require entire interval inside Run, report <= capture end. A straddling Flow is outside Run; partial/invalid interval is an attention blocker, never report fallback. Legacy absence of start/end retains existing report-only Run check; other Events also use normalized timestamp. Late capture does not permit unrelated HTTP or audit observations after Run. Distinguish invalid interval, outside Run and report outside capture, count admitted delayed reports and interval/legacy basis. No automatic selection, raw unprojected timestamp check, capture completeness or clock alignment proof.

Example (synthetic boundary using observed delay shape): Run ends 12:49:31Z, interval 12:49:30.293091–12:49:30.313763Z, report 12:50:36.113798Z. Default cutoff blocks; separately approved capture end at/after report permits review. No claim of actual same-Run mapping. No arbitrary grace duration prescribed.

Four new synthetic regression methods cover delayed report with/without explicit cutoff, straddling/legacy Flow, malformed intervals, invalid capture bound and non-Flow grace. Existing tests retained. New CI pending; no real Lab/DB writes/main merge. Remaining Flow time semantics for Recon/DET-001/Timeline are separate deliberate compatibility boundaries, not silently changed.
