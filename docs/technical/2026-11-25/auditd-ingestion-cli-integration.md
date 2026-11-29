# Development Log — 2026-11-25 #99 전체 통합 CI 성공 및 선택적 auditd CLI 연결

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Detection · Shared Integration |
| Task | #99 전체 통합 CI 성공 및 선택적 auditd CLI 연결 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) · [`21894d6`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/21894d6693abc193d4a5af3dd34efaf7e727d432) |
| Base | `integration/scenario-b-release-candidate-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

RAW auditd 수집 단계부터 기존 DET-003 입력까지 계약을 연결한다.

### Objective

통합 후보의 검증을 완료하고 팀 리뷰에 넘기며, 기존 파일 수집 CLI와 auditd RAW ingestion 사이의 연결을 보완한다.

## 3. Work Performed

기존 RAW auditd ingest 경로를 CLI 및 준비된 실행 입력으로 연결하고 parser/normalizer, host identity, schema, 원본 참조 및 누락 처리의 회귀를 구성한다.

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Work Area | Shared Integration · Backend / Detection |
| Status | #99 CI passed / ready for review; #100 Draft / CI pending |
| Related PR | [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) · [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) |
| Candidate head | `21894d6693abc193d4a5af3dd34efaf7e727d432` |

### Work Performed

- #99 head a6c968a의 세 Workflow 성공, PG/API 및 Chromium의 모든 검증 단계 성공을 확인했다. main cc14cb1→bd23228 변경은 Markdown 8개뿐이다. 승인 리뷰 기록은 없으므로 기능 병합 및 기존 PR 종료 없이 Ready for review로 전환했다.
- #100: 기존 두 입력 소스/출력 계약을 유지하면서 auditd 3옵션을 선택적으로 추가했다. 옵션 누락·빈 값·중복 Source ID를 거부한다.
- auditd Event 및 오류 보고서를 기존 staging/no-overwrite 절차에 포함한다. 지원 범위 외 레코드 수를 별도 표시한다.
- CLI 테스트 5개 및 JSONL→DET-003 테스트 1개 추가, 기존 CLI 회귀를 Quality workflow에 포함했다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45590393124](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393124) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45590393034](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393034) | Passed |
| Frontend and Backend API Quality Checks | [Run 45590393033](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393033) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification & Results

| Test | State |
| --- | --- |
| #99 Detection/Contract | [CI 45588490368](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490368) success |
| #99 Frontend/Backend | [CI 45588490359](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490359) success |
| #99 PostgreSQL/API/Chromium | [CI 45588490315](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490315) success |
| #100 new CLI + DET-003 tests | Authored; CI not yet verified |

#100은 5개 파일 변경(+173/-6)이며 #99에 대한 후속 Draft다. 실제 Lab, 공용 DB, 팀원 기능 브랜치 및 기존 기능 main은 변경하지 않았다. 문서는 별도로 main에 반영한다.

### 후속 CI 확인

#100 head 21894d6의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393124), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393033), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393034) 모두 성공. [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) (a427a4e)에 검토된 JSONL → DET-001~004 → Scenario B → Attack Path/Storage Handoff 오프라인 실행 경로를 추가했다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. 기능 미병합, DB 쓰기 및 실제 Lab 실측 없음.

## 5. Deliverables

- [PR #100 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 서비스 계정이나 요청-프로세스 대응이 입증된 것은 아니다.

### Limitations & Next Steps

실제 RAW auditd export, 서비스 계정·호스트 및 연결 근거 검토, 전체 원본→UI 실행, Provenance 영속화 및 결합 트랜잭션, 평가 실측은 남아 있다. #99 팀 리뷰 및 기능 병합과 #100 CI를 확인한 뒤 통합을 이어간다. 수동 CI 실행 없음.

## 7. Next Steps & Dependencies

검토된 Run 입력을 기존 네 가지 Detection과 상관·사건 구성 엔진으로 연결한다.

## 8. References

- [PR #100 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/21894d6693abc193d4a5af3dd34efaf7e727d432)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/auditd-ingestion-cli-integration.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

