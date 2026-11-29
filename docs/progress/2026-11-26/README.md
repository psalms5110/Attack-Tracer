# Development Log — 2026-11-26

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | RAW→DB/API 검증, 실제 개별 센서 관측 및 Witness 설계 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [#118](https://github.com/psalms5110/2026-fall-semester-capstone/pull/118) · [#119](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119) · [#120](https://github.com/psalms5110/2026-fall-semester-capstone/pull/120) · [#121](https://github.com/psalms5110/2026-fall-semester-capstone/pull/121) · [#122](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122) · [#123](https://github.com/psalms5110/2026-fall-semester-capstone/pull/123) · [#124](https://github.com/psalms5110/2026-fall-semester-capstone/pull/124) · [#125](https://github.com/psalms5110/2026-fall-semester-capstone/pull/125) · [#126](https://github.com/psalms5110/2026-fall-semester-capstone/pull/126) · [#127](https://github.com/psalms5110/2026-fall-semester-capstone/pull/127) · [#128](https://github.com/psalms5110/2026-fall-semester-capstone/pull/128) · [#129](https://github.com/psalms5110/2026-fall-semester-capstone/pull/129) · [#130](https://github.com/psalms5110/2026-fall-semester-capstone/pull/130) · [#131](https://github.com/psalms5110/2026-fall-semester-capstone/pull/131) · [#132](https://github.com/psalms5110/2026-fall-semester-capstone/pull/132) · [#133](https://github.com/psalms5110/2026-fall-semester-capstone/pull/133) · [#134](https://github.com/psalms5110/2026-fall-semester-capstone/pull/134) · [#135](https://github.com/psalms5110/2026-fall-semester-capstone/pull/135) · [#136](https://github.com/psalms5110/2026-fall-semester-capstone/pull/136) · [#137](https://github.com/psalms5110/2026-fall-semester-capstone/pull/137) |

> 동일 날짜의 관련 작업을 통합한 개발 기록이다. PR별 상세 구현, 실행 명령, 검증 시점 및 정확한 head는 아래 연결된 원본 기록에서 확인할 수 있다. 다른 작성자의 기록은 합치지 않는다.

## 2. Objective

실제 형식의 원본 입력을 검토·저장·브라우저 검증에 연결하고 Flow 시간 계약과 독립 Process–Socket–Flow 증거 설계를 보강한다.

## 3. Work Performed

### 3.1. RAW 인수·분석·저장 및 통합 후보

- RAW 3종→정규화 snapshot→독립 review→Workflow prepare/analyze 재현 경로 (#118; [상세 기록](scenario-b-raw-workflow.md))
- 검토된 Workflow package의 offline plan·명시적 PostgreSQL insert·읽기 전용 verify (#119; [상세 기록](scenario-b-persistence-workflow.md))
- v0.5 단일 통합 후보 — #119 기능 검증 기준·팀 인수·실행 및 시연 체크리스트 (#120; [상세 기록](scenario-b-v05-release-candidate.md))
- 동일 합성 RAW→Workflow→일회용 PostgreSQL/API→Chromium 연속 회귀 및 참조 비교 (#121; [상세 기록](scenario-b-raw-browser-e2e.md))
- RAW 자료 인수 — POSIX private workspace·세 원본 파일·UTC·관측 구조의 읽기 전용 preflight (#122; [상세 기록](scenario-b-lab-intake-preflight.md))
- v0.5 현장 준비 통합 후보 — #121 연속 E2E·#122 intake 반영, 실제 Lab 실행·승인 기준 (#123; [상세 기록](scenario-b-field-readiness.md))

### 3.2. 재현성·성능·실제 개별 관측

- 안정화 Phase 01 — 동일 호출의 중복 replay 제거, 원본 분석 결과·검증 경계 보존 (#124; [상세 기록](scenario-b-workflow-replay-refinement.md))
- 안정화 Phase 02 — 합성 Scenario B 6개 분석·replay 단계 성능 기준 및 반복 측정 (#125; [상세 기록](scenario-b-performance-benchmark.md))
- Host–Outbound Flow 시작 시각 사용, 지연 보고와 기존 normalized timestamp·review 구분 (#126; [상세 기록](scenario-b-flow-time-semantics.md))
- native auditd ENRICHED 호환성 — ASCII enrichment 경계, RAW 실행 필드·원본 locator 보존 (#127; [상세 기록](scenario-b-auditd-enriched-compatibility.md))
- 비공개 정상 probe 5파일 digest·정규화·탐지 개별 검증 CLI 및 회귀 (#128; [상세 기록](scenario-b-private-probe-validation.md))
- 독립 정상 센서 실측 probe 5파일·29줄·10 Events 정규화, DET-003/004 및 Flow 보고 지연 검증 (#129; [상세 기록](scenario-b-real-probe-results.md))

### 3.3. 독립 Witness 설계 및 환경 inventory

- Process–Socket–Flow Phase 1 — native audit 실행·socket/connect 관측과 불완전 증거 경계 (#130; [상세 기록](scenario-b-audit-socket-evidence.md))
- Process–Socket–Flow Phase 2 — boot·PID/namespace·lifetime·FD/cookie 기반 동일 프로세스 Witness 비교 (#131; [상세 기록](scenario-b-process-socket-mapping.md))
- Process–Socket–Flow Phase 3 — 독립 socket tuple·SNAT 구간·센서 Flow 일치 비교 (#132; [상세 기록](scenario-b-socket-flow-mapping.md))
- Process–Socket–Flow Phase 4 — RAW audit serial/EVE 행과 재생성 Event의 정확한 검토 bridge (#133; [상세 기록](scenario-b-mapping-review-bridge.md))
- Process–Socket–Flow Phase 5 — 직접 자식 생성 Witness, 부모 DET-003과 자식 Flow 연결 검토 (#134; [상세 기록](scenario-b-child-flow-mapping.md))
- Process–Socket–Flow Phase 6a — Witness 수집 가능성 inventory 및 운영자 보고 13/13 tracepoint 조회 (#135, #136, #137; [상세 기록](scenario-b-witness-collector-preflight.md))

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| #118 · RAW 3종→정규화 snapshot→독립 review→Workflow prepare/analyze 재현 경로 | [상세 기록](scenario-b-raw-workflow.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #119 · 검토된 Workflow package의 offline plan·명시적 PostgreSQL insert·읽기 전용 verify | [상세 기록](scenario-b-persistence-workflow.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #120 · v0.5 단일 통합 후보 — #119 기능 검증 기준·팀 인수·실행 및 시연 체크리스트 | [상세 기록](scenario-b-v05-release-candidate.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #121 · 동일 합성 RAW→Workflow→일회용 PostgreSQL/API→Chromium 연속 회귀 및 참조 비교 | [상세 기록](scenario-b-raw-browser-e2e.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #122 · RAW 자료 인수 — POSIX private workspace·세 원본 파일·UTC·관측 구조의 읽기 전용 preflight | [상세 기록](scenario-b-lab-intake-preflight.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #123 · v0.5 현장 준비 통합 후보 — #121 연속 E2E·#122 intake 반영, 실제 Lab 실행·승인 기준 | [상세 기록](scenario-b-field-readiness.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #124 · 안정화 Phase 01 — 동일 호출의 중복 replay 제거, 원본 분석 결과·검증 경계 보존 | [상세 기록](scenario-b-workflow-replay-refinement.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #125 · 안정화 Phase 02 — 합성 Scenario B 6개 분석·replay 단계 성능 기준 및 반복 측정 | [상세 기록](scenario-b-performance-benchmark.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #126 · Host–Outbound Flow 시작 시각 사용, 지연 보고와 기존 normalized timestamp·review 구분 | [상세 기록](scenario-b-flow-time-semantics.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #127 · native auditd ENRICHED 호환성 — ASCII enrichment 경계, RAW 실행 필드·원본 locator 보존 | [상세 기록](scenario-b-auditd-enriched-compatibility.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #128 · 비공개 정상 probe 5파일 digest·정규화·탐지 개별 검증 CLI 및 회귀 | [상세 기록](scenario-b-private-probe-validation.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #129 · 독립 정상 센서 실측 probe 5파일·29줄·10 Events 정규화, DET-003/004 및 Flow 보고 지연 검증 | [상세 기록](scenario-b-real-probe-results.md) | Completed (운영자 보고 정상 probe; 전체 Run 미검증) |
| #130 · Process–Socket–Flow Phase 1 — native audit 실행·socket/connect 관측과 불완전 증거 경계 | [상세 기록](scenario-b-audit-socket-evidence.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #131 · Process–Socket–Flow Phase 2 — boot·PID/namespace·lifetime·FD/cookie 기반 동일 프로세스 Witness 비교 | [상세 기록](scenario-b-process-socket-mapping.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #132 · Process–Socket–Flow Phase 3 — 독립 socket tuple·SNAT 구간·센서 Flow 일치 비교 | [상세 기록](scenario-b-socket-flow-mapping.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #133 · Process–Socket–Flow Phase 4 — RAW audit serial/EVE 행과 재생성 Event의 정확한 검토 bridge | [상세 기록](scenario-b-mapping-review-bridge.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #134 · Process–Socket–Flow Phase 5 — 직접 자식 생성 Witness, 부모 DET-003과 자식 Flow 연결 검토 | [상세 기록](scenario-b-child-flow-mapping.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #135, #136, #137 · Process–Socket–Flow Phase 6a — Witness 수집 가능성 inventory 및 운영자 보고 13/13 tracepoint 조회 | [상세 기록](scenario-b-witness-collector-preflight.md) | In Progress (CI 및 운영자 보고 inventory 확인; 실제 수집 대기) |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

위 결과는 원본 작업별 기록에 명시된 검증 상태를 인용한 것이다. 통합 문서를 작성하면서 테스트나 CI를 재실행한 것은 아니다. 원본 기록의 상세 CI·실측 근거 및 실패/재시도 이력을 우선한다.

## 5. Deliverables

- [scenario-b-witness-collector-preflight.md](scenario-b-witness-collector-preflight.md)
- [scenario-b-child-flow-mapping.md](scenario-b-child-flow-mapping.md)
- [scenario-b-mapping-review-bridge.md](scenario-b-mapping-review-bridge.md)
- [scenario-b-socket-flow-mapping.md](scenario-b-socket-flow-mapping.md)
- [scenario-b-process-socket-mapping.md](scenario-b-process-socket-mapping.md)
- [scenario-b-audit-socket-evidence.md](scenario-b-audit-socket-evidence.md)
- [scenario-b-real-probe-results.md](scenario-b-real-probe-results.md)
- [scenario-b-private-probe-validation.md](scenario-b-private-probe-validation.md)
- [scenario-b-auditd-enriched-compatibility.md](scenario-b-auditd-enriched-compatibility.md)
- [scenario-b-flow-time-semantics.md](scenario-b-flow-time-semantics.md)
- [scenario-b-performance-benchmark.md](scenario-b-performance-benchmark.md)
- [scenario-b-workflow-replay-refinement.md](scenario-b-workflow-replay-refinement.md)
- [scenario-b-field-readiness.md](scenario-b-field-readiness.md)
- [scenario-b-lab-intake-preflight.md](scenario-b-lab-intake-preflight.md)
- [scenario-b-raw-browser-e2e.md](scenario-b-raw-browser-e2e.md)
- [scenario-b-v05-release-candidate.md](scenario-b-v05-release-candidate.md)
- [scenario-b-persistence-workflow.md](scenario-b-persistence-workflow.md)
- [scenario-b-raw-workflow.md](scenario-b-raw-workflow.md)

## 6. Issues & Limitations

별개 정상 probe는 하나의 연속 Run이 아니다. 당시 Witness inventory는 실제 커널 attachment, socket cookie 및 NAT 수집을 증명하지 않았다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-26)
- [Release Readiness](../../release-readiness.md)
