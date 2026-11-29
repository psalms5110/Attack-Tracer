# Development Log — 2026-11-30

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-30 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | 최신 개발 후보와 Frontend Local 화면 통합 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [#170](https://github.com/psalms5110/2026-fall-semester-capstone/pull/170) · [Frontend 7bd45f0](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7bd45f098b6a7065251de8993135199a5f866501) |

## 2. Objective

팀원의 6개 커밋을 최신 검증 후보에 반영하고 이전 합성 DB/API/Chromium 계약을 보존한다.

## 3. Work Performed

- 두 부모를 갖는 통합 커밋으로 #170과 #106 기반 Frontend 브랜치를 연결한다. 46개 팀원 변경 파일 중 공통 변경 4개를 검토하고 나머지는 해당 팀원의 blob을 보존하되 호출부·회귀에 필요한 일부를 조정했다.
- Sample SVG는 별도 컴포넌트로 유지한다. Local 상세와 Dashboard 미리보기는 동일한 엄격한 API projection 및 기존 #155 그래프(60 nodes/120 edges 제한, 방향·선택·zoom·참조 목록)를 사용한다. 선택한 Edge의 Event는 Local 상세로 연결한다.
- Local Incident에서 Dashboard로 돌아갈 때 source=local 유지. 기존 E2E의 Sample Preview 재방문은 Header에서 명시적으로 전환하도록 조정했다.
- 목록에서 total 감소로 offset이 범위 밖이 된 경우 빈 페이지를 허용하되 잘못된 비어 있지 않은 페이지는 거부한다. 회귀 추가.
- 팀원 원본 개발 일지와 Index 단일 View log 구조 유지. 기존 팀원 브랜치와 main은 변경하지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 이전 Frontend 검증 | 담당자 보고 npm test 94건, lint/build 및 Sample·Local 오류 화면 | Passed (보고 범위) |
| 통합 후보 검증 | 신규 PR의 exact-head CI 필요 | Not Tested |
| 실제 전체 Scenario B / Local 실측 데이터 | 별도 현장 Run·독립 검토 필요 | Not Tested |

## 5. Deliverables

- [Frontend](../../../frontend/) · [팀원 개발 기록](../2026-11-28/frontend-local-data-integration.md)
- [API 계약](../../specs/api-contract.md) · [재현 가이드](../../reproduction-guide.md)

## 6. Issues & Limitations

두 그래프의 구현은 당장 하나의 컴포넌트로 재작성하지 않는다. Local 자유 텍스트·원문 Evidence 표시 허용 범위는 확대하지 않는다. 기존 합성 CI는 신규 통합 후보의 실행 결과가 아니다. Rule/Severity 집계 API 및 표시 계약은 다음 기능 단계로 분리한다.

## 7. Next Steps & Dependencies

신규 통합 CI 확인, Local 데이터 화면·기존 E2E 회귀, 집계 API 및 안전한 표시 계약. 실제 Lab과 팀 DB는 변경하지 않는다.

## 8. References

- [Frontend 브랜치 작업 기준 #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106)
- [기존 Local 그래프 #155](https://github.com/psalms5110/2026-fall-semester-capstone/pull/155)
- [Development Log Index](../README.md)
