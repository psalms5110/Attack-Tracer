# Scenario B — RAW intake preflight and Lab handoff

2026-11-26 KST / Detection & Correlation + Telemetry/Lab. Based on #121 `a2433831b9da57a692105d98b0e4be7f4739d656`. #121 Quality CI passed; PG/API/Chromium was still running at initial review. Existing `run_preflight.py` checks reviewed Recon-Web Event/Detection membership and replays its gate. This new tool is earlier in the pipeline: it checks private file intake before review, not a replacement for the existing tool.

## Before collecting or transferring data

- Lab owner and Detection agree on approved isolated environment, independent Run ID, UTC start/end, sensor/source partitions, reviewed auditd host, and planned positive/normal/noise opportunities. Do not use independent historical runs as one chain.
- Lab owner confirms sensor collection coverage, clock alignment, service identity, request/process and socket/Flow review material. No automatic flag or label. Missing evidence is recorded as missing; do not manufacture a complete chain.
- Export only approved stable files, scoped to one Run. Native RAW or ENRICHED auditd is supported by the execution projection, not historic CSV or interpreted-only exports. Preserve the original native file bytes; one ASCII group separator may delimit opaque enrichment, and only validated RAW fields enter Common Event. Socket/connect and auxiliary record types remain outside projection. Preserve originals and record exclusions privately. The new tool does not collect from servers, change sensor settings or run any experiment.
- No real Lab evidence, shared DB connection, migration, or main merge was performed by this development task.

## Private workspace (Linux/POSIX analysis machine)

Use a new directory outside every Git working tree. Owner-only directories (0700) and owner-only regular files (0600 or read-only 0400); no symlinks or hard-linked exports. The tool checks mode/owner of the workspace, its five subdirectories and three fixed export files. It does not audit ACLs, other processes, ancestor-directory permissions, live file races or source authenticity. Use trusted local storage and immutable exports.

```text
private-run/
  raw/nginx.log
  raw/eve.json
  raw/audit.log
  normalized/
  reviewed/
  labels/
  reports/
```

From repository root on the approved implementation branch, with existing isolated Python dependencies, actual absolute RUN_DIR and independently determined values:

```bash
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_lab_intake \
  --run-dir "${RUN_DIR:?}" \
  --nginx-source-id "${NGINX_SOURCE_ID:?}" \
  --suricata-source-id "${SURICATA_SOURCE_ID:?}" \
  --auditd-source-id "${AUDITD_SOURCE_ID:?}" \
  --auditd-host "${AUDITD_HOST:?}" \
  --start "${RUN_START_UTC:?}" --end "${RUN_END_UTC:?}"
```

UTC inputs must end in Z; start before end. As of stabilization Phase 03, summary schema 1.1 separates the inclusive Run window from the explicit optional `--capture-end` (UTC Z, at or after Run end; default Run end). For validated Suricata Flow intervals require the entire interval inside Run and report at or before capture end. Report-only legacy Flow and other Events still require normalized timestamps inside Run; extra capture time does not expand membership. Malformed partial or reversed intervals block review. Counts include normalized records, ingestion errors, auditd outside projection, out-of-Run observations, invalid intervals, report beyond capture end, validated intervals, report-only Flows and accepted delayed Flow reports. Set capture end based on actual approved collection bounds, never to make results pass. No automatic selection, clock correction or Event timestamp modification. Blank lines and unprojected RAW timestamps are not assessed by the window check. Stdout only aggregate counts and fixed issue codes; no raw data, path, host, IDs, digests, review or label. No files are created. Exit 0 = ready for independent review, not verified attack or complete capture; 3 = needs attention; 2 = invalid/unreadable input. A missing shape or empty source is an attention condition for full Scenario B, not proof of an attack's absence. No automatic exclusion or time correction. If the original export spans several Runs, use the existing reviewed JSONL route with documented selection, not this pre-scoped intake.

## Actual handoff checklist (pending team confirmation)

| Owner | Deliverable | Acceptance |
| --- | --- | --- |
| Telemetry/Lab | three immutable exports, UTC window and capture record | actual sources and scope confirmed privately |
| Lab + Detection | independent identity, endpoint and link evidence | unresolved/missing links remain unverified |
| Detection | intake summary and preserved prepare package | no unresolved intake errors; exact source/Run review |
| Lab + Detection | independent opportunity labels | defined before examining predictions, real observations only |
| Backend | approved isolated DB and migration/rollback readiness | no shared DB write without approval |
| Frontend | actual Incident/Timeline/Path comparison | distinguish mock, synthetic and real |

After intake, follow [RAW prepare/analyze](../technical/2026-11-26/scenario-b-raw-workflow.md), [RC checklist](../history/scenario-b-v05-release-candidate.md), [independent labels](scenario-b-prediction-matching.md) and [persistence](../technical/2026-11-26/scenario-b-persistence-workflow.md). The preflight summary is not a preserved prepare package, and does not authorize analyze or insert. Six synthetic regression methods cover local intake, permissions/missing files, symlinks/Git, UTC window, parse/empty coverage, CLI status and privacy. New CI pending. Real Lab host readiness and evidence acquisition remain external.

## 2026-12-03 integrated intake readiness

[Sensor and intake checklist](v07-lab-sensor-intake-checksheet.md) supplements the existing field checksheet without replacing the intake contract. Four regression methods add hard-linked export rejection, symlink directory/noncanonical root, Git ancestor and invalid source/UTC inputs, and read-only file acceptance. Invalid layouts are checked to block before parsing; no new intake behavior or output format. New exact-head CI pending. Immutable exports and actual sensor coverage remain independently required.

## 2026-12-05 — offline handoff boundary reinforcement

Reuse shared identity text validation for RAW source IDs/host in prepare and intake, rejecting NUL, lone surrogates and outer whitespace before file reading. RAW prepare now compares dev/inode/size/mtime/ctime/mode/owner/link count in addition to existing SHA-256; even ordinary same-byte replacement during parsing is rejected. This is not race-proof or source authentication. Independent opportunity reviewer and basis text must be valid nonempty trimmed UTF-8 without NUL; no new labels, review approval or metric definitions. Five regression methods added across RAW, intake and prediction modules; exact CI pending. No sensor, actual original, or database change.
