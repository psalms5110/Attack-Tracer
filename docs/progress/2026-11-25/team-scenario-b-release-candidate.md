# Development Log — 2026-11-25 Scenario B release candidate 통합

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Work Area | Shared Integration · Detection / Correlation |
| Status | Integration Draft; 기능 main 병합 및 실측 대기 |
| Base | `cc14cb1d657b768939e2d1ecb0c446b23a00fadb` |
| Related PR / Head | [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) · `a6c968a68ef0e20d8947d1fa9558fd0658157135` |

## 1. Objective

기존 개별 기능 Draft를 최신 main의 코드 및 팀원 Evidence 접근 정책과 충돌하지 않도록 통합하고 한 개의 검증 가능한 release candidate를 구성한다. 실제 Lab/DB 접근 및 기능 main 병합은 별도다.

## 2. Work Performed

| 원본 | 반영 내용 |
| --- | --- |
| #95 (6444614) | DET-003/004, 단계 상관분석, Incident/Path/Storage, DB/API 및 Chromium 테스트 |
| #96 (6a75103) | RAW auditd Parser·Normalizer·파일 ingestion 및 DET-003 연결 테스트 |
| #77 (e42c0d7) | 정량 평가 함수 및 Offline Report CLI |
| #75 (ff4b09e) | 합성 Recon-Web Backend 계약 검증 |
| #82 (2b39703) | Local Event/metadata UI 및 선택적 단위·DB·브라우저 회귀 |
| 최신 main (cc14cb1) | 팀원 Evidence Gate, schema, main.py, API 라우트와 보안 테스트 보존 |

#95의 기존 전체 통합 파일을 재사용하여 하위 PR을 중복 반영하지 않는다. 최신 main의 routes.py에는 Timeline UTC datetime 정렬 변경만 이식하고 test_api.py에는 Timeline 회귀 2개를 추가했다. 실제 팀원 evidence_access.py, schemas.py, main.py blob이 main과 동일함을 확인했다. 기존 Events E2E는 보존하면서 opt-in metadata, retry, full Evidence UI 요청 금지, HTTP 응답 필드 및 503을 검사한다. 일회용 DB 테스트에 미설정·미인증·유효 Bearer 및 no-store 검증을 반영한다.

## 3. Verification & Results

53개 코드/테스트/워크플로 파일 변경 (+5,645/-42), 기존 파일 삭제 없음. 원격 tree 비교 및 PR mergeability 확인. 아래 CI 조회 시점의 상태이며 이후 결과를 확인해야 한다.

| Workflow | Run | Status |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [CI 45588490368](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490368) | success |
| Ephemeral PostgreSQL to FastAPI Integration | [CI 45588490315](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490315) | in_progress |
| Frontend and Backend API Quality Checks | [CI 45588490359](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490359) | success |

이전 Draft CI 성공 및 main의 로컬 테스트는 이번 통합 head 성공을 대신하지 않는다. 신규 CI를 수동 실행하지 않았다.

## 4. Issues & Limitations

- RAW auditd → 전체 파이프라인 CLI 연동과 실측 단일 Run은 아직 미검증이다. 평가 CLI의 원래 지원 대상도 확장하지 않았다.
- Evidence Gate는 임시 개발 접근 제어이며 사용자별 인가/감사/HTTPS는 미완료다.
- Provenance binding 영속화, Incident+Path 결합 트랜잭션, 후보 중복/승격 정책은 별도다.
- 초기 Lab 도구 PR #13/#14/#20/#21은 이번 범위 외다. 원본 Draft를 닫거나 병합하지 않는다.
- 실제 Lab/공용 DB, 팀원 브랜치, 기능 main은 변경하지 않았다. 이 기록 및 관련 README/API 계약만 main 문서에 반영한다.

## 5. Next Steps

#99 정확한 head의 세 CI를 확인하고 실패 시 수정한다. 팀 리뷰 및 기능 병합 후 중복 PR을 정리한다. 실제 RAW/서비스 계정·요청/프로세스/소켓 증거를 확보하고 실측 평가를 진행한다.
