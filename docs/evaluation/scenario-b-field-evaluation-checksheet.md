# Scenario B — 실측 Run 및 독립 평가 인수 체크시트

2026-11-30 KST · v0.7 Phase 03 준비 · 빈 양식 / 팀 검토 제안.

이 문서는 [현장 실행서](scenario-b-field-runbook.md)와 [예측 대조 계약](scenario-b-prediction-matching.md)을 실제 Run에서 함께 적용하기 위한 인수 체크시트다. 수집기나 평가기를 대체하지 않는다. 모든 칸은 미확인으로 시작하며 실제 관측 없이 승인하거나 채우지 않는다. 작성한 사본은 Git 외부의 접근 제한된 private-run 디렉터리에 보관한다. 공개 저장소에는 익명화한 집계 및 상태만 남긴다.

## 1. 실행 전 고정 (분석 결과 열람 이전)

| 항목 | 기록 |
| --- | --- |
| Run ID 및 승인된 대상/행위 범위 | 미확인 |
| Lab 담당 승인 / 담당자 / 승인 참조 | 미확인 |
| 정확한 코드 SHA / Rule 버전 / 정책 참조 | 미확인 |
| 예정 Run 시작·종료 UTC 및 별도 capture-end | 미확인 |
| 수집원·센서 방향·서비스/컨테이너 구획 | 미확인 |
| 독립 평가자 및 정답 근거 확보 방법 | 미확인 |
| 정상/Noise 및 관계 음성 기회 정의 | 미확인 |
| 평가 계획 고정 시각 / 비공개 기록 참조 | 미확인 |

Run 범위와 지연된 Flow의 보고 수집 범위를 혼동하지 않는다. 승인 범위 밖 행위, 서버 설정 변경, 공용 DB 쓰기는 이 양식에 포함되지 않는다.

## 2. 현장 Gate

| Gate | 확인할 증거 | 초기 상태 |
| --- | --- | --- |
| G0 | 현재 NTP, 서비스, 원본 로그·회전·손실 상태, 승인 범위 | Pending |
| G1 | 별도 승인된 bounded attach 및 benign child 관측, 종료코드 및 집계 | Pending |
| G2 | 실제 operation-time process identity, clock calibration | Pending |
| G3 | socket cookie/FD lifecycle, 경쟁 관측 및 손실 검토 | Pending |
| G4 | 방향성 tuple, namespace, 해당 시점 NAT/Flow 대응 | Pending |
| G5 | 동일 Run 원본과 독립적인 Web–Host / Host–Outbound 대응 검토 | Pending |
| G6 | 독립 labels, 재실행 대조 및 별도 격리 DB 승인 | Pending |

G1은 [기존 제한적 Smoke Test](../technical/2026-11-26/scenario-b-witness-collector-preflight.md) 및 [field gates](../technical/2026-11-27/scenario-b-witness-field-gates.md)의 중단 조건을 따른다. 실패 또는 경고 시 다음 수집으로 진행하지 않는다. G1 통과는 G2–G4 통과가 아니다. G5에서 자료가 부족하면 partial 또는 inconclusive 상태를 보존한다.

## 3. 사전 정의할 평가 기회

실제 정답은 계획한 행동 자체가 아니라 독립 관측과 검토를 근거로 확정한다. 다음 표는 기회 정의 기준이며 실제 표본이나 정답이 아니다.

| Target | 계약에 맞는 단위 | 양성·음성 기회 계획 / 근거 |
| --- | --- | --- |
| DET-001 | Suricata Flow 4개 이상의 정확한 집합 | 미정 |
| DET-002 | Nginx 또는 Suricata HTTP Event 1개 | 미정 |
| DET-003 | auditd process_exec Event 1개 | 미정 |
| DET-004 | Suricata Flow Event 1개 | 미정 |
| CORR-RECON-WEB | 순서 있는 Recon Flow IDs + Suricata HTTP ID | 미정 |
| CORR-WEB-HOST | Suricata HTTP → auditd exec | 미정 |
| CORR-HOST-OUTBOUND | auditd exec → Suricata Flow | 미정 |
| SCENARIO-B-COMPLETE | 정확한 전체 후보 membership 집합 | 미정 |

DET-002는 센서 Event 단위와 요청 단위 지표를 구분한다. exact-match 계약에 맞지 않는 실제 기회는 별도 수동 검토로 남긴다. 센서 미관측·실행 실패·불충분한 검토는 음성이 아니다. 일부 게이트 실패를 모든 관계의 음성으로 복제하지 않는다.

## 4. Run 종료 후 독립 자료 인수 (예측 열람 이전)

| 자료 | 확인 기록 |
| --- | --- |
| 실제 Run / capture UTC 경계 및 차이 | 미확인 |
| Nginx / EVE / RAW auditd 원본 export, source별 해시 및 물리 참조 | 미확인 |
| 회전, 누락, 지원 밖 기록, 수집 손실 및 scope | 미확인 |
| 독립 Witness 원본 및 clock / identity / tuple 대응 | 미확인 |
| RAW intake / prepare 결과와 reviewed Event 집합 | 미확인 |
| 실제 정답 근거, 제외 사유, 평가자 및 labels 고정 시각 | 미확인 |

[인수 계약](scenario-b-lab-handoff.md)대로 원본 해시와 event_fingerprint를 별개로 보존한다. 정규화 후 실제 Event 참조로 사전 기회를 대응하되 예측 결과에서 역으로 정답을 작성하지 않는다. 정답/기회 결정 및 변경 이력은 private 기록으로 남긴다. 검토 승인 플래그를 미리 true로 채우지 않는다.

## 5. 예측 대조 및 평가 후 인수

| 항목 | 확인 기록 |
| --- | --- |
| 승인된 정확한 입력 및 분석/replay 결과 | 미확인 |
| labels의 events_sha256 및 신뢰 가능한 receipt 대조 | 미확인 |
| target별 emitted / unmatched / matched_excluded | 미확인 |
| target별 TP/FP/TN/FN 및 excluded | 미확인 |
| target별 Precision/Recall/F1/FPR/FNR | N/A (미실측) |
| partial/complete 판단과 관계 검토 근거 | 미확인 |
| 별도 격리 DB 승인 / 저장 / readback / UI 확인 | 미확인 |

[예측 자동 대조](scenario-b-prediction-matching.md)와 [다중 Run 평가](scenario-b-multi-run-evaluation.md)의 기존 계약을 유지한다. 대상별 미대응 예측이나 분모 0을 임의 숫자로 채우지 않는다. 독립 Run만 합산하며 서로 다른 Run으로 하나의 Incident를 만들지 않는다. 실제 원본·식별자·검토 참조·정답 파일은 커밋하지 않는다.

## 6. 검토 결론

- 수집 Gate: Pending
- 독립 Ground Truth: 미확보
- 실제 Scenario B: 미실행
- 실측 지표: N/A
- DB/팀 승인: 미확정

위 초기 상태는 실제 실행 결과가 아니다. 이 양식의 작성만으로 현장 승인, 수집 성공, 실제 공격 탐지 또는 팀 인수가 완료되지 않는다.
