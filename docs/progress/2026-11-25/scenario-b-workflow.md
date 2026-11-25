# Scenario B private offline workflow

2026-11-25 KST (development series date) / Detection & Correlation / based on #116 `c223e7c`.

## Baseline and objective

#116 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45640859249) and [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45640859293) completed successfully. The individual analysis, replay, diagnostic and exact opportunity evaluation modules require separate invocations and file management. Add an orchestration CLI without changing their contracts or enabling persistence.

## Workflow

Initial execution creates the existing analysis report, regenerates it for a receipt, and runs aggregate diagnostics. It marks receipt_scope=current_execution, not a historical verification. Evaluation is not requested and no labels are generated. For evaluation, preserve the first package privately and obtain independently reviewed opportunity labels bound to the Event snapshot. A subsequent invocation supplies the previous package and the labels; the existing report and receipt are replay-verified against current Events and review, retaining the original detected_at. Diagnostics and evaluation are recomputed; previous diagnostic/evaluation outputs are not trusted. Missing labels do not imply negative ground truth.

Each output contains the unmodified nested report, receipt, diagnostics, optional evaluation, and package status. The file contains private identifiers and hashes; do not commit or publish it. Stdout contains aggregate status/counts/blockers only. Reuse the existing exclusive hard-link publisher (mode 0600, same-filesystem temporary staging, no overwrite). Use an existing restricted output directory on a filesystem supporting hard links. No input file changes, network access, DB writes, automatic labels, or source authenticity proof. The package is not the multi-run five-file manifest; individual tools remain available, and nested report/receipt can be extracted privately when required.

## Commands (project root, implementation branch, dependencies installed)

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

## Verification and limits

Six new synthetic test methods cover exact existing output preservation, verified baseline evaluation, partial candidates/withheld metrics, mismatches and timestamp rejection, untrusted previous diagnostic sections, and CLI privacy/no overwrite/failed output. New CI pending. No actual Lab evaluation, team DB changes, progress percentage change, or main merge. Repeated replay costs are not optimized; prioritize correctness and existing contract compatibility.
