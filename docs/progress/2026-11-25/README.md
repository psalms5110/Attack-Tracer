# Development Log — 2026-11-25

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Scenario B 분석 파이프라인·저장·독립 평가 통합 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) · [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) · [#99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) · [#100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) · [#101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) · [#102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) · [#103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) · [#104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) · [#105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) · [#106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106) · [#107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) · [#108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108) · [#110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) · [#111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) · [#113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) · [#114](https://github.com/psalms5110/2026-fall-semester-capstone/pull/114) · [#115](https://github.com/psalms5110/2026-fall-semester-capstone/pull/115) · [#116](https://github.com/psalms5110/2026-fall-semester-capstone/pull/116) · [#117](https://github.com/psalms5110/2026-fall-semester-capstone/pull/117) |

> 동일 날짜의 관련 작업을 통합한 개발 기록이다. PR별 상세 구현, 실행 명령, 검증 시점 및 정확한 head는 아래 연결된 원본 기록에서 확인할 수 있다. 다른 작성자의 기록은 합치지 않는다.

## 2. Objective

DET-001~004 분석을 RAW 수집부터 Incident 구성, 검증 기반 PostgreSQL 저장, 독립 평가 및 재현 Workflow까지 이어지는 단일 후보로 정비한다.

## 3. Work Performed

### 3.1. RAW 입력·분석 및 Incident 구성

- RAW auditd Parser·Normalizer 및 DET-003 연동 (#96; [상세 기록](../../technical/2026-11-25/auditd-raw-ingestion-and-det003-verification.md))
- 선택적 RAW auditd CLI 및 DET-003 JSONL 연결, 기존 #99 통합 CI 확인 (#100; [상세 기록](../../technical/2026-11-25/auditd-ingestion-cli-integration.md))
- Scenario B Offline Runner — reviewed JSONL→DET-001~004→Incident/Path·저장 인계 preview (#101; [상세 기록](../../technical/2026-11-25/scenario-b-offline-runner.md))
- Incident v0.1.0 매퍼 — UTC·Event/Detection membership·Reason ID 계약 및 canonical/storage 일치 검증 (#115; [상세 기록](../../technical/2026-11-25/incident-mapper-compatibility.md))
- Scenario B 구성 실패 진단 — 단계별 집계, 관계 부족·경쟁 후보·disconnected anchor 보류 (#116; [상세 기록](../../technical/2026-11-25/scenario-b-diagnostics.md))
- 통합 분석·replay receipt·구성 진단·선택적 독립 평가 Workflow CLI (#117; [상세 기록](../../technical/2026-11-25/scenario-b-workflow.md))

### 3.2. 저장·재조회 및 migration

- Scenario B 단일 PostgreSQL 트랜잭션 저장, 사전 replay·충돌 rollback·API readback (#102; [상세 기록](../../technical/2026-11-25/scenario-b-atomic-persistence.md))
- Scenario B Reason provenance 영속화 — private binding·FK·원자적 저장 및 readback (#103; [상세 기록](../../technical/2026-11-25/scenario-b-provenance-persistence.md))
- 검증 기반 기존 Event/Detection 재사용, 정확한 필드/membership 일치 및 rollback (#104; [상세 기록](../../technical/2026-11-25/scenario-b-verified-record-reuse.md))
- 기존 9테이블 populated schema에 SQL migration 적용 검증, 기존 데이터·API 보존 (#105; [상세 기록](../../technical/2026-11-25/scenario-b-migration-validation.md))

### 3.3. 독립 평가와 재현성

- 평가 schema 1.1의 8개 target 확장, 1.0 호환성 및 실측 판정 기회 인수 (#107; [상세 기록](../../technical/2026-11-25/scenario-b-evaluation-preparation.md))
- 13열 검토 CSV 직접 평가·JSON 결과 동등성·제외 및 비공개 입력 검증 (#108; [상세 기록](../../technical/2026-11-25/reviewed-evaluation-csv.md))
- 저장된 분석 report 재실행 및 canonical Event/review/report SHA-256 snapshot receipt (#110; [상세 기록](../../technical/2026-11-25/scenario-b-replay-receipt.md))
- 독립 Ground Truth와 재생성 예측의 8개 target 정확한 기회별 대조 및 coverage 보류 (#111; [상세 기록](../../technical/2026-11-25/scenario-b-prediction-matching.md))
- 독립 Run 2~100개 재실행 검증·중복/혼합 거부·target별 confusion count 합산 (#113; [상세 기록](../../technical/2026-11-25/scenario-b-multi-run-evaluation.md))

### 3.4. 통합 후보 및 브라우저 검증

- Full Scenario B Chromium 브라우저 검증 및 비교 오류 수정 (#95; [상세 기록](../../technical/2026-11-25/full-scenario-b-browser-verification-summary.md))
- 최신 main 기반 Scenario B 통합 후보, 팀 Evidence 정책 보존·Timeline 계약 및 DB/브라우저 회귀 (#99; [상세 기록](../../technical/2026-11-25/team-scenario-b-release-candidate.md))
- #105 검증 기준의 단일 기능 검토 후보, 저장/평가·실측 승인 경계 (#106; [상세 기록](../../technical/2026-11-25/scenario-b-final-review.md))
- #113까지의 누적 평가 기능과 최신 main의 통합 검토 후보 (#114; [상세 기록](../../technical/2026-11-25/scenario-b-v05-integration.md))

### 3.5. 원자적 저장의 실패 경계

저장 전에 offline report를 재생성하고 검토된 후보와 대조한다. 신규 Run은 하나의 트랜잭션에서 관계 레코드까지 저장한다. #102의 초기 원자적 저장은 9개 테이블을 대상으로 했고, #103에서 Reason binding을 10번째 테이블로 추가했다.

```text
입력 및 참조 검증
  → 단일 트랜잭션 시작
  → Event / Detection / Incident / Reason / Path 저장
  → 성공 시 commit, 충돌·예외 시 rollback
```

#102 최초 head의 Detection 427개는 통과했으나 공개 Repository가 잘못된 Incident를 DB 연결 전에 거부해야 하는 회귀에 실패했다. 입력 준비·검증과 connection-bound INSERT를 분리하고 회귀 2개를 추가한 `6f65f95`에서 CI 3종이 통과했다. 의도적으로 PK 충돌을 발생시킨 격리 PostgreSQL 테스트에서 부분 저장이 남지 않는지 확인했다. [실패 및 수정 기록](../../technical/2026-11-25/scenario-b-atomic-persistence.md). 실제 공유 DB migration이나 저장은 수행하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| RAW 입력 및 Offline Runner·Incident mapper·Workflow | 개별 PR의 합성 CI 기록 #96/#100/#101/#115–#117 | Passed |
| 원자적 저장·provenance·기존 레코드 재사용·migration | 개별 PR의 격리 DB/API 회귀 #102–#105 | Passed |
| 평가 8개 target·CSV·replay·multi-run | 개별 PR의 합성 CI #107/#108/#110/#111/#113 | Passed |
| 통합 후보 및 브라우저 | 개별 PR의 합성 CI #95/#99/#106/#114 | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

개별 검증의 정확한 커밋·CI 링크·실패 및 수정 이력은 3절의 상세 기록에 남아 있다. 이번 통합 기록 작성 과정에서 테스트를 재실행하지 않았다.

## 5. Deliverables

- RAW auditd 입력 및 DET-001~004 분석 Workflow
- Incident mapper·진단 및 replay receipt
- PostgreSQL 저장·기존 레코드 재사용·migration
- 독립 평가 및 통합 검토 후보

구현 파일·재현 명령과 정확한 변경 범위는 3절의 상세 기록 및 1절의 PR을 참조한다.

추가 기술 상세: [scenario-b-browser-roundtrip.md](../../technical/2026-11-25/scenario-b-browser-roundtrip.md)

## 6. Issues & Limitations

동일 날짜의 여러 Draft를 한 작업 기록으로 묶었으며 각각의 PR·head 검증 범위는 원본에 보존한다. 실제 연속 Run, 독립 Ground Truth, 팀 승인 및 운영 DB 적재는 확인되지 않았다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-25)
- [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

---

### 같은 날짜의 다른 작성자 기록

- kimmi: Incident v0.1.0 계약 매퍼 점검 — 예제 5개, RAW→Incident 6건, Preflight 43건 — [View log](telemetry-lab-contract-and-preflight-check.md)
- somm3122: Evidence API 임시 접근 게이트 및 메타데이터 API 구현·로컬 테스트 — [View log](backend-data-evidence-access-boundary.md)
- somm3122: Ephemeral PostgreSQL → FastAPI → Chromium E2E CI 재검증 (Run #54) — [View log](ephemeral-postgres-api-ci-verification.md)
- L_kkkxn (문서 통합): 이전 Draft 기술 문서·상세 검증 기록 통합 — [View log](team-technical-document-reconciliation.md)
- L_kkkxn (릴리스 문서): 최신 검증 기준선, PR 통합 및 실측 평가·Demo 계획 문서화 — [View log](team-documentation-release-readiness.md)
