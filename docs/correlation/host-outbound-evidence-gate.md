# Host → Outbound Correlation — process/socket evidence gate v0.1.0

> **문서 통합 주석 (2026-11-25 KST):** [PR #90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90]()의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/4950dc70e8cebb6f92a3fc280273996bd64bf7c0/docs/correlation/host-outbound-evidence-gate.md]()를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45409388957]()는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 소켓과 Flow 대응의 실제 근거는 미검증이다. [최신 검증 기준선](../project-status-2026-11-25.md]().


Status: prototype and synthetic tests written; CI pending. Combined preview
based on #89, with the exact DET-004 files from #88. No actual socket or
process lineage collection, real Lab proof, Incident construction or DB writes.

```mermaid
flowchart TD
    H["DET-003 · Host process execution"] --> G["Reviewed evidence gate"]
    F["DET-004 · Outbound Flow"] --> G
    S["Process → socket → Flow review"] --> G
    R["Verified Run + Event snapshots"] --> G
    G --> V{"Replay / observed order / unique Flow"}
    V -->|Pass| C["Inferred Host → Outbound candidate"]
    V -->|Missing or ambiguous| N["No link"]
    V -->|Invalid| E["Reject input"]
    C --> L["Not proof of connection success or exfiltration"]
```

## Review contract

Use the existing verified_run manifest and full reviewed Event set,
DET-003 ServiceIdentity and DET-004 ReviewedOutboundEndpoint. Supply all
competing reviewed_links. Each contains run_id, host_event_id,
outbound_event_id, review_ref, host_event_sha256, outbound_event_sha256,
process_socket_mapping_checked and socket_flow_mapping_checked (true).
Use event_fingerprint() from web_host.py for both snapshots.

A private external review must verify process identity (including lifetime,
PID reuse and namespace), socket identity/ownership or verified descendant
lineage, observed local/remote tuple, protocol, sensor orientation, NAT
mapping where relevant, clock alignment and actual Run membership. A UID,
a nearby timestamp, or a matching IP alone is not enough. This function
does not gather or independently authenticate those records. Never create
a review merely because the desired association would make the chain complete.

## Decision

Replay both rules exactly using the supplied reviewed policies. Require
unique Event and Detection references, matching snapshot hashes, and a
one-to-one reviewed pair. Reject ambiguous reviewed links even if one is
outside the time window. Also withhold a relation when multiple eligible
Events in the reviewed Run represent the same source partition/Flow ID
(including numeric-string representations), even without another Detection.
Require strict positive observed time difference at most 60 seconds
(configurable up to 3600; tentative policy). Flow report time may differ
from connection start, so this is not evidence that a process opened a
connection. Missing review or Run returns no candidates; invalid evidence
is rejected. All checks depend on supplied inputs and their completeness.

Output is candidate_host_precedes_outbound, inferred, referenced Event and
Detection IDs, safe matching criteria and limitations. No review ref,
fingerprint, socket or process identity, IP or raw log is copied to output.
No generic C2/exfiltration assessment, severity escalation or Incident
creation. Normal traffic may still satisfy the endpoint rule.

## Validation and integration

12 synthetic tests cover positive output, absent/invalid review, snapshot
changes, incomplete inputs, detector replay, wrong policies, time,
competing links, duplicate Flow observations, invalid config, determinism.
Current branch carries #88 unchanged so the full suite exercises all four
rules and both new gates together. #89 is a review dependency, and #88
must not be merged twice. Existing Recon-Web integration is unchanged.
Next: revalidate the same shared Host and Web anchors before constructing a
full Scenario B candidate; preserve separate reasons and unpersisted
provenance. Real auditd mapping and socket evidence remain prerequisites.

## 2026-11-26 private audit evidence follow-up

[Phase 1](../progress/2026-11-26/scenario-b-audit-socket-evidence.md]() adds private native audit execution/socket/connect observations and tentative same-export PID/FD pairs. The existing review contract remains unchanged; tentative pairs do not establish ownership or justify review flags. Actual phase 1 inspection and independent full mapping remain pending.

Phase 2 [same-process witness comparison](../progress/2026-11-26/scenario-b-process-socket-mapping.md]() validates consistency of supplied operation-time identities and socket cookies bound to a private audit export. It does not collect or authenticate witnesses, establish ownership or emit review flags. Descendant and NAT/Flow mapping remain separate.

Phase 3 [Socket–Flow witness comparison](../progress/2026-11-26/scenario-b-socket-flow-mapping.md]() replays phase 2 and compares supplied socket and optional source NAT observations against original EVE Flow records. No actual capture, ownership authentication or automatic reviewed link; current gate unchanged.

Phase 4 [opt-in RAW mapping review bridge](../progress/2026-11-26/scenario-b-mapping-review-bridge.md]() regenerates mapping and Event snapshots and validates separately supplied independent review/approval before calling this existing gate and Workflow. The legacy paths remain unchanged and do not automatically enforce the opt-in contract. No automatic review or evidence authentication.

Phase 5 [direct-child witness comparison](../progress/2026-11-26/scenario-b-child-flow-mapping.md]() optionally binds a parent execution to its independently witnessed direct child that owns the socket. No inferred PPID lineage, inherited descriptor, automatic review or actual collector. Previous same-process mode unchanged.

Phase 6a [collector capability inventory](../progress/2026-11-26/scenario-b-witness-collector-preflight.md]() provides unprivileged read-only feasibility checks and a proposed bounded collection plan. It does not attach instrumentation or generate any witness.

2026-11-27 [Mapping-aware persistence](../progress/2026-11-27/scenario-b-mapping-persistence.md]() adds opt-in pre-insert/readback original evidence replay. Mapping wrapper is retained externally; no mapping-specific DB provenance or global enforcement of the new path.

2026-11-27 [Clock consistency](../progress/2026-11-27/scenario-b-clock-consistency.md]() withholds mapping candidates when supplied same-boot UTC/monotonic elapsed-time envelopes disagree. Provisional tolerance, no clock calibration or authentication claim; independent cross-sensor alignment remains required.

2026-11-27 [Audit socket evidence classification](../progress/2026-11-27/scenario-b-audit-parser-stabilization.md]() adds aggregate incomplete-group diagnosis while retaining strict rejection by all mapping paths. Failed connects with complete evidence compete but cannot generate a tentative pair. No inferred destination or capture completeness assertion.

2026-11-27 [Private Mapping Workflow CLI](../progress/2026-11-27/scenario-b-mapping-workflow-cli.md]() connects existing strict modules with private fixed outputs and explicit isolated DB handoff. No automatic review or witness generation; no global enforcement.

2026-11-27 [Mapping integration regression](../progress/2026-11-27/scenario-b-mapping-integration-regression.md]() adds CI-only synthetic same-process SNAT mapping CLI, actual isolated DB rollback/insert/readback and same browser candidate privacy assertions. Pending new CI, not real capture or global security audit.

2026-11-27 [Direct-child integration](../progress/2026-11-27/scenario-b-direct-child-integration.md]() extends the CI-only mapping CLI DB/browser regression to parent anchor/child connector and lineage rejection. Pending new CI; no actual witness or global security claim.
