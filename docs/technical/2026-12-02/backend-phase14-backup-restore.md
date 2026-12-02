# Backend Phase 14 — disposable PostgreSQL logical backup and restore

2026-12-02 KST / team support candidate / CI result pending.

## Scope and method

Base: develop/v0.7 at 1c32c6b2168b53800d6b1f93e941e98611a89014. Separate support branch; no owner branch or runtime API/schema changes. Existing browser CI populates the dedicated PostgreSQL 16 service with synthetic browser, Recon-Web, full Scenario B, RAW workflow, mapping and direct-child fixtures. After the final Chromium check, use the exact workflow service container ID to dump the populated synthetic DB in custom format and restore into a fresh database in the same disposable service. createdb fails if the destination exists. No --clean, drop, overwrite, shared DB or AWS. Private runner archive removed at step exit; no artifact uploaded. Restore uses one transaction and stops on errors.

Verify actual database identity, exact public table set, column types/nullability/defaults, primary/foreign/unique/check constraints and indexes, every column in every populated application table including provenance bindings and link tables, representative API lists/statistics/details and each bound Incident detail/display/Timeline/Attack Path, and no-store. Recompare source and restored snapshots after readback. Dedicated CI guard and read-only SQL snapshots. No runtime contract changes.

## Acceptance and limitations

- Existing CI tests must pass first, then new backup/restore step must pass. Inspect exact-head job output. No actual execution claimed at authoring.
- Logical schema/data/application readback for synthetic fixtures in a fresh database on the same isolated service; not cross-cluster disaster recovery, roles/ACLs (excluded), extensions outside fixture, PITR, encrypted offsite backup, RPO/RTO or actual Lab data. No performance result.
- Failure of dump/create/restore/schema comparison/readback blocks the candidate. Never retry using shared DB or reuse destination.
- Backend owner reviews the proposal and exact CI evidence; Phase 14 remains pending until verified. Existing Phase 13 API review and Phase 16 actual handoff are separate. No team approval or merge asserted.

## CI follow-up — 2026-12-03 KST

Exact 7a9d692 [run 46909836386](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46909836386): existing Repository/API and performance jobs passed; browser job reached the new verification step after successful dump/create/restore, then strict schema equality failed. Row and API comparison not reached. Root cause not yet established. Added bounded per-table/section DDL reflection differences for fixed synthetic schema only, keeping equality strict. No field removed or normalized; rerun required. Quality and Local Demo passed. No actual Lab DB involved.

## CI follow-up — equivalent array casts

Exact 23a80fa [run 46915033250](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46915033250) isolated differences to four CHECK expressions in detections and incidents. PostgreSQL rendered source varchar array cast to text[] and restored individual varchar literals cast to text; same non-null literal lists, operators, null guard and constraint names. No other reflected differences logged. Row/API checks not reached. Allow only the two exact known forms for those four named checks; no general SQL rewriting, missing constraints, changed values/operators/comments/null guards remain failures. Each database's raw reflected schema must remain unchanged across readback. Added three tests for equivalent forms, changed conditions and nullable guard. New CI pending; no real recovery claim.
