# Full Scenario B Attack Path — integration preview v0.1.0

> **문서 통합 주석 (2026-11-25 KST):** [PR #92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/0d77b65b459fc26ceb9ef02ebb2e205ecbf0384c/docs/correlation/scenario-b-attack-path.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45411790219)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 후속 #93–95의 합성 저장 인계 및 DB/API/Chromium 검증과 구분한다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


Status: prototype and synthetic tests authored; CI pending. Based on #91.
The original builder/test/docs are carried unchanged from #84/#86 to avoid
changing the already tested Recon-Web path. No DB or UI integration here.

## Evidence projection

```mermaid
flowchart LR
    R["Recon Flow group"] -. "inferred · Reason 1" .-> W["Suricata HTTP"]
    W -. "inferred · Reason 2" .-> H["Host execution"]
    H -. "inferred · Reason 3" .-> O["Outbound Flow"]
    S["Observed Host"] -->|"recorded_host_execution"| H
    I["Observed source IP"] --> O
    O --> D["Observed destination IP"]
```

The diagram is schematic: actual network source/destination edges are
retained from the original builder for Recon and Web as well. A Host node
is not automatically identified with a network IP node. No socket or
process ownership edge is invented; the external review establishes the
inferred relation, not an observed causal connection.

## Input and validation

Pass the full producer preview and the same reviewed inputs used by
reconstruct_scenario_b(). Re-run verify_scenario_b_preview() before any
projection; reject stale or changed Reason, stage record, Event, policy,
Run or incomplete chain. Reuse build_attack_path() with the Recon-Web
record and reviewed Run; identify the exact Web and Outbound activity
nodes using their observed Event edges. Append one anonymized Host node,
one execution activity and the observed Host execution edge. Add the
two inferred edges with the exact supporting Reason/Event IDs; retain the
existing Recon-Web inferred edge. Validate membership and unique graph IDs.
For incomplete evidence use the independent original partial builder, not
this full-path function. No inference from timestamps alone.

| Synthetic fixture | Nodes | Observed edges | Inferred edges |
| --- | ---: | ---: | ---: |
| Four stages | 8 | 7 | 3 |
| Four stages + Nginx observation | 9 | 8 | 3 |

Counts are fixture-specific. Nginx remains an independent observation;
its optional same-request Reason does not produce a fourth inferred edge.
The labels are fixed safe categories, not raw values. Incident-local IDs
are deterministic but not stable entity identities across graph changes.

## Integration and limitations

Same Backend payload shape: incident_id, nodes, edges. Tests call the
existing repository shape validator and check exact Reason membership.
The existing Frontend projection discards raw labels/relation text; this
does not by itself implement a visual node graph in the browser. The
full Scenario B DB/API/UI round-trip is still unverified. Do not save
alongside partial Incidents sharing globally keyed Reasons until storage
policy is agreed. No schema, DB, existing PR or Lab changes. No proof
of source authenticity, successful compromise, socket ownership or
exfiltration. Keep #84/#86 dependency overlap in mind at merge review.

Ten synthetic test methods cover graph contract, chain continuity, observed
Host projection, optional Nginx, missing review, tampered preview/evidence,
safe output, deterministic order and missing members/Run. The earlier
Recon-Web regression tests remain unchanged.
