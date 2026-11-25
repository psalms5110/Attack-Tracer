# Scenario B RAW export to reviewed workflow bridge

2026-11-26 KST / Detection & Correlation + Backend handoff / #117 `6bce759`.

## Baseline and purpose

#117 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45643815308) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45643815007) CI completed/success. Connect existing Nginx/Suricata/auditd ingestion functions to the existing reviewed workflow without replacing the independent Lab review gate.

## Two steps

1. Prepare exactly three immutable, pre-scoped single-Run raw exports. Use distinct stable source identifiers and explicit auditd host. Store raw SHA-256 before/after ingestion, normalized Event snapshot and digest, counts of errors and auditd records outside projection. No automatic review or detection.
2. Independently inspect original exports and prepare package, reconcile all records and obtain the actual review.json according to [Lab handoff](../../evaluation/scenario-b-lab-handoff.md). Re-ingest original exports and compare the complete preserved package, then validate explicit reviewed source configuration and exact Run membership using the existing workflow. No automatic subset selection; this conservative route is for exports already scoped to one Run. For wider exports use existing reviewed-JSONL procedure with separately documented selection and exclusions.

## Execution

Project root, implementation branch, existing dependencies and restricted directories outside Git. Set actual approved variables first. Example:

```bash
umask 077
export PYTHONPATH=backend:detection-correlation
raw_args=(--nginx "${RUN_DIR:?}/raw/nginx.log"
  --suricata "$RUN_DIR/raw/eve.json"
  --auditd "$RUN_DIR/raw/audit.log"
  --nginx-source-id "${NGINX_SOURCE_ID:?}"
  --suricata-source-id "${SURICATA_SOURCE_ID:?}"
  --auditd-source-id "${AUDITD_SOURCE_ID:?}"
  --auditd-host "${AUDITD_HOST:?}")
python -m detection_engine.scenario_b_raw_workflow prepare "${raw_args[@]}" \
  --output "$RUN_DIR/normalized/raw-preparation.json"
# STOP: independent evidence review and actual review.json required.
python -m detection_engine.scenario_b_raw_workflow analyze "${raw_args[@]}" \
  --prepared "$RUN_DIR/normalized/raw-preparation.json" \
  --review "$RUN_DIR/reviewed/review.json" \
  --output "$RUN_DIR/reports/workflow-initial.json"
```

Prepare exit 0 = review required; exit 3 = report with ingestion errors published privately, analysis blocked. Exit 2 = invalid/unreadable/mismatched input or existing output. Analyze exit 0 = workflow execution, not necessarily a complete candidate. Output mode 0600 and exclusive publication; existing files never overwritten. Private packages contain Event values and hashes; stdout is aggregate only. Existing workflow package remains unchanged, retain preparation package and approved review separately. For evaluation use the existing reviewed Event JSONL workflow with independent labels; no new evaluation or DB switch.

## Scope and verification

Hashes and exact regeneration do not authenticate capture, prove independence or protect against adversarial file races. Use immutable files on a trusted filesystem; parser limitations, skipped/blank records and capture completeness still need external review. Existing parser semantics and identity derivation are unchanged. Errors are counted by type without raw error messages; use existing private ingestion error reports for record-level remediation. No automatic correction, evidence fabrication or source authentication. Seven synthetic tests cover full RAW-format candidate, changed bytes with same Event snapshot, tampered package and scope, ingestion errors, repeated sources, partial chain, private CLI/no overwrite. New CI pending; no real Lab execution, team DB, main merge, or percentage change.
