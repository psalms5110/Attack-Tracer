# Scenario B browser round-trip — integration review

> **문서 통합 주석 (2026-11-25 KST):** [PR #95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6444614f31a077df3517b180c6f01eb20555459e/docs/progress/2026-11-25/scenario-b-browser-roundtrip.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638459)는 성공했다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 수정 후 Full Scenario B seed 및 Chromium 단계까지 성공했다.


Status: authored; CI execution pending. Base: #94 at bbf53f7 (all three CI
workflows passed). Reuse the exact #86 Frontend local detail / Attack Path
implementation and browser regressions, without replacing #94's corrected
Backend Timeline or database tests. This is a synthetic, read-only UI check,
not a real Lab replay or a new interactive graph canvas.

## Test sequence

1. Existing fixed browser seed and Mock / local API regressions.
2. Existing #86 generated Recon-Web seed and Chromium regression.
3. Check the disposable service has 31 Events, 5 Detections, 2 Incidents,
   3 Reasons, 2 Paths. Verify shared Event/Detection records and the partial
   candidate/graph against the producer. Generate full Scenario B from the
   same synthetic Run, append only 2 new Events, 2 new Detections and a full
   Incident with 4 scoped Reasons and 9 nodes / 11 edges. No overwrite.
4. Check totals 33 / 7 / 3 / 7 / 3, preserve partial candidate/graph.
5. Fresh Chromium page: opt into local results, select full candidate,
   verify 8 Events, 5 Detections, 4 Reasons, candidate status and unscored
   confidence. Check Timeline order including Suricata before the 0.2-second
   later Nginx observation, and exact rendered timestamp attributes.
6. Request Attack Path only after tab selection. Verify actual API graph:
   8 observed and 3 inferred edges; shared Web/Host anchors and Reason/Event
   membership. Check UI edge rows and references. Navigate to the partial
   candidate and reject stale full references. No raw Evidence requests,
   non-GET API calls, private labels or page errors.

## Boundaries

Existing UI remains an opt-in local API relationship list. It does not show
raw entity labels or arbitrary free-text relations, does not render a graph
canvas, and does not link references to real Event/Evidence detail. Mock
views remain separate. Counts refer to synthetic test records, not distinct
attacks. No backend schema, lifecycle policy, provenance persistence, real
Lab or shared database changes. #82 raw Evidence protection is not included.
The copied #86 implementation and tests must be reconciled at merge review.
No manual CI dispatch; use the existing disposable workflow.

## Initial CI finding and correction

Run 45422000461 passed the disposable DB/API job and all fixed/Recon-Web
browser regressions, then failed at the shared Detection equality check
before appending the full candidate. The producer uses six fractional UTC
digits; the Repository omits zero fractions on readback. Normalize the
expected detected_at to the Repository representation and retain exact
comparison of all other fields. Future mismatch diagnostics show only field
names. This is a targeted correction based on source inspection; the log
itself did not identify the differing field. Full browser CI remains pending.
