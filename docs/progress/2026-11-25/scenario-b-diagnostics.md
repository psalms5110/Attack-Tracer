# Development Log — 2026-11-25 Scenario B 구성 실패 진단

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Scenario B 구성 실패 진단 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #116](https://github.com/psalms5110/2026-fall-semester-capstone/pull/116) · [`c223e7c`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/c223e7c94bda3548d9128a054adc0b5099b1f3a4) |
| Base | `fix/incident-mapper-compatibility-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

Scenario B 전체 후보가 구성되지 않을 때 어떤 연결 또는 증거가 부족한지 파악한다.

## 3. Work Performed

재실행 검증된 분석 결과에서 단계별 구성 상태와 관계 부족·차단 사유를 집계하고 기존 후보를 변경하지 않는 진단을 추가했다.

2026-11-25 KST / Detection & Correlation / stacked on #115 `eb5fb5a`.

### Baseline and gap

#115 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45637642238) and [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45637642690) completed successfully. Existing Scenario B returns no complete candidate if any of three correlation gates does not emit exactly one candidate, or adjacent anchors differ. The offline preview does not distinguish these conditions.

### Implementation

Share existing gate invocation and composition-blocker logic between reconstruction and a separate diagnostic module. Existing gate policy, output schemas, identifiers, replay receipts, storage and evaluation behavior remain unchanged. Diagnostics require the original reviewed Events, review, report and separately preserved receipt, then independently verify the report and compare the receipt before returning aggregate counts.

| Code | Meaning |
| --- | --- |
| no_emitted_candidate | Gate emitted zero candidates, not proof of missing logs or no attack |
| multiple_emitted_candidates | Gate emitted more than one candidate; no selection |
| disconnected_anchor | Each gate emitted one candidate, but adjacent Event or Detection identity differs |

When any gate cardinality fails, anchor checks are not performed. Ambiguity suppressed inside a gate may yield zero candidates. Review-link and source counts support investigation but do not prove why a gate rejected a link or whether original capture was complete. Invalid or mismatched input fails with exit 2 and no diagnostic JSON. No labels, raw data, identifiers, hashes, timestamps or review references are exported.

### Execution (implementation branch; project root; existing dependencies)

```bash
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_diagnostics \
  --events "${RUN_DIR:?}/reviewed/events-nginx.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-suricata.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-auditd.jsonl" \
  --review "${RUN_DIR:?}/reviewed/review.json" \
  --report "${RUN_DIR:?}/reports/scenario-b-preview.json" \
  --receipt "${RUN_DIR:?}/reports/replay-receipt.json"
```

Use actual approved private file paths outside Git. Exit 0 means diagnostic execution succeeded, not necessarily a complete Incident. No DB or network access, no writes. Receipt is not authentication.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45640859293](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45640859293) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45640859249](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45640859249) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification and limitations

Seven new synthetic test methods cover complete replay, missing reviewed links, absent host observation, competing reviewed links and disconnected anchors, multiple emitted candidate composition guard, altered inputs/receipt and CLI behavior. Existing full replay and storage regression remain required. New-head CI pending; no actual Lab logs, measured evaluation, team DB or main merge. No progress percentage change.

## 5. Deliverables

- [PR #116 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/116/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

실패 이유가 증거 부재와 실제 공격 부재를 동일시하지 않으며 후보를 자동으로 승격하지 않는다.

## 7. Next Steps & Dependencies

진단을 독립 평가 및 Workflow의 보고 경로에 연결한다.

## 8. References

- [PR #116 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/116)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/c223e7c94bda3548d9128a054adc0b5099b1f3a4)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-diagnostics.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](../../release-readiness.md)

