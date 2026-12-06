# Capstone 제출 준비 및 최종 검증 범위 — 2026-12-07 (KST)

> Historical record — 작성 당시의 개발·검증 근거다. 현재 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

최종 기능 통합 및 검증 범위 기록. 신규 기능을 동결하고 실제 전체 Scenario B와 독립 평가를 후속 검증으로 분리했다. #194와 #183은 프로젝트 책임자의 진행 승인에 따라 병합했으며 별도 팀원 GitHub Review는 없었다. 운영 배포 또는 공식 버전 선언을 의미하지 않는다.

## 1. 코드 기준과 검증 근거

| 대상 | 정확한 기준 | 결과 |
| --- | --- | --- |
| 공통 develop/v0.7 | `377f652193f5b033e0178191e8739c058e1b4f83` | 기존 CI 4/4 |
| #194 이전 통합 후보 | `7230bfc0d688354c0cdb0b4e8718dd7ab11219a6` | 기존 CI 5/5 |
| #200 Child Launch Fix | `eb1bc06a9a39cda775bd95cafcaca2ef7877cc3e` | Kali 회귀 797/797, 11.473초, CI 3/3, AWS 4/4 (실행자 보고) |
| #200 통합 병합 | `14ea99ee5a2846f99d7e80f14a470cc6f9669967` | #200 exact tree 동일, support 후보에만 병합 |
| 최종 통합 후보 #194 | `74615df5fdca87e5df9eaf2751c20c9148b25e22` | CI 5/5, Local Demo 기대 결과 확인(실행자 보고) |
| develop/v0.7 병합 | `7e5d9242389e04edf34c9c31406002fdd8f83dc1` | #194 Merged, #183 CI 5/5 |
| 최종 main | `439b98b817060e458ae657dfc4bacb0cca9466a0` | #183 Merged, 검증 후보와 동일 tree |

#200 CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47669496952) · [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47669496949) · [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47669496944). #194 이전 CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47661174912) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47661175000) · [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47661174921) · [Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47661174943) · [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47661175009). 이전 head 성공을 신규 head 실행 결과로 바꾸어 표현하지 않는다.

| Workflow | #194 exact head | #183 exact head |
| --- | --- | --- |
| Detection | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197253) | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013008) |
| Quality | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197252) | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013089) |
| Lab BASE-001 | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197174) | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013106) |
| Local Demo | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197214) | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013122) |
| PostgreSQL/API | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47677197165) | [success](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47683013140) |

최종 main은 #194/#183의 검증 트리와 동일하다. 병합 후 새 runtime CI를 실행했다고 주장하지 않는다.

## 2. 실제 개별 검증과 합성 통합 검증 구분

| 영역 | 확보한 성과 | 적용 범위 |
| --- | --- | --- |
| 로그 수집 / 정규화 | Nginx, Suricata, native auditd의 개별 실측 및 Common Event 투영 | 별개 실측, 전체 연속 Run 아님 |
| Detection | DET-001~004, 회귀 797개 통과, 과거 정상 probe DET-003/004 각각 1개 규칙 일치 | 합성 회귀 + 제한적 실측, 공격 정확도 아님 |
| Correlation | Event 근거, Incident, Reasons, Timeline, Attack Path 구성 | 합성 전체 후보 및 실제 Recon–Web 부분 관측, 실제 전체 인과관계 미검증 |
| AWS Witness | P1, FD, TCP, Same-child, Coordinated를 포함한 진단 10/10 | 고정 benign child/격리 loopback; 일반화 금지 |
| Outbound | tailscale0 Host→Kali HTTP 200, EVE HTTP 및 Flow 동일 ID | 해당 경로에 한정. ens5/Docker 직접 관측 및 NAT 미검증 |
| Backend/Frontend | 격리 PostgreSQL/FastAPI/React 저장 및 조회, API/브라우저 자동 검증 | 합성 자료, 실제 팀 DB/운영 배포 아님 |

[실제 개별 센서 기록](../technical/2026-11-26/scenario-b-real-probe-results.md) · [AWS Witness 수정 검증](../technical/2026-12-07/aws-witness-child-launch-validation.md) · [기존 기술 설계](../scenario-b-technical-design.md). 원본 로그/독립 정답은 외부 비공개 자료이며 본 문서는 실행자 출력과 CI 결과로 확인한 집계다.

## 3. 제출용 독립 Local Demo

[실행 가이드](../../demo/README.md) · [화면 사용법](user-guide-v07.md) · [발표 실행서](../evaluation/scenario-b-demo-runbook.md).

최종 main 또는 동일 소스 트리의 승인된 고정 커밋으로 개인 PC 로컬 Docker에서 실행한다. 기존 동일 프로젝트 및 포트 18080 충돌이 없음을 확인한 후 `docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180` 실행. 브라우저 `http://127.0.0.1:18080/?source=local`. 실제 DB/API를 사용하지만 fixture와 review는 합성이다.

| 화면 | 기대 결과 (합성 계약) |
| --- | --- |
| Dashboard | Events 8, Detections 5, Incidents 1 |
| Rule 분포 | DET-001/002/003/004 = 1/2/1/1 |
| Incident Detail | 4 Reasons, 8 Events, 5 Detections |
| Timeline | 8 Events |
| Attack Path | 9 Nodes, 11 Edges (Observed / Inferred 구분) |
| Evidence | metadata 조회, 미설정 Full Evidence 거부 |

Kali 최종 리허설은 실행자가 기대 결과와 같다고 확인했다. 개별 브라우저 캡처/API 원문은 독립 열람하지 않았다. 종료는 본인이 시작한 스택만 `docker compose -f demo/compose.yaml down`. 임시 합성 DB는 종료 시 소멸한다. 팀 DB, AWS, 실제 비밀값 불필요.

## 4. 남은 제출 작업 및 후속 연구

- [x] 최종 #194 exact-head CI 5/5, 로컬 합성 리허설 실행자 확인.
- [x] #194 develop 병합, #183 exact-head CI 5/5 및 main 병합. 검증 트리 동일 확인. #184/#187/#188/#193 등 중복 후보는 별도 병합하지 않는다.
- README와 시연 가이드에서 개별 실측과 합성 시연의 구분을 유지한다.

후속 검증으로 남기는 항목: 승인된 실제 동일 Run과 독립 Web–Host/Host–Outbound 근거, 실제 Ground Truth 및 Precision/Recall/F1, 실제 operation-time/일반 socket ownership/수집 완전성/NAT·Flow 매핑, 실제 DB/API/UI 인수 및 운영 배포. 미측정 지표는 N/A로 유지한다. 검증 Gate를 제거하거나 미검증 플래그를 true로 설정하지 않는다.

## 5. 기록 보존

2026-12-06 Lab Phase 13/14 기록은 main의 원본을 그대로 보존한다. Phase 14의 I2 실제 Run 승인은 Pending 상태였으며 이번 합성 제출 경로가 이를 승인한 것은 아니다. 이전 [중간점검](project-status-2026-12-06.md)의 진행률 및 PR 상태는 역사적 기록이다. 팀 공식 릴리스 버전과 공식 진행률은 별도 합의한다.
