# Development Log — 2026-11-27

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Witness·Mapping 안정화, 보안 및 합성 성능·화면 검증 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [#137](https://github.com/psalms5110/2026-fall-semester-capstone/pull/137) · [#139](https://github.com/psalms5110/2026-fall-semester-capstone/pull/139) · [#140](https://github.com/psalms5110/2026-fall-semester-capstone/pull/140) · [#141](https://github.com/psalms5110/2026-fall-semester-capstone/pull/141) · [#142](https://github.com/psalms5110/2026-fall-semester-capstone/pull/142) · [#143](https://github.com/psalms5110/2026-fall-semester-capstone/pull/143) · [#144](https://github.com/psalms5110/2026-fall-semester-capstone/pull/144) · [#145](https://github.com/psalms5110/2026-fall-semester-capstone/pull/145) · [#146](https://github.com/psalms5110/2026-fall-semester-capstone/pull/146) · [#147](https://github.com/psalms5110/2026-fall-semester-capstone/pull/147) · [#148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) · [#149](https://github.com/psalms5110/2026-fall-semester-capstone/pull/149) · [#150](https://github.com/psalms5110/2026-fall-semester-capstone/pull/150) · [#151](https://github.com/psalms5110/2026-fall-semester-capstone/pull/151) · [#152](https://github.com/psalms5110/2026-fall-semester-capstone/pull/152) · [#153](https://github.com/psalms5110/2026-fall-semester-capstone/pull/153) · [#154](https://github.com/psalms5110/2026-fall-semester-capstone/pull/154) · [#155](https://github.com/psalms5110/2026-fall-semester-capstone/pull/155) |

> 동일 날짜의 관련 작업을 통합한 개발 기록이다. PR별 상세 구현, 실행 명령, 검증 시점 및 정확한 head는 아래 연결된 원본 기록에서 확인할 수 있다. 다른 작성자의 기록은 합치지 않는다.

## 2. Objective

검토된 Mapping의 재현·저장·시각화 경로를 안정화하고 입력·API 경계 및 합성 성능을 검증한다.

## 3. Work Performed

### 3.1. 통합·Mapping·현장 검증 조건

- v0.5 통합 안정화 Phase 01 — main + #137 실제 merge, Lab 문서 보존 및 통합 기준 (#139, #137; [상세 기록](../../technical/2026-11-27/scenario-b-v05-stabilization-integration.md))
- 안정화 Phase 02 — private mapping 전체 replay, 저장·재조회 전 증거 일치 검증 (#140; [상세 기록](../../technical/2026-11-27/scenario-b-mapping-persistence.md))
- 안정화 Phase 03 — Suricata Flow 관측 구간과 capture-end 분리, 지연 보고·intake 검증 (#141; [상세 기록](../../technical/2026-11-27/scenario-b-flow-intake-window.md))
- 안정화 Phase 04 — 동일 boot의 UTC/monotonic 시각 일관성 및 creation witness 회귀 (#142; [상세 기록](../../technical/2026-11-27/scenario-b-clock-consistency.md))
- 안정화 Phase 05 — audit socket 불완전 그룹 분류와 strict mapping 보류 조건 (#143; [상세 기록](../../technical/2026-11-27/scenario-b-audit-parser-stabilization.md))
- 안정화 Phase 06 — 비공개 Mapping Workflow CLI 7개 모드, 명시적 승인·저장·재조회 계약 (#144; [상세 기록](../../technical/2026-11-27/scenario-b-mapping-workflow-cli.md))
- 안정화 Phase 07 — mapping CLI의 same-process/SNAT, 일회용 DB rollback·재조회·Chromium 회귀 (#145; [상세 기록](../../technical/2026-11-27/scenario-b-mapping-integration-regression.md))
- 안정화 Phase 08 — Witness 실제 attach·독립 시각·프로세스/소켓/Flow 현장 검증 게이트 (#146; [상세 기록](../../technical/2026-11-27/scenario-b-witness-field-gates.md))
- 안정화 Phase 07-A — direct-child mapping의 부모/자식 참조, PostgreSQL rollback 및 Chromium 검증 (#147; [상세 기록](../../technical/2026-11-27/scenario-b-direct-child-integration.md))

### 3.2. 보안·기술 설계·릴리스

- 안정화 Phase 07-B — Evidence 토큰·중복 Authorization·no-store·UTC overflow API 경계 강화 (#148; [상세 기록](../../technical/2026-11-27/scenario-b-api-boundary-hardening.md))
- 안정화 Phase 07-C — #148 기능 기준의 단일 통합 후보 및 담당자 승인·현장 검증 조건 (#149; [상세 기록](../../technical/2026-11-27/scenario-b-stabilized-release-candidate.md))
- 안정화 Phase 07-D — 아키텍처·증거 검증·저장 ERD·API/UI·평가 종합 기술 설계서 (#150; [상세 기록](../../technical/2026-11-27/scenario-b-technical-design.md))

### 3.3. 성능 및 Attack Path 시각화

- 안정화 Phase 07-E — 합성 밀도별 DET-001·Recon-Web·RAW/mapping 단계별 성능 기준 (#151; [상세 기록](../../technical/2026-11-27/scenario-b-stage-performance-baseline.md))
- 안정화 Phase 07-F — DET-001 필요조건 window bound, greedy 선택 보존 및 차등 검증 (#152; [상세 기록](../../technical/2026-11-27/scenario-b-det001-window-optimization.md))
- 안정화 Phase 07-F2 — Recon-Web endpoint/time index, 상호 유일성 보존 및 차등·paired 측정 (#153; [상세 기록](../../technical/2026-11-27/scenario-b-recon-web-index-optimization.md))
- 안정화 Phase 07-F3 — DET-001 lazy suffix bound, 기존 선택 보존 및 original/eager/lazy 성능 비교 (#154; [상세 기록](../../technical/2026-11-27/scenario-b-det001-lazy-bound.md))
- 안정화 Phase 07-G — 저장 Attack Path의 방향 그래프·관측/추론 표시 및 브라우저 회귀 (#155; [상세 기록](../../technical/2026-11-27/scenario-b-attack-path-graph.md))

### 3.4. DET-001 최적화의 조건과 측정

기존 greedy 선택을 바꾸지 않고, 첫 실패 이후 필요한 suffix bound를 한 번만 계산하는 lazy 방식으로 개선했다. 해당 시간창에서 필요한 고유 포트와 Flow 집합을 확보할 수 없는 경우에만 불가능한 시작점을 제외한다. 경쟁 후보로 인한 최악 O(n²)은 남으며 추가 공간은 O(n)이다.

동일 CI 실행의 2,048개 합성 Event, 방법별 3회 측정 중앙값:

| Workload | Original (ms) | Eager (ms) | Lazy (ms) |
| --- | ---: | ---: | ---: |
| 단일 포트 밀집 | 360.900 | 18.355 | 18.658 |
| 4포트 밀집 | 24.160 | 27.357 | 23.962 |
| 양성/음성 혼합 | 108.341 | 24.584 | 24.070 |

감소율 = (기존 중앙값 - 변경 중앙값) / 기존 중앙값 × 100. 단일 포트에서 lazy는 94.83% 감소했지만 eager보다는 1.65% 느렸다. 512개 4포트 밀집에서는 기존 대비 0.73% 느렸다. 600개 seeded differential 테스트와 3자 결과 동등성을 통해 탐지 결과가 동일한지 확인했다. [#154 전체 비교표와 CI](../../technical/2026-11-27/scenario-b-det001-lazy-bound.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 통합·Mapping·입력 경계·저장 및 브라우저 | 개별 PR의 합성 CI #139–#145/#147 | Passed |
| 독립 현장 Witness | 검증 게이트 문서 #146; 당시 실제 관측 없음 | Not Tested |
| API 경계 및 통합 후보 | 개별 PR의 합성 CI #148/#149 | Passed |
| 기술 설계 문서 | 문서 #150; 별도 CI 기록 없음 | Not Tested |
| 합성 성능·Attack Path 화면 | 개별 PR의 CI #151–#155 | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

개별 검증의 정확한 커밋·CI 링크·실패 및 수정 이력은 3절의 상세 기록에 남아 있다. 이번 통합 기록 작성 과정에서 테스트를 재실행하지 않았다.

## 5. Deliverables

- Mapping CLI·저장 및 브라우저 회귀
- API 경계 강화 및 종합 기술 설계
- DET-001·Recon-Web 성능 개선 및 Attack Path 그래프

구현 파일·재현 명령과 정확한 변경 범위는 3절의 상세 기록 및 1절의 PR을 참조한다.

## 6. Issues & Limitations

일회용 PostgreSQL/Chromium과 합성 데이터 성능 검증은 실제 Lab 정확도나 운영 성능을 대체하지 않는다. 독립 현장 증거는 별도 확보해야 한다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-27)
- [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

---

### 같은 날짜의 다른 작성자 기록

- kimmi: EC2 텔레메트리·시간 동기화·로그 상태, 계약/Preflight 재검증 및 Scenario B 인수 준비 — [View log](telemetry-lab-readiness-and-handoff.md)
