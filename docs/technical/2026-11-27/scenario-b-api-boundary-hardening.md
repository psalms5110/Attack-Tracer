# Development Log — 2026-11-27 안정화 Phase 07-B: API access boundary hardening

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Security |
| Task | 안정화 Phase 07-B: API access boundary hardening |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) · [`ee80a5f`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ee80a5f26bb983b88cf687a9e42ee529128a364f) |
| Base | `test/scenario-b-direct-child-integration-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

임시 Evidence 접근 제어와 API 오류 응답의 보안 경계를 보강한다.

## 3. Work Performed

공유 토큰의 제한된 ASCII 문법, 중복 Authorization 거부, bytes 비교, 요청 Evidence ID 일치, 정상·오류 v1 응답 no-store, UTC 변환 overflow 422를 적용했다. 다섯 회귀를 추가했다.

2026-11-27 KST. #147 `7407f111b55c6b2f843d26b3f9ca15b9c7ab955b`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969102) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969073) completed/success. The actual direct-child rollback/lineage and same-candidate Chromium steps succeeded. Detection-only workflow did not run at that head; no detection production code change.

### Review findings and scope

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

### Access logic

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

### Regression coverage and deployment limits

Five new injected-repository test functions: non-ASCII/duplicate/comma/whitespace/oversized credentials never read DB; invalid config never reads DB; mismatched reference returns generic 500 for both evidence endpoints; no-store for normal and handled-error v1 routes; UTC boundary conversion returns 422. Existing response schemas and default local preview behavior remain. Cache middleware does not govern unhandled server failures, hostile proxies, or client retention. Actual deployment must separately verify private network boundary and proxy policies.

P0 before public release: approved user authentication, authorization including evidence and object scope, access audit, credential lifecycle, TLS and proxy configuration. This is a narrow reviewed change proposal for Backend owner, not completion of production security. No public deployment, real DB/schema changes, server changes, frontend behavior change or main merge. New CI pending.

### CI follow-up

#148 exact head `ee80a5f26bb983b88cf687a9e42ee529128a364f` [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) all completed/success. Production identity/RBAC/audit/TLS still not implemented. No deployment approval.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46000125926](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) | Passed |
| Frontend and Backend API Quality Checks | [Run 46000125354](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 46000125307](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #148 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

임시 공유 토큰은 사용자별 인가나 감사 로그가 아니다. 공개 배포는 승인하지 않는다.

## 7. Next Steps & Dependencies

Backend 담당자와 접근 제어·인증·배포 기준을 검토한다.

## 8. References

- [PR #148 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ee80a5f26bb983b88cf687a9e42ee529128a364f)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-api-boundary-hardening.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

