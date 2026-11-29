# Full Scenario B PostgreSQL / FastAPI round-trip — CI review

> **문서 통합 주석 (2026-11-25 KST):** [PR #94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/bbf53f77e177250e23fa26cc6d64b526b830c183/docs/progress/2026-11-24/scenario-b-postgres-api-roundtrip.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45419645275)는 성공했다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 수정 후 Detection/Quality/PG API 세 workflow가 성공했다. #95에서 전체 브라우저를 추가 검증했다.


Status: integration test authored; execution pending at authoring.
Base: #93. Carries #85 Attack Path Reason membership fix and #86's existing
Repository/API tests, without the #86 Frontend changes. The original browser
job remains a regression job, not a full Scenario B browser test.

## Scope

The existing guarded PostgreSQL 16 service in GitHub Actions is the only
write target. The module fixture refuses a non-empty service DB and skips
outside its exact CI environment. All observations and review records are
synthetic. No actual Lab logs, service-account mapping or socket evidence.

The test generates a partial Recon-Web candidate and a full Scenario B
candidate from the same reviewed fixture (optional Nginx included). It saves
8 unique Events and 5 Detections once, then the partial Incident and Path.
Attempting to insert the unprojected full Incident must fail on the global
Reason PK and roll back all its membership rows. The projected full Incident
must coexist with the partial record: 4 scoped Reasons, 9 nodes, 11 edges
(8 observed, 3 inferred). The existing partial record must remain unchanged.

## Acceptance checks

- Count all nine involved tables before/after rejected writes; check missing
  full Incident API after the deliberate unscoped collision.
- Reject another Incident's Reason even when an Event is shared, and reject
  an unrelated Event within an otherwise valid full Incident Reason edge.
- Save real producer graph, verify Repository readback and actual FastAPI
  TestClient detail/Timeline/Attack Path, plus all five Detection records.
- Compare readback using the in-memory canonical binding and original inputs.
  No mapping/sidecar persistence or public exposure in this work.
- Reject duplicate Incident and Path inserts without changing stored records.
  Clean up only fabricated IDs proven absent before the test; verify original
  row counts. This is not a transactional combined Incident+Path save test:
  those methods still run in separate transactions.

## CI and remaining work

Use the existing ephemeral-postgres-api workflow, extend its Python import
path and triggers to include Detection modules/tests. No manual workflow
dispatch; existing unit, quality, PG/API and browser regressions remain.
Full Scenario B browser rendering, lifecycle/deduplication, combined save
atomicity, binding persistence, raw Evidence access controls (#82) and
real Lab evidence are separate work. Reconcile #85/#86 overlap before merge.
No DB schema changes; no production/teammate DB access.


## CI finding and corrective commit (2026-11-24)

Original run [45416455086](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45416455086):
17 passed, 1 failed in the PostgreSQL job; browser job skipped.
The full candidate reached successful Incident/Path storage and repository/API
readback before the Timeline order assertion failed. The API sorted UTC
timestamp strings lexically; the whole-second Suricata observation was ordered
after the later fractional-second Nginx observation. Corrected the API to
sort parsed timezone-aware datetime values and then Event ID, retaining the
original response timestamps. Invalid stored timestamps return an integrity
error. Added mixed precision and invalid timestamp regressions to test_api.py.
Corrected the older Recon-Web integration assertion to compare parsed times,
not lexical strings. The full Scenario B chronological expectation is unchanged.
New CI results pending at corrective commit; later checks in the originally
failed test (Detection detail, duplicate saves and final row counts) are not
yet verified by the original run. No production DB access or schema change.
