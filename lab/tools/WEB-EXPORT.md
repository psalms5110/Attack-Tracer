# WEB-001 / WEB-002 sanitized HTTP candidate export

> 2026-12-05 integrated candidate: restores the historical offline exporter and adds private POSIX path/file checks, strict UTF-8 and gzip failure handling, duplicate physical-file rejection, input metadata stability checks and cleanup of newly created partial outputs. Only use existing authorized immutable exports outside Git. The output parent must already be owned mode 0700 and the destination must not exist. This is not atomic publication or protection against concurrent malicious path changes/ACLs; no actual historical original has been inspected. Flow IDs in the supported EVE input are positive uint64 JSON integers. New CI pending. Historical integration note below describes the earlier state.

> **문서 통합 주석 (2026-11-25 KST):** [PR #21](https://github.com/psalms5110/2026-fall-semester-capstone/pull/21)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/60a2e08ec10f852198d534066ed281b6c185f2c3/lab/tools/WEB-EXPORT.md)를 보존한다. 이번 문서 통합에서는 해당 초기 코드의 실행이나 CI를 재검증하지 않았다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 초기 WEB 샘플 정제 도구 제안이다. 당시 기록이며 실제 로그 보존 상태나 현재 .gitignore 보장을 뜻하지 않는다. 승인된 비공개 저장소에서만 검토하고 원문/민감정보를 커밋하지 않는다.


This tool prepares the **first reviewable, sanitized dataset candidate** from the previously documented, separate DVWA test runs on 2026-10-24 UTC.

Source notes:
- [Kali experiment record](../scenarios/kali-validation-2026-10-25/README.md)
- [Observed summary](../scenarios/kali-validation-2026-10-25/observation-summary.csv)
- [Development log](../../docs/progress/2026-10-25/telemetry-lab-kali-scenario-execution.md)

## Why it exists

The lab has recorded six HTTP observations in total: WEB-001 SQLi test (3) and WEB-002 Command Injection test (3). However, the corresponding sanitized raw Nginx/Suricata datasets have **not** been committed. This offline exporter checks whether the original files still contain the exact documented requests and makes minimal, reduced-field candidate copies.

It does **not** create traffic, change live services, claim an IDS alert, prove exploitation or automatically establish final Ground Truth.

## 1. Unit tests (VS Code integrated terminal on Kali)

```bash
python3 -m unittest discover -s lab/tools -p 'test_export_web_samples.py' -v
```

The tests use fabricated source addresses and local temporary log files; **they are not the original AWS experiment logs**.

## 2. Inspect log retention first (AWS SSH terminal)

```bash
sudo find /var/log/nginx /var/log/suricata -maxdepth 1 -type f \
  \( -name 'access.log*' -o -name 'eve.json*' \) -printf '%p\t%k KB\n' | sort
```

Check whether files covering **2026-10-24 UTC** still exist, including `.1` and `.gz` rotations. Listing files does not establish that the six events are retained. Do not print raw lines to chat, GitHub, or a public terminal transcript.

If original logs are missing, stop and record the retention gap; do **not** fabricate evidence or retroactively re-label a new experiment as WEB-001/WEB-002.

## 3. Run on authorized, privately held input copies

Copy raw files only to an authorized, access-restricted workspace, not to the Git repository or a shared team directory. Run the exporter where those input files are legitimately readable:

```bash
python3 lab/tools/export_web_samples.py \
  --nginx /PRIVATE/INPUT/access.log /PRIVATE/INPUT/access.log.1.gz \
  --suricata /PRIVATE/INPUT/eve.json /PRIVATE/INPUT/eve.json.1.gz \
  --output-dir /PRIVATE/OUTPUT/web-20261024
```

Use **only the actual existing source paths**. It is fine to supply just one file per source, or multiple rotated files; `.gz` files are supported. Input files must be canonical absolute, regular, single-link, owner-readable, owner-only files outside Git. The output directory must not already exist and its existing parent must be private. Unsupported nonblank Nginx lines or malformed EVE envelopes block export; do not silently repair the original. Plain/gzip files are supported; file metadata comparison is not a completeness or authenticity proof. The tool does not copy original logs into the output.

Expected success message (only when all observations really match):

```text
PASS: 6 documented requests matched in each source (WEB-001=3, WEB-002=3)
```

On mismatch, missing evidence, duplicate requests, differing response status or inconsistent client/server IP mapping, the tool stops instead of silently guessing. Time tolerance is 3 seconds by default and can be tuned to 0–10 seconds for a documented reason.

## 4. What the candidate output contains

Written into a newly created mode-700 directory, with mode-600 files:

| File | Meaning |
|---|---|
| `web-001-002-nginx.log` | Six sanitized standard-combined HTTP observations, original timestamp/method/URI/status/size; real IP and headers removed |
| `web-001-002-suricata.jsonl` | Six allowlisted EVE HTTP observations; example IPs and synthetic flow IDs preserve grouping |
| `web-001-002-candidate-matches.csv` | Correspondence with documented experimental steps, including evidence limitations |

The output addresses `192.0.2.10` and `192.0.2.20` are documentation-only placeholders. Non-HTTP EVE records, raw cookies, body, credentials, User-Agent, hostnames, XFF, and actual network addresses are not exported.

**Caution:** Nginx HTTP POST access records do not contain POST bodies. The WEB-002 normal/test POST step attribution comes from the original experiment sequence and UI notes, **not captured POST payloads**. The final Ground Truth must cite that distinction; the CSV here is explicitly a candidate matching manifest.

The existing observed command execution in the DVWA UI is **not** new auditd host evidence; auditd remains unverified. WEB-001 and WEB-002 were distinct experiments and must not automatically become one Incident.

## 5. Review before any Git commit

1. Independently check that six expected requests and time/status pairs match the source evidence.
2. Check the candidate files manually for secrets and unwanted values, regardless of automated filtering.
3. Compare the observed labels and POST input sequence against the lab operator's contemporaneous notes.
4. Only after approval, copy a deliberately reviewed sanitized sample to `lab/samples/` and draft a separately reviewed experiment-specific Ground Truth file.
5. Do not commit files from `lab/private/`, `lab/raw/`, or `lab/exports/`. Their folders are ignored by `lab/.gitignore`.

This phase ends when actual source files have been checked and signed off; generating candidate files alone is not the final data handoff.
