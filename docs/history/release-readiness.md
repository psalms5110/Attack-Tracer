# Integration & Release Readiness

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

## 2026-12-07 — 최종 통합 결과

#200 → #194 → #183 순서로 호환성 수정, 공통 develop, main을 병합했다. #194와 #183은 정확한 각 head의 CI 5/5를 확인했으며 최종 main `439b98b`의 Git tree는 검증된 후보 `74615df`와 동일하다. 프로젝트 책임자의 진행 승인에 따른 병합이며 별도 팀원 GitHub Review는 기록되지 않았다. [최종 검증 현황](project-status-2026-12-07.md). 실제 동일 Run, 독립 평가, 운영 배포는 미검증으로 유지한다. 이하 제안 및 대기 기록은 당시 상태를 보존한 역사적 자료다.

## 2026-12-07 — 제출 우선 통합 기준

[최신 제출 준비 체크포인트](project-status-2026-12-07.md). #200은 검증된 `eb1bc06` 소스 트리를 통합 후보에 병합했다(`14ea99e`). AWS 제한 Witness 10/10, 수정 모듈 4/4, Host Outbound HTTP/Flow 대응과 Kali 회귀 797/797은 작업자 보고이며, #200 CI 3/3은 조회 확인이다. 기존 기능과 검증 정책을 유지하고 실제 전체 Run/독립 평가/실제 DB 인수는 후속 과제로 제안한다. 제출용 시연은 격리 합성 E2E로 명시한다. #194만 통합 검토하고 기존 중복 PR을 개별 병합하지 않는다. 최종 head CI 및 팀 승인 전 develop/main 병합이나 배포를 진행하지 않는다. 아래 12월 6일 이전 기록은 역사적 상태다.

## 2026-12-06 — 최신 통합 후보 및 제출 준비 (팀 검토 전)

[중간점검 보고서](project-status-2026-12-06.md)를 최신 상태의 진입점으로 사용한다. Kali 제한 로컬 Witness 9/9 및 Detection 777/777 PASS(작업자 보고, `4f71b93`); #198 `96b9b72` CI 3/3 성공 및 Detection 병합 `9d0a712`. #199 통합 후보 반영/신규 CI 대기. 실제 동일 Run, 독립 Ground Truth, DB/UI 인수, 운영 배포는 미검증. #194와 기존 Draft의 중복 병합 금지, 최신 main/develop 대조 및 팀 승인 필요. I2/G0~G6, 동일 Run, 독립 평가, 실제 DB/UI 인수와 운영 배포는 대기. 이하 기존 검토 기록은 역사로 보존한다.


기준일: 2026-11-25 (KST). 이 문서는 팀 합의 전 병합 계획이며 실제 병합
지시나 승인 기록이 아니다. 초기 기준선은 `main` 4b2ff58 및 Draft PR 25건이었다.
[검증 기준선](project-status-2026-11-25.md)을 먼저 확인한다.

## 2026-11-28 — v0.6 main 동기화 후보 (팀 검토 전)

#163 `3e3086c`와 #164 병합 main `be53779`의 두 부모 merge `2dd9543`를 검증했다. #163 대비 Lab 기록 하나만 변경되고 main 대비 behind 0, Lab blob 동일. 후속 DET-001 추적 가능성 수정과 회귀 및 문서 추가를 포함하는 [신규 통합 후보 기록](../technical/2026-11-28/v06-main-sync-det001-traceability.md). 신규 head CI 및 팀 승인 전 병합/배포 금지. #159 이전 검토 후보와 누적 PR은 보존하며 실제 단일 Run·Witness·DB 인수는 미완료.

## 2026-11-28 — v0.6 후속 개발 검증 (팀 검토 전)

