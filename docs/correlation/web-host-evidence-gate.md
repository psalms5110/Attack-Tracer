# Web → Host Correlation — 검토 기반 초기 게이트 v0.1.0

> **문서 통합 주석 (2026-11-25 KST):** [PR #89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/2cdd25029df9912844daf28eb2817fa116e2025e/docs/correlation/web-host-evidence-gate.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45408532517)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 외부 연결 검토와 단일 Run 실측이 필요하다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


상태: 합성 테스트 작성, CI 미확인. PR #87의 DET-003을 기반으로 하는 별도 검토 브랜치.
실제 auditd 정규화 및 요청-프로세스 추적 증거는 확보·검증하지 않았다.

## Visual overview

```mermaid
flowchart TD
    W["DET-002 · Suricata HTTP"] --> G["Evidence gate"]
    H["DET-003 · auditd process exec"] --> G
    R["Reviewed Run + request/process evidence"] --> G
    G --> V{"Snapshot / rule replay / order / unique pair"}
    V -->|Pass| C["Inferred Web → Host candidate"]
    V -->|Missing or ambiguous| N["No link"]
    V -->|Invalid or inconsistent| E["Reject input"]
    C --> L["Not proof of compromise"]
```

## Required inputs

- Existing verified_run v0.1.0 manifest, all listed normalized Events, full
  relevant Detection collection and one reviewed ServiceIdentity from DET-003.
- Separate private reviewed_links array. Each object requires run_id,
  web_event_id, host_event_id, review_ref, web_event_sha256, host_event_sha256,
  request_process_mapping_checked (true). Hashes are the event_fingerprint()
  SHA-256 of sorted-key compact UTF-8 JSON of the normalized Event snapshot.
  This detects snapshot differences, not authenticity or original log integrity.
- The independent review must establish the HTTP target/service/container
  mapping and actual request-to-process evidence, e.g. a traceable request
  identity and verified process lineage, including clock/namespace context.
  Do not create a review from timestamps, IP proximity or matching UID alone.
  All competing reviewed links must be supplied; this code cannot prove
  completeness or authenticate reviewer assertions. No real review data in Git.

## Conditions

Use only a traceable Suricata HTTP DET-002 and auditd DET-003, exact regenerated
Detection results, valid target address and service identity, same reviewed Run,
matching snapshot digests, unique 1:1 reviewed association and strict observed
order within 60 seconds (initial policy; configurable up to 3600). Same-time
observations or out-of-window pairs are not linked. Invalid inputs fail closed.
No reviewed link or Run returns no candidates; ambiguous links return none
for affected pairs. The module does not infer links from raw logs.

Output follows the existing internal candidate shape, with relation_type
candidate_web_precedes_host and evidence_kind inferred. No source IP, UID,
process path, review reference, digest or raw evidence in output. No Incident
creation, DB writes, API changes or provenance storage in this stage.
The existing Recon-Web handoff is not reused as a Web-Host handoff.

## Verification and remaining work

12 synthetic test methods cover successful pair, no review, invalid run,
changed snapshot, missing/duplicate inputs, rule replay, identity, time,
ambiguity, deterministic output, malformed inputs and wrong HTTP source.
This is an external-review-gated adapter, not an autonomous causal inference
engine. Lab and Backend must agree on the actual auditd mapping and evidence
collection before real verification. Host → Outbound needs its own reviewed
process/socket evidence. Full Scenario B and accuracy assessment remain open.
