# v0.7 — isolated integration validation candidate

2026-12-03 KST. Team review candidate; not a release, shared branch merge or field approval.

## Exact inputs

| Input | Exact SHA | Independent result |
| --- | --- | --- |
| Common develop | `614acd1a5d12e1306235b66a81c5b46ae0a814a1` | 4 workflows passed |
| Detection #184 | `99390ecb22398bcf765a93a1f20ae56a142ceb95` | 3 workflows passed (47123785792, 47123785543, 47123785594) |
| Backup #187 | `d7726a9eb1bb45c322741f559e46b698bbfccb84` | 3 workflows passed |
| Frontend #188 | `2af1d6596533271ad1770d43cdb4b06614309c9f` | 3 workflows passed |
| Readiness #193 | `4e9994b0c278a9f2b5ffe5cb5e13c80f88ca892b` | documentation only; no separate workflow found |

See [final readiness](v07-final-readiness-20261203.md) for individual workflow links and role records. #184's latest checkpoint CI has since succeeded. No claim about live S1.

## Integration method and scope

Created four ordered two-parent merge commits on a separate candidate based on common develop. Detection/backup/frontend diffs were checked against common ancestor 1c32c6b; readiness diff against 614acd1. For each exact file path, previous blob and mode had to match the candidate base, and additions/modifications could not overlap another input. No deleted/renamed file, manual conflict resolution or semantic change was needed.

| Parent integrated | Resulting commit | Input changed paths |
| --- | --- | ---: |
| #184 | `94ba2c3c25c7a24cdb14d9759da7c609a3b092d0` | 54 |
| #187 | `3e04a6bfef7a0740d0fa3fa2b8c4ec67faebc591` | 4 |
| #188 | `018aa912a92b227e50694f342d526490f0175e7a` | 6 |
| #193 | `0b734517aefcd537cc77fe89fd0274f7d7c4fd2a` | 4 |

After the four merges, independently compared the entire recursive leaf tree to the expected composition: 628 leaf entries, 68 changed paths and zero unexpected blob/mode/type differences. This checks file composition only, not execution. Subsequent documentation commit updates root README and this record, leaving runtime code unchanged. Source and common refs remain untouched. Original draft PRs remain open; avoid merging them separately after an approved combined merge.

## Required exact-head CI

- Detection unit/contract suites, including synthetic witness, mapping, evaluation, storage boundary.
- Frontend/backend quality checks (unit, lint, build).
- Ephemeral PostgreSQL/API integration, performance and Chromium, including restored DB comparison.
- Disposable Local Demo, including Reason navigation, invalid membership/retry, keyboard selection and graph fallback.
- CI status and actual result logs must be recorded against the final candidate SHA. Independent earlier success is not combined success. Do not treat absent or skipped checks as passed.

## Decision boundaries

Review candidate only. The S1 warning diagnosis remains on exact Kali 7098088, with A–D minimal test not yet executed. No source changes to the producer in this documentation commit. Lab coverage, same Run RAW evidence, independent labels, actual database/UI handoff, local cross-OS rehearsal and final release approval remain pending. No real log ingestion, AWS changes, public exposure, team/shared DB or main/develop update performed. If field gates remain blocked, use the explicitly synthetic Local Demo and report limited field results separately, subject to team agreement.
