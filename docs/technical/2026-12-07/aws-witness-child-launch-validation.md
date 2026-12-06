# AWS Witness Child Launch Compatibility

- Author: L_kkkxn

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

## Initial open gates (historical, before committed validation)

The operator-reported success was a diagnostic command override, not a live test of this proposed commit. Offline regression, exact-head CI and original public capture functions on AWS still require verification. Independent child identity, operation-time validation, completeness, socket ownership, NAT validity, actual Scenario B, review and database persistence are not established. No host network reconfiguration or database writes are authorized by this change.

## Committed validation checkpoint — 2026-12-07 KST

Source `eb1bc06a9a39cda775bd95cafcaca2ef7877cc3e`; archive SHA256 `ef2beb94cc576842524bb095377e722e5c386e198d7b6db839c0ab28592162c5`. Kali Python 3.14.8 regression: 797 tests in 11.473 s, OK, clean. Exact-head CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47669496952), [Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47669496949), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47669496944) all success.

AWS operator reports, stock bpftrace 0.25.0, kernel 7.0.0-1014-aws, no runtime command/probe/decoder overrides or replacement binary:

| Stage | Result |
| --- | --- |
| S1 FD | P1 1, S1 9, REJECT 0, FD reused, decoder passed; 1177 bytes |
| TCP Connect | P1 1, S1 3, K1 1, X1 1, REJECT 0, 4 operations, peer matched, 0 open tracked FDs; 673 bytes |
| Same-child | Process, operation and peer match; 4 operations; max observation lag 35881 ns; kernel 673 bytes, user 727 bytes |
| Coordinated | Disposable loopback namespace, empty baseline, snapshot 1, notifications 8 datagrams/8 observations, direct tuple and notification pair matched, blockers 0, exact owned tuple delete exit 0, outside scope unchanged, isolated process success |

All four stages PASS; all ten tracked restricted AWS diagnostic checkpoints PASS. Raw private evidence was not independently inspected. #200 merged into the integration candidate at `14ea99ee5a2846f99d7e80f14a470cc6f9669967`, exact source tree unchanged. No claim of actual operation-time attribution, general socket ownership, capture completeness, NAT validity, natural expiry, audit serial binding, same-Run Scenario B or real DB persistence. These are not prerequisite claims for a labeled synthetic submission demo.

## Implementation detail

In [fixed_child_launch.py](../../../detection-correlation/detection_engine/fixed_child_launch.py), the original fixed Python program and validated internal arguments are placed in a temporary script instead of passing a quoted multiline program to the bpftrace command parser. The critical source statements are:

```python
script = "import sys\nsys.argv[1:] = " + repr(list(arguments)) + "\n" + source
compile(script, "fixed-child.py", "exec")
```

The helper uses an owner-only temporary directory (0700) and exclusive regular script creation with `O_EXCL | O_NOFOLLOW`, mode 0600. Only a validated whitespace-free path enters the child invocation. Each producer retains the context while the tracer is supervised; the file is removed during normal context unwind. The fixed trusted source and internal argument contract are essential; this is not a sandbox for arbitrary Python.

The initial AWS error demonstrates why tracer exit 0 is insufficient: the child itself failed before the expected S1 records were produced. The successful committed diagnostic required valid native framing, strict stderr and decoder checks, and the exact expected operations, rather than suppressing the warning or accepting a partial trace. [Launcher tests](../../../detection-correlation/tests/test_fixed_child_launch.py).
