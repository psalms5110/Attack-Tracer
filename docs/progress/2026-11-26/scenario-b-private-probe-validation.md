# Private independent sensor probe validation

2026-11-26 KST. Parent #127 `089f6fa4a8dfd639e876863dfb61d993a4d98571` CI passed: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479565), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479408), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479501).

The operator preserved five independent benign probe files and their SHA256SUMS. This read-only tool is specific to that export shape (29 physical lines). Expected normalized counts: nginx inbound 1, Suricata inbound 4, Suricata outbound 3, audit host 2, audit outbound 0. Expected audit outside projection 12/7. Rules run per source/probe partition; expected DET-001/002=0, DET-003/004=1. These are rule matches, not malicious ground truth. No correlation, review manifest, Incident or database operation. Socket/connect remain outside projection.

## Private execution

Use approved isolated checkout with Python 3.10+ and existing project jsonschema dependency. Verify exact commit. Copy the original five files and SHA256SUMS via approved private SSH if needed, to owner-only directory outside Git; chmod 600 on files and 700 on directory. Original AWS absolute paths in checksum manifest are used only as basenames; never opened by the validator. Require exact five names, private regular single-link files (up to 1 MiB each), explicit host/EUID and outbound sensor endpoint, check original hashes before/after read. Not authentication, completeness, or adversarial race protection. No output files. Stdout aggregate counts, known check booleans and delay only; exit 0 expected probe results, 3 needs attention, 2 invalid/unreadable input. Ingestion/schema errors block detection counts. Preserve private originals, don't upload to GitHub.

From repository root:
```bash
PYTHONPATH=backend:detection-correlation python3 -m detection_engine.scenario_b_probe_validation \
  --evidence-dir "$PROBE_DIR" --auditd-host "$AUDITD_HOST" \
  --service-euid "$SERVICE_EUID" --internal-ip "$SENSOR_SRC" \
  --external-ip "$SENSOR_DST" --port "$PROBE_PORT"
```

Four synthetic regression methods: shape and private output, checksum/permissions, parse errors and CLI attention, wrong endpoint. Actual preserved evidence not available to GitHub or this development session; operator execution and new CI pending. Do not combine historical probes or fabricate reviewed links. Next: actual aggregate results, remediation if needed, separate full Run with independent evidence.

## Operator-reported execution result (2026-11-26 KST)

#128 exact head `338471e` CI both passed. On Kali, the operator reported exit 0 and expected_probe_results against the preserved five real private exports. See [real probe results](scenario-b-real-probe-results.md) for aggregate counts, provenance and limitations. The earlier pending statement above describes the initial PR state. No full Run correlation or independent ground truth.
