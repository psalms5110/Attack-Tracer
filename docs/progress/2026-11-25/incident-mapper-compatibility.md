# Incident mapper compatibility and validation

2026-11-25 KST / Detection & Correlation, with Telemetry / Lab review

## Baseline

#114 head `ad72f9f61cb9bced70dfb5daebffc1997f8c0297`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45635424565), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45635424705), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45635424225) all completed/success.

## Findings and implementation

The generic mapper could emit duplicate Reason IDs rejected by Backend, raise IndexError for an empty implicit Event list, accept non-schema UTC forms, and accept a supplied Detection whose Event membership lies outside the Incident. Reject these inputs before producing the contract. Validate reason containers and malformed status/severity consistently. Preserve existing optional detection list behavior: when no Detection records are supplied only IDs are mapped, not verified.

New regression tests reconstruct the synthetic full Scenario B with/without optional Nginx evidence, map canonical and storage-projected Incidents with their existing IDs, check exact equality (including Reason IDs and membership), validate JSON schema and call Backend preparation without any DB connection. Negative tests reject cross-Incident Detection membership and duplicate Reason identity. Existing producer, storage, replay, and identity derivation algorithms are unchanged. Generic auto-generated chain Reason IDs remain label-based; separate policy review required before using arbitrary chain summaries for DB persistence.

## Status and limits

Code and tests prepared for a stacked Draft PR against #114, not merged into main. New CI required; no real Lab data, shared database write, evaluation metric, team approval or progress percentage change. Mapper mapping does not authenticate evidence, replace Scenario B replay or establish attack causality. Review requested from responsible areas before integration.
