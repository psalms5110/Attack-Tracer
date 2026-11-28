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

분석·진단·평가를 개별 도구에서 실행하는 대신 동일 검토 입력으로 일관된 private Workflow를 구성한다.

### Baseline and objective

#116 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45640859249) and [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45640859293) completed successfully. The individual analysis, replay, diagnostic and exact opportunity evaluation modules require separate invocations and file management. Add an orchestration CLI without changing their contracts or enabling persistence.

## 3. Work Performed

기존 offline 분석과 composition diagnostics, 독립 기회 평가 및 replay 검증을 하나의 실행 흐름으로 연결했다. 원본 review 및 labels를 자동 생성하지 않고 결과의 참조와 재현성 경계를 유지한다.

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

### Verification and limits

Six new synthetic test methods cover exact existing output preservation, verified baseline evaluation, partial candidates/withheld metrics, mismatches and timestamp rejection, untrusted previous diagnostic sections, and CLI privacy/no overwrite/failed output. New CI pending. No actual Lab evaluation, team DB changes, progress percentage change, or main merge. Repeated replay costs are not optimized; prioritize correctness and existing contract compatibility.

## 5. Deliverables

- [PR #117 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/117/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

실측 Ground Truth와 실제 전체 Run, 자동 저장·배포 및 팀 승인과 구분한다.

## 7. Next Steps & Dependencies

RAW prepare/analyze 경로를 연결하고 검토된 결과의 저장을 별도로 진행한다.

## 8. References

- [PR #117 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/117)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6bce759fe83ae24a392c711d670a71dee929631f)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-workflow.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](../../release-readiness.md)

