# Scenario B Verified Record Reuse — Draft #104

Status: [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104), head `8d8fb7afdf6a5e5c07abae4ea35a3345f7eec406`, based on #103. CI snapshot: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. Not merged into main.

## 1. Purpose

Preserve a previously stored partial Recon-Web candidate while inserting a separate complete Scenario B candidate that references exactly the same Events and Detections. Reuse is not proof that the partial and complete candidates represent different attacks. Neither is automatically promoted, merged, deleted, or counted as a confirmed compromise.

## 2. Explicit storage policies

| Function | Behavior |
| --- | --- |
| persist_new_scenario_b | Existing insert-only interface unchanged; duplicate ID rejects |
| persist_scenario_b_with_verified_reuse | Explicit opt-in; reuse only matching Event and Detection records; insert remaining rows and a new Incident/Reasons/Path/binding |

Both require original normalized inputs, reviewed Run/links, complete offline report, and an authorized PostgreSQL engine. Both regenerate the report before DB writes. No new CLI or HTTP write endpoint.

## 3. Match and transaction rules

- Compare all Event DB fields, including raw reference, raw event, source fields, HTTP object and timestamp. Never compare only a masked API view or an ID.
- Compare all Detection DB fields, including rule version, creation timestamp, reason, assessment, matched fields, and the complete set of Event memberships.
- Use repository preparation rules for timestamps and column values; canonical JSON serialization distinguishes Boolean and numeric values. Conservative JSONB normalization differences may reject reuse. No mutation to make mismatches pass.
- Require the same UTC Detection creation time. Reports built at a different time may reject previously stored Detection rows; reconcile with the original reviewed creation timestamp, not by rewriting historical records.
- Acquire existing Event and Detection row locks in deterministic ID order and lock existing Detection membership rows. Read and compare within the same transaction used for all new writes. PostgreSQL FK key-share checks constrain concurrent membership insertion on a locked Detection. This is not a proof of all concurrent application workflows; a previously absent ID can still race and cause a conflict.
- Any mismatch or insert failure aborts the transaction. Existing Incident, Reason, Path or binding ID rejects even when all Events/Detections match. No automatic retry, upsert, overwrite or promotion.
- Return reused and inserted counts only after commit. If commit outcome is uncertain, inspect the DB rather than automatically repeating a write.

## 4. Synthetic test plan

Using a disposable PostgreSQL service, store the partial candidate (6 Events, 3 Detections), then attempt a full candidate (8 Events, 5 Detections). Verify insert-only rejection; raw reference mismatch; changed Detection timestamp; missing Detection membership; late binding PK conflict and rollback; successful reuse (6 Events, 3 Detections) with new rows (2 Events, 2 Detections); existing candidate/API and original records unchanged; full candidate and private binding readback; duplicate Incident rejection. Only clean up IDs verified absent before this test.

The existing 10-table transaction and private binding are unchanged. A fresh-schema CI result does not validate SQL migration against an existing DB. Actual Lab evidence, review authentication, candidate lifecycle/aggregation, authorized private access and empirical evaluation remain pending.

## 후속 CI 및 마이그레이션 경로

#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행. [Migration validation](scenario-b-migration-validation.md).