[#162](https://github.com/psalms5110/2026-fall-semester-capstone/pull/162) `db45d8253b642659a64cc814459719d74cec15db`는 #161 후속 평가 입력 무결성 수정이다. main 대비 ahead 76 / behind 0, [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349886) 및 [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349857) 2 workflows / 4 jobs success. [중간 개발 현황](project-status-2026-11-28.md)에서 각 head 검증 및 남은 Gate를 구분한다. #159의 main 대상 검토 후보 지위를 자동 변경하지 않으며, 실제 현장·DB·팀 승인 및 병합은 미완료이다.

## 2026-11-28 — v0.5 통합 검토 후보

기능 기준 [#158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) `de23033532d7cc07fbfc69c6f267936d110c4190`. main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 포함, ahead 66 / behind 0, 190 files (+16872/-255). 정확한 기능 head CI 3종 및 6개 Job 모두 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422565) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) · [PG/API/Chromium + benchmark](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564). 합성 RAW 및 same-process/direct-child mapping → PostgreSQL → FastAPI → Chromium, 그래프, 탐지·상관·DB/API 성능 비교 검증. 새 단일 검토 브랜치 `release/scenario-b-v05-final-review-20261128`는 이 기능 기준에서 Markdown만 수정/추가한다. 새 PR head의 별도 CI 및 팀 승인 대기. [종합 검증 보고서](../evaluation/scenario-b-consolidated-validation-20261128.md) · [통합 검토 기록](../technical/2026-11-28/scenario-b-final-integration-candidate.md).

이전 #139–158 누적 작업은 개별 병합/종료하지 않는다. #13/#14/#20/#21은 조회 시 모두 open Draft, main과 충돌; 별도 담당자 검토 대상이며 이 후보에 추가 병합하지 않는다. 실제 Witness Collector, 단일 실제 Scenario B, 독립 Ground Truth, 공용 DB migration/복구, 운영 인증·인가·TLS, 최종 시연·병합/배포는 미완료. 실제 실험 없이 합성 시연만 진행할 경우 반드시 합성임을 표시한다.

## 2026-11-27 — 이전 안정화 Release Candidate (역사적 기록)

기능 기준 [#148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) `ee80a5f26bb983b88cf687a9e42ee529128a364f`, main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 포함(ahead 54 / behind 0, 157 files, +15464/-170). 정확한 기능 head의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354), [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) 모두 completed/success. #147 direct-child E2E도 성공. 신규 검토 브랜치 `release/scenario-b-v05-stabilized-20261127`는 위 기준에서 Markdown 문서만 추가/수정하며 기존 코드/SQL/테스트/workflow를 유지한다. #139–148은 누적 이력이며 별도 병합/종료하지 않는다. 최신 main을 다시 확인하고 새 RC head CI 및 팀 승인 후 병합을 결정한다.

[통합 검토 기록 및 승인 Gate](../technical/2026-11-27/scenario-b-stabilized-release-candidate.md). 실제 Witness Collector 및 전체 단일 Scenario B/독립 Ground Truth는 Kali 미사용으로 보류; 별도 과거 probe를 결합하지 않는다. Mapping 증거는 외부 비공개 보존, 기존 경로에 새 정책 강제하지 않음. 운영 사용자 인증/RBAC/audit/TLS 미완료로 폐쇄형 개발 환경만 검토한다. 팀 DB migration/backup/restore 및 실제 배포/병합은 미승인·미수행. #13/#14/#20/#21 독립 Draft PR은 충돌 상태로 담당자 별도 확인 대상이며 이 RC에 독립 변경을 추가 병합하지 않는다.

## 2026-11-27 — 이전 안정화 통합 검토 기준 (#139, 역사적 기록)

`integration/scenario-b-v05-stabilization-20261127`는 #137 `939405b`와 main `75a3382`의 실제 두 부모 merge `bb40da9`를 포함한다. 병합 직전 비교: ahead 43 / behind 2, 139 files; main 독립 변경 2문서, 공통 변경 경로는 progress index 하나. merge 결과 main 대비 ahead 44 / behind 0, 139 files; #137 대비 변경은 Lab 인수 문서와 progress index뿐이다. Lab 문서 blob 동일 검증 완료. 이후 통합 검토 문서만 추가한다. 기능 기준 #135 Detection 및 PG/API/Chromium CI 성공 ([Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790831), [Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790796)); #136–137 문서만 변경. 새 통합 head의 세 CI는 별도 확인해야 한다. [통합·안정화 기록](../technical/2026-11-27/scenario-b-v05-stabilization-integration.md).

이 브랜치를 다음 단일 검토 대상으로 제안한다. 아래 이전 기준과 개별 PR은 역사적 기록이다. 이전 PR의 독립 병합/종료 금지(팀 합의 전). main 직접 병합, 팀 DB migration, 실제 전체 Scenario B 및 eBPF/NAT 수집 미완료. 우선 Mapping evidence→persistence 재검증, Flow 시작/종료·보고 시각의 intake 정책, clock consistency, audit 불완전 기록 처리, 선택적 Mapping CLI를 안정화한다. 신규 기능 범위 확대보다 실제 단일 Run 및 팀 인수 우선.

## 2026-11-26 — 실측 인수 포함 이전 통합 검토 제안 (역사적 기록)

기능 기준 [#122](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122) `eea0b30ab3be5fb4b69583263196d6302753489d`는 main `3d7b2fe` 대비 ahead 27 / behind 0, 106 files (+10385/-148). #121 동일 합성 RAW→Workflow→DB/API→Chromium CI 최종 성공 ([Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914065) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914073)). #122 현재 CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329544) success · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329515) in_progress (조회 시점). 최신 통합 검토 브랜치 `release/scenario-b-v05-lab-20261126`는 #122 위의 문서 변경만 포함한다. 정확한 신규 head CI 및 담당자 승인 필요. 이전 #120은 역사적 기준이며 별도 독립 병합을 제안하지 않는다. [현장 검증 실행서](../evaluation/scenario-b-field-runbook.md). 실제 Lab, Ground Truth, 팀 DB 적용·병합·배포는 미완료.

## 2026-11-26 — 이전 v0.5 단일 Release Candidate (역사적 기록)

기능 기준: [#119](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119) `e9f496e594f47bf4f14fa4ee4353597d3157ff9b`, main `3d7b2fee63600b8c922dcfd960bd5a6f0f25701a` 포함. 비교 결과 ahead 24, behind 0, 변경 93개 (+9598/-141). 기능 기준 CI 3종 최종 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926801) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926942) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926778). 신규 RC는 해당 head 위에 문서만 추가하며 기능·테스트·workflow·SQL blob은 유지한다. RC head의 별도 CI와 팀 검토는 아직 미완료다.

팀 검토 브랜치: `release/scenario-b-v05-20261126`. [RC 인수·실행 체크리스트](scenario-b-v05-release-candidate.md). #114–119는 누적 검토 이력이며 독립 병합을 제안하지 않는다. 과거 #106 및 이전 통합 계획은 아래의 역사적 기록으로 보존한다. 실제 단일 Run, 독립 Ground Truth, 공용 DB migration/배포, 운영 Evidence 인증·인가 및 최종 시연 승인은 미완료다.

## 이전 통합 후보 (2026-11-25, 역사적 기록)

최신 단일 팀 검토 후보: [PR #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106) (`a07c7d4`, base `b35dc85`). #99–105의 기능 파일 67개를 #105 head `a5e13a1`와 동일한 blob으로 통합하고 main에서 변경된 Markdown 24개를 보존했다. #105 Quality 및 PostgreSQL/API/Chromium 최종 성공, #104 Detection CI 성공( #105는 test-only 변경으로 별도 Detection 실행 없음). #106 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180672): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180665): success; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180549): success. 기능 main 병합·실측·팀 DB 적용은 미수행. 이전 PR은 독립 병합하지 않고 팀 합의 전까지 기록으로 보존한다. Dashboard 개선은 Frontend 담당자의 별도 작업으로 유지한다.

당시 리뷰 기준은 #106이었다. 현재는 위 v0.5 RC를 기준으로 하며 하단 초기 계획 및 개별 PR 상태는 역사적 기록으로 해석한다. [팀 검토 및 인수 체크리스트](scenario-b-final-review.md).


#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행. #99–105 팀 리뷰·기능 통합, 실제 DB 운영 절차 및 실측 평가를 진행해야 한다.


#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행. 기존 DB migration 시험, 재사용 정책 리뷰, #99–104 기능 통합 및 실제 Run 실측이 필요하다.


#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합. 기존 데이터 재사용, SQL migration 실제 검증·승인, #99–103 통합 리뷰와 실측이 필요하다.


#101 head a427a4e의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) 모두 성공. [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) (`83585d9`)에 검토된 전체 후보의 Event·Detection·Incident·Reason·Attack Path 일괄 저장을 단일 트랜잭션으로 구현했다. 새 CI 조회: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. 기존 ID 충돌은 전체 rollback, 자동 재사용/덮어쓰기 없음. 기능 미병합 및 실제 Lab/DB 미실행. #99 팀 리뷰 및 기능 병합, #100–102 후속 통합, 실측과 저장 정책 검토가 필요하다.

#100 head 21894d6의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393124), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393033), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393034) 모두 성공. [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) (a427a4e)에 검토된 JSONL → DET-001~004 → Scenario B → Attack Path/Storage Handoff 오프라인 실행 경로를 추가했다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. 기능 미병합, DB 쓰기 및 실제 Lab 실측 없음. #99 승인 리뷰 및 코드 병합, #100/#101 후속 통합, 실측 입력 및 저장 정책이 남아 있다.

[PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) `a6c968a`의 Detection ([CI 45588490368](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490368)), Quality ([CI 45588490359](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490359)), PostgreSQL/API/Chromium ([CI 45588490315](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490315)) 모두 성공. main의 후속 변경은 문서 8개뿐임을 확인했다. PR은 Ready for review로 전환했으며 팀 승인·기능 병합은 미완료다. [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) `21894d6`에는 선택적 RAW auditd 수집 CLI 및 JSONL→DET-003 테스트를 추가했다. 신규 CI 결과 및 실제 RAW/전체 실측은 미확인이다.


[PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) — main cc14cb1 기반, 기존 25개 Draft의 핵심 최신 기능을 단일 검토 후보로 구성했다. #95/#96/#77/#75 및 #82의 Local Event UI와 테스트를 포함하고, main의 Backend Evidence Gate/metadata 구현을 그대로 보존한다. 기존 Draft를 일괄 병합 또는 종료하지 않는다. 새 head CI와 담당자 검토 후 중복 여부를 확정한다. 초기 Lab 도구 #13/#14/#20/#21은 제외했다. [작업 기록](../technical/2026-11-25/team-scenario-b-release-candidate.md).

## 1. PR 의존 관계 및 중복 방지 (초기 계획)

```text
main
├─ #87 → #89 → #90 → #91 → #92 → #93 → #94 → #95
│   └─ #96 (auditd, independent)
├─ #88 (DET-004 copied into #90)
├─ #84 (builder copied into #92)
├─ #85 → #86 (integrity/tests in #94; UI subset in #95)
├─ #75 / #76 / #77 / #78 / #79 / #80
├─ #81 → #82 (separate preflight/security)
└─ #13 / #14 / #20 / #21 (older Lab/Backend review)
```

| 그룹 | 처리 제안 |
| --- | --- |
| [#87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87) [#89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89) [#90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) [#91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91) [#92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92) [#93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) [#94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) | 최신 #95 전체 diff를 기준으로 기능·테스트·문서 리뷰. 스택 순차 또는 단일 통합 브랜치 중 팀이 결정 |
| [#88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) [#84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84) [#85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85) [#86](https://github.com/psalms5110/2026-fall-semester-capstone/pull/86) | 이미 포함된 파일과 아직 포함되지 않은 문서/수정 비교. 전부 별도 병합하지 않음 |
| [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) | auditd 구현 독립 검토, #95와 결합 후 회귀 |
| [#77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77) | 평가 도구와 정의 검토, README 충돌은 문서 통합으로 처리 |
| [#75](https://github.com/psalms5110/2026-fall-semester-capstone/pull/75) [#76](https://github.com/psalms5110/2026-fall-semester-capstone/pull/76) [#78](https://github.com/psalms5110/2026-fall-semester-capstone/pull/78) [#79](https://github.com/psalms5110/2026-fall-semester-capstone/pull/79) | #86/#94/#95와 실제 diff 비교 후 대체 여부 결정 |
| [#80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80) [#81](https://github.com/psalms5110/2026-fall-semester-capstone/pull/81) [#82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) | Evidence 상세와 보안 계약 재정리. #81은 preflight로 승인된 릴리스 아님. #82를 새 통합 기준에 재적용하고 테스트 |
| [#13](https://github.com/psalms5110/2026-fall-semester-capstone/pull/13) [#14](https://github.com/psalms5110/2026-fall-semester-capstone/pull/14) [#20](https://github.com/psalms5110/2026-fall-semester-capstone/pull/20) [#21](https://github.com/psalms5110/2026-fall-semester-capstone/pull/21) | 담당자와 최신 main 대비 유효성 확인, 자동 닫기/병합 금지 |

중복은 기능 및 파일 단위의 관찰에 근거한 검토 후보일 뿐 모든 변경이
완전히 대체되었다는 선언이 아니다. PR의 base/head 및 mergeability를
다시 확인한다. Draft를 닫거나 rebase/force-push/merge하기 전에 작성자와
리뷰어가 변경 이력 보존을 협의한다.

## 2. 단계별 통합 기준

| 단계 | 제안 담당 | 완료 조건 |
| --- | --- | --- |
| A. 통합 기준선 | 전원 | main 최신 확인, #95/#96/#77/#82 및 기존 PR diff 검토, 충돌 해결, 단일 통합 후보 생성 |
| B. 입력 연결 | Lab + Backend + Detection | 실제 RAW 검토, source ID/host/EUID 일치, 기존 CLI 호환, 지원 밖/실패 기록 보고 |
| C. 데이터 저장 | Backend + Detection | 원래 Reason/저장 Reason 매핑, 중복 후보/승격 정책, 원자적 저장 또는 명시적 복구 검증 |
| D. UI와 보호 | Backend + Frontend | Local API 읽기 전용, Mock 분리, Evidence 접근 기본 차단, 응답에 민감정보 배제, 에러/재시도 |
| E. 통합 CI | 전원 | Detection/Contract, Quality, disposable PG/API/Chromium 성공; 실행 head와 결과 고정 |
| F. 실측 및 제출 | 전원 | 평가·실제 데이터 데모·설치 재현·문서 링크·검토 승인, 제출 기준 commit/tag |

CI는 새 변경에 따른 자동 실행을 활용하며 동일 실패의 무의미한 반복 실행은
피한다. 각 실패의 원인·수정·재실행 결과를 기록한다. 실제 공용 DB를 테스트
대상으로 사용하지 않고, CI에 개인 실험 원본이나 인증 비밀을 전달하지 않는다.

## 3. 아직 승인되지 않은 정책

- Incident-scoped Reason ID: #93의 결정적 식별자 방식은 DB 충돌을 회피하는
  제안이며 기존 부분 사건을 삭제하지 않는다. 같은 사건의 중복 집계/승격 및
  Canonical Reason Binding 영속화는 별도 결정이다.
- Incident와 Attack Path 저장은 현재 별도 트랜잭션이다. 결합 저장 원자성 또는
  실패 후 복구/재시도 계약을 정의해야 한다.
- #82는 Raw Evidence의 임시 공유 토큰 및 metadata-only 응답이다. 사용자별
  RBAC·객체별 인가·감사·HTTPS가 아니며 #95에는 포함되지 않았다. 이후 main dfa5688에서 서버 Gate와 metadata가 구현되었고 #99에서 Local UI/테스트를 결합했다.
- #96은 RAW execution SYSCALL만 지원하며, 소켓 소유권이나 요청 인과관계,
  실제 Lab에서의 parser coverage를 보장하지 않는다.
- 현재 관계 목록을 그래프 캔버스로 오인하지 않는다. 시각화 고도화는 MVP
  시연에 필수인지 팀에서 결정한다. 필수 검증과 보안을 우선한다.

## 4. 제출 체크리스트

- [ ] 깨끗한 checkout에서 설치/실행 절차 재현 (Python/Node/PostgreSQL 버전 기록)
- [ ] 비밀값 없는 환경 설정 예시, 실패 시 복구 방법 및 DB 초기화 범위 확인
- [ ] 실제 Run·합성 fixture·Mock 각각의 표시와 결과 설명 구분
- [ ] Evidence 권한 및 로그 정제 검토, 외부 공개 금지
- [ ] 기능·테스트·문서의 최종 기준 SHA 및 실행 결과 확인
- [ ] 팀원별 대표 기여/PR 확인; 개인 기여를 임의로 재배정하지 않음
- [ ] README, 설계 문서, 테스트 결과, 사용 안내, 보고서 및 발표 자료 동기화
- [ ] 팀 승인 및 main 병합; 필요 시 제출용 tag 생성

이 문서 작업에서는 코드·PR 상태·실제 DB·Lab을 변경하지 않는다.


### 2026-11-25 — 원자적 저장 회귀 수정

#102 최초 head `83585d9`의 Detection 단위 테스트 427개는 통과했으나 Repository 회귀에서 기존 잘못된 Incident 입력을 DB 연결 전에 거부하는 동작이 깨졌다 ([실패 기록](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888)). 최초 PG/API job은 성공했으며 새 원자적 저장·rollback 테스트를 포함했다 ([실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651)). 수정 head `6f65f95`에서는 입력 준비/검증과 connection-bound INSERT를 분리하여 공개 save의 사전 검증을 복구하고 2개 회귀 테스트를 추가했다. 변경 범위 8개 파일 (+382/-128). 수정 head CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580): pending; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600): in_progress. 기능 미병합.

## 2026-12-03 — v0.7 combined review candidate

[#194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194) on support/v07-integrated-validation combines #184/#187/#188/#193 with common 614acd1, plus Lab intake regressions. Exact 01a0868 four workflows succeeded; [verification record](../evaluation/v07-integrated-validation.md). [User guide](user-guide-v07.md) accompanies the candidate. New documentation head CI remains separate. Team review before merge; no approval to merge main/develop, enable external access, use shared DB, or treat isolated Kali diagnostics as actual Scenario B. Actual independent labels/Run/UI, live S1 and rehearsal pending. Keep original drafts until team chooses one integration path.
