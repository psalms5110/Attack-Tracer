# Field observation follow-up — native auditd ENRICHED compatibility

2026-11-26 KST / Backend & Detection. Parent #126 exact head `26ce3475e115bcc6ab8ad6eb29cf94c800b5f380`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45698563758) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45698563689) completed/success.

## Field evidence and compatibility

Operator reported native log_format ENRICHED, six ASCII group separators (0x1d) across fourteen host-export records (2 SYSCALL, 4 EXECVE, 2 CWD, 4 PATH, 2 PROCTITLE). All five private export checksums matched. No actual raw log, ID, address, path or credential is copied into repository. Separate normal probes are not a full Scenario B Run.

Support native RAW or ENRICHED physical LF-delimited records (also CRLF). Keep existing length limit. A single optional 0x1d separates a RAW prefix and opaque enrichment beginning with an uppercase key assignment, permitting spaces before that key. Reject missing/malformed boundary and other ASCII control characters, including repeated separators. This is envelope validation, not validation of the complete interpreted suffix or all possible auditd versions. Parse and validate the RAW SYSCALL fields using unchanged numeric ABI/syscall mapping, EUID, success, executable and timestamp/serial rules. Ignore enrichment, never use translated account/syscall/architecture to repair or override RAW values. Non-SYSCALL and supported-ABI non-exec SYSCALL are outside projection; unsupported architectures remain errors. Physical line numbering, duplicate timestamp/serial rejection, source_id, schema, DET-003 behavior, raw locator, sanitized error reporting and private export hashes are preserved. Blank separators are not treated as blank lines. No socket decoding, process ownership, multi-record assembly or interpreted-only/CSV support.

## Verification

Five new audit unit/ingestion regression methods cover equivalent RAW/ENRICHED projection, conflicting translations, missing/invalid RAW fields, invalid separators/control characters, mixed record types and physical locators, no private suffix leakage, immutable input and duplicate identity. One new synthetic RAW workflow regression checks unchanged normalized Event and counts but changed original-byte digest, rejection of prior preparation, and successful analysis after new preparation and synthetic review. Existing RAW tests remain, except the intentionally expanded boundary contract. Existing auditd config and five actual export files are unchanged; no actual parser/detector execution in this PR, no team DB or main merge. New CI must be confirmed.

## Next

Run the supported projection and individual rules against retained private probe files in an isolated checkout; keep inbound, host, outbound as separate observations. Check unsupported records and errors. Do not construct a combined manifest or claim attack correctness. Process/socket/Flow mapping including EINPROGRESS and NAT evidence still require independent review and potentially additional capture; broader Flow timestamp semantics remain separate.
