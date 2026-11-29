# Development Log — 2026-11-26 RAW → 검토 → Workflow

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Backend |
| Task | RAW → 검토 → Workflow |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #118](https://github.com/psalms5110/2026-fall-semester-capstone/pull/118) · [`7807a5d`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7807a5df2af5d0463840d0297801501c1748739a) |
| Base | `feat/scenario-b-workflow-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

실제 형식의 RAW export에서 검토된 Common Event와 Workflow로 이어지는 입력 경로를 구성한다.

## 3. Work Performed

원본 snapshot, prepare 산출물과 독립 review를 검증한 뒤 기존 분석/평가 계약에 연결한다. 원본과 검토 결과를 임의 생성하거나 바꾸지 않는다.

2026-11-26 KST / Detection & Correlation + Backend handoff / #117 `6bce759`.

### Baseline and purpose

#117 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45643815308) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45643815007) CI completed/success. Connect existing Nginx/Suricata/auditd ingestion functions to the existing reviewed workflow without replacing the independent Lab review gate.

### Two steps

1. Prepare exactly three immutable, pre-scoped single-Run raw exports. Use distinct stable source identifiers and explicit auditd host. Store raw SHA-256 before/after ingestion, normalized Event snapshot and digest, counts of errors and auditd records outside projection. No automatic review or detection.
2. Independently inspect original exports and prepare package, reconcile all records and obtain the actual review.json according to [Lab handoff](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-lab-handoff.md). Re-ingest original exports and compare the complete preserved package, then validate explicit reviewed source configuration and exact Run membership using the existing workflow. No automatic subset selection; this conservative route is for exports already scoped to one Run. For wider exports use existing reviewed-JSONL procedure with separately documented selection and exclusions.

### Execution

Project root, implementation branch, existing dependencies and restricted directories outside Git. Set actual approved variables first. Example:

```bash
umask 077
export PYTHONPATH=backend:detection-correlation
raw_args=(--nginx "${RUN_DIR:?}/raw/nginx.log"
  --suricata "$RUN_DIR/raw/eve.json"
  --auditd "$RUN_DIR/raw/audit.log"
  --nginx-source-id "${NGINX_SOURCE_ID:?}"
  --suricata-source-id "${SURICATA_SOURCE_ID:?}"
  --auditd-source-id "${AUDITD_SOURCE_ID:?}"
  --auditd-host "${AUDITD_HOST:?}")
python -m detection_engine.scenario_b_raw_workflow prepare "${raw_args[@]}" \
  --output "$RUN_DIR/normalized/raw-preparation.json"
# STOP: independent evidence review and actual review.json required.
python -m detection_engine.scenario_b_raw_workflow analyze "${raw_args[@]}" \
  --prepared "$RUN_DIR/normalized/raw-preparation.json" \
  --review "$RUN_DIR/reviewed/review.json" \
  --output "$RUN_DIR/reports/workflow-initial.json"
```

Prepare exit 0 = review required; exit 3 = report with ingestion errors published privately, analysis blocked. Exit 2 = invalid/unreadable/mismatched input or existing output. Analyze exit 0 = workflow execution, not necessarily a complete candidate. Output mode 0600 and exclusive publication; existing files never overwritten. Private packages contain Event values and hashes; stdout is aggregate only. Existing workflow package remains unchanged, retain preparation package and approved review separately. For evaluation use the existing reviewed Event JSONL workflow with independent labels; no new evaluation or DB switch.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45652340927](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45652340927) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45652340908](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45652340908) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Scope and verification

Hashes and exact regeneration do not authenticate capture, prove independence or protect against adversarial file races. Use immutable files on a trusted filesystem; parser limitations, skipped/blank records and capture completeness still need external review. Existing parser semantics and identity derivation are unchanged. Errors are counted by type without raw error messages; use existing private ingestion error reports for record-level remediation. No automatic correction, evidence fabrication or source authentication. Seven synthetic tests cover full RAW-format candidate, changed bytes with same Event snapshot, tampered package and scope, ingestion errors, repeated sources, partial chain, private CLI/no overwrite. New CI pending; no real Lab execution, team DB, main merge, or percentage change.

## 5. Deliverables

- [PR #118 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/118/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

합성 RAW의 재현은 실제 연속 Run 및 공격 인과관계의 증거가 아니다.

## 7. Next Steps & Dependencies

검토된 결과의 원자적 저장 및 재조회 경로를 연결한다.

## 8. References

- [PR #118 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/118)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7807a5df2af5d0463840d0297801501c1748739a)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-raw-workflow.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

