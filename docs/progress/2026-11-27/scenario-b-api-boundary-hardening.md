# Stabilization Phase 07-B — API access boundary hardening

2026-11-27 KST. #147 `7407f111b55c6b2f843d26b3f9ca15b9c7ab955b`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969102) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969073) completed/success. The actual direct-child rollback/lineage and same-candidate Chromium steps succeeded. Detection-only workflow did not run at that head; no detection production code change.

## 1. Review findings and scope

Reviewed current routes, evidence_access, main, API schemas, repository Evidence projection, sanitization and frontend clients. Current API is a private development preview, not a production authorization system. Existing temporary shared token only gates full Evidence. Metadata/Event/Detection/Incident/Timeline/Path are anonymous local preview reads and can expose operational information. Frontend currently uses same-origin requests without a login session. Do not treat response filtering or no-store as authorization.

| Finding | Action |
| --- | --- |
| Non-ASCII str compare_digest can raise TypeError | Validate ASCII and bounded token grammar before bytes comparison |
| Duplicate or joined Authorization credentials | Require exactly one header and valid token |
| Cache policy only on Evidence success | Set no-store on all v1 success/handled error responses |
| Full Evidence missing requested-ID equality check | Reject mismatched reference without returning record |
| UTC conversion under/overflow for extreme offsets | Return 422 instead of uncaught exception |
| Anonymous local read endpoints and shared token | Remain private, require team authentication/RBAC/audit design |
| Redaction is heuristic, arbitrary free text / matched_fields / graph labels can carry sensitive data | Not a complete confidentiality guarantee; review field policy, avoid public exposure |
| Metadata currently retrieves/sanitizes full evidence in repository | Follow-up optimization, not changed in this patch |

## 2. Access logic

```mermaid
flowchart TD
  A[Full Evidence request] --> B{Valid configured token}
  B -->|No| X[503 disabled]
  B -->|Yes| C{Exactly one valid Bearer header}
  C -->|No| Y[401 challenge]
  C -->|Yes| D{Constant-time byte comparison}
  D -->|Mismatch| Y
  D -->|Match| E[Repository query]
  E -->|Missing| Z[404]
  E -->|Wrong Event ID| W[500 generic error]
  E -->|Expected ID| F[Existing redacted Evidence projection]
  X --> N[No store]
  Y --> N
  Z --> N
  W --> N
  F --> N
```

Let C be configured token, H the received Authorization header list, P the presented token, and V a bounded ASCII grammar predicate. Evidence query eligibility:

$$
Q=V(C)\land (|H|=1)\land \operatorname{Bearer}(H_1)\land V(P)\land \operatorname{CTEq}(P,C)
$$

Only if Q holds may the evidence repository be queried. Valid grammar: 32–512 ASCII characters, token characters A-Z/a-z/0-9/dot/underscore/tilde/plus/slash/hyphen with optional up to two trailing equals. Existing exact Bearer prefix kept for compatibility. Invalid configuration returns 503, wrong/malformed/duplicate credentials 401, generic error text only. Token length/grammar is not entropy, user identity, transport security or authorization by role. No credentials in frontend or source.

## 3. Regression coverage and deployment limits

Five new injected-repository test functions: non-ASCII/duplicate/comma/whitespace/oversized credentials never read DB; invalid config never reads DB; mismatched reference returns generic 500 for both evidence endpoints; no-store for normal and handled-error v1 routes; UTC boundary conversion returns 422. Existing response schemas and default local preview behavior remain. Cache middleware does not govern unhandled server failures, hostile proxies, or client retention. Actual deployment must separately verify private network boundary and proxy policies.

P0 before public release: approved user authentication, authorization including evidence and object scope, access audit, credential lifecycle, TLS and proxy configuration. This is a narrow reviewed change proposal for Backend owner, not completion of production security. No public deployment, real DB/schema changes, server changes, frontend behavior change or main merge. New CI pending.

## CI follow-up

#148 exact head `ee80a5f26bb983b88cf687a9e42ee529128a364f` [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) all completed/success. Production identity/RBAC/audit/TLS still not implemented. No deployment approval.
