# Development Log — 2026-11-26 실측 센서 관측 및 Host–Outbound Flow 시작 시각 처리

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 실측 센서 관측 및 Host–Outbound Flow 시작 시각 처리 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #126](https://github.com/psalms5110/2026-fall-semester-capstone/pull/126) · [`26ce347`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/26ce3475e115bcc6ab8ad6eb29cf94c800b5f380) |
| Base | `test/scenario-b-benchmark-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

Suricata Flow 보고 지연 때문에 Host–Outbound 시각 순서가 잘못 판단되는 문제를 보완한다.

## 3. Work Performed

검증된 원본 Flow interval이 있을 때 시작 시각을 시간 조건에 사용한다. Common Event timestamp, 기존 report-only 동작과 review gate를 유지하고 interval 기반 reason version을 구분한다.

2026-11-26 KST / Detection & Correlation. Parent #125 corrected head `6bfe2e0`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45690438590) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45690438593) success.

### Observations (operator-reported, separate benign sensor probes)

Nginx and Suricata observed a matching normal HTTP redirect; auditd observed two administrator-triggered process executions with the reviewed web-service EUID (ordinary executable and shell); a separate normal container-to-private-client HTTP request returned 200, auditd observed nonblocking connect (EINPROGRESS), and Suricata observed HTTP and closed Flow. Flow duration approximately 21 ms; report emitted approximately 66 s after Flow end. Five private export files (29 lines total) passed operator SHA-256 checks. ENRICHED audit format and six 0x1d separators in the host export observed. Original files and IDs/IPs are not included in the repo. Checksums are not proof of completeness, identity or authenticity. These independent probes are not one Run or an Incident.

### Scope and compatibility

Common Event timestamp stays the report timestamp, preserving existing schema, source fields, Event/Detection identities and historical timeline behavior. Normalized sanitized raw_event already contains Flow metadata. Host–Outbound only: when both Flow interval timestamps are available, require valid timezone-aware start/end/report and start <= end <= report, plus raw report equality to normalized Event. Use Flow start for the existing strict positive <=60s default gap, keep end/report distinct and expose aggregate delay and time basis in private candidate criteria. Incomplete/malformed intervals reject rather than fall back. Legacy records without interval fields retain existing report-time behavior and reason version/ID/output (not proof of initiation time). New interval-based candidate uses reason version 0.2.0 and its own ID; existing reviewed snapshots, unique candidate gate and independently attested process/socket/flow links still required. No review assertions inferred. Existing actual Event/Incident Timeline and DET-001 Recon still use report-time semantics; broader time-model migration requires separate review. Existing stored reports with affected interval data may differ on replay under new version; preserve historical code/receipts, never overwrite them.

### Regression

Three targeted Host–Outbound test methods cover delayed report, start ordering/window, invalid intervals and legacy version. One RAW workflow regression covers a synthetic late Flow report and candidate completion with preserved Event timestamp. No actual raw export uploaded, no actual detector executed on preserved Lab files here. New CI separate.

### Next

ENRICHED audit support (discard enrichment for supported RAW prefix without trusting interpreted names; validate boundary and retain private original), actual parser/detector checks on operator files, reviewed process-socket mapping, and separate full Run. No server config change, main merge or team DB operation.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45698563758](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45698563758) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45698563689](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45698563689) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #126 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/126/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 Flow 시작만으로 특정 프로세스 소유권이나 인과관계를 확정하지 않는다.

## 7. Next Steps & Dependencies

native ENRICHED 실행 호환성과 별도 실측 probe를 검증한다.

## 8. References

- [PR #126 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/126)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/26ce3475e115bcc6ab8ad6eb29cf94c800b5f380)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-flow-time-semantics.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

