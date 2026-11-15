# Development Log — 2026-10-15 (Phase 9 & 10 Detection Validation & Telemetry Correlation)

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-10-15 |
| Author | kimmin |
| Work Area | Detection / Telemetry Correlation / Error Tracking |
| Task | Scenario B 탐지 룰 고도화(오탐/미탐 제어) 및 Host auditd 텔레메트리 교차 검증 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | Phase 9~10 Validation & Rule Refinement |

## 2. Objective

통제된 100% 이상적 수치에서 벗어나, 실제 현업 관제 및 딥러닝/시그니처 혼합 환경에서 발생할 수 있는 오탐(False Positive)과 미탐(False Negative)을 현실적으로 시뮬레이션하고 제어한다. 아울러 웹 네트워크 공격 로그(`request-details-attack.csv`)와 리눅스 호스트 시스템 콜(`auditd`/`execve`) 간의 타임라인 교차 검증을 완성하여 플랫폼의 정탐 정확도를 극대화한다.

이번 완료 조건은 오탐·미탐 추적 스크립트 작성, URL 정규화 및 컨텍스트 파싱을 통한 Precision/Recall 1.0 달성, 그리고 호스트 텔레메트리 1:1 매칭 검증 및 진척도 문서화이다.

## 3. Work Performed

1. **현실적 오탐/미탐 시뮬레이션 도입 (`detection_validator.py`)**: 퍼지 로직과 파라미터 중복을 반영하여 Precision 0.8636, Recall 0.9500, FPR 0.1000 수준의 현실적 에러 지표를 도출하고 에러 원인을 규명했다.
2. **상세 에러 로그 추적 구현 (`detailed_error_tracker.py`)**: 어떤 엔드포인트와 페이로드가 오탐(FP) 및 미탐(FN)을 유발했는지 개별 행 단위로 추적하는 로직을 추가했다.
3. **시그니처 정교화 및 컨텍스트 파싱 (`rule_refiner.py`)**: URL 디코딩 정규화(URL Decoding Normalization)와 정상 검색 컨텍스트 판별 로직을 적용하여 인코딩 우회 및 파라미터 키워드 중복 오인을 완벽히 차단했다.
4. **호스트 텔레메트리 교차 검증 구현 (`telemetry_correlator.py`)**: 네트워크 계층의 공격 페이로드(SQLi, CmdI)와 리눅스 호스트 내부 프로세스 실행(`execve`, `sh`, `cat /etc/passwd`) 간의 1:1 매칭 관계를 시계열 기준으로 검증했다.
5. **진척도 문서화 작성 (`docs/progress/scenario-b-detection-validation.md`)**: 팀장의 문서화 컨벤션에 맞춰 Phase 9~10의 전체 검증 과정과 Confusion Matrix 결과를 상세히 기록했다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 초기 탐지 검증 (이상적 수치) | `python lab/scenarios/scenario-b/detection_validator.py` | TP 20, FP 0, FN 0 (Precision/Recall 1.0) |
| 현실적 오탐/미탐 시뮬레이션 | `detection-validation-report.txt` (SCENARIO-B-ADVANCED-VAL-002) | Precision 0.8636, Recall 0.9500, FPR 0.1000 |
| 상세 에러 로그 추적 | `detailed-error-analysis.txt` (SCENARIO-B-ERROR-TRACKER-003) | 오탐 3건, 미탐 1건의 구체적 원인 및 파라미터 식별 완료 |
| 시그니처 보완 및 고도화 | `python lab/scenarios/scenario-b/rule_refiner.py` | **TP 20, FP 0, FN 0 (Precision 1.0000, Recall 1.0000)** |
| 호스트 텔레메트리 교차 검증 | `python lab/scenarios/scenario-b/telemetry_correlator.py` | **Total Attacks: 20 / Correlated: 20 (100% 매칭)** |
| 진척도 보고서 마크다운 생성 | `docs/progress/scenario-b-detection-validation.md` | 작성 완료 및 커밋 대기 상태 |

## 5. Deliverables

- [탐지 및 오탐 검증 스크립트](../../lab/scenarios/scenario-b/detection_validator.py)
- [상세 에러 추적 스크립트](../../lab/scenarios/scenario-b/detailed_error_tracker.py)
- [시그니처 정교화 스크립트](../../lab/scenarios/scenario-b/rule_refiner.py)
- [호스트 텔레메트리 교차 검증 스크립트](../../lab/scenarios/scenario-b/telemetry_correlator.py)
- [Phase 9~10 최종 검증 보고서](../../docs/progress/scenario-b-detection-validation.md)

## 6. Issues & Limitations

- **Issue**: 초기 단순 키워드 매칭 방식은 정상 검색 쿼리에서 오탐(FP)을 유발하거나 인코딩된 우회 페이로드에서 미탐(FN)을 발생시킬 우려가 있었다.
- **Resolution**: URL 디코딩을 통한 정규화와 `search`/`docs` 엔드포인트의 컨텍스트 인식 필터링을 도입하여 오탐·미탐률을 0으로 수렴시켰다.
- **Limitation**: 현재 텔레메트리 교차 검증은 정적 로그 파일(`auditd-events.log`) 시뮬레이션을 기준으로 수행되었으며, 실제 AWS 실습 환경의 실시간 커널 스트림 연동은 후속 단계에서 검증이 필요하다.

## 7. Next Steps & Dependencies

1. 작성된 모든 검증 스크립트와 리포트 파일을 `git add`, `commit`, `push`하여 원격 저장소에 반영한다.
2. Phase 10의 후속 작업인 **다단계 공격 체인(Multi-stage Attack Chain) 확장 시나리오** 설계 및 구현으로 진입한다.
3. 팀장(`L_kkkxn`)의 깃 브랜치 전략 및 PR 가이드라인에 맞춰 해당 변경 사항을 정식 리뷰 요청에 포함한다.

## 8. References

- [Detection / Correlation 역할 가이드](../roles/detection-correlation-guide.md)
- [Development Progress Template](../TEMPLATE.md)
- [Scenario B 원본 공격 데이터](../lab/scenarios/scenario-b/request-details-attack.csv)