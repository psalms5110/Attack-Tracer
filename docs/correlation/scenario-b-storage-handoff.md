# Scenario B Reason identity / storage handoff proposal v0.1.0

> **문서 통합 주석 (2026-11-25 KST):** [PR #93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/607b1a2361895c0739c1b3b68b8b93c837b4d369/docs/correlation/scenario-b-storage-handoff.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45414321350)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 후속 #94에서 합성 저장 공존과 충돌 rollback을 검증했다. binding 영속화 및 결합 트랜잭션 정책은 미확정이다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


Status: prototype, synthetic tests authored; CI pending. Backend review required.
No existing DB data, schema, APIs or legacy producer IDs are changed.

## Existing conflict and alternatives

correlation_reasons.reason_id is a global primary key; the reason belongs
to one Incident. correlation_reason_events references that key. A partial
Recon-Web Incident and a full Scenario B candidate may have identical
canonical correlation IDs. A second insert would violate the primary key.

| Alternative | Benefit | Cost / risk |
| --- | --- | --- |
| Replace or extend partial Incident | One incident for an evolving case | Needs update/transaction/history and authorization policy |
| Shared Reason entity or composite key | Explicit shared canonical evidence model | Schema/FK migration and repository/API changes |
| Incident-scoped storage IDs (this proposal) | Existing insert contracts, preserve partial record | Separate canonical-to-storage mapping; overlapping candidates remain visible |

The third option is a conservative, opt-in full-Scenario-B handoff preview.
It is not the team's approved lifecycle policy. Do not automatically save
or label overlapping partial/full candidates as independent attacks.

```mermaid
flowchart LR
    C["Canonical Reason A"] --> P["Existing partial Incident: A"]
    C --> M["Hash policy + full Incident ID + A"]
    M --> F["Full Incident: scoped Reason A'"]
    F --> E["Attack Path edge: A'"]
    M --> B["Separate binding: A ↔ A'"]
```

## Projection

prepare_scenario_b_storage(preview, **reviewed_inputs) regenerates the
whole producer preview through the full Attack Path builder before mapping.
For each canonical Reason ID compute corr_ + SHA-256 of the compact JSON
array [policy, incident_id, canonical_reason_id]. Remap all Incident Reasons
(including optional same-request Reason) and all non-null graph Reason IDs
consistently; never change Event, Detection, Incident or graph node/edge IDs.
Retain reason content and Event membership. Reject mapping collisions or
invalid references. Deterministic for the same validated inputs; retrying an
insert still requires an explicit DB duplicate/transaction policy.

Return three separate values:
- incident: existing Incident v0.1.0 payload using scoped storage IDs.
- attack_path: existing payload with matching scoped Reason references.
- unpersisted_reason_binding: versioned mapping, canonical/stored Reason
  consistency digests and canonical Recon-Web/new stage provenance records.
  This is not an existing Backend storage payload. Keep it and the original
  producer preview separate; legacy Recon-Web provenance storage cannot
  accept a remapped Reason without a mapping-aware contract.

verify_scenario_b_storage regenerates all three values from the original
reviewed inputs. verify_loaded_scenario_b_storage checks initial insert
readback, allowing only membership order and equivalent UTC formatting
differences for Incident; graph array order stays exact. Neither performs DB
access, verifies source authenticity or permits later lifecycle updates.
Hashes are consistency checks, not signatures.

## Verification and integration boundaries

Ten synthetic tests cover overlapping canonical Reasons, disjoint storage
IDs, existing validators/schema, exact edge/Reason membership, optional
Nginx Reason, deterministic/no mutation output, canonical bindings, readback
comparison, tampered mapping and missing review. No PostgreSQL write yet.

Next: isolated PostgreSQL transaction tests must save partial and full
records against shared Events/Detections without overwriting existing rows,
check #85's Reason membership rule, read via repository/API and check
duplicate insert/rollback. Current Incident and Attack Path save methods
use separate transactions; do not claim atomic combined storage. Binding
and new stage provenance persistence, case deduplication and promotion,
authorization, recovery and UI exposure need Backend/team review. No
production or Lab DB changes in this proposal.
