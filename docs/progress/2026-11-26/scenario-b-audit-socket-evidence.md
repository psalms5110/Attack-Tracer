# Process–Socket–Flow mapping phase 1 — private audit observations

2026-11-26 KST. Parent #129 documents successful independent #128 actual probes; code unchanged there. This phase is an additive private evidence layer, not a new Common Event contract, detection rule or reviewed link.

## Contract

Bounded immutable native RAW/ENRICHED export (1 MiB), explicit reviewed host/source, physical line locators. Reuse native audit parser envelope; group SYSCALL/SOCKADDR by audit serial and require same timestamp/node; duplicate/conflicting/orphan/missing connect address rejects input. Ignore auxiliary records and enrichment. Preserve PID, PPID, EUID, executable, ABI, timestamp/serial and return status privately. Native x86_64/AArch64 only, little-endian IPv4 sockaddr_in; IPv4 TCP stream socket creation and IPv4 connect observations; other socket families/types and auxiliary records outside projection. Connect alone does not establish protocol. Nonblocking EINPROGRESS distinct from returned error and returned success; none proves final connection success. No argv, raw addresses from unsupported families, or enrichment in output. Scope is the current small approved probe files; not a general audit parser.

Tentative socket/connect pair requires identical source/host/ABI/PID/PPID/EUID/exe/FD, strictly increasing serial, 0–60s observed gap, unique successful socket and unique connect among supplied observations. This cannot exclude unobserved close/dup/fork/exec or PID/FD reuse. It does not assert ownership, process lineage, local tuple, NAT mapping, Flow mapping or independent Run membership. Do not feed these pairs directly into existing review flags. Different exports never paired. Separate current host and outbound probes remain independent.

## Operator verification (after CI)

Use existing private five-file probe directory and approved checkout:
```bash
PYTHONPATH=backend:detection-correlation python3 -m detection_engine.audit_socket_evidence \
  --evidence-dir "$PROBE_DIR" --auditd-host "$AUDITD_HOST"
```
Reuse existing checksums and file gates; recheck before/after. Output aggregate counts and limitations only; no raw fields. Exit 0 means inspection completed, not expected results or mapping proof; exit 2 invalid input. Seven synthetic tests cover native grouping and address decoding, pending/success/error return, unsupported local socket, malformed/incomplete records, ambiguous reuse/cross-export, AArch64, and private inspection. CI and actual execution pending.

## Next phase

Need independently captured process lifetime/boot and namespace identity, successful execution of actual connector or verified descendant chain, FD lifecycle (close/dup/fork/exec), original local+remote tuple and NAT translation with sensor 5-tuple and Flow start, all competing records and clock alignment. Do not infer missing evidence from the old separate shell/curl probes. A new approved benign same-run test can verify evidence collection before correlation. Existing Host–Outbound gate remains unchanged. No server config change, DB, main merge or automatic review.
