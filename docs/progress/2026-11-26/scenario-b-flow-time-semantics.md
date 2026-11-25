# Field observation follow-up — Host–Outbound Flow time semantics

2026-11-26 KST / Detection & Correlation. Parent #125 corrected head `6bfe2e0`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45690438590) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45690438593) success.

## Observations (operator-reported, separate benign sensor probes)

Nginx and Suricata observed a matching normal HTTP redirect; auditd observed two administrator-triggered process executions with the reviewed web-service EUID (ordinary executable and shell); a separate normal container-to-private-client HTTP request returned 200, auditd observed nonblocking connect (EINPROGRESS), and Suricata observed HTTP and closed Flow. Flow duration approximately 21 ms; report emitted approximately 66 s after Flow end. Five private export files (29 lines total) passed operator SHA-256 checks. ENRICHED audit format and six 0x1d separators in the host export observed. Original files and IDs/IPs are not included in the repo. Checksums are not proof of completeness, identity or authenticity. These independent probes are not one Run or an Incident.

## Scope and compatibility

Common Event timestamp stays the report timestamp, preserving existing schema, source fields, Event/Detection identities and historical timeline behavior. Normalized sanitized raw_event already contains Flow metadata. Host–Outbound only: when both Flow interval timestamps are available, require valid timezone-aware start/end/report and start <= end <= report, plus raw report equality to normalized Event. Use Flow start for the existing strict positive <=60s default gap, keep end/report distinct and expose aggregate delay and time basis in private candidate criteria. Incomplete/malformed intervals reject rather than fall back. Legacy records without interval fields retain existing report-time behavior and reason version/ID/output (not proof of initiation time). New interval-based candidate uses reason version 0.2.0 and its own ID; existing reviewed snapshots, unique candidate gate and independently attested process/socket/flow links still required. No review assertions inferred. Existing actual Event/Incident Timeline and DET-001 Recon still use report-time semantics; broader time-model migration requires separate review. Existing stored reports with affected interval data may differ on replay under new version; preserve historical code/receipts, never overwrite them.

## Regression

Three targeted Host–Outbound test methods cover delayed report, start ordering/window, invalid intervals and legacy version. One RAW workflow regression covers a synthetic late Flow report and candidate completion with preserved Event timestamp. No actual raw export uploaded, no actual detector executed on preserved Lab files here. New CI separate.

## Next

ENRICHED audit support (discard enrichment for supported RAW prefix without trusting interpreted names; validate boundary and retain private original), actual parser/detector checks on operator files, reviewed process-socket mapping, and separate full Run. No server config change, main merge or team DB operation.
