# Development Log — 2026-11-24

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-24 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Scenario B 탐지·상관분석·Attack Path 및 DB/API 통합 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [#84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84) · [#85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85) · [#86](https://github.com/psalms5110/2026-fall-semester-capstone/pull/86) · [#87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87) · [#88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) · [#89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89) · [#90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) · [#91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91) · [#92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92) · [#93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) · [#94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) |

> 동일 날짜의 관련 작업을 통합한 개발 기록이다. PR별 상세 구현, 실행 명령, 검증 시점 및 정확한 head는 아래 연결된 원본 기록에서 확인할 수 있다. 다른 작성자의 기록은 합치지 않는다.

## 2. Objective

Recon-Web에서 Host·Outbound까지 분석 범위를 확장하고 Incident와 Attack Path의 저장 및 조회 계약을 연결한다.

## 3. Work Performed

### 3.1. 탐지 및 상관분석

- DET-003 Host 실행 및 DET-004 Outbound 탐지 (#87, #88; [상세 기록](../../technical/2026-11-24/detection-host-and-outbound-rules.md))
- Web-Host 및 Host-Outbound 증거 기반 상관분석 (#89, #90; [상세 기록](../../technical/2026-11-24/web-host-outbound-correlation-gates.md))

### 3.2. Incident·Attack Path 및 저장

- Recon-Web Attack Path 생성 및 저장·브라우저 검증 (#84, #85, #86; [상세 기록](../../technical/2026-11-24/recon-web-attack-path-integration.md))
- Full Scenario B 사건 재구성·Attack Path·저장 인계 (#91, #92, #93; [상세 기록](../../technical/2026-11-24/scenario-b-reconstruction-path-and-storage-handoff.md))
- Scenario B PostgreSQL·FastAPI 통합 및 UTC 오류 수정 (#94; [상세 기록](../../technical/2026-11-24/full-scenario-b-backend-verification-summary.md))

### 3.3. 전체 후보 조합과 저장 참조

관계 후보는 Recon→Web, Web→Host, Host→Outbound의 공유 anchor가 동일할 때만 하나의 체인으로 조합한다. 각 연결이 개별적으로 유효하더라도 Web 또는 Host 참조가 다르면 하나의 Incident를 구성하지 않는다. 초기 전체 합성 후보와 Nginx 복수 관측을 포함한 확장 후보의 계약은 다음과 같다.

| 합성 입력 | Events | Detections | Reasons | Path Nodes | Path Edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| 기본 Scenario B | 7 | 4 | 3 | 8 | 10 |
| Nginx HTTP 관측 포함 | 8 | 5 | 4 | 9 | 11 |

#93은 전역 Reason PK 충돌을 피하기 위해 Incident ID, canonical Reason ID와 정책 버전에 기반한 저장 ID를 구성하고 Path의 참조도 함께 변환한다. 원래 ID와 binding은 별도로 유지한다. 이 단계의 저장 인계는 실제 저장 자체가 아니다. [#91–93 상세 기록](../../technical/2026-11-24/scenario-b-reconstruction-path-and-storage-handoff.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| DET-003/004 및 Web–Host/Host–Outbound 관계 | 관련 Draft 합성 CI #87–#90 | Passed |
| Attack Path·Incident·PostgreSQL·FastAPI | 관련 Draft 합성 CI #84–#86, #91–#94 | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

개별 검증의 정확한 커밋·CI 링크·실패 및 수정 이력은 3절의 상세 기록에 남아 있다. 이번 통합 기록 작성 과정에서 테스트를 재실행하지 않았다.

## 5. Deliverables

- DET-003/004 및 상관분석 규칙
- Scenario B Incident·Attack Path 및 저장/API 검증

구현 파일·재현 명령과 정확한 변경 범위는 3절의 상세 기록 및 1절의 PR을 참조한다.

추가 기술 상세: [scenario-b-postgres-api-roundtrip.md](../../technical/2026-11-24/scenario-b-postgres-api-roundtrip.md) · [attack-path-reason-event-integrity.md](../../technical/2026-11-24/attack-path-reason-event-integrity.md) · [attack-path-postgres-api-roundtrip.md](../../technical/2026-11-24/attack-path-postgres-api-roundtrip.md)

## 6. Issues & Limitations

합성 통합 검증이며 실제 연속 Run이나 운영 DB 검증으로 해석하지 않는다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-24)
- [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

---

### 같은 날짜의 다른 작성자 기록

- somm3122: Phase 11 — 파이프라인 통합 Backend 독립 검증 및 Common Event 정규화 계약 테스트 보강 — [View log](../2026-11-20/backend-data-phase11-integration.md)
- somm3122: Backend API 오류 응답 및 Event Repository 페이지네이션 경계 테스트 보강 — [View log](backend-data-api-repository-test-hardening.md)
- somm3122: Phase 12 데이터 품질 및 성능 검증 — [View log](backend-data-phase12-data-quality-performance.md)
