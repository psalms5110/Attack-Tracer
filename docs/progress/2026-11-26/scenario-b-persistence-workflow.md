# Scenario B explicit persistence workflow

2026-11-26 KST / Detection & Correlation / #118 baseline `7807a5d`.

#118 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45652340927) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45652340908) CI completed successfully.

## Design

Use existing complete candidate replay and atomic ten-table insert, with no schema changes, no automatic reuse or overwrite. A previous private workflow package and original reviewed Events/review are required. The CLI independently replays and compares the preserved report/receipt before connection; the evaluation section is not authorization. Plan is offline. Insert requires explicit confirmation and a private URL environment variable plus independently approved DB name. Verify only reads Incident, graph and private Reason binding. No automatic retry, repair, deletion, migration or API write endpoint.

The CLI accepts only explicit postgresql+psycopg URLs on 127.0.0.1 with explicit port, user and password, matching database name, and no URL query overrides. Intended for an authorized local test database; loopback does not itself prove isolation (a tunnel could point elsewhere). Review the destination before use; do not use the shared Lab database without team approval. Existing programmatic persistence/reuse APIs remain unchanged. Schema and migrations must already be applied by the responsible owner.

## Usage

Project root, isolated venv, private files outside Git. Set RUN_DIR to actual approved directory. Commands are examples, not executed against Lab.

```bash
export PYTHONPATH=backend:detection-correlation
inputs=(--events "${RUN_DIR:?}/reviewed/events-nginx.jsonl"
  --events "$RUN_DIR/reviewed/events-suricata.jsonl"
  --events "$RUN_DIR/reviewed/events-auditd.jsonl"
  --review "$RUN_DIR/reviewed/review.json"
  --package "$RUN_DIR/reports/workflow-initial.json")
python -m detection_engine.scenario_b_persistence_workflow plan "${inputs[@]}"
```

Only after explicit approval and local database configuration (CAPSTONE_PRIVATE_PG_URL provided privately; do not echo, commit or place its value on command line):

```bash
target=(--database-url-env CAPSTONE_PRIVATE_PG_URL --expected-database "${APPROVED_DB_NAME:?}")
python -m detection_engine.scenario_b_persistence_workflow insert "${inputs[@]}" "${target[@]}" --confirm-insert
python -m detection_engine.scenario_b_persistence_workflow verify "${inputs[@]}" "${target[@]}"
```

Exit 0 means requested operation succeeded. 2 means preflight/destination/standalone readback error. 3 means insert returned successfully but subsequent readback failed; transaction is already committed, do not retry insert. 4 means insert attempt failed or commit outcome uncertain; investigate using read-only verify and database owner before retrying. A process/network failure can also leave outcome uncertain; do not assume exit failure implies rollback. Stdout contains aggregate counts and status, no credentials, IDs or hashes. Readback uses separate repository reads and expects no concurrent editing; not a full Event/Detection row audit or later review status verification. Receipt and original evidence must remain private. For RAW workflow, use exact prepared Events as reviewed JSONL, retaining preparation package separately.

## Tests and status

Six synthetic test methods cover offline plan, invalid/incomplete input, destination/confirmation checks, post-commit readback failure, verify-only and altered graph. Extend existing disposable PostgreSQL integration test to invoke the package-based insert and readback on its already guarded CI database, preserve API assertions, and reject altered private binding. New CI pending; no actual DB connection or migration performed by this development task, no main merge or real Lab evaluation.
