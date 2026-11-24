# RAW auditd execution ingestion — prototype v0.1.0

> **문서 통합 주석 (2026-11-25 KST):** [PR #96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6a751035ba7dbe85177645d66bfe61c79a14f85e/docs/data/auditd-execution-ingestion.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427943112)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. #87 기반 독립 CI 검증이며 #95와 결합된 RAW→UI 검증이 아니다. [최신 검증 기준선](../project-status-2026-11-25.md).


Status: implementation and synthetic tests authored; CI pending. Based on
#87 (DET-003). Independent of the Scenario B browser branch.

## Evidence and scope

The Lab note docs/progress/2026-11-02/telemetry-lab-auditd-validation.md
reports real auditd SYSCALL collection. The checked-in
lab/scenarios/scenario-b/auditd-events.log is a synthetic CSV with timestamp,
syscall, uid, comm, args, not a RAW Linux Audit export. It does not establish
effective UID, execution success, executable path or timezone. Do not feed
it to this parser or manufacture the missing fields.

Supported initial input: immutable single-host RAW audit export, SYSCALL
execution records (x86-64 or AArch64 native ABI only). Kernel audit epoch
timestamp/serial, architecture-specific syscall number, explicit success
flag, numeric euid and actual exe field (quoted conservative ASCII path or
hex-encoded equivalent). No fallback from comm, uid, auid, audit key or argv.
Unknown architecture, malformed/duplicate fields, unset euid, unsupported
paths and enriched formats are rejected. Non-exec syscalls and auxiliary
record types are outside scope and skipped, not classified as benign.
No EXECVE/PATH/PROCTITLE/SOCKADDR reconstruction, other ABI support or
cross-export deduplication. Duplicate supported timestamp/serial within an
export withholds both records. Source and host must be independently reviewed;
optional node prefix must match the supplied host. This is not authentication.

## Mapping

| RAW SYSCALL | Common Event |
| --- | --- |
| audit epoch timestamp | timestamp (UTC) |
| explicit reviewed host | host |
| exe | process |
| architecture and syscall number | source_fields.arch / syscall_number / syscall |
| success=yes/no | source_fields.success boolean |
| euid | source_fields.euid |
| audit serial | source_fields.audit_serial |
| source ID and file line | raw_ref |

category=host, action=process_exec, source=auditd. User, network and HTTP
fields are null. raw_event is intentionally null, and no raw arguments or
free text are copied to source_fields or error reports. Actual executable
path and host remain internal Common Event fields; restricted access and
retention are still required. This does not authorize publication of raw logs.

Call app.ingestion.auditd.ingest_auditd_file(path, source_id=..., host=...).
It returns the existing IngestionReport with deterministic source/line
identity; keep the immutable file separately under restricted access. No
change to existing required Nginx/Suricata CLI inputs or automatic DB writes.
DET-003 is called separately with the reviewed ServiceIdentity. Success=no
remains an observation but does not satisfy the detector.

## Validation

12 synthetic tests cover raw-format parsing, schema, actual DET-003 replay,
architecture, success, euid, path, malformed records, CSV rejection,
traceability, error privacy, duplicate observations, host/partition and
determinism. Existing detection workflow runs the tests. Real sample,
host/UID review, request/process/socket evidence and CLI/DB orchestration
remain separate. No real Lab or shared DB changes.

References:
- https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/7/html/security_guide/sec-understanding_audit_log_files
- https://github.com/torvalds/linux/blob/master/arch/x86/entry/syscalls/syscall_64.tbl
- https://github.com/torvalds/linux/blob/master/include/uapi/asm-generic/unistd.h
