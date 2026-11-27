# Stabilization Phase 07-A — Direct-child mapping integration

2026-11-27 KST. Actual Lab phase 08 paused because operator cannot currently use Kali. Parent #146 `ca57df0248fc0ca60f97e82381cf07473ecd8ba0` documents #145 CI success; no production code change since validated `3717faf`. This is a CI-only extension, no real evidence acquisition or new mapping behavior.

## 1. Architecture and acceptance

```mermaid
flowchart LR
  P[Parent shell exec] -->|Independent creation witness| C[Direct child exec]
  C --> S[Child socket and connect]
  S --> N[Reviewed synthetic SNAT tuple]
  N --> F[Suricata Flow]
  P --> D[DET-003]
  F --> O[DET-004]
  D --> R[Host outbound reason]
  O --> R
  R --> I[Incident candidate]
  I --> B[PostgreSQL and browser]
```

Use existing synthetic direct-child fixture and separate namespace, preserve the validated same-process test unchanged in intent. Actual child is a synthetic curl exec; only parent shell matches DET-003. Both normalized exec Events stored, only parent participates in the seven-event Incident. Require exact parent/child/connect serials in the test fixture and exact parent/Flow reason anchors. These are fixture values, not a generalized claim of real process causation.

$$
E_{parent}\in I,\qquad E_{child}\notin I,\qquad
R_{host,outbound}=[E_{parent},E_{flow}]
$$

Both cases retain four Detections, three Reasons, exact observed/inferred Attack Path anchors and null confidence. Browser renders the same persisted candidate through live loopback FastAPI, no mocked API. Additional privacy regression checks creation witness references/serial fields and child executable display, not a comprehensive privacy proof.

| Stage | Events | Detections | Incidents |
| --- | ---: | ---: | ---: |
| Prior browser fixtures | 41 | 12 | 4 |
| After verified same-process fixture | 49 | 16 | 5 |
| After direct-child fixture (expected) | 58 | 20 | 6 |

The child fixture appends nine normalized Events and four Detections. Incident membership remains seven Events, four Detections, three Reasons. No collision with prior fixture IDs. Preserve exact previous table row multisets.

## 2. Negative tests

Reuse the same CLI and real PostgreSQL test path from Phase 07: partial candidate, altered approval/process/flow/result/RAW, wrong DB, missing confirmation, actual late duplicate binding SQL error and exact ten-table rollback, explicit successful insert/readback and duplicate rejection. In child mode additionally mutate creation reference, remove lineage file, and attempt mode downgrade after removing lineage while retaining approved child preview/result. Each must fail before insert; row snapshots unchanged. Restore test fixture bytes only; no editing of real reviewed evidence. Both modes use separate private browser expectation files, guarded CI-only database, no automatic production retry.

## 3. Scope

No new production code, SQL migration, API or UI behavior, collection, team DB or main changes. New CI pending. Same-process baseline #145 already verified, direct-child end-to-end success requires new CI. Actual independent witnesses, clock calibration, full real Scenario B and broader operational security remain pending. Do not mistake synthetic lineage for measured lineage.

## CI follow-up

#147 exact head `7407f11`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969102) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969073) completed/success; both new direct-child integration and browser steps successful. Detection-only workflow not executed at this test-only head. No actual Lab acquisition.
