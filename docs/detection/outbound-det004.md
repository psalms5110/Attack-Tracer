# DET-004 — Outbound Network Activity (proposal v0.1.0)

> **문서 통합 주석 (2026-11-25 KST):** [PR #88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/a7cd80b0fd6f5761d4dca9ca880d3a25ae1f90af/docs/detection/outbound-det004.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45404810023)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. #90에 원래 규칙 파일이 재사용되었다. 실제 통신 및 인과관계는 미검증이다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


Status: independent prototype, synthetic tests written; CI pending at authoring.

## Basis and rule boundary

The existing Scenario B scope defers outbound evidence until destination,
time and preceding activity can be validated. The current Suricata parser
and Common Event normalizer preserve source/destination IP, port, protocol
and flow_id. The parser does not expose the nested flow object as a normalized
source field. This rule does not read raw_event, connection state, traffic
volume, DNS names, or infer host/process identity.

Require a reviewed sensor collection partition and exact internal IP,
external interest IP, protocol and destination port. The operator must
independently verify the observed direction, topology, routing/NAT, ownership
and purpose of the interest endpoint for that partition. Public/private IP
classification is not a substitute for that review; test addresses use
documentation ranges. No built-in watch destination or network access.

Only Suricata network/flow events with traceable raw_ref, valid flow_id,
source port and matching reviewed tuple qualify. The reverse direction,
other endpoints, HTTP/alert records and missing fields do not qualify.
Output is low-severity suspicious_activity, confidence null, one Event
reference and deterministic ID. Do not copy IPs, ports, flow_id, raw logs
or collection metadata into Detection matched_fields.

## Limits

This is a narrow review-candidate rule, not a generic anomaly detector,
connection-success detector, C2 classifier or exfiltration detector.
A legitimate connection to the reviewed endpoint can match. Unconfigured
destinations and unavailable telemetry will not match. No-detection does
not prove normal activity. Multiple Event IDs for the same flow are not
deduplicated here; ingestion/assessment must address observation identity.

The service identity, initiating process, actual transmission or preceding
Host activity cannot be derived from the Flow alone. No correlation,
Incident promotion, CLI change, automatic DB write or schema change.

## v0.6 Phase 05 — input boundary (review candidate)

Flow ID는 독립 Socket–Flow 검증의 uint64 범위와 일치하도록 1~2^64-1만 허용한다. 기존 양의 ASCII 십진 문자열 및 선행 0 표기는 유지하되, 값을 바꾸거나 무제한 길이 정수 변환을 하지 않는다. DET-003과 동일한 식별자 문자열 검증을 공통 모듈로 사용해 NUL 및 UTF-8 인코딩 불가 고립 surrogate를 거부한다. 기존 IP, 프로토콜, 포트, 방향 및 중복 처리 정책은 유지한다. [개발 기록](../technical/2026-11-29/v06-det004-flow-boundary.md).

## Verification

Ten synthetic unit tests include a positive case through the existing
parse_suricata_line -> normalize_suricata -> DET-004 path and shared JSON
Schemas. Test reverse flow, different tuple/partition, incomplete evidence,
protocol, IPv6, configuration validity, deterministic ID and output
minimization. Tests are not real Lab accuracy evaluation.

Next: independently review the Lab boundary and capture provenance;
validate labeled positive/negative and missing-coverage cases, then design
Host -> Outbound correlation with process/socket evidence and reviewed
same-run identity/time. A nearby timestamp alone cannot establish causation.
See detection-scope.md and the separate DET-003 proposal. Catalog integration
is deferred to avoid competing edits with PR #87.
