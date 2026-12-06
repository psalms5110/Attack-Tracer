# AWS Witness Child Launch Compatibility

- Baseline: `7230bfc0d688354c0cdb0b4e8718dd7ab11219a6`
- Environment (operator-reported): AWS x86_64, kernel 7.0.0-1014-aws, Python 3.14.4, stock bpftrace 0.25.0.
- P1 original producer/decoder: PASS, one EXEC, 115 transport bytes, 113 record bytes.
- S1 FD original producer: BLOCKED; all 9 required tracepoint formats readable.
- S1 dry-run: exit 0, stdout/stderr empty.
- Original live S1: Python unterminated string literal, tracer exit 0, P1=1, S1=0, REJECT=1.
- Same S1 child source in a root-owned temporary script: PASS, P1=1, S1=9, REJECT=0, FD reused, original decoder accepted.
- Successful diagnostic transport: 1177 bytes, SHA256 `0d7027d9aaf500f2bd09cecee4ffce96425bd043814c7726fbe16882d0501c95`.
- Probe SHA256 `dc3adbbe80f18ba630abc80f3fec189630758b794cade768d2fe10157df59644`; child source SHA256 `c67832d09a3ad4ab16289a1f03a3fec06b2ab6b3947ac8e7454e9153191f88d2`.
- Diagnostic used an in-memory command override only. No probe/decoder/binary replacement; local worktree clean.

## Proposed source fix

Use a private mode-0700 temporary directory and mode-0600 fixed Python script for the bpftrace child command in FD, TCP Connect, Same-child and Coordinated Witness. Pass only the whitespace-free script path through bpftrace -c. Internal arguments are represented as Python literals in the script, preserving their values. Retain existing tracer flags, time limits, process-group supervision, strict diagnostics, record decoders, loopback restrictions and coordinated isolation/approval requirements.

## Open gates

The operator-reported success was a diagnostic command override, not a live test of this proposed commit. Offline regression, exact-head CI and original public capture functions on AWS still require verification. Independent child identity, operation-time validation, completeness, socket ownership, NAT validity, actual Scenario B, review and database persistence are not established. No host network reconfiguration or database writes are authorized by this change.
