# v0.7 — isolated integration validation candidate

2026-12-03 KST. Historical integration-candidate record. Final functional merge completed on 2026-12-07; field approval remains separate. See the final checkpoint below.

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

## Exact combined verification — 2026-12-03 KST

PR #194 head `de5f280d05d602210982e0a2dcbd90bed9c21647`: four workflows / seven jobs completed successfully. Verified run and job logs:

- [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127368890): 771 unit tests, 11 and 8 Backend contract tests; bounded synthetic benchmark step succeeded.
- [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127369461): Backend 77 passed / 1 warning; Frontend unit, lint and build succeeded.
- [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127368862): 23 DB tests passed / 1 warning; performance job succeeded; same-process/direct-child synthetic mapping, tamper, partial rejection, late SQL rollback, commit/readback and Chromium passed. Backup/restore guard 6 tests passed; 10 tables, 247 rows and 21 API responses matched.
- [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127369227): actual Compose synthetic DB/API/SPA, chart drill-down, Reason-specific Event links, back navigation, invalid membership/retry, keyboard zoom/selection/reset, 60/120 graph and oversized fallback, metadata gate passed.

Combined CI is verified for de5f280 only. Subsequent Lab intake regression and documentation changes require new exact-head CI. No field collector, actual Run, real evidence, independent Ground Truth, production authorization or team release approval established. Common develop remains 614acd1 at check time.

## Lab intake regression verification — 2026-12-03 KST

Exact `01a0868ff6b565a3dd919054f288fdcd927ec79c` passed [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130492705), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130492780), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130492829), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130493059). Detection job log confirms all four added Lab tests passed and 775 tests ran (7.717s), plus 11 and 8 Backend contract tests. No intake runtime change. The subsequent user guide documentation update does not alter runtime or tests, but any new head's CI is distinct. No actual Lab inspection or rehearsal.

## 2026-12-04 — offline DET-002 / HTTP correlation identity hardening

Exact cf0f1a0 CI 4/4 success (Detection 47135546509, Quality 47135546452, PG/API 47135546467, Local Demo 47135546621). Code review identified inconsistent identifier validation in DET-002 versus DET-003/004, and per-source-only duplicate checks in HTTP correlation. Apply shared UTF-8/NUL/trimmed text validation to matching Event IDs and correlation Event/Detection references; reject cross-source Event ID overlap even without detections and cross-source eligible DET-002 detection ID overlap. Reject non-object inputs with fixed ValueError; range-check integer window before float finite check. Preserve valid identifier hash, rule/version, HTTP match criteria and ambiguity policy. Seven new regression methods (2 DET-002, 5 correlation); new exact-head CI pending. No kernel producer, AWS, shared DB, or actual field change.

## 2026-12-05 KST — Lab offline checks and dependency compatibility regression

Exact 9b83303 passed five workflows; Lab run 47380126517 explicitly matched 9/9/9 sanitized BASE-001 rows and passed 15 tests. Exact 26a2fd8 Lab run 47388014643 passed 31 tests including restored WEB exporter synthetic regressions; Detection 47388014758 passed. Quality 47388014787, PG/API 47388015025 and Local Demo 47388014741 failed with TypeError in FastAPI telemetry _logs.get_logger (positional argument signature); frontend job succeeded, PG Chromium skipped. Successful and failed Quality installation logs show identical FastAPI 0.165.1 and Starlette 1.10.0 but OpenTelemetry API 1.45.3 vs 1.46.0 respectively. Pin the last known CI-working OpenTelemetry API 1.45.3 in shared Backend requirements for pip and Compose. This is a targeted compatibility mitigation, not yet confirmed by new exact-head CI or proof of the upstream root cause; no API/runtime source, telemetry setting, AWS or team DB changes. Do not claim a full integration pass until new CI succeeds. Revisit dependency compatibility before future upgrades.

## 2026-12-05 — Backend per-repository read snapshot support candidate

Phase 15 identified READ COMMITTED count/page and relationship snapshot mismatch. Introduce scoped read-only REPEATABLE READ transaction for multi-statement Event list/Timeline batch, Detection detail/page and Incident detail/page. Existing SQL order, filters, write transactions, single-statement reads, engine defaults and API contracts unchanged. This is per repository invocation, not a transaction across separate repositories or HTTP requests; OFFSET pagination can still shift between requests. Six disposable PostgreSQL regression cases: commit a new row between count/page for each resource; commit membership between parent and link query for Detection/Incident; verify read-only/isolation and same physical pooled connection restoration. Interleaving uses the SQLAlchemy event hook and a separate writer connection, no sleep. Exact CI pending. No actual Run/Phase 16, shared DB or AWS changes.

## 2026-12-05 — snapshot verification and atomic concurrent insertion regression

Exact ff618ca passed all five workflows (PG/API 47529180368: 29 passed, one warning; six new snapshot cases). Add one bounded two-writer same-Run regression with precommit all-table read visibility, single winner/23505 loser, complete exact counts and existing row preservation, replay/API readback and cleanup. Existing late rollback tests retained; no persistence implementation change. New exact CI pending. Consolidated [development log](../progress/2026-12-05/shared-lab-backend-stabilization.md) and index record the work, provenance and limitations.

