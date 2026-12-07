# Full Scenario B Incident Reconstruction — integration preview v0.1.0

> **문서 통합 주석 (2026-11-25 KST):** [PR #91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/cb629abaf26a1c0b650ea9b577818902f4bc446e/docs/correlation/scenario-b-incident-reconstruction.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45411250748)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 후속 #92–95에서 합성 Path·저장 인계·DB/API·브라우저 검증을 진행했다. 실제 원본 입력부터의 전체 검증은 남아 있다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


Status: synthetic prototype, tests authored; CI pending at authoring.
Based on #90 (and its #89/#87 dependencies plus the unchanged #88 files).

```mermaid
flowchart LR
    R["DET-001 · Recon"] --> RW["Recon → Web"]
    W["DET-002 · Web"] --> RW
    W --> WH["Web → Host"]
    H["DET-003 · Host"] --> WH
    H --> HO["Host → Outbound"]
    O["DET-004 · Outbound"] --> HO
    RW --> J["Shared Web / Host IDs + full Run replay"]
    WH --> J
    HO --> J
    J -->|Unique complete chain| I["Incident Candidate"]
    J -->|Incomplete or ambiguous| N["No full candidate"]
    I --> P["Separate unpersisted provenance"]
```

## Inputs and composition

Use a reviewed Run manifest and complete normalized Events / Detection results,
reviewed ServiceIdentity and ReviewedOutboundEndpoint, and both sets of private
reviewed_links. Default DET-001 policy (4 ports / 60 s) only; custom DET-001
outputs are not supported by this preview. Replay all four rules against the
entire supplied Run to reject omitted or altered supported detections. Reject
cross-Run Detection references; unrelated observations outside the reviewed Run
are not joined. The manifest's completeness and external evidence authenticity
remain caller responsibilities. Review assertions are not cryptographic proof.

Require exactly one regenerated candidate of each stage, with exact shared
Web Event/Detection IDs and Host Event/Detection IDs. This conservative
single-chain-per-Run policy is proposed, not calibrated. Missing or ambiguous
stage or mismatching anchor returns None; malformed evidence raises an error.
No partial chain is promoted. Existing independent Recon-Web candidate behavior
remains available and unchanged. Optional same-request Nginx observation is
validated by reconstruct_recon_web_incident, not required for the four stages.

| Synthetic case | Events | Detections | Reasons |
| --- | ---: | ---: | ---: |
| Four stages, no Nginx pair | 7 | 4 | 3 |
| Four stages + Nginx/Suricata HTTP pair | 8 | 5 | 4 |

Incident follows the existing v0.1.0 contract. Members are unique, Events
ordered by observed UTC time, status candidate, severity/confidence null.
No automatic upgrade, replacement, storage or attack-success claim.

## Provenance and integration boundary

The Recon-Web sidecar is regenerated against the new Incident ID using the
existing validator. Web-Host and Host-Outbound are separate preview-only
records, containing safe regenerated candidate metadata and consistency hashes
bound to the new Incident and corresponding Backend Reason. They are NOT
accepted by the existing Recon-Web-only persistence adapter. Optional HTTP
pair retains existing three-field Reason; no new HTTP sidecar. No raw evidence,
external review references or Event snapshot hashes are copied into output.
verify_scenario_b_preview replays the whole producer result from reviewed inputs;
it is not a DB round-trip validator or evidence authentication.

Existing Backend Reason IDs are globally keyed. This preview reuses the original
Reason IDs, so do not save a full candidate alongside a partial Incident that
already owns those Reasons. Team must agree on replacement/identity/transaction
policy before DB integration. No schema changes or DB writes here.

## Validation and next steps

12 synthetic tests include complete candidate, optional HTTP pair, missing
and mismatched anchors, omitted/tampered detections, cross-run references,
snapshot change, time/ambiguity, provenance replay, deterministic output and
out-of-scope records. Validate Incident JSON Schema and existing Backend
shape validator; this is not PostgreSQL integration or real Lab verification.
Next: Attack Path builder for new relations, storage policy, disposable DB/API
and browser round-trip, and independent auditd/process/socket evidence.
