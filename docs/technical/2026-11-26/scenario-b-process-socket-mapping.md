# Development Log — 2026-11-26 Process–Socket–Flow Phase 2: independent witness comparison

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Process–Socket–Flow Phase 2: independent witness comparison |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #131](https://github.com/psalms5110/2026-fall-semester-capstone/pull/131) · [`f35bc75`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/f35bc75f32f7b70550dacb327be2204579ca0f38) |
| Base | `feat/scenario-b-audit-socket-evidence-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

동일 프로세스의 exec/socket/connect를 독립 관측으로 비교하여 PID·FD 재사용으로 인한 잘못된 후보를 억제한다.

## 3. Work Performed

원본 audit bytes 및 정확한 관측 membership을 기반으로 boot·PID/network namespace·start ticks·cookie/FD·순서·경쟁 후보를 검사한다. 여덟 합성 회귀를 작성했다.

2026-11-26 KST. Parent #130 `0775dd8`: Detection CI [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739564387); PG/API/Chromium [in progress at inspection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739563979). Private phase 1 audit observations remain unchanged.

### Private input contract

`compare_process_socket(data, source_id=..., host=..., evidence=...)` uses original immutable native audit bytes and phase 1 supported observations. Evidence object exactly schema_version (1.0), run_id, source_id, host, audit_sha256, witnesses. Each witness exactly serial, kind, pid, ppid, euid, exe, fd, boot_id (UUID), pid_namespace, network_namespace (positive inode IDs), start_ticks (process start time ticks), socket_cookie (positive uint64 when fd present), observed_at (UTC Z), monotonic_ns (positive nanoseconds in common boot clock), evidence_ref (unique opaque locator). No fd or cookie for exec or failed socket. A witness is an independently captured and externally reviewed operation-time observation, associated with its audit serial; it must not be synthesized by copying audit data or later process snapshots. Host-visible PID, namespace and clock semantics must be reviewed externally. Evidence ref must point to retained original witness. Exact supported observation coverage and immutable byte digest required; unrelated auxiliary/unsupported records are not evidence of completeness.

### Candidate policy

Only one same-process, same executable successful exec -> successful IPv4 TCP socket -> IPv4 connect returned success or EINPROGRESS. Require same boot, PID namespace, PID, start ticks, network namespace, ABI, EUID, PPID and executable, same FD and socket cookie, unique operation and cookie observations across supplied data, increasing serial and independent monotonic time, nondecreasing audit time and maximum 60s span; each witness wall timestamp within 1s of its audit observation. Multiple competing operations withhold even outside window. Missing or malformed witness rejects. No descendant, inherited socket, fork/exec chain, NAT, Flow or ownership proof. No real collector implemented; caller must capture operation-time facts and review associations. Process start ticks and namespace/cookie values are compared, not independently verified. Input is trusted private data; no signature or coverage proof. Result is private candidate with references and aggregate blockers, no automatic reviewed flags or changes to Common Event, Detection or existing correlation. No DB.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45739888672](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739888672) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45739888578](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739888578) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Tests and next

Eight synthetic regression methods cover equivalence, immutable digest/membership, malformed/altered witness, PID/namespace/FD reuse, boot mismatch, monotonic ordering, competitors and failed connect. Actual kernel witness acquisition is still missing. Next: design independent local tuple and NAT-to-sensor Flow witness comparison, plus a bounded benign same-run collection plan with team approval. Existing probes can validate phase 1 only; cannot be promoted by fabricating witnesses. New CI pending; no main merge, Lab configuration changes or team DB writes.

## 5. Deliverables

- [PR #131 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/131/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

원본 인증 및 실제 Witness 수집, 자손 관계, NAT와 Flow 연결은 별도다.

## 7. Next Steps & Dependencies

socket tuple 및 NAT–Flow Witness 비교를 구현한다.

## 8. References

- [PR #131 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/131)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/f35bc75f32f7b70550dacb327be2204579ca0f38)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-process-socket-mapping.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