## 2026-12-05 — verified common synchronization and concurrent persistence checkpoint

Exact 175312a9062cd66737770dd19063249d07399e6e includes owner PR #195 common 377f652 via a two-parent merge. Recursive tree comparison found zero mismatches outside explicitly reconciled Markdown. Exact CI [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261693), [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261705), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261680), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261668), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261725) passed; PG/API test log 30 passed, 1 warning. Actual phase 16 remains gated. Historical b6888da CI 4/4, 782 Detection test executions plus 11 and 8 contract tests verified; see dated PROGRESS records. These notes supersede earlier pending statements only for named exact commits. No runtime change in documentation reconciliation.

## 2026-12-05 — bounded concurrent performance extension

Retain existing 1/8/32 synthetic mapping benchmark, append two 512-Event single-row transaction workloads (1/4 workers) and three fixed 64-request ASGI workloads (1/4/8 workers). Compare full new rows, all pre-existing rows, stable baseline responses and read-only snapshots. See [technical record](../technical/2026-12-05/backend-concurrent-workload.md) and dated PROGRESS. Not a bulk insert implementation, live workload or SLA. Exact new CI pending; no runtime API/schema or actual DB changes.

## 2026-12-06 — performance checkpoint and scalar query boundary

Exact 6c73288 all five workflows passed, PG/API https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803257 includes successful PERF_CONCURRENT: 1024 writes, 192 reads, zero errors, existing rows/response/read-only checks true. Actual results in [technical record](../technical/2026-12-05/backend-concurrent-workload.md). New API list duplicate known scalar query keys reject 422 before repository reads; legitimate single keys and unknown keys retain behavior. Two new regression methods, exact CI pending. No general auth or public deployment claim, no Phase 16. [PROGRESS](../progress/2026-12-06/shared-backend-api-boundary-review.md).

## 2026-12-06 — exact-head CI and separate local FD checkpoint

Exact `5b969e058ca8ce7669f9ec13e30c2db35ee7096a` (PR #194) workflow status queried: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195021), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195018), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195052), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195022), [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195012) all completed/success. This resolves the prior exact-CI pending statement for that head, not a new execution or a fresh inspection of every job log. The local FD fix `1cd15d5` passed limited live validation by operator report and is not included in this remote CI evidence. TCP Connect live, same-child, coordinated, actual field Run, independent labels and team approval remain pending. [Current project checkpoint](../history/project-status-2026-12-06.md).

## 2026-12-06 — local Witness complete; Detection merged

Kali 제한 로컬 Witness 9/9 및 Detection 777/777 PASS(작업자 보고, `4f71b93`); #198 `96b9b72` CI 3/3 성공 및 Detection 병합 `9d0a712`. #199 통합 후보 반영/신규 CI 대기. 실제 동일 Run, 독립 Ground Truth, DB/UI 인수, 운영 배포는 미검증.

[FD 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-fd-lifecycle-live-validation.md) · [TCP/Same-child/Coordinated 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-tcp-same-child-coordinated-live-validation.md). #199 base `5b969e0` already contains old Detection `99390ec`; only six new files, +404/-12. New integrated candidate validation is required. Previous sections are historical evidence only.

## 2026-12-07 — submission candidate scope

#200 `eb1bc06a9a39cda775bd95cafcaca2ef7877cc3e` passed 797 local regression tests (operator report), all three exact-head CI workflows and four committed AWS fixed-child stages on stock bpftrace. Merged into this candidate at `14ea99ee5a2846f99d7e80f14a470cc6f9669967` with identical tree. See [AWS evidence](../technical/2026-12-07/aws-witness-child-launch-validation.md). Host Tailscale outbound benign HTTP 200 and HTTP/Flow same-ID matched; direct container/ens5 capture and NAT remain unverified. [Submission checkpoint](../history/project-status-2026-12-07.md) distinguishes actual component diagnostics from synthetic E2E. Actual complete same-Run, independent labels and real DB/UI are deferred, not passed; team approval and final candidate CI remain necessary. Do not merge overlapping historical drafts separately.

## 2026-12-07 — final integration result

PR #194 exact head `74615df5fdca87e5df9eaf2751c20c9148b25e22`: Detection [47677197253](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197253), Quality [47677197252](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197252), Lab [47677197174](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197174), Demo [47677197214](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197214), PG/API [47677197165](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197165) — 5/5 success. Merged into develop at `7e5d9242389e04edf34c9c31406002fdd8f83dc1`.

PR #183 exact head CI 5/5: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013008), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013089), [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013106), [Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013122), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013140). Final main `439b98b817060e458ae657dfc4bacb0cca9466a0` has the same tree as the validated candidate. Local Demo result match was reported by the operator. No additional field Run, independent accuracy measurement or production deployment is claimed. See [final integration record](../progress/2026-12-07/final-witness-and-integration.md).
