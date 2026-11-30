# Development Log — 2026-11-27 v0.5 통합 안정화 Phase 01: main + #137

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Shared Integration / Detection |
| Task | v0.5 통합 안정화 Phase 01: main + #137 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #139](https://github.com/psalms5110/2026-fall-semester-capstone/pull/139) · [`5178edf`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/5178edf603974fd057ebc5d4ec93aaf1302d583b) · [PR #137](https://github.com/psalms5110/2026-fall-semester-capstone/pull/137) |
| Base | `main` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

#137과 최신 main을 하나의 안정화 후보로 통합한다.

## 3. Work Performed

실제 두 부모 merge bb40da9를 생성하고 Lab 기록 blob을 보존했다. 문서와 인덱스를 통합하여 안정화 우선순위를 정리했다.

2026-11-27 KST / Shared Integration & Detection. 팀 검토 후보이며 main 병합·배포 승인 아님.

### 기준 및 검증

| 항목 | 결과 |
| --- | --- |
| main | `75a3382ca7e3db9b0001625a2a921ff3a826447d` |
| #137 | `939405bc936deeb713137f786730f51fe941efb5` |
| 공통 기준 | `3d7b2fee63600b8c922dcfd960bd5a6f0f25701a` |
| 병합 전 | ahead 43 / behind 2, 변경 139 files |
| 두 부모 merge | `bb40da9a45e7eb1c0f76c6f4ed3c15658c5f4b30` (첫 부모 #137, 두 번째 부모 main) |
| merge 결과 vs main | ahead 44 / behind 0, 변경 139 files |
| merge 결과 vs #137 | 변경 2문서; 기능·테스트·workflow·SQL 변경 없음 |
| Lab 인수 문서 | 원본 blob 동일 확인 |
| progress index | main 추가 1행을 구분선 아래로 옮겨 기존 #137 전체 내용 보존 |

[Lab 담당자 기록](../../progress/2026-11-27/telemetry-lab-readiness-and-handoff.md)의 실제 내용 및 원본 blob을 유지했다. main의 progress index에는 새 행이 표 헤더와 구분선 사이에 있어 merge 결과에서 구분선 다음에 배치했다. 신규 통합 문서는 위 merge 위의 별도 문서 commit으로 유지한다. #135 exact head `25db0af`의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790831)와 [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790796) 최종 성공. #136–137은 문서 변경. 새 PR head 자체의 CI/팀 승인은 별도 확인 대상이다.

### 안정화 작업 순서 (제안)

| 우선순위 | 작업 및 승인 기준 |
| --- | --- |
| P0 | mapping wrapper/approval/원본 evidence를 persistence 직전 재실행하는 opt-in 경로; 기존 호환 진입점 구분; 변조·누락 회귀 |
| P1 | Flow 실제 interval과 보고 시각 분리, 수집 여유 구간과 Run 판정 구간의 명시적 계약; 지연·잘못된 interval 회귀 |
| P1 | UTC/monotonic 경과 일관성·clock calibration 검토, audit sockaddr 누락과 실패/손상 분리, 실제 자료에서 후보 보류 검증 |
| P1 | 승인된 최소 eBPF smoke, 실제 witness 수집/독립 review, Web–Host 연결, 단일 Run 및 독립 labels |
| P2 | private mapping CLI, replay 및 저장·브라우저 통합, 팀 인수와 평가/문서 |

기존 #13/#14/#20/#21은 별도 Lab/Backend 담당자 검토 대상이며 자동 포함/종료하지 않는다. 누적 PR은 새 단일 검토 후보로 제안하되 팀 합의 전 기존 PR/branch 보존. 실제 수집·실험 및 team DB, migration, main 기능 병합, 배포, 공식 진행률 변경 없음. 검토는 코드/문서/CI 상태 기반이며 신규 실측 결과를 생성하지 않았다.

### Phase 01 CI follow-up / Phase 02

#139 exact head `5178edf` [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349203), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349238), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349196) completed/success. [Phase 02](scenario-b-mapping-persistence.md) adds opt-in full mapping replay before insert/readback; new CI and mapping-specific DB integration pending. No team approval or main merge.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45991349203](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349203) | Passed |
| Frontend and Backend API Quality Checks | [Run 45991349238](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349238) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45991349196](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349196) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #139 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/139/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

기존 PR을 독립 병합하거나 종료하지 않는다. 실제 단일 Run·Witness는 미완료다.

## 7. Next Steps & Dependencies

후속 mapping persistence와 증거 시각·입력 경계를 검토한다.

## 8. References

- [PR #139 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/139) · [PR #137](https://github.com/psalms5110/2026-fall-semester-capstone/pull/137)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/5178edf603974fd057ebc5d4ec93aaf1302d583b)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-v05-stabilization-integration.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

