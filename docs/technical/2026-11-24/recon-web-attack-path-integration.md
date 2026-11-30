# Development Log — 2026-11-24 Recon-Web Attack Path 생성 및 저장·브라우저 검증

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-24 (KST, 관련 PR 생성일 기준) |
| Work Area | Detection / Correlation · Backend · Frontend |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84), [PR #85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85), [PR #86](https://github.com/psalms5110/2026-fall-semester-capstone/pull/86) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

기존 후보와 직접 관측된 Event를 저장 가능한 그래프로 투영하고 추론 관계를 Reason 근거와 연결한다.

## 3. Work Performed

- #84: 익명 IP/activity node와 observed source/destination 관계를 생성. Recon-Web inferred 관계는 검토 Run과 sidecar에 대한 재실행 검증이 성공할 때만 추가한다. 누락 시 observed-only, 불일치 시 거부.
- #85: non-null reason_id의 Incident 소속 및 edge Event 집합의 Reason 소속 검사. 기존 트랜잭션 내 저장 이전 검증 및 부정 사례 테스트 추가.
- #86: 합성 producer가 생성한 6 Event/3 Detection/2 Reason 후보와 5 node/6 edge(Observed 5, Inferred 1)를 일회용 PostgreSQL→FastAPI→Chromium에서 검증. 저장 전 404, 저장 후 실제 응답과 graph 일치, UI 참조 및 민감 필드 표시 제한 확인. 기존 #83 Events 회귀 유지.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84) | `6463d76` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45382558450) |
| [PR #85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85) | `0ec1e37` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45390568849) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45390568914) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45390569052) |
| [PR #86](https://github.com/psalms5110/2026-fall-semester-capstone/pull/86) | `5c3b430` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45398429336) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45398429105) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45398429007) |

## 5. Deliverables

- [docs/correlation/attack-path-builder.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6463d76d5bc50824dc588d0a18b3dcc505b49fd6/docs/correlation/attack-path-builder.md)
- [docs/technical/2026-11-24/attack-path-postgres-api-roundtrip.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/5c3b4309f06196b4b9081271a15aae20b568637c/docs/progress/2026-11-24/attack-path-postgres-api-roundtrip.md)

## 6. Issues & Limitations

합성 데이터의 생성·저장·표시 검증이며 실제 Lab 전체 시나리오가 아니다. #86은 #85와 #84/#76/#79 등의 변경을 포함하므로 중복 병합 주의. #82의 보호 및 provenance 영속화는 미포함.

## 7. Next Steps & Dependencies

Host와 Outbound 관계로 확장. 기존 그래프 검증 기준은 유지한다.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
