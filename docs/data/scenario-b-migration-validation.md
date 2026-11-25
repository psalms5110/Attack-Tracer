# Scenario B Existing Schema Migration Validation — Draft #105

Status: [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105), head `a5e13a1b20be1a8708b8da4f477b5b04c0d58214`, based on #104. CI snapshot: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. Not merged into main.

## 1. Purpose

Validate the exact additive SQL introduced by #103 on a populated PostgreSQL database that starts with the nine pre-binding table definitions. This differs from creating all ten tables in an empty database with SQLAlchemy metadata.

## 2. Disposable test sequence

1. Require the existing GitHub Actions disposable environment, loopback DB host, known database/user and port 5432; also verify the Engine URL before running SQL.
2. Refuse a nonempty initial public schema. Create exactly nine legacy tables from the existing model, excluding the new binding table.
3. Insert fabricated Event, Detection, Incident, Reason, relationship and Attack Path rows. Require every legacy table to be populated.
4. Snapshot every column of every legacy row in primary-key order and nine existing API responses.
5. Execute the actual `backend/migrations/001_scenario_b_reason_bindings.sql` in its own explicit BEGIN/COMMIT transaction using a driver connection in autocommit mode. Do not run a nested SQL transaction inside engine.begin().
6. Verify the exact ten-table set, all legacy rows unchanged and all nine API responses unchanged.
7. Verify the new columns, nullability, PK, FK and named check constraints. Invalid FK, policy, digest format, non-object JSON and mismatched identity must raise the expected SQLSTATE. The new table starts empty; no invented backfill.
8. Reapply the same migration and require DuplicateTable, rollback of the failed script and unchanged legacy data/API.
9. Run all existing disposable PostgreSQL Repository/API/atomicity/provenance/reuse tests on the migrated schema. Existing separate Chromium job continues using fresh-schema metadata creation.

The test reads the actual committed migration file, not a reconstructed equivalent DDL. A duplicate migration deliberately fails rather than silently accepting an unknown schema.

## 3. Limits

The test uses the legacy model's definitions and synthetic seed data, not a copy of the team's actual database. It does not establish actual legacy schema drift, database role/grant configuration, backup/restore, concurrent migration/DDL lock behavior, migration tracking or production rollout success. No actual team or Lab DB access. Existing binding-less incidents remain valid; no backfill. A rollback deployment must preserve any newly stored evidence; no automatic DROP is provided.

## 4. Release checks still required

Review schema and backup/restore with Backend owner; verify permissions and deployment order in an authorized disposable copy; consolidate #99–105 into a single reviewed feature candidate; run actual reviewed Lab inputs and quantitative evaluation. The current implementation is still Draft.
