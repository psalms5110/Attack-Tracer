# Development Log — 2026-11-24 Full Scenario B 사건 재구성·Attack Path·저장 인계

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-24 (KST, 관련 PR 생성일 기준) |
| Work Area | Detection / Correlation · Backend |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91), [PR #92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92), [PR #93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

네 가지 탐지 결과와 세 단계 연관 후보를 동일 Run의 검증 가능한 한 체인으로 구성하고 DB 입력 계약에 연결한다.

## 3. Work Performed

- #91: 전체 지원 Rule 재생성, 누락/변조/교차 Run/모호 연결 거부. 공유 Web/Host ID가 동일한 단일 체인만 candidate로 구성한다. 합성 기준 7 Event/4 Detection/3 Reason 또는 Nginx 포함 8/5/4. severity/confidence null. 상세 sidecar는 미영속화. 12개 테스트.
- #92: 기존 #84/#86 Builder를 재사용하고 전체 preview 재검증 후 Host 실행 observed edge, Web-Host 및 Host-Outbound inferred edge 추가. 합성 기준 8 node/10 edge 또는 Nginx 포함 9/11. 10개 테스트.
- #93: 전역 Reason PK 충돌을 회피하기 위해 Incident ID·canonical Reason ID·정책 버전 기반 저장용 ID를 생성하고 그래프 참조를 함께 변환한다. 원래 ID 및 대응 binding은 별도 보존, 초기 readback 비교를 지원한다. 10개 테스트.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91) | `cb629ab` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45411250748) |
| [PR #92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92) | `0d77b65` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45411790219) |
| [PR #93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) | `607b1a2` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45414321350) |

## 5. Deliverables

- [docs/correlation/scenario-b-incident-reconstruction.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/cb629abaf26a1c0b650ea9b577818902f4bc446e/docs/correlation/scenario-b-incident-reconstruction.md)
- [docs/correlation/scenario-b-attack-path.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/0d77b65b459fc26ceb9ef02ebb2e205ecbf0384c/docs/correlation/scenario-b-attack-path.md)
- [docs/correlation/scenario-b-storage-handoff.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/607b1a2361895c0739c1b3b68b8b93c837b4d369/docs/correlation/scenario-b-storage-handoff.md)

## 6. Issues & Limitations

초기 단일 체인/시간창/저장 ID 정책은 팀 검토 전 제안이다. 부분 사건과 전체 사건을 서로 다른 공격으로 집계하지 않는다. 이 단계 자체는 DB 쓰기를 수행하지 않으며 binding 영속화·원자적 저장은 미확정이다.

## 7. Next Steps & Dependencies

#94에서 실제 일회용 DB의 공존 및 rollback을 검증한다.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
