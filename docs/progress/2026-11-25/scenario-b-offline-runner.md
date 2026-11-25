# Development Log — 2026-11-25 Scenario B Offline Runner

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Work Area | Detection / Correlation · Shared Integration |
| Status | #100 CI passed; #101 implementation Draft |
| Related PR | [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) · [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) |
| Head | `a427a4e161a8f43ab24ac5a91431155589e0da03` |

## Objective

Connect normalized JSONL reports to the existing four detectors, candidate reconstruction, Attack Path and proposed storage handoff without writing a database.

## Work Performed

- Confirmed all three #100 workflows passed. #99 remains ready for review and unmerged.
- Added scenario_b_runner.py: strict JSON input, exact reviewed membership, schema/UTC validation, deterministic detector creation time and full candidate replay. Missing relations withhold full candidate; no independent review assertion is invented.
- Added test_scenario_b_runner.py: seven synthetic tests. Uses existing graph validation rather than an absent Attack Path JSON Schema.
- Report publication stages a restricted file, refuses overwrite and emits only counts to stdout. No automatic persistence.

## Verification

2 code/test files, +306 lines. New CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. This is a separate test result from #100. [Interface and limitations](../../correlation/scenario-b-offline-runner.md).

## Next Steps

Check #101 CI, integrate producer-side report into a reviewed storage operation with explicit failure recovery, and verify actual normalized Lab inputs and external relation evidence. No real experiment, actual DB write, team branch or existing feature main change. Documents only are updated on main.
