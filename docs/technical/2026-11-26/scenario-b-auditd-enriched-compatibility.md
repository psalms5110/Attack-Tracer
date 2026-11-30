# Development Log — 2026-11-26 native auditd ENRICHED 실행 투영 호환성

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Detection |
| Task | native auditd ENRICHED 실행 투영 호환성 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #127](https://github.com/psalms5110/2026-fall-semester-capstone/pull/127) · [`089f6fa`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/089f6fa4a8dfd639e876863dfb61d993a4d98571) |
| Base | `fix/scenario-b-flow-time-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

native ENRICHED auditd의 실행 레코드를 RAW 의미를 보존하며 처리한다.

## 3. Work Performed

검증된 ASCII group separator 하나와 불투명 enrichment를 구분하고 RAW 필드만 실행 projection에 사용한다. 원본 digest 및 물리 행 locator를 유지하며 여섯 합성 회귀를 추가했다.

2026-11-26 KST / Backend & Detection. Parent #126 exact head `26ce3475e115bcc6ab8ad6eb29cf94c800b5f380`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45698563758) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45698563689) completed/success.

### Field evidence and compatibility

Operator reported native log_format ENRICHED, six ASCII group separators (0x1d) across fourteen host-export records (2 SYSCALL, 4 EXECVE, 2 CWD, 4 PATH, 2 PROCTITLE). All five private export checksums matched. No actual raw log, ID, address, path or credential is copied into repository. Separate normal probes are not a full Scenario B Run.

Support native RAW or ENRICHED physical LF-delimited records (also CRLF). Keep existing length limit. A single optional 0x1d separates a RAW prefix and opaque enrichment beginning with an uppercase key assignment, permitting spaces before that key. Reject missing/malformed boundary and other ASCII control characters, including repeated separators. This is envelope validation, not validation of the complete interpreted suffix or all possible auditd versions. Parse and validate the RAW SYSCALL fields using unchanged numeric ABI/syscall mapping, EUID, success, executable and timestamp/serial rules. Ignore enrichment, never use translated account/syscall/architecture to repair or override RAW values. Non-SYSCALL and supported-ABI non-exec SYSCALL are outside projection; unsupported architectures remain errors. Physical line numbering, duplicate timestamp/serial rejection, source_id, schema, DET-003 behavior, raw locator, sanitized error reporting and private export hashes are preserved. Blank separators are not treated as blank lines. No socket decoding, process ownership, multi-record assembly or interpreted-only/CSV support.

### Next

Run the supported projection and individual rules against retained private probe files in an isolated checkout; keep inbound, host, outbound as separate observations. Check unsupported records and errors. Do not construct a combined manifest or claim attack correctness. Process/socket/Flow mapping including EINPROGRESS and NAT evidence still require independent review and potentially additional capture; broader Flow timestamp semantics remain separate.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Frontend and Backend API Quality Checks | [Run 45734479408](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479408) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45734479565](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479565) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45734479501](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479501) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification

Five new audit unit/ingestion regression methods cover equivalent RAW/ENRICHED projection, conflicting translations, missing/invalid RAW fields, invalid separators/control characters, mixed record types and physical locators, no private suffix leakage, immutable input and duplicate identity. One new synthetic RAW workflow regression checks unchanged normalized Event and counts but changed original-byte digest, rejection of prior preparation, and successful analysis after new preparation and synthetic review. Existing RAW tests remain, except the intentionally expanded boundary contract. Existing auditd config and five actual export files are unchanged; no actual parser/detector execution in this PR, no team DB or main merge. New CI must be confirmed.

## 5. Deliverables

- [PR #127 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/127/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

번역 필드를 독립 증거로 사용하지 않으며 socket/connect 및 전체 실제 Run은 별도다.

## 7. Next Steps & Dependencies

기존 독립 probe의 파서 호환성을 실제 파일에서 확인한다.

## 8. References

- [PR #127 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/127)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/089f6fa4a8dfd639e876863dfb61d993a4d98571)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-auditd-enriched-compatibility.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

