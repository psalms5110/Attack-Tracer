# Development Log — 2026-11-26 Process–Socket–Flow Phase 1: private audit observations

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Process–Socket–Flow Phase 1: private audit observations |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #130](https://github.com/psalms5110/2026-fall-semester-capstone/pull/130) · [`0775dd8`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0775dd8b2153ca6ef4a176abaa69f7b648d0e7b8) |
| Base | `docs/scenario-b-real-probe-results-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

native audit 로그의 실행·socket 관측을 보존해 후속 독립 Witness 비교의 기초를 마련한다.

## 3. Work Performed

SYSCALL/SOCKADDR 그룹, PID/PPID/EUID/exe, IPv4 socket/connect 및 EINPROGRESS를 제한적으로 해석한다. 잠정 PID/FD 대응과 집계 검사를 제공하고 일곱 합성 회귀를 작성했다.

2026-11-26 KST. Parent #129 documents successful independent #128 actual probes; code unchanged there. This phase is an additive private evidence layer, not a new Common Event contract, detection rule or reviewed link.

### Contract

Bounded immutable native RAW/ENRICHED export (1 MiB), explicit reviewed host/source, physical line locators. Reuse native audit parser envelope; group SYSCALL/SOCKADDR by audit serial and require same timestamp/node; duplicate/conflicting/orphan/missing connect address rejects input. Ignore auxiliary records and enrichment. Preserve PID, PPID, EUID, executable, ABI, timestamp/serial and return status privately. Native x86_64/AArch64 only, little-endian IPv4 sockaddr_in; IPv4 TCP stream socket creation and IPv4 connect observations; other socket families/types and auxiliary records outside projection. Connect alone does not establish protocol. Nonblocking EINPROGRESS distinct from returned error and returned success; none proves final connection success. No argv, raw addresses from unsupported families, or enrichment in output. Scope is the current small approved probe files; not a general audit parser.

Tentative socket/connect pair requires identical source/host/ABI/PID/PPID/EUID/exe/FD, strictly increasing serial, 0–60s observed gap, unique successful socket and unique connect among supplied observations. This cannot exclude unobserved close/dup/fork/exec or PID/FD reuse. It does not assert ownership, process lineage, local tuple, NAT mapping, Flow mapping or independent Run membership. Do not feed these pairs directly into existing review flags. Different exports never paired. Separate current host and outbound probes remain independent.

### Next phase

Need independently captured process lifetime/boot and namespace identity, successful execution of actual connector or verified descendant chain, FD lifecycle (close/dup/fork/exec), original local+remote tuple and NAT translation with sensor 5-tuple and Flow start, all competing records and clock alignment. Do not infer missing evidence from the old separate shell/curl probes. A new approved benign same-run test can verify evidence collection before correlation. Existing Host–Outbound gate remains unchanged. No server config change, DB, main merge or automatic review.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45739564387](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739564387) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45739563979](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739563979) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Operator verification (after CI)

Use existing private five-file probe directory and approved checkout:
```bash
PYTHONPATH=backend:detection-correlation python3 -m detection_engine.audit_socket_evidence \
  --evidence-dir "$PROBE_DIR" --auditd-host "$AUDITD_HOST"
```
Reuse existing checksums and file gates; recheck before/after. Output aggregate counts and limitations only; no raw fields. Exit 0 means inspection completed, not expected results or mapping proof; exit 2 invalid input. Seven synthetic tests cover native grouping and address decoding, pending/success/error return, unsupported local socket, malformed/incomplete records, ambiguous reuse/cross-export, AArch64, and private inspection. CI and actual execution pending.

## 5. Deliverables

- [PR #130 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/130/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

PID/FD 근접성은 독립적인 소켓 소유권이나 실제 연결의 증거가 아니다.

## 7. Next Steps & Dependencies

독립 수집된 process lifetime 및 socket identity와 비교한다.

## 8. References

- [PR #130 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/130)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0775dd8b2153ca6ef4a176abaa69f7b648d0e7b8)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-audit-socket-evidence.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

