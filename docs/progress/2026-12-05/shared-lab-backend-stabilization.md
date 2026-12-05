# Development Log — 2026-12-05

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-05 KST (includes preceding support checkpoints) |
| Author | psalms5110 |
| Work Area | Shared |
| Task | v0.7 integrated candidate — offline Lab and Backend stabilization |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194), [verified baseline ff618ca](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ff618ca4a94253a8f4febc7e64815e54b0befe90) |

Work was implemented through the project operator's GitHub integration with AI assistance on the separate support branch; it is not a claim that the Lab or Backend role owners performed these changes. Their own development records remain unchanged.

## 2. Objective

Restore the missing historical offline Lab tools, reinforce RAW handoff integrity and independent label inputs, and close the Backend Phase 15 multi-statement snapshot gap before actual Run handoff. Preserve existing contracts and write behavior. Do not treat synthetic fixtures as a new actual Run or as Backend Phase 16 completion.

## 3. Work Performed

### 3.1 Lab offline support (2026-12-05 KST)

- [9b83303](https://github.com/psalms5110/2026-fall-semester-capstone/commit/9b8330326acdc5ddc3d63c7c1896daf39702ef84): restored BASE-001 consistency checker from historical PR #20; reject ambiguous matching; added dedicated CI and 15 tests.
- [26a2fd8](https://github.com/psalms5110/2026-fall-semester-capstone/commit/26a2fd8f969a434fd6636ea9c918e997e76bb450): restored historical WEB exporter from PR #21; strict decoding, gzip failure handling, private POSIX paths/permissions, duplicate inputs and metadata changes, partial output cleanup. Added 16 tests.
- [b5a0dc9](https://github.com/psalms5110/2026-fall-semester-capstone/commit/b5a0dc9de78a1de177799772b9c29cae252d4e8a): validated source/host/reviewer/basis strings; compared RAW metadata with existing SHA-256 before/after ingestion; five additional regression methods.
- Offline work paused at the verified candidate; actual AWS collection and independent labels remain pending. [Checkpoint](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194#issuecomment-7420051673).

### 3.2 Backend compatibility and read consistency

- [d824926](https://github.com/psalms5110/2026-fall-semester-capstone/commit/d824926d59023a295395414886c1a4577d65675a): pinned OpenTelemetry API 1.45.3 after FastAPI logging TypeError with 1.46.0; full integrated verification later succeeded at b5a0dc9.
- [ff618ca](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ff618ca4a94253a8f4febc7e64815e54b0befe90): added per-repository read-only REPEATABLE READ for Event list/Timeline batch, Detection list/detail, Incident list/detail. Six real PostgreSQL regressions interleave a committed insert/membership change with reads and verify pool option restoration.
- Prior owner Phase 13–15 work and API contracts preserved; see [Phase 15 record](../2026-12-03/backend-data-phase15-api-performance-review.md).

### 3.3 Concurrent persistence regression (current change)

Existing synthetic CI already covers late graph/binding failures, duplicate sequential insertion, rollback and verified reuse. Add a deterministic same-Run concurrent insert test rather than reimplement existing transaction code. Two connections meet at a bounded barrier before the first Event insert. Check that a separate read snapshot sees no uncommitted rows after the binding insert, one writer commits and the other reports SQLSTATE 23505, exact table increments and pre-existing rows are preserved, replay binding/API readback agree, and cleanup restores the baseline. No new persistence policy, migration or API schema.

### 3.4 Kali scalar warning diagnostic — later operator report, recorded 2026-12-05

- A–D comparisons and E–H intermediate variable/map variants all reported exit 0 with Addrspace mismatch; extra casts did not resolve the issue. Strict warning rejection remains.
- Minimal raw syscall-return probe without comparison compiled without stderr. The first live attempt with inline Python child failed at child parsing (SyntaxError) despite tracer exit 0, no records. A private temporary script child replacement was reported to match expected PASS by the operator; exact final stdout and exact HEAD were not reprinted. This is a minimal probe, not S1 producer success.
- Socket Cookie independent comparison probe was supplied but no result has been reported. No S1 source change or warning bypass. Resume at the last [field checkpoint](../../evaluation/v08-detection-resume-and-handoff.md), confirm exact local SHA and finish Cookie/S1 validation before promotion.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| BASE-001 stored sanitized sample | 9 Ground Truth, 9 Nginx, 9 Suricata HTTP; exact matching/status | Passed |
| Lab offline tests | [b5a0dc9 Lab CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47391804375), 31 tests | Passed |
| RAW/label regression | [b5a0dc9 Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47391804438), 789 test executions including all five added methods | Passed |
| Integrated pre-snapshot baseline | b5a0dc9 five workflows/eight jobs; synthetic backup/restore 10 tables, 247 rows, 21 API responses | Passed |
| Snapshot + concurrency tests | [ff618ca PG/API CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180368), 29 passed, 1 warning (six new tests) | Passed |
| ff618ca integrated quality | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180373), [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180436), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180393), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180387), PG/API above | Passed |
| Current same-Run concurrent insert test | [175312a PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261725); 30 passed, 1 warning (one added test) | Passed |
| Combined 175312a | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261693), [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261705), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261680), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261668), PG/API above | Passed (5 workflows) |
| Actual AWS/Kali Run, independent Ground Truth, Phase 16 | Separate approved field work | Not Tested |

## 5. Deliverables

- [Lab tool guide](../../../lab/tools/README.md), [WEB Export](../../../lab/tools/WEB-EXPORT.md)
- [RAW intake contract](../../evaluation/scenario-b-lab-intake-preflight.md)
- [Read snapshot helper](../../../backend/app/repositories/read_snapshot.py)
- [PostgreSQL/API integration tests](../../../backend/tests/test_ci_postgres_api_integration.py)
- [Integrated validation record](../../evaluation/v07-integrated-validation.md)

## 6. Issues & Limitations

- Historical WEB originals not inspected; synthetic exporter tests do not establish actual coverage. RAW metadata checks are not adversarial race protection or source authentication.
- OpenTelemetry pin is a verified compatibility mitigation at the tested dependency combination, not a full lockfile or permanent upstream fix.
- Read consistency is per repository invocation, not across separate HTTP calls or all repositories in one API response. Offset pagination may shift between requests.
- New concurrent insertion coverage is synthetic; exact 175312a CI passed. No throughput or general concurrency SLA is inferred.
- Development log index previously omitted these recent support activities. This dated consolidated entry and index update reconcile them without rewriting role-owner histories.

## 7. Next Steps & Dependencies

The exact 175312a candidate CI passed. Record this checkpoint separately from subsequent documentation-only commits. Continue bounded Backend performance and Frontend stability checks if useful. Actual I2/I3 Run, independent labels, isolated DB approval and Phase 16 remain gated. No main/develop or owner branch merge, actual AWS or shared DB change.

## 8. References

- [Development Log Index](../README.md)
- [Common follow-up gates](../../roles/v07-followup/README.md)
- [Field runbook](../../evaluation/scenario-b-field-runbook.md)

### Common branch synchronization

The common `develop/v0.7` advanced to [377f652](https://github.com/psalms5110/2026-fall-semester-capstone/commit/377f652193f5b033e0178191e8739c058e1b4f83) through owner PR #195 while the support work was in progress. Merge into the support candidate only; preserve both documentation histories and all owner code changes. The owner’s `ui-stability-verification.md` is an empty blob at that exact common commit despite its index entry; preserve it without inventing the owner's log. The owner README contains their reported verification summary. Combined exact-head 175312a CI subsequently passed (5/5); see section 4.
