# Scenario B Offline Runner — Draft implementation

Status: [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101), head `a427a4e161a8f43ab24ac5a91431155589e0da03`, based on #100. [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. This is not merged into main; use the implementation branch for the following interface.

## Purpose and boundaries

Run all four supported detectors on one independently reviewed, exact set of normalized Common Events, then use the existing Scenario B reconstruction and storage projection. No network access or DB write. Missing or ambiguous relationships do not become a complete candidate. No partial Incident promotion.

## Inputs

Repeat `--events` for the reviewed JSONL files (Nginx, Suricata, auditd). The union of Event IDs must exactly equal the manifest; duplicate, missing and extra records are rejected. Every Event is checked against Common Event JSON Schema and UTC/traceability requirements. JSON duplicate keys and non-finite values are rejected.

`--review` is a private JSON object with the following fields:

| Field | Contract |
| --- | --- |
| verified_run | Existing manifest: schema_version, run_id, verification_ref, event_ids, identity_mapping_checked, clock_alignment_checked |
| identity | Reviewed ServiceIdentity: source_id, host, euid |
| endpoint | ReviewedOutboundEndpoint: source_id, internal_ip, external_ip, protocol, destination_port |
| web_host_links | Independently reviewed request/process link records; [contract](web-host-evidence-gate.md) |
| host_outbound_links | Independently reviewed process/socket/flow records; [contract](host-outbound-evidence-gate.md) |
| http_candidate | Optional existing validated DET-002 same-request candidate; absent/null does not invent a pairing |

The external reviewer must check original evidence, identity, clock and ingestion error/skipped reports. Exact membership is not proof that every raw observation was captured. This program never generates approval flags, review references or link hashes as a substitute for external verification. An empty link array can intentionally withhold a full candidate.

## Execution

Use the project root on the implementation branch, installed Backend dependencies and detection-correlation/requirements-dev.txt (jsonschema). Paths below are illustrative; supply private, reviewed files and an existing restricted directory, not public repo paths.

```bash
umask 077
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_runner \
  --events /private/reviewed/events-nginx.jsonl \
  --events /private/reviewed/events-suricata.jsonl \
  --events /private/reviewed/events-auditd.jsonl \
  --review /private/reviewed/review.json \
  --output /private/reports/scenario-b-preview.json
```

Optional `--detected-at` is a UTC creation timestamp for reproducible replay, not evidence time. Without it the current UTC time is used. Existing DET-002 CLI stays unchanged.

## Output and verification

| Status | Meaning |
| --- | --- |
| candidate_preview | Four-stage candidate plus verified canonical preview and unpersisted storage handoff |
| no_complete_candidate | Valid analysis, detections preserved, both preview fields null |
| nonzero exit | Invalid input or file publication failure; no new report |

JSON output includes rule counts, detections, canonical_preview, unpersisted_storage_handoff, external_review_authenticated=false and database_written=false. It does not contain a copy of input Events. The report may still contain sensitive identifiers; keep it private. Stdout contains summary counts only; stderr reports exception type only. File publication stages a 0600 file in the destination directory, then uses hard-link creation without overwrite.

Common Event, Detection Result and Incident JSON Schemas are reused. Attack Path has no standalone JSON Schema in this repository; existing graph replay and storage projection checks are used, with Backend graph structure validation in the test. Seven synthetic tests check full replay, optional HTTP, missing links, exact membership, malformed/tampered records, schema validation, and CLI output/no-overwrite. No new real experiment. Existing [storage handoff](scenario-b-storage-handoff.md) remains unpersisted. Actual DB atomicity, provenance persistence, actual raw-to-UI and performance evaluation are separate.

## Follow-up — private replay receipt (Draft #110)

#108 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) (`b6a680b`, #108 기반)에 저장된 분석 결과 전체의 재실행 비교와 비공개 snapshot receipt 기능을 추가했다. 새 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357370): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357270): in_progress. 원본 로그 진위·외부 검토 인증·실측·공용 DB 적용은 별도이며 수행하지 않았다.

The independent offline verifier recomputes the full preview using the stored detected_at, compares strict canonical JSON and produces aggregate counts and snapshot digests. See [replay receipt contract](../evaluation/scenario-b-replay-receipt.md). This is a separate optional operation; no change to the original preview format or runner CLI.
