# Stabilization Phase 05 — audit socket evidence classification

2026-11-27 KST. Parent #142 `0dd59ae`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993007446) success; [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993007430) in progress at initial inspection.

## 1. Problem and design

A connect call can return an error with no SOCKADDR record. Missing records can also indicate an incomplete export. The parser cannot prove which cause applies. Previously both situations terminated even diagnostic inspection. Keep mapping strict, but provide useful aggregate diagnostics without accepting incomplete evidence.

```mermaid
flowchart TD
    A[Native audit export] --> B[Group by Audit Serial]
    B --> C{Header and available fields valid?}
    C -->|No| D[Reject malformed or conflicting input]
    C -->|Yes| E{Required record partner present?}
    E -->|No| F[Classify incomplete group]
    E -->|Yes| G{Supported operation?}
    G -->|No| H[Outside projection]
    G -->|Yes| I[Private observation]
    F --> J[Aggregate diagnostics: needs attention]
    F --> K[Strict mapping rejects export]
    I --> L[Check complete export and competitors]
    L --> M[Potential socket pair, no ownership proof]
```

## 2. Classification contract

| Condition | Diagnostic classification | Strict mapping |
| --- | --- | --- |
| Valid supported record group with required partners | observations | Existing rules |
| Valid unsupported operation / auxiliary record | outside_projection | Existing exclusion |
| Failed connect other than EINPROGRESS, missing SOCKADDR | failed_connect_without_sockaddr | Reject |
| Successful or EINPROGRESS connect missing SOCKADDR | success_or_pending_connect_without_sockaddr | Reject |
| Valid SOCKADDR without SYSCALL | orphan_sockaddr | Reject |
| Malformed available fields, duplicate or conflicting group | Error | Reject |

The missing-address path validates available identity, return and raw hexadecimal arguments; negative-error calls may have invalid descriptor values, and no destination/protocol is inferred. The orphan path validates available sockaddr. The reason for absence remains unknown. Do not interpret a failed call without address as a verified normal event. No permissive mapping flag.

For a successfully classified input, the physical nonblank record count satisfies:

$$
N_{raw}=N_{outside}+\sum_{g\in I}1+\sum_{o\in O}|\operatorname{record\_lines}(o)|
$$

where I contains incomplete single-record groups and O contains complete supported observations. Auxiliary records are counted outside projection. This accounting is not proof of capture completeness.

## 3. Entry points and gate

`classify_audit_observations` returns private complete observations, outside_projection count and incomplete_groups aggregate. Existing `read_audit_observations` calls it, rejects any incomplete group, and preserves its prior output contract for complete inputs. All mapping/bridge/persistence callers still use the strict entry point. No change to public Common Event parser or normalized records.

`inspect_preserved_probes` summary schema 1.1 reports incomplete group counts by separate audit partition. Any incomplete group suppresses tentative pair generation for that partition. CLI exit 0 = inspection completed (not proof of mapping), 3 = needs attention, 2 = malformed/unreadable. Original checksums remain required; output aggregate only. The tentative pair routine counts every complete competing connect, but only returned_success or in_progress can become a candidate. Index connects by identity rather than scan for each socket (expected linear-time dictionary lookup), no ownership assertion.

Six new synthetic regression methods: missing address classes, malformed available records, failed connect/competitor, record accounting, aggregate CLI attention and strict mapping despite rebound digest. Existing strict malformed/incomplete regression retained. Actual kernel capture still pending; no server settings, DB migration/write, main merge or automatic review. New CI pending.
