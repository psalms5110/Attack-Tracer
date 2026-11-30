# Development Log — 2026-11-26 Workflow → PostgreSQL 저장·재조회

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Backend |
| Task | Workflow → PostgreSQL 저장·재조회 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #119](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119) · [`e9f496e`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/e9f496e594f47bf4f14fa4ee4353597d3157ff9b) |
| Base | `feat/scenario-b-raw-workflow-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

검토된 Workflow 산출물을 명시적인 저장과 재조회로 연결한다.

## 3. Work Performed

offline plan, 명시적 insert-only, 읽기 전용 verify 모드를 추가하고 기존 atomic persistence/replay를 재사용한다. 격리 loopback DB와 명시적 확인을 요구하고 uncertain insert와 readback 실패를 구분한다.

2026-11-26 KST / Detection & Correlation / #118 baseline `7807a5d`.

#118 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45652340927) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45652340908) CI completed successfully.

### Design

Use existing complete candidate replay and atomic ten-table insert, with no schema changes, no automatic reuse or overwrite. A previous private workflow package and original reviewed Events/review are required. The CLI independently replays and compares the preserved report/receipt before connection; the evaluation section is not authorization. Plan is offline. Insert requires explicit confirmation and a private URL environment variable plus independently approved DB name. Verify only reads Incident, graph and private Reason binding. No automatic retry, repair, deletion, migration or API write endpoint.

The CLI accepts only explicit postgresql+psycopg URLs on 127.0.0.1 with explicit port, user and password, matching database name, and no URL query overrides. Intended for an authorized local test database; loopback does not itself prove isolation (a tunnel could point elsewhere). Review the destination before use; do not use the shared Lab database without team approval. Existing programmatic persistence/reuse APIs remain unchanged. Schema and migrations must already be applied by the responsible owner.

### Usage

Project root, isolated venv, private files outside Git. Set RUN_DIR to actual approved directory. Commands are examples, not executed against Lab.

```bash
export PYTHONPATH=backend:detection-correlation
inputs=(--events "${RUN_DIR:?}/reviewed/events-nginx.jsonl"
  --events "$RUN_DIR/reviewed/events-suricata.jsonl"
  --events "$RUN_DIR/reviewed/events-auditd.jsonl"
  --review "$RUN_DIR/reviewed/review.json"
  --package "$RUN_DIR/reports/workflow-initial.json")
python -m detection_engine.scenario_b_persistence_workflow plan "${inputs[@]}"
```

Only after explicit approval and local database configuration (CAPSTONE_PRIVATE_PG_URL provided privately; do not echo, commit or place its value on command line):

```bash
target=(--database-url-env CAPSTONE_PRIVATE_PG_URL --expected-database "${APPROVED_DB_NAME:?}")
python -m detection_engine.scenario_b_persistence_workflow insert "${inputs[@]}" "${target[@]}" --confirm-insert
python -m detection_engine.scenario_b_persistence_workflow verify "${inputs[@]}" "${target[@]}"
```

Exit 0 means requested operation succeeded. 2 means preflight/destination/standalone readback error. 3 means insert returned successfully but subsequent readback failed; transaction is already committed, do not retry insert. 4 means insert attempt failed or commit outcome uncertain; investigate using read-only verify and database owner before retrying. A process/network failure can also leave outcome uncertain; do not assume exit failure implies rollback. Stdout contains aggregate counts and status, no credentials, IDs or hashes. Readback uses separate repository reads and expects no concurrent editing; not a full Event/Detection row audit or later review status verification. Receipt and original evidence must remain private. For RAW workflow, use exact prepared Events as reviewed JSONL, retaining preparation package separately.

### Tests and status

Six synthetic test methods cover offline plan, invalid/incomplete input, destination/confirmation checks, post-commit readback failure, verify-only and altered graph. Extend existing disposable PostgreSQL integration test to invoke the package-based insert and readback on its already guarded CI database, preserve API assertions, and reject altered private binding. New CI pending; no actual DB connection or migration performed by this development task, no main merge or real Lab evaluation.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45657926801](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926801) | Passed |
| Frontend and Backend API Quality Checks | [Run 45657926942](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926942) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45657926778](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926778) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #119 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

자동 재시도·migration·reuse를 하지 않으며 공용 DB 및 실제 평가와 별개다.

## 7. Next Steps & Dependencies

동일 RAW 후보를 PostgreSQL/API/Chromium까지 연결해 검증한다.

## 8. References

- [PR #119 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/e9f496e594f47bf4f14fa4ee4353597d3157ff9b)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-persistence-workflow.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

