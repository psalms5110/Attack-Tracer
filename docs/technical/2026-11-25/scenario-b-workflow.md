# Development Log — 2026-11-25 통합 분석·평가 실행 CLI

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 통합 분석·평가 실행 CLI |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #117](https://github.com/psalms5110/2026-fall-semester-capstone/pull/117) · [`6bce759`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6bce759fe83ae24a392c711d670a71dee929631f) |
| Base | `feat/scenario-b-diagnostics-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

기존 offline 분석, replay receipt, 구성 진단 및 독립 기회 평가를 하나의 재현 가능한 Workflow로 연결한다.

## 3. Work Performed

단일 offline CLI가 분석·receipt·aggregate diagnostics·optional exact-opportunity evaluation을 구성하고 비공개 JSON package를 기존 파일 덮어쓰기 없이 원자적으로 발행한다.

신규 생성 receipt와 별도로 보존된 prior baseline을 구분한다. 평가는 이전 package 및 독립 labels가 있어야 하며 diagnostics/evaluation도 재계산한다. nested contract 및 detected_at을 유지하고 변경된 입력·baseline을 거부한다. 새 label을 자동 생성하지 않는다.

여섯 합성 회귀 메서드에서 CLI, 비공개 출력, 부분 후보 및 metrics 보류를 검사한다. 자동 DB 저장은 포함하지 않는다.

### 세부 구현 및 입력 계약 (당시 기록)

2026-11-25 KST (development series date) / Detection & Correlation / based on #116 `c223e7c`.

### Workflow

Initial execution creates the existing analysis report, regenerates it for a receipt, and runs aggregate diagnostics. It marks receipt_scope=current_execution, not a historical verification. Evaluation is not requested and no labels are generated. For evaluation, preserve the first package privately and obtain independently reviewed opportunity labels bound to the Event snapshot. A subsequent invocation supplies the previous package and the labels; the existing report and receipt are replay-verified against current Events and review, retaining the original detected_at. Diagnostics and evaluation are recomputed; previous diagnostic/evaluation outputs are not trusted. Missing labels do not imply negative ground truth.

Each output contains the unmodified nested report, receipt, diagnostics, optional evaluation, and package status. The file contains private identifiers and hashes; do not commit or publish it. Stdout contains aggregate status/counts/blockers only. Reuse the existing exclusive hard-link publisher (mode 0600, same-filesystem temporary staging, no overwrite). Use an existing restricted output directory on a filesystem supporting hard links. No input file changes, network access, DB writes, automatic labels, or source authenticity proof. The package is not the multi-run five-file manifest; individual tools remain available, and nested report/receipt can be extracted privately when required.

### Commands (project root, implementation branch, dependencies installed)

Initial execution (use actual private paths):

```bash
umask 077
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_workflow \
  --events "${RUN_DIR:?}/reviewed/events-nginx.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-suricata.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-auditd.jsonl" \
  --review "${RUN_DIR:?}/reviewed/review.json" \
  --output "${RUN_DIR:?}/reports/workflow-initial.json"
```

Evaluation (after independent labels and preserved package are available):

```bash
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_workflow \
  --events "${RUN_DIR:?}/reviewed/events-nginx.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-suricata.jsonl" \
  --events "${RUN_DIR:?}/reviewed/events-auditd.jsonl" \
  --review "${RUN_DIR:?}/reviewed/review.json" \
  --previous "${RUN_DIR:?}/reports/workflow-initial.json" \
  --labels "${RUN_DIR:?}/labels/independent-opportunities.json" \
  --output "${RUN_DIR:?}/reports/workflow-evaluated.json"
```

Repeat --events for actual approved inputs only. --detected-at may be supplied for initial execution but not with --previous. Replay alone is supported without --labels. Exit 0 means the requested workflow executed, not proof of a complete Incident or available metrics for every target. Exit 2 for invalid input or existing output. No partial package is published on input/evaluation failure.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45643815007](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45643815007) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45643815308](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45643815308) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`README.md`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6bce759fe83ae24a392c711d670a71dee929631f/README.md) (modified)
- [`detection-correlation/detection_engine/scenario_b_workflow.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6bce759fe83ae24a392c711d670a71dee929631f/detection-correlation/detection_engine/scenario_b_workflow.py) (added)
- [`detection-correlation/tests/test_scenario_b_workflow.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6bce759fe83ae24a392c711d670a71dee929631f/detection-correlation/tests/test_scenario_b_workflow.py) (added)
- [PR #117 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/117/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

실제 Ground Truth, 원본 증거, 팀 승인 및 공용 DB는 별도이며 생성된 package 자체가 실제 공격 성공이나 수집 완전성을 보증하지 않는다.

## 7. Next Steps & Dependencies

RAW export의 prepare/analyze 경계를 연결하고 저장 및 readback을 별도 검증한다.

## 8. References

- [PR #117 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/117)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6bce759fe83ae24a392c711d670a71dee929631f)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-workflow.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

