# Development Log — 2026-11-27 안정화 Phase 07-G: stored relationship graph

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Frontend / Shared Integration |
| Task | 안정화 Phase 07-G: stored relationship graph |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #155](https://github.com/psalms5110/2026-fall-semester-capstone/pull/155) · [`46df0f1`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/46df0f17e6c3b8bfad90869f560fda9c41b71de0) |
| Base | `perf/scenario-b-det001-lazy-bound-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

저장된 Attack Path 관계를 임의로 추론하지 않고 Frontend에서 시각화한다.

## 3. Work Performed

기존 API projection을 유지하면서 결정적인 원형 SVG 배치, 관측/추론 선 구분, 노드·간선 선택, 키보드 조작과 제한된 확대를 구현했다. RAW 및 두 mapping fixture의 브라우저 검증도 추가했다.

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

### Layout and controls

For n sorted node IDs, number i begins at 0; radius R=max(145,24n), canvas side S=2R+200. Position is purely a stable presentation choice:

$$
\theta_i=-\pi/2+2\pi i/n,\quad
(x_i,y_i)=(S/2+R\cos\theta_i,S/2+R\sin\theta_i).
$$

Single node is centered. Preserve isolated vertices, directions, parallel/reverse edges and self loops. Quadratic paths for distinct endpoints; bounded curvature with canonical pair ordering; cubic self loops. No topological/temporal order or causality inference. Layout O(V log V+E log E) time, O(V+E) memory, excluding API validation and rendering. Large preview cap 60 nodes or 120 edges; no truncation or fake edges, retain list. Dense edges may overlap; dropdown selection remains available.

SVG uses arrows and solid Observed / dashed Inferred strokes, keyboard Enter/Space and native selection controls, details only for selected reference, bounded zoom 50–200%, scroll-based pan (not drag-to-pan). Reset restores 100% and clears selection; graph remount on Incident/retry key. Existing list stays visible and complete; missing/error no graph, no sample substitution. IDs themselves are opaque but may still contain sensitive data; same private environment policy. No complete accessibility audit or public release.

### CI follow-up — #155

Exact head `46df0f17e6c3b8bfad90869f560fda9c41b71de0`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46021226529) and [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46021226525) success. Browser job 140581405752 verified RAW, same-process and direct-child graph assertions plus prior browser regressions. Manual visual/accessibility review and Frontend owner approval remain pending.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46021226525](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46021226525) | Passed |
| Frontend and Backend API Quality Checks | [Run 46021226529](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46021226529) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification

Two layout unit tests cover deterministic order, direction, exact references, safe projection, parallel/reverse/cycles/self loops, isolated/empty/limits and unknown endpoints. Existing browser regression expanded for actual RAW/same-process/direct-child PG→API→UI: exact node/edge IDs/direction/evidence kind, arrow and dash, keyboard node selection, native relationship selection and reference details, zoom/reset, existing list and privacy/GET-only checks. Missing and error paths must not create a graph. New CI pending; no manual visual inspection, touch/drag interaction, independent Lab or team approval. [Consolidated performance report](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-synthetic-performance-summary.md) records #154 exact measurements. No main merge, shared DB or AWS change.

## 5. Deliverables

- [PR #155 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/155/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

수동 UI 및 접근성, 실제 승인 데이터 검토는 별도다.

## 7. Next Steps & Dependencies

Frontend 담당자의 그래프와 표시 정책 검토를 받는다.

## 8. References

- [PR #155 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/155)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/46df0f17e6c3b8bfad90869f560fda9c41b71de0)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-attack-path-graph.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

