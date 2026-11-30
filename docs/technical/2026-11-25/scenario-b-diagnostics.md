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

완전한 Scenario B 후보가 생성되지 않는 경우 원본을 노출하지 않고 조합 단계의 차단 사유를 진단한다.

## 3. Work Performed

기존 세 correlation gate 및 composition eligibility 검증을 공유하는 독립 diagnostic CLI를 추가했다. 원본 Events/review/report와 별도로 보존한 receipt를 요구하며 변경된 분석 결과를 그대로 신뢰하지 않는다.

source/detection/review-link/stage candidate의 집계 및 0개/복수 후보, disconnected anchor의 blocker를 구분한다. 후보가 없어도 센서 미수집이나 공격 부재, 인과관계를 추론하지 않는다. 출력에 ID·원본 로그·review reference를 복사하지 않으며 잘못된 입력에는 diagnostic JSON을 발행하지 않는다.

일곱 합성 회귀 메서드로 집계, 차단 및 개인정보 비노출을 검사한다. 기존 report/receipt/storage schema와 탐지 정책은 유지한다.

### 세부 구현 및 입력 계약 (당시 기록)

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

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`README.md`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/c223e7c94bda3548d9128a054adc0b5099b1f3a4/README.md) (modified)
- [`detection-correlation/detection_engine/scenario_b.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/c223e7c94bda3548d9128a054adc0b5099b1f3a4/detection-correlation/detection_engine/scenario_b.py) (modified)
- [`detection-correlation/detection_engine/scenario_b_diagnostics.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/c223e7c94bda3548d9128a054adc0b5099b1f3a4/detection-correlation/detection_engine/scenario_b_diagnostics.py) (added)
- [`detection-correlation/tests/test_scenario_b_diagnostics.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/c223e7c94bda3548d9128a054adc0b5099b1f3a4/detection-correlation/tests/test_scenario_b_diagnostics.py) (added)
- [PR #116 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/116/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

진단은 입력과 현재 규칙의 구성 상태를 설명한다. 실제 센서 완전성, 누락된 공격 및 현장 인과관계를 입증하지 않는다.

## 7. Next Steps & Dependencies

기존 분석·replay와 선택적 독립 평가를 하나의 private Workflow로 연결한다.

## 8. References

- [PR #116 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/116)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/c223e7c94bda3548d9128a054adc0b5099b1f3a4)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-diagnostics.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

