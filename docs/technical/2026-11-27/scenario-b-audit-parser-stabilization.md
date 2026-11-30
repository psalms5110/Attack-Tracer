# Development Log — 2026-11-27 안정화 Phase 05: audit socket classification and strict gate

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Lab |
| Task | 안정화 Phase 05: audit socket classification and strict gate |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #143](https://github.com/psalms5110/2026-fall-semester-capstone/pull/143) · [`6826f9d`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6826f9d11aec5ee95a3110d2e14e40939e8578ce) |
| Base | `fix/scenario-b-witness-clock-consistency-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

불완전한 audit socket 관측을 분류하면서 strict mapping의 보류 정책을 유지한다.

## 3. Work Performed

성공·실패·진행 중 connect 및 SOCKADDR 누락·고아 그룹을 구분한다. 불완전 partition에서는 잠정 후보도 억제하고, 실패 connect는 경쟁 관측으로만 고려한다. 진단 schema 1.1과 exit 3을 도입했다.

2026-11-27 KST. Parent #142 `0dd59ae`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993007446) success; [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993007430) in progress at initial inspection.

### Problem and design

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

### Classification contract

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

### Entry points and gate

`classify_audit_observations` returns private complete observations, outside_projection count and incomplete_groups aggregate. Existing `read_audit_observations` calls it, rejects any incomplete group, and preserves its prior output contract for complete inputs. All mapping/bridge/persistence callers still use the strict entry point. No change to public Common Event parser or normalized records.

`inspect_preserved_probes` summary schema 1.1 reports incomplete group counts by separate audit partition. Any incomplete group suppresses tentative pair generation for that partition. CLI exit 0 = inspection completed (not proof of mapping), 3 = needs attention, 2 = malformed/unreadable. Original checksums remain required; output aggregate only. The tentative pair routine counts every complete competing connect, but only returned_success or in_progress can become a candidate. Index connects by identity rather than scan for each socket (expected linear-time dictionary lookup), no ownership assertion.

Six new synthetic regression methods: missing address classes, malformed available records, failed connect/competitor, record accounting, aggregate CLI attention and strict mapping despite rebound digest. Existing strict malformed/incomplete regression retained. Actual kernel capture still pending; no server settings, DB migration/write, main merge or automatic review. New CI pending.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45993368280](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993368280) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45993368341](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45993368341) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #143 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/143/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

진단에서 관측을 설명할 수 있어도 연결 증거를 승인하지 않는다.

## 7. Next Steps & Dependencies

실제 native export의 누락 여부를 별도 검토하고 mapping CLI에 진단을 연결한다.

## 8. References

- [PR #143 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/143)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6826f9d11aec5ee95a3110d2e14e40939e8578ce)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-audit-parser-stabilization.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

