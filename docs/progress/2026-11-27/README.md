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

- v0.5 통합 안정화 Phase 01 — main + #137 실제 merge, Lab 문서 보존 및 통합 기준 (#139, #137; [상세 기록](scenario-b-v05-stabilization-integration.md))
- 안정화 Phase 02 — private mapping 전체 replay, 저장·재조회 전 증거 일치 검증 (#140; [상세 기록](scenario-b-mapping-persistence.md))
- 안정화 Phase 03 — Suricata Flow 관측 구간과 capture-end 분리, 지연 보고·intake 검증 (#141; [상세 기록](scenario-b-flow-intake-window.md))
- 안정화 Phase 04 — 동일 boot의 UTC/monotonic 시각 일관성 및 creation witness 회귀 (#142; [상세 기록](scenario-b-clock-consistency.md))
- 안정화 Phase 05 — audit socket 불완전 그룹 분류와 strict mapping 보류 조건 (#143; [상세 기록](scenario-b-audit-parser-stabilization.md))
- 안정화 Phase 06 — 비공개 Mapping Workflow CLI 7개 모드, 명시적 승인·저장·재조회 계약 (#144; [상세 기록](scenario-b-mapping-workflow-cli.md))
- 안정화 Phase 07 — mapping CLI의 same-process/SNAT, 일회용 DB rollback·재조회·Chromium 회귀 (#145; [상세 기록](scenario-b-mapping-integration-regression.md))
- 안정화 Phase 08 — Witness 실제 attach·독립 시각·프로세스/소켓/Flow 현장 검증 게이트 (#146; [상세 기록](scenario-b-witness-field-gates.md))
- 안정화 Phase 07-A — direct-child mapping의 부모/자식 참조, PostgreSQL rollback 및 Chromium 검증 (#147; [상세 기록](scenario-b-direct-child-integration.md))

### 3.2. 보안·기술 설계·릴리스

- 안정화 Phase 07-B — Evidence 토큰·중복 Authorization·no-store·UTC overflow API 경계 강화 (#148; [상세 기록](scenario-b-api-boundary-hardening.md))
- 안정화 Phase 07-C — #148 기능 기준의 단일 통합 후보 및 담당자 승인·현장 검증 조건 (#149; [상세 기록](scenario-b-stabilized-release-candidate.md))
- 안정화 Phase 07-D — 아키텍처·증거 검증·저장 ERD·API/UI·평가 종합 기술 설계서 (#150; [상세 기록](scenario-b-technical-design.md))

### 3.3. 성능 및 Attack Path 시각화

- 안정화 Phase 07-E — 합성 밀도별 DET-001·Recon-Web·RAW/mapping 단계별 성능 기준 (#151; [상세 기록](scenario-b-stage-performance-baseline.md))
- 안정화 Phase 07-F — DET-001 필요조건 window bound, greedy 선택 보존 및 차등 검증 (#152; [상세 기록](scenario-b-det001-window-optimization.md))
- 안정화 Phase 07-F2 — Recon-Web endpoint/time index, 상호 유일성 보존 및 차등·paired 측정 (#153; [상세 기록](scenario-b-recon-web-index-optimization.md))
- 안정화 Phase 07-F3 — DET-001 lazy suffix bound, 기존 선택 보존 및 original/eager/lazy 성능 비교 (#154; [상세 기록](scenario-b-det001-lazy-bound.md))
- 안정화 Phase 07-G — 저장 Attack Path의 방향 그래프·관측/추론 표시 및 브라우저 회귀 (#155; [상세 기록](scenario-b-attack-path-graph.md))

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| #139, #137 · v0.5 통합 안정화 Phase 01 — main + #137 실제 merge, Lab 문서 보존 및 통합 기준 | [상세 기록](scenario-b-v05-stabilization-integration.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #140 · 안정화 Phase 02 — private mapping 전체 replay, 저장·재조회 전 증거 일치 검증 | [상세 기록](scenario-b-mapping-persistence.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #141 · 안정화 Phase 03 — Suricata Flow 관측 구간과 capture-end 분리, 지연 보고·intake 검증 | [상세 기록](scenario-b-flow-intake-window.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #142 · 안정화 Phase 04 — 동일 boot의 UTC/monotonic 시각 일관성 및 creation witness 회귀 | [상세 기록](scenario-b-clock-consistency.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #143 · 안정화 Phase 05 — audit socket 불완전 그룹 분류와 strict mapping 보류 조건 | [상세 기록](scenario-b-audit-parser-stabilization.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #144 · 안정화 Phase 06 — 비공개 Mapping Workflow CLI 7개 모드, 명시적 승인·저장·재조회 계약 | [상세 기록](scenario-b-mapping-workflow-cli.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #145 · 안정화 Phase 07 — mapping CLI의 same-process/SNAT, 일회용 DB rollback·재조회·Chromium 회귀 | [상세 기록](scenario-b-mapping-integration-regression.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #146 · 안정화 Phase 08 — Witness 실제 attach·독립 시각·프로세스/소켓/Flow 현장 검증 게이트 | [상세 기록](scenario-b-witness-field-gates.md) | Completed (문서 작성; 팀 검토·현장 확인 대기) |
| #147 · 안정화 Phase 07-A — direct-child mapping의 부모/자식 참조, PostgreSQL rollback 및 Chromium 검증 | [상세 기록](scenario-b-direct-child-integration.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #148 · 안정화 Phase 07-B — Evidence 토큰·중복 Authorization·no-store·UTC overflow API 경계 강화 | [상세 기록](scenario-b-api-boundary-hardening.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #149 · 안정화 Phase 07-C — #148 기능 기준의 단일 통합 후보 및 담당자 승인·현장 검증 조건 | [상세 기록](scenario-b-stabilized-release-candidate.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #150 · 안정화 Phase 07-D — 아키텍처·증거 검증·저장 ERD·API/UI·평가 종합 기술 설계서 | [상세 기록](scenario-b-technical-design.md) | Completed (문서 작성; 팀 검토·현장 확인 대기) |
| #151 · 안정화 Phase 07-E — 합성 밀도별 DET-001·Recon-Web·RAW/mapping 단계별 성능 기준 | [상세 기록](scenario-b-stage-performance-baseline.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #152 · 안정화 Phase 07-F — DET-001 필요조건 window bound, greedy 선택 보존 및 차등 검증 | [상세 기록](scenario-b-det001-window-optimization.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #153 · 안정화 Phase 07-F2 — Recon-Web endpoint/time index, 상호 유일성 보존 및 차등·paired 측정 | [상세 기록](scenario-b-recon-web-index-optimization.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #154 · 안정화 Phase 07-F3 — DET-001 lazy suffix bound, 기존 선택 보존 및 original/eager/lazy 성능 비교 | [상세 기록](scenario-b-det001-lazy-bound.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #155 · 안정화 Phase 07-G — 저장 Attack Path의 방향 그래프·관측/추론 표시 및 브라우저 회귀 | [상세 기록](scenario-b-attack-path-graph.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

위 결과는 원본 작업별 기록에 명시된 검증 상태를 인용한 것이다. 통합 문서를 작성하면서 테스트나 CI를 재실행한 것은 아니다. 원본 기록의 상세 CI·실측 근거 및 실패/재시도 이력을 우선한다.

## 5. Deliverables

- [scenario-b-attack-path-graph.md](scenario-b-attack-path-graph.md)
- [scenario-b-det001-lazy-bound.md](scenario-b-det001-lazy-bound.md)
- [scenario-b-recon-web-index-optimization.md](scenario-b-recon-web-index-optimization.md)
- [scenario-b-det001-window-optimization.md](scenario-b-det001-window-optimization.md)
- [scenario-b-stage-performance-baseline.md](scenario-b-stage-performance-baseline.md)
- [scenario-b-technical-design.md](scenario-b-technical-design.md)
- [scenario-b-stabilized-release-candidate.md](scenario-b-stabilized-release-candidate.md)
- [scenario-b-api-boundary-hardening.md](scenario-b-api-boundary-hardening.md)
- [scenario-b-direct-child-integration.md](scenario-b-direct-child-integration.md)
- [scenario-b-witness-field-gates.md](scenario-b-witness-field-gates.md)
- [scenario-b-mapping-integration-regression.md](scenario-b-mapping-integration-regression.md)
- [scenario-b-mapping-workflow-cli.md](scenario-b-mapping-workflow-cli.md)
- [scenario-b-audit-parser-stabilization.md](scenario-b-audit-parser-stabilization.md)
- [scenario-b-clock-consistency.md](scenario-b-clock-consistency.md)
- [scenario-b-flow-intake-window.md](scenario-b-flow-intake-window.md)
- [scenario-b-mapping-persistence.md](scenario-b-mapping-persistence.md)
- [scenario-b-v05-stabilization-integration.md](scenario-b-v05-stabilization-integration.md)

## 6. Issues & Limitations

일회용 PostgreSQL/Chromium과 합성 데이터 성능 검증은 실제 Lab 정확도나 운영 성능을 대체하지 않는다. 독립 현장 증거는 별도 확보해야 한다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-27)
- [Release Readiness](../../release-readiness.md)

---

### 같은 날짜의 다른 작성자 기록

- kimmi: EC2 텔레메트리·시간 동기화·로그 상태, 계약/Preflight 재검증 및 Scenario B 인수 준비 — [View log](telemetry-lab-readiness-and-handoff.md)
