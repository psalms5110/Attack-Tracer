# Scenario B composition diagnostics

2026-11-25 KST / Detection & Correlation / stacked on #115 `eb5fb5a`.

## Baseline and gap

#115 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45637642238) and [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45637642690) completed successfully. Existing Scenario B returns no complete candidate if any of three correlation gates does not emit exactly one candidate, or adjacent anchors differ. The offline preview does not distinguish these conditions.

## Implementation

Share existing gate invocation and composition-blocker logic between reconstruction and a separate diagnostic module. Existing gate policy, output schemas, identifiers, replay receipts, storage and evaluation behavior remain unchanged. Diagnostics require the original reviewed Events, review, report and separately preserved receipt, then independently verify the report and compare the receipt before returning aggregate counts.

| Code | Meaning |
| --- | --- |
| no_emitted_candidate | Gate emitted zero candidates, not proof of missing logs or no attack |
| multiple_emitted_candidates | Gate emitted more than one candidate; no selection |
| disconnected_anchor | Each gate emitted one candidate, but adjacent Event or Detection identity differs |

When any gate cardinality fails, anchor checks are not performed. Ambiguity suppressed inside a gate may yield zero candidates. Review-link and source counts support investigation but do not prove why a gate rejected a link or whether original capture was complete. Invalid or mismatched input fails with exit 2 and no diagnostic JSON. No labels, raw data, identifiers, hashes, timestamps or review references are exported.

## Execution (implementation branch; project root; existing dependencies)

```bash
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_diagnostics \
  --events "${RUN_DIR:?}/reviewed/events-nginx.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-suricata.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-auditd.jsonl" \
  --review "${RUN_DIR:?}/reviewed/review.json" \
  --report "${RUN_DIR:?}/reports/scenario-b-preview.json" \
  --receipt "${RUN_DIR:?}/reports/replay-receipt.json"
```

Use actual approved private file paths outside Git. Exit 0 means diagnostic execution succeeded, not necessarily a complete Incident. No DB or network access, no writes. Receipt is not authentication.

## Verification and limitations

Seven new synthetic test methods cover complete replay, missing reviewed links, absent host observation, competing reviewed links and disconnected anchors, multiple emitted candidate composition guard, altered inputs/receipt and CLI behavior. Existing full replay and storage regression remain required. New-head CI pending; no actual Lab logs, measured evaluation, team DB or main merge. No progress percentage change.
