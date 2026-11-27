# v0.6 Phase 01 — Evaluation Case ID integrity

2026-11-28 KST · Detection / Evaluation · review candidate

## Observation

The direct binary evaluator and JSON report accepted any nonblank string as a case ID and compared exact strings for duplicates. The CSV adapter already rejected boundary whitespace and NUL. Consequently, JSON rows such as `case-1` and `case-1 ` could both count even though they may represent the same review opportunity. This is an input integrity risk, not evidence that prior real metrics were corrupted.

## Change

Use one `valid_case_id` predicate in the direct evaluator, JSON v1.0/v1.1 report (including excluded rows), and CSV adapter. Reject empty IDs, leading/trailing Unicode whitespace and NUL rather than silently normalizing or merging records. Other opaque IDs remain case-sensitive; internal spaces and the same ID across distinct targets remain valid. The existing exact duplicate rejection, metrics/denominator policy, report schema and provenance flag are unchanged for valid inputs. Compatibility: previously accepted malformed JSON/direct IDs are now invalid; correct the private source and review its duplicates before retrying.

## Verification

Added synthetic cross-format regression cases covering boundary whitespace, tabs, NBSP, NUL, excluded rows, both JSON schema versions, direct evaluator, CSV, case-sensitive IDs, internal spaces, cross-target reuse and aggregate equality. These tests are not real Lab labels or measured accuracy. Exact candidate CI and independent execution are pending at commit time.

Base: #161 `9c9fb353aba9e9759d75293f1bd6d9433ee86bad`; comparison with main `75a3382ca7e3db9b0001625a2a921ff3a826447d` showed ahead 69 / behind 0. No DB, Lab, Frontend, deployment, workflow, existing PR or main changes. No actual Ground Truth or team approval claim.

## CI follow-up — #162

Exact head `db45d8253b642659a64cc814459719d74cec15db`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349886) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349857) completed/success; all four jobs successful. Detection log confirms 609 + 11 + 8 tests OK and `test_case_id_integrity_across_input_formats ... ok`. No separate Quality run was observed for this head. Independent local execution, actual labels and team approval remain pending. [Interim checkpoint](../../project-status-2026-11-28.md).
