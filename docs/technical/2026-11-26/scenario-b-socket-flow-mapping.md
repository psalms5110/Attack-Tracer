# Development Log — 2026-11-26 Process–Socket–Flow Phase 3: socket tuple / SNAT / Flow witness comparison

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Process–Socket–Flow Phase 3: socket tuple / SNAT / Flow witness comparison |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #132](https://github.com/psalms5110/2026-fall-semester-capstone/pull/132) · [`3d59c6d`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/3d59c6d63a838826553b1e8e52b2f98b3d4aecd1) |
| Base | `feat/scenario-b-process-socket-mapping-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

독립 socket tuple과 SNAT 근거를 실제 센서의 Flow 관측에 대응시키는 검증 경로를 마련한다.

## 3. Work Performed

audit/process Witness/EVE digest를 확인하고 direction·IPv4 TCP tuple·NAT original/reply·유효 구간·Flow 시작 시각 및 경쟁 관측을 검사한다. 아홉 합성 회귀를 작성했다.

2026-11-26 KST. Parent #131 exact head `f35bc75`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739888672) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45739888578) completed/success.

### Scope and input

`compare_socket_flow(audit_data, flow_data, source_id=..., host=..., process_evidence=..., evidence=...)` regenerates phase 2 from original audit bytes and its supplied witness object. Flow evidence exactly schema_version (1.0), run_id, audit_source_id, host, audit_sha256, process_evidence_sha256 (SHA256 of UTF-8 JSON sorted keys, no spaces, ensure_ascii=False, allow_nan=False), flow_source_id, flow_sha256, sensor_interface, mappings. Bind original export bytes and exact process witness snapshot. EVE source must differ from audit source; both externally reviewed same Run. Bounded UTF-8 EVE JSONL (1 MiB) strict duplicate/nonfinite JSON rejection. Inspect all supplied flow records; unique positive integer Flow IDs, matching interface, explicit IPv4 TCP and validated interval. Non-flow records, non-TCP and explicit IPv6 outside projection. Invalid supported input rejects. Flow report timestamp is not used as connection initiation time.

Each mapping exactly connect_serial, boot_id, network_namespace, socket_cookie, observed_at (UTC Z), socket_tuple, socket_ref, nat. Tuple exactly src_ip, src_port, dst_ip, dst_port, protocol TCP. Independent socket tuple observation must match boot/netns/cookie and audit remote tuple, observed within 2s of connect. Ref distinct from all supplied process and NAT refs. No fabricated local address or port. NAT null means direct exact tuple match only; otherwise explicit source NAT witness exactly boot_id, network_namespace (NAT observation namespace, may differ from socket), zone (0..65535), original, reply, valid_from, valid_until (UTC Z), evidence_ref. Conntrack original must equal independently observed socket tuple; invert reply to obtain observed translated tuple. Require destination unchanged, source address and/or port changed, validity covers socket observation and Flow start/end. No DNAT, chained NAT, reverse-direction matching, IPv6, UDP or inferred translations. The supplied validity interval is an external reviewed claim, not computed from a single conntrack snapshot. Sensor orientation and capture scope must be established outside code.

### Decision and boundaries

Compare exact directional TCP 5-tuple, Flow start within 2s of audit connect, one supplied matching tuple/Flow across whole partition (even outside window), phase 2 candidate present. Count competing mappings even without phase 2 candidates. Missing tuple witness or ambiguous/absent Flow withholds candidate. Private output includes original digests, serial/Flow line/ID and refs, mapping type and aggregate blockers; never emit review flags. All relevant records and competitors must be provided externally; digest and equality do not authenticate identity, NAT or ownership. 2s fixed conservative tolerance is a design choice pending real clock/capture validation. No collector or automatic Correlation Gate change.

Nine synthetic test methods cover SNAT/direct, report delay, digest/scope, identity, invalid NAT/DNAT, timing, duplicate Flow/interface, missing mapping/replay, strict JSON and HTTP exclusion. Actual independent witness collection and new CI pending. Existing Common Event, Detection, Host–Outbound gate and DB unchanged. No Lab config change/main merge. Next: private same-Run evidence collection feasibility and binding reviewed candidate to exact existing Common Event references; descendant mapping remains separate.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45741505236](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45741505236) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45741505243](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45741505243) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #132 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/132/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 NAT 수집이나 소켓 소유권 입증 및 자동 review를 수행하지 않는다.

## 7. Next Steps & Dependencies

정규화된 Event와 독립 검토를 RAW workflow에 연결한다.

## 8. References

- [PR #132 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/132)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/3d59c6d63a838826553b1e8e52b2f98b3d4aecd1)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-socket-flow-mapping.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

