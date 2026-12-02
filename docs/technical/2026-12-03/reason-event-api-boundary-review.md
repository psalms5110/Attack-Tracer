# v0.7 Frontend Phase 13 / Backend Phase 13 — evidence navigation and API boundary review

2026-12-03 KST / support candidate, exact CI pending. Common base 1c32c6b. Existing implementation already renders reason.event_ids in LocalIncidentDetail, validates membership in resultsApi, and uses same-mode encoded links. The historical missing-link observation is not yet reproduced; do not attribute it to absent rendering code. Add Compose Chromium regression: four actual synthetic reasons, exact per-reason link membership/order/target, navigate one real Event and back, then intercept one response with an unrelated Event reference, require explicit error/no links and retry to genuine API. The negative response is browser-only fault injection, not a server defect or actual Lab data. Existing baseline counts and graph checks remain. No production UI changes.

## Static API boundary review (Backend Phase 13)

Reviewed routes.py, schemas.py, dependencies.py, main.py and sanitization.py on exact common base. All paths below are under /api/v1. Local UI hiding is not authorization.

| Endpoint group | Access in current app | Returned fields / residual boundary |
| --- | --- | --- |
| Events list/detail | No user-level auth | Event identity, times, host/user/process, IP/ports, HTTP summary; not raw_ref/raw_event/source_fields |
| Detection list/detail | No user-level auth | IDs, rule/severity/confidence, reason, matched_fields (recursive heuristic sanitization); arbitrary text can remain |
| Incident list/detail | No user-level auth | IDs, times, title, reason descriptions and memberships (heuristic sanitization); not a safe public projection |
| Timeline | No user-level auth | Event IDs, observed time/category, action-derived label; label is stored action |
| Attack Path | No user-level auth | node labels, relation strings, IDs and references; returns stored graph, not just UI-safe codes |
| Event/Detection/Incident display | No user-level auth | controlled codes/limited fields and IDs; reduces disclosure, not authorization |
| Detection statistics | No user-level auth | rule/severity counts |
| Evidence metadata | No user-level auth | ID, source type and booleans only, no raw ref/content |
| Full Evidence | separate token dependency | raw_ref and sanitized raw record; not user-level RBAC |

All v1 responses covered by no-store middleware and general exception handler. Detail routes validate requested identity; Timeline rejects missing/mismatched Event references. Sanitizer handles recognized keys/patterns and URL query parameters, not arbitrary text or all possible secrets. No public deployment, no claims of full sanitization or authentication. A new auth or response-contract migration requires team coordination; not undertaken here. Existing CI tests cover synthetic data and error boundaries, not production authorization. This document is static review, not evidence of an actual information leak.

## Remaining

Run exact-head Compose/quality/browser CI. Record actual result and compare original reported missing link on matching build if available. Manual desktop/keyboard and actual Run UI remain pending. Backend owner reviews whether further projection/auth boundary is necessary before deployment; no actual data, shared DB or owner branch changes. Team approval remains required.
