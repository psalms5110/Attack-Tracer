# DET-003 — Suspicious Host Activity (proposal v0.1.0)

> **문서 통합 주석 (2026-11-25 KST):** [PR #87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/7df622fe18008035bc9cf6e7e33bfe834bd1fd51/docs/detection/host-det003.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45402818982)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 후속 #96에서 RAW 형식 auditd 합성 입력 계약을 별도로 검증했다. 실측 서비스 계정 및 요청-프로세스 대응은 남아 있다. [최신 검증 기준선](../project-status-2026-11-25.md).


Status: independent prototype; synthetic tests written, CI pending at authoring.
No auditd parser integration or real Lab validation.

## Basis and gap

The current detection scope leaves Host Activity deferred. The 2026-11-02 Lab
record reports real host auditd collection of execve/process_execution; the
Scenario B validation document explicitly limits its host correlation to a
static simulation. Backend common_event.py currently implements only Nginx
and Suricata normalization. A host-side whoami test does not prove DVWA
execution, and simulated accuracy is not real detector performance.

## Proposed input mapping for Backend/Lab review

| Field | Required meaning |
| --- | --- |
| source_type / event_category / event_action | auditd / host / process_exec |
| host | independently reviewed host identity |
| process | exact observed executable path (audit exe, not comm or argv) |
| source_fields.syscall | architecture-resolved execve or execveat string |
| source_fields.success | actual boolean syscall success |
| source_fields.euid | numeric effective UID, not login UID (auid) |
| raw_ref | collection partition and traceable logical audit event locator |

Group raw audit records by verified audit event identity in a future adapter;
do not treat SYSCALL/EXECVE/PATH records as independent executions. Normalize
architecture, UID namespace and container/host identity explicitly. The
existing process_execution audit key is not by itself a normalized action.
Missing fields do not match. This mapping is a proposal, not a claim about
current Backend output. Do not feed raw or simulated audit logs as real data.

## Rule

Caller must supply ServiceIdentity(source_id, host, euid) from a reviewed Lab
mapping; no built-in service UID, root, or wildcard. Match only exact listed
shell executable paths and successful exec under that identity. Normal service
scripts may also match, while other executables, paths, failed exec and missing
coverage may be missed. No attack success, shell parent, container ownership,
HTTP linkage or outbound inference is asserted. No UID, host, executable path,
raw reference or arguments are copied into Detection output. Severity low,
confidence null, assessment suspicious_activity. One stable ID per rule,
version and Event ID. No change to existing CLI or aggregate rule behavior.

## Next gates

Lab and Backend confirm actual audit mapping and service/container identity;
validate with independent normal and reviewed suspicious execution examples,
report unobservable cases separately from TN/FN, then verify correlation
using same-run host/container identity, request evidence and clocks. Time
proximity alone is insufficient. DET-004 and automatic Incident inclusion
remain outside this PR. No schema migration or shared DB access.
