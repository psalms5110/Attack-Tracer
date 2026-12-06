# RAW auditd execution ingestion — prototype v0.1.0

> **문서 통합 주석 (2026-11-25 KST):** [PR #96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6a751035ba7dbe85177645d66bfe61c79a14f85e/docs/data/auditd-execution-ingestion.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427943112)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. #87 기반 독립 CI 검증이며 #95와 결합된 RAW→UI 검증이 아니다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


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

## 후속 CLI 연결 제안 — PR #100

[PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100)에서 기존 ingestion CLI에 아래 세 옵션을 함께 지정할 수 있도록 확장했다. 기존 Nginx/Suricata 필수 옵션은 그대로 유지한다. 이 코드는 아직 main에 병합되지 않았다. #99 기반 신규 CI 확인 및 팀 리뷰가 필요하다.

| 옵션 | 의미 |
| --- | --- |
| `--auditd` | 검토된 단일 호스트의 불변 RAW 로그 파일 경로 |
| `--auditd-source-id` | 해당 export에 고정된 고유 ID |
| `--auditd-host` | 독립적으로 확인한 호스트 ID |

세 source ID는 고유해야 한다. 출력은 기존 네 개 보고서와 `events-auditd.jsonl`, `errors-auditd.jsonl`이며, 원본 인자와 auditd 오류 원문은 제외한다. 비어 있지 않은 입력 레코드는 Event/오류/지원 범위 외로 나누어 집계한다. 지원 범위 외는 정상 판정이 아니며 record-level 오류가 있더라도 보고서 작성 자체는 성공할 수 있다. 파일 수준 실패나 기존 출력 파일 충돌 시 보고서를 덮어쓰지 않는다. 출력은 제한된 로컬 디렉터리에 저장해야 하며 Nginx/Suricata의 기존 오류 정제 정책은 변경하지 않았다. DET-003 JSONL 연결은 합성 테스트 대상이고, 전체 RAW→UI 및 실측은 별도다.
