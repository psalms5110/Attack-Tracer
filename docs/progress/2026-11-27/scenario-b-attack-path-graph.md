# Phase 07-G — stored Attack Path graph review candidate

2026-11-27 KST. Frontend owner review proposal. Existing API adapter, contract, DB, Detection and list are unchanged. Graph derives only from validated safe projection, not raw labels, stage names, free-text relation, or inferred chronological ordering. No library or package change.

```mermaid
flowchart TD
  A[Selected Incident] --> B[Existing GET Attack Path]
  B --> C{Existing validation}
  C -->|Missing or invalid| D[Existing empty/error/retry]
  C -->|Safe projected graph| E[Existing complete relationship list]
  C -->|Safe projected graph| F{Graph preview limits}
  F -->|Within bounds| G[Deterministic circular SVG layout]
  F -->|Exceeded| H[Explain list-only fallback]
  G --> I[Node / edge selection and zoom / scroll]
  I --> J[Only existing reference IDs and evidence kind]
```

## Layout and controls

For n sorted node IDs, number i begins at 0; radius R=max(145,24n), canvas side S=2R+200. Position is purely a stable presentation choice:

$$
\theta_i=-\pi/2+2\pi i/n,\quad
(x_i,y_i)=(S/2+R\cos\theta_i,S/2+R\sin\theta_i).
$$

Single node is centered. Preserve isolated vertices, directions, parallel/reverse edges and self loops. Quadratic paths for distinct endpoints; bounded curvature with canonical pair ordering; cubic self loops. No topological/temporal order or causality inference. Layout O(V log V+E log E) time, O(V+E) memory, excluding API validation and rendering. Large preview cap 60 nodes or 120 edges; no truncation or fake edges, retain list. Dense edges may overlap; dropdown selection remains available.

SVG uses arrows and solid Observed / dashed Inferred strokes, keyboard Enter/Space and native selection controls, details only for selected reference, bounded zoom 50–200%, scroll-based pan (not drag-to-pan). Reset restores 100% and clears selection; graph remount on Incident/retry key. Existing list stays visible and complete; missing/error no graph, no sample substitution. IDs themselves are opaque but may still contain sensitive data; same private environment policy. No complete accessibility audit or public release.

## Verification

Two layout unit tests cover deterministic order, direction, exact references, safe projection, parallel/reverse/cycles/self loops, isolated/empty/limits and unknown endpoints. Existing browser regression expanded for actual RAW/same-process/direct-child PG→API→UI: exact node/edge IDs/direction/evidence kind, arrow and dash, keyboard node selection, native relationship selection and reference details, zoom/reset, existing list and privacy/GET-only checks. Missing and error paths must not create a graph. New CI pending; no manual visual inspection, touch/drag interaction, independent Lab or team approval. [Consolidated performance report](../../evaluation/scenario-b-synthetic-performance-summary.md) records #154 exact measurements. No main merge, shared DB or AWS change.

## CI follow-up — #155

Exact head `46df0f17e6c3b8bfad90869f560fda9c41b71de0`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46021226529) and [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46021226525) success. Browser job 140581405752 verified RAW, same-process and direct-child graph assertions plus prior browser regressions. Manual visual/accessibility review and Frontend owner approval remain pending.
