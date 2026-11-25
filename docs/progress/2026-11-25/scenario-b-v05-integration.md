# Scenario B v0.5 integration candidate

2026-11-25 KST / team review proposal

## Goal

Evaluate the latest main and the complete Scenario B evaluation stack together without modifying main or closing prior PRs.

## Verified inputs

- main: `3d7b2fee63600b8c922dcfd960bd5a6f0f25701a`.
- #113 head: `fcbc8c73df60603602f3cc200cabdbdfc2501c72`.
- Common ancestor: `b35dc85409161372fcbbb4738b92d4b18f8a8c4f`.
- #113 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832) and [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949): completed/success.

## Integration

- #113 had 75 changed feature paths; main had 24 changed paths since the common ancestor, including `incident_contract_mapper.py` and its tests. No overlapping paths were found in the two compare results.
- Created merge commit `c81d8d6ec105ac673586121027b64dc518c51030` with main and #113 as parents. Its tree starts from #113 and restores all 24 changed main paths by existing blob SHA.
- Compared the merge commit against both parents: 75 and 24 paths respectively; file status and addition/deletion statistics match the expected comparisons. This is a structural check, not a semantic compatibility test.

## Acceptance gates

- New-head Detection/Contract, Quality and disposable PostgreSQL/API/Chromium workflows must succeed, including the new mapper tests where discovered by CI.
- Review mapper and Scenario B storage handoff contract compatibility; no automatic semantic equivalence claim.
- Team review and approval before feature merge, superseding or closing any PR.
- Actual reviewed Lab Run, independent labels, measured evaluation and shared database migration remain pending. No private input or credentials committed. No progress percentage change.
