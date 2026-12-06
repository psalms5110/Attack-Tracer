# Development Log — 2026-12-03

> 2026-12-05 KST에 기존 개발 기록·기술 문서·정확한 커밋/CI를 대조하여 소급 정리한 기록이다. 신규 실행이나 과거 시각의 직접 검증을 주장하지 않는다. GitHub 연동을 통한 AI 지원 작업과 운영자 보고를 구분한다.

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-03 KST |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Witness 제한 실측, Backend/Frontend 지원 및 통합 검증 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #184](https://github.com/psalms5110/2026-fall-semester-capstone/pull/184), [#187](https://github.com/psalms5110/2026-fall-semester-capstone/pull/187), [#188](https://github.com/psalms5110/2026-fall-semester-capstone/pull/188), [#193](https://github.com/psalms5110/2026-fall-semester-capstone/pull/193), [#194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194) |

## 2. Objective

역할별 후보를 승인된 공통 기준과 별도 지원 브랜치에서 결합하고, 합성 통합 결과와 실제 Witness 관측의 범위를 분리한다.

## 3. Work Performed

### Detection

- 12월 3일 운영자 보고: d22f0c8 격리 Lifecycle replay NEW 1 / UPDATE 5 / DESTROY 1, 동일 tuple pair 1, scope stable, loss none_reported. explicit delete이며 자연 만료 아님.
- 4002a44 U1 connect 4 operations 및 peer tuple match true. S1 FD 경고에 signed FD cast 반영한 7098088의 CI 및 단위 5/5 성공 보고; 실제 scalar Addrspace 경고로 차단. 99390ec checkpoint에 당시 A–D 재개 절차 보존.

### Backend/Frontend 지원

- [d7726a9](https://github.com/psalms5110/2026-fall-semester-capstone/commit/d7726a9eb1bb45c322741f559e46b698bbfccb84): disposable PostgreSQL 합성 logical backup/restore 자동화. 4개 명명된 CHECK의 제한적 동등 cast 정규화 후 전체 행·schema·API 대조. 담당자 개인 DB Phase 14 기록과 별개.
- [2af1d65](https://github.com/psalms5110/2026-fall-semester-capstone/commit/2af1d6596533271ad1770d43cdb4b06614309c9f): 기존 Reason 링크 정확한 참조·오류/Retry, Loading/Empty/Error 접근성 상태, 그래프 24/25 및 60/120 경계, 키보드/초과 fallback 검증. 과거 링크 누락 원인 재현 아님.
- #193 현장 인수 체크시트 및 통합 준비 문서; 실제 승인/자료를 생성하지 않음.

### 통합 후보

- 공통 614acd1 기준 #184/#187/#188/#193 네 개의 실제 두 부모 merge, 전체 628 leaf 및 68 변경 경로 비교 일치. [de5f280](https://github.com/psalms5110/2026-fall-semester-capstone/commit/de5f280d05d602210982e0a2dcbd90bed9c21647)에서 4 workflow/7 jobs 통과.
- [01a0868](https://github.com/psalms5110/2026-fall-semester-capstone/commit/01a0868ff6b565a3dd919054f288fdcd927ec79c): RAW intake hardlink, symlink/경로, Git ancestor/식별자/UTC 입력 및 0400 파일 회귀 네 개 추가. 실제 AWS 파일 조사 없음.

### 통합의 검사 기준

기존 네 후보의 변경 경로를 공통 base의 Git tree와 비교했다. 비교 단위는 파일 경로뿐 아니라 blob SHA, mode, type이다. 후보에서 독립적으로 추가된 파일이 병합에서 사라지거나 의도하지 않은 다른 변경으로 대체되지 않는지 검사한다. 628개 leaf와 68개 변경 경로의 일치는 소스 구성 보존에 대한 결과이며, 실행 검증은 별도 4개 workflow/7개 job으로 수행했다.

복구 시험은 table count만 검사하지 않는다. 합성 10개 테이블의 247개 행 전체와 21개 API 응답의 대응을 비교한다. RAW intake는 symlink, hardlink, Git ancestor, 비정상 UTC/식별자 및 read-only 0400 export의 수용 여부를 독립 회귀 대상으로 삼았다. 기존 담당자 데이터베이스와 실제 원본을 사용한 시험은 아니다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection field checkpoint | 운영자 Lifecycle 및 U1 결과, S1 blocked; [99390ec Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47123785792) | Passed (제한 단계); S1 Blocked |
| Backend backup | [#187 PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920633899); 10 tables/247 rows/21 API responses | Passed (합성) |
| Frontend boundary | [#188 Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920852049), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920852189), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920852180) | Passed (합성) |
| Combined de5f280 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127368890), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127369461), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127368862), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47127369227) | Passed (771 Detection executions, Backend 77, PG 23) |
| RAW intake 01a0868 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130492705), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130492780), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130492829), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130493059) | Passed (775 Detection executions) |
| 실제 전체 Run/독립 Ground Truth | 미확보 | Not Tested |

## 5. Deliverables

- [Backend backup 기술 문서](../../technical/2026-12-02/backend-phase14-backup-restore.md)
- [Reason/API 경계 검토](../../technical/2026-12-03/reason-event-api-boundary-review.md)
- [통합 준비](../../evaluation/v07-final-readiness-20261203.md), [통합 검증](../../evaluation/v07-integrated-validation.md), [Lab 체크시트](../../evaluation/v07-lab-sensor-intake-checksheet.md)

## 6. Issues & Limitations

CI는 합성 fixture이고 운영자 실측은 제한된 보고다. S1 strict stderr 차단 유지. 실제 동일 Run, 독립 검토 및 저장 승인 없음. 팀원 소유 브랜치/공통 DB/AWS 변경 없음.

## 7. Next Steps & Dependencies

S1 진단 재개, 별도 승인된 실제 실험 준비, 추가 오프라인 입력 경계 검토.

## 8. References

- [원본 상세 기록 §3.65–3.67](../2026-11-30/shared-frontend-local-integration.md)
- [Backend 담당 Phase 14](backend-data-phase14-postgres-backup-restore.md)
- [12월 4일 후속 작업](../2026-12-04/shared-correlation-identity-hardening.md)
- [Development Log Index](../README.md)
