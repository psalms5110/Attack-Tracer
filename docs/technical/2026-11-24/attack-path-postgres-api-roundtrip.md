# Generated Attack Path PostgreSQL/API round trip — 2026-11-24

> **문서 통합 주석 (2026-11-25 KST):** [PR #86](https://github.com/psalms5110/2026-fall-semester-capstone/pull/86)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/5c3b4309f06196b4b9081271a15aae20b568637c/docs/progress/2026-11-24/attack-path-postgres-api-roundtrip.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45398429007)는 성공했다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 최종 head에서 PG/API 및 브라우저 CI 성공. 후속 #94/#95에서 확장했다.


Review-only integration branch. Based on PR #85 (0ec1e37), carrying the exact four
builder files from PR #84 (6463d76), and adapting the generated Incident
round-trip test of PR #78 (d2477fe) to the current main-based suite.
The prior PRs remain untouched; this is a combined preview, not a merge.

## Contract under test
- Reuse the independent synthetic IncidentPathIntegrationTests fixture:
  6 Events, 3 Detections, 2 Reasons, 1 candidate.
- Build 5 nodes and 6 edges (5 observed, 1 inferred) using reviewed synthetic
  Run and in-memory sidecar. Check exact inferred Reason and Event references.
- Persist the generated Event/Detection/Incident using existing repositories,
  verify loaded provenance, and check detail and Timeline.
- Verify Attack Path API returns 404 before explicit storage, then save the
  actual builder output and check exact repository and HTTP round-trip.
- Check that no raw locator, raw event, example IP, URL query, or review ref
  escapes via the graph. Verify reference membership and candidate status.
- Keep PR #85 negative regression cases. Guard the test against reused fixture
  identifiers; clean up only the synthetic records in the disposable CI DB,
  deleting Path before its Incident.

## Limits
CI execution pending at authoring. No real Kali/Lab evidence, shared DB, UI
rendering of the generated graph, automatic production writes, provenance
persistence/authentication or Scenario B Host/Outbound proof. The combined
branch is deliberately based on #85; #84 and #78 remain review dependencies
in substance. After those are reviewed, reconcile equivalent changes rather
than merging duplicate implementations. No manual workflow reruns requested.


## Browser extension — same PR #86
The earlier be0a5f7 revision passed all three Actions workflows, including the
disposable DB and prior browser job. This revision adds the existing #76/#79
Frontend files (excluding the overlapping ci-events-browser.mjs, already fixed
in #83), plus explicit activity type projection. It keeps the previous fixed
browser seed and regressions intact, appends a generated candidate only after
those tests, and checks the real HTTP response, 6 Timeline items, 5 observed
and 1 inferred rendered edges, Reason/Event references, explicit opt-in, and
hidden free text in Chromium. This revision has not yet run CI.

This is a combined review preview; #76/#79 and #84/#78 remain source PRs and
should not be merged twice. #80/#81/#82 Evidence changes are not included.
Do not expose these read-only development endpoints externally. UI projection
is not server-side masking or user authorization. No actual Lab or production
database is involved.
