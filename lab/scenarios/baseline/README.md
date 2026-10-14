# BASE-001 — Normal Traffic Baseline

## 1. Overview

BASE-001 is a normal-traffic dataset collected from the project's
AWS-based DVWA test environment.

The purpose of this dataset is to establish a reference for normal
web activity before evaluating attack detection and event correlation.

- Scenario ID: BASE-001
- Date: 2026-10-14
- Time range: 12:48:02–12:48:54 UTC
- Traffic label: normal
- DVWA security level: Low
- Log sources: Nginx Access Log, Suricata EVE JSON
- Time standard: UTC

## 2. Test Environment

The experiment was performed in an isolated, authorized lab.

- Client: Kali Linux
- Server: AWS EC2 (Ubuntu)
- Web application: DVWA
- Web entry point: Nginx reverse proxy
- Network monitoring: Suricata on tailscale0
- Network access: Tailscale

The IP addresses in the published samples are anonymized:

- 192.0.2.10 — Test client
- 192.0.2.20 — Lab server

These are documentation-only addresses, not the original lab IPs.

## 3. Test Procedure

The following actions were performed through a web browser:

1. Opened the DVWA Home page.
2. Opened the Instructions page.
3. Opened the SQL Injection page.
4. Submitted the normal user ID `1`.
5. Opened the Command Injection page.
6. Submitted the normal IP address `127.0.0.1`.
7. Returned to the Home page.
8. Logged out.
9. Observed the redirect to the login page.

Although the application contains intentionally vulnerable pages,
this scenario uses benign inputs and is labeled as normal traffic.

## 4. Dataset Files

| File | Description | Records |
|---|---|---:|
| [ground-truth.csv](ground-truth.csv) | Recorded actions and expected labels | 9 |
| [Nginx sample](../../samples/nginx/baseline-001.log) | Sanitized Nginx access log | 9 |
| [Suricata sample](../../samples/suricata/baseline-001.jsonl) | Selected and sanitized HTTP events | 9 |

The CSV contains one additional header line.

## 5. Validation Results

Nine HTTP requests were identified in both the Nginx and Suricata logs.

The requests were compared using:

- HTTP method
- Request path and query string
- HTTP response status
- Source and destination context
- Event timestamps

The observed requests were consistent across both log sources.
Timestamp precision and recording points differ, so their timestamps
are not necessarily identical.

This establishes cross-source observations of the same normal
web activity. It does not establish a universal request identifier.

## 6. Ground Truth and Labeling

All nine recorded requests are labeled `normal`.

The label is based on the controlled actions performed during
the experiment, not merely on the HTTP response status.

The Command Injection form submission used the normal input
`127.0.0.1`. This value is documented from the performed action;
the HTTP POST body is not included in the Nginx access sample.

The timestamps in ground-truth.csv were reconstructed from the
observed access logs after the experiment.

## 7. Data Sanitization

Before inclusion in the repository:

- Client and server IP addresses were replaced consistently.
- PHP session identifiers in the Nginx sample were redacted.
- Only selected Suricata HTTP fields were exported.
- Original system log files were not modified.

The Suricata sample is a reduced-field JSONL dataset, not a complete
copy of the original EVE JSON events.

Because session identifiers were redacted, session-based correlation
cannot be evaluated using this published sample alone.

## 8. Scope and Limitations

- This is a small, controlled baseline, not a statistically
  representative model of general user behavior.
- No attack was intentionally performed in this scenario.
- Only Nginx and Suricata HTTP events are included.
- Host-level auditd events are outside this dataset's scope.
- Matching requests across log sources does not by itself prove
  malicious activity or an incident.
- Detection rules must also be evaluated with additional normal,
  benign-noise, and attack scenarios.

## 9. Intended Use

This dataset can be used to:

- Develop and test Nginx and Suricata parsers.
- Validate timestamp and field normalization.
- Exercise cross-source event matching.
- Check whether detection rules incorrectly flag benign activity.
- Provide reference data for later attack-scenario comparisons.
