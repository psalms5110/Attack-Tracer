# Development Log — 2026-11-28 v0.6 Phase 01: 평가 Case ID 무결성

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Evaluation |
| Task | v0.6 Phase 01: 평가 Case ID 무결성 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #162](https://github.com/psalms5110/2026-fall-semester-capstone/pull/162) · [`db45d82`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/db45d8253b642659a64cc814459719d74cec15db) |
| Base | `docs/scenario-b-demo-runbook-20261128` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

직접 평가·JSON·CSV의 평가 Case ID 계약 차이로 동일 기회가 별도로 집계될 가능성을 제거한다.

## 3. Work Performed

빈 값·경계 공백·NUL을 거부하고 정상 opaque ID, 내부 공백, 대소문자와 target 간 재사용을 보존한다. 제외 행도 검사한다.

2026-11-28 KST · Detection / Evaluation · review candidate

### Observation

The direct binary evaluator and JSON report accepted any nonblank string as a case ID and compared exact strings for duplicates. The CSV adapter already rejected boundary whitespace and NUL. Consequently, JSON rows such as `case-1` and `case-1 ` could both count even though they may represent the same review opportunity. This is an input integrity risk, not evidence that prior real metrics were corrupted.

### Change

Use one `valid_case_id` predicate in the direct evaluator, JSON v1.0/v1.1 report (including excluded rows), and CSV adapter. Reject empty IDs, leading/trailing Unicode whitespace and NUL rather than silently normalizing or merging records. Other opaque IDs remain case-sensitive; internal spaces and the same ID across distinct targets remain valid. The existing exact duplicate rejection, metrics/denominator policy, report schema and provenance flag are unchanged for valid inputs. Compatibility: previously accepted malformed JSON/direct IDs are now invalid; correct the private source and review its duplicates before retrying.

### CI follow-up — #162

Exact head `db45d8253b642659a64cc814459719d74cec15db`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349886) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349857) completed/success; all four jobs successful. Detection log confirms 609 + 11 + 8 tests OK and `test_case_id_integrity_across_input_formats ... ok`. No separate Quality run was observed for this head. Independent local execution, actual labels and team approval remain pending. [Interim checkpoint](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-28.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46038349857](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349857) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 46038349886](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349886) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

Detection job 140639401734: 609 + 11 + 8 tests OK; Case ID 회귀 통과.

Added synthetic cross-format regression cases covering boundary whitespace, tabs, NBSP, NUL, excluded rows, both JSON schema versions, direct evaluator, CSV, case-sensitive IDs, internal spaces, cross-target reuse and aggregate equality. These tests are not real Lab labels or measured accuracy. Exact candidate CI and independent execution are pending at commit time.

Base: #161 `9c9fb353aba9e9759d75293f1bd6d9433ee86bad`; comparison with main `75a3382ca7e3db9b0001625a2a921ff3a826447d` showed ahead 69 / behind 0. No DB, Lab, Frontend, deployment, workflow, existing PR or main changes. No actual Ground Truth or team approval claim.

### 재현 방법 (저장소 루트, 개발 의존성 설치 후)

```bash
PYTHONPATH=backend:detection-correlation python -m unittest discover -s detection-correlation/tests -p 'test_evaluation_csv.py' -v
```

이 명령은 재현 안내이며 이번 문서 정리에서 로컬 실행하지 않았다.

## 5. Deliverables

- [`detection-correlation/detection_engine/evaluation.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/db45d8253b642659a64cc814459719d74cec15db/detection-correlation/detection_engine/evaluation.py)
- [`detection-correlation/detection_engine/evaluation_report.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/db45d8253b642659a64cc814459719d74cec15db/detection-correlation/detection_engine/evaluation_report.py)
- [`detection-correlation/detection_engine/evaluation_csv.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/db45d8253b642659a64cc814459719d74cec15db/detection-correlation/detection_engine/evaluation_csv.py)
- [`detection-correlation/tests/test_evaluation_csv.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/db45d8253b642659a64cc814459719d74cec15db/detection-correlation/tests/test_evaluation_csv.py)
- [PR #162 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/162/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 중복 집계나 정확도 왜곡을 관측했다는 뜻은 아니며 지표 정의는 변경하지 않는다.

## 7. Next Steps & Dependencies

공통 입력 검증 후 독립 labels와 실제 판정 기회를 확보한다.

## 8. References

- [PR #162 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/162)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/db45d8253b642659a64cc814459719d74cec15db)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/evaluation-case-id-integrity.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
