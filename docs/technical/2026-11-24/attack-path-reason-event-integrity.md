# Attack Path Reason–Event integrity review

> **문서 통합 주석 (2026-11-25 KST):** [PR #85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/0ec1e373bdfbb322cbb9e95ea16c544dcc5f5e27/docs/progress/2026-11-24/attack-path-reason-event-integrity.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45390569052)는 성공했다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 후속 #94에서 전체 Scenario B에 적용했다.


Date: 2026-11-24. Status: proposed Backend contract hardening; DB execution pending.

## Finding
PR #84 projects only evidence-bound inferred links. The existing repository checks
Incident membership of edge Events and inferred Reasons independently, but does
not check whether the cited Reason actually references the edge Events.
Optional non-null Reasons on observed edges also bypass the Reason check.

## Proposal
Validate all non-null Reason IDs against the same Incident, then require each
edge's Event IDs to be a subset of that Reason's stored Event IDs. Null Reasons
on observed edges remain supported; inferred edges still require a Reason.
Checks run within the existing save transaction before INSERT. No schema change,
overwrite policy, automatic Path write, or provenance authentication is added.

## Verification
Add five negative cases to the existing disposable PostgreSQL/FastAPI test suite.
The existing fixture's inferred edge cites a valid subset of Reason Events and
remains the positive control. Each negative case expects a specific ValueError
and checks the previously stored graph remains unchanged. No Lab/production DB
or real evidence is used. Execution and CI are not yet verified at authoring.

Backend owner review is required before merging. This branch is independent of
PR #84 and does not merge or modify any existing Draft PR.
