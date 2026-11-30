# Development Log — 2026-11-24 Scenario B PostgreSQL·FastAPI 통합 및 UTC 오류 수정

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-24 (KST, 관련 PR 생성일 기준) |
| Work Area | Shared Integration · Backend / Detection |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

실제 일회용 DB에서 합성 부분 후보와 전체 후보의 공존, 참조 무결성 및 조회를 검사한다.

## 3. Work Performed

- #85 참조 검사와 #86 회귀를 재사용하여 동일 Run의 8 Event/5 Detection 및 부분·전체 후보를 저장한다. 원본 Reason ID 중복 삽입 실패, 롤백, scoped ID로 공존, 다른 Incident의 Reason·관련 없는 Event 거부, 중복 저장 거부, 기존 자료 보존 및 정리 검증.
- 최초 [PG/API 실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45416455086)에서는 17건 통과, 1건 실패. Timeline에서 UTC 문자열의 소수점 표현에 따라 순서가 뒤바뀌는 결함을 발견했다.
- 수정 commit bbf53f7: UTC datetime 및 Event ID로 정렬하고, 기존 응답 표현 유지. 잘못된 시각을 무결성 오류로 처리하며 혼합 정밀도 회귀 테스트를 추가한다. 수정 후 세 Workflow 성공.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) | `bbf53f7` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45419645244) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45419645241) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45419645275) |

## 5. Deliverables

- [docs/technical/2026-11-24/scenario-b-postgres-api-roundtrip.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/bbf53f77e177250e23fa26cc6d64b526b830c183/docs/progress/2026-11-24/scenario-b-postgres-api-roundtrip.md) (기존 구현 브랜치의 상세 개발 기록)

## 6. Issues & Limitations

합성 Event 기반의 DB/API 검증이며 실제 Lab/공용 DB는 변경하지 않았다. Incident와 Attack Path 저장은 별도 트랜잭션이고 provenance binding은 미영속화다.

## 7. Next Steps & Dependencies

전체 생성 결과를 Frontend 브라우저에 연결하고 기존 부분 후보와 구분한다.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
