# Detection / Correlation — v0.7 후속 진행 지침서

담당: L_kkkxn | 브랜치: `work/v07-detection` | PR: #184 → `develop/v0.7`  
작성 기준: 2026-12-01 KST / 팀 검토용

## 1. 목적과 현재 상태

[기존 Phase 1~11 지침](../detection-correlation-guide.md)을 이어서 실제 동일 Run의 독립적인 관측 근거를 확보하고 연관분석과 Incident Reconstruction을 검증한다. Phase 8·9·11의 실제 데이터 검증 및 평가는 아직 완료되지 않았다.

기준 `078e2a6`: Decoder/Transport/Acquisition 신규 모듈과 테스트, 격리 환경의 direct/SNAT 및 clock·scope·hash 검증 기록이 존재한다. 기초 eBPF process/FD/cookie 및 NAT 실험은 전체 Collector가 아니다. 기존 Rule, Candidate, replay, 평가 및 API 계약은 유지한다. 먼저 공통 지침 I0에 따라 최신 develop과 동기화하고 PR #184의 통합 CI를 재검증한다.

## 2. Phase 12 — Mixed Protocol Processing (P0)

### 목적

일반 AWS 환경의 IPv4 Conntrack에는 TCP 외 프로토콜이 함께 존재할 수 있다. 기존 strict TCP acquisition의 UDP 거부 정책은 초기 검증에 적합했으나 운영 전 명시적인 프로토콜 분류가 필요하다.

### 수행 작업

- `conntrack_decode.py`, `conntrack_transport.py`, `conntrack_acquisition.py`의 기존 계약과 테스트를 보존한다. 기존 strict API의 의미를 조용히 바꾸지 말고 명시적인 새 처리 경로 또는 별도 옵션을 설계한다.
- IPv4 nfgenmsg, Original/Reply의 공통 구조 및 프로토콜 번호를 확인한다. 지원되는 TCP는 기존 엄격 Decoder에 전달한다. 정상적으로 분류 가능한 non-TCP는 분석 제외 사유와 원본 레코드 위치를 기록한다. 구조 손상·불일치·분류 불능은 fail-closed 처리한다. 지원 밖 프로토콜의 전체 의미적 유효성까지 검증했다고 주장하지 않는다.
- 원본 CT_NEW payload 순서와 기존 framed SHA-256의 의미를 유지한다. 전체/분석/제외 건수를 대조하고 중복 레코드를 임의 제거하지 않는다. Zone 부재는 None으로 유지한다.
- 합성 단위 테스트: 빈 dump, TCP-only, UDP-only, 혼재, malformed/duplicate/mismatched protocol, 수집 중단/한계 초과. 원본 보존·제외 계수·TCP 결과·기존 strict API 회귀를 확인한다.
- 정확한 CI 성공 후 별도 승인된 loopback-only Namespace에서 실제 TCP/UDP 통신을 발생시켜 관측 건수 및 양단 Tuple을 대조한다. 공유 AWS 전체 테이블 조회나 센서 변경은 별도 승인 없이는 하지 않는다.

### 완료 확인 항목

- [ ] 합성 테스트에서 정상 제외와 손상 데이터를 구별한다.
- [ ] 전체 payload 수 = 분석 대상 + 명시적 제외 수이며 원본 hash/순서가 보존된다.
- [ ] 기존 strict TCP 검증과 수집 실패 경계가 유지된다.
- [ ] 정확한 커밋 CI 및 승인된 격리 실측 결과가 기록되었다.

### 산출물

Protocol 분류/Projection 코드, 단위 테스트, 제외 사유 계약, 실측 집계 및 기술 문서.

## 3. Phase 13 — Conntrack Event Lifecycle (P0)

### 목적

Snapshot만으로는 연결 생성 시점, 종료 시점, NAT 유효기간 또는 연결 소유권을 증명할 수 없다. 제한된 이벤트 관측을 추가해 동일 연결의 수명을 검토할 근거를 확보한다.

### 수행 작업

- 별도 승인된 Namespace에서 ctnetlink 이벤트의 생성/갱신/종료 관측 가능성과 필요한 권한을 확인한다. 실제 커널의 메시지/시퀀스/zone 의미를 기준으로 설계한다.
- 단일 연결 및 재사용/동시 연결의 구분 기준, dump와 이벤트 관측 사이의 경쟁, 중복, 손실, 중단, timeout, 종료 정리를 정의한다. 이벤트 알림은 dump 응답과 같은 transport 계약으로 무조건 처리하지 않는다.
- 필요한 경우 최초 snapshot 및 이벤트 관측을 조합하되 누락 가능 구간과 시간 경계를 명시한다. 확실한 lifecycle이 확보되지 않으면 validity interval을 생성하지 않는다.
- 제한된 실제 테스트와 실패 경계 회귀를 수행한다. 커널/수집기의 관측 가능성, 손실을 확인할 수 없는 경우의 보류 정책을 문서화한다.

### 협업 지점

Lab: 승인 범위, Namespace/zone 대응, 실제 sensor 관측 경계. 운영 호스트 multicast 구독·설정 변경은 사전 승인 대상으로 관리한다.

### 완료 확인 항목

- [ ] 연결 생성/종료 관측을 실제 제한 시험에서 독립적으로 대조했다.
- [ ] 재사용·경쟁·손실·중단 시 잘못된 lifetime을 발행하지 않는다.
- [ ] 시간/namespace/zone의 적용 범위와 미확인 항목이 명시되었다.
- [ ] 원본 관측 보존과 정리 절차, 테스트 결과가 기록되었다.

### 산출물

Lifecycle 관측 코드 또는 제한된 검증 가능한 구현, 테스트 및 실패 정책, 기술 기록. 실제 lifetime 근거가 부족하면 Blocked로 남긴다.

## 4. Phase 14 — Independent Witness Collector 통합 (P0)

### 목적

프로세스의 실제 실행과 소켓 생성·연결을 operation-time에서 수집해 auditd 및 네트워크 로그 대응에 필요한 독립 근거를 만든다.

### 수행 작업

- 기존 process/socket/clock field gates를 기준으로 boot ID, PID/Network/Time namespace, start ticks, PID/PPID/EUID/exe 및 syscall 경계를 검증하는 수집 경로를 구현한다.
- FD 생성·복제·close·재사용, connect 성공/실패 및 비동기 연결, cookie/tuple의 유효성, fork/exec/exit, 다중 스레드와 경쟁 관측을 제한된 테스트로 확인한다. 지원하지 않는 경우는 명시적으로 제외하거나 중단한다.
- Phase 12~13의 Conntrack 관측과 연결하되 namespace 및 zone의 동등성, 방향, 실제 시각과 연결 소유권을 독립적으로 확인한다. Clock calibration은 기존 정책을 사용하며 이번 acquisition의 내부 clock 검증으로 외부 센서 동기화를 대체하지 않는다.
- 원본 관측은 비공개로 보존하고 exact audit serial, 원본 파일 hash, source/host, Run ID 및 고유 evidence_ref를 실제 자료에 근거해 연결한다. 기존 witness/mapping 계약으로 변환하기 전에 손실·불일치·경쟁 여부를 검사한다. 나중에 읽은 /proc 값으로 과거 operation-time identity를 생성하지 않는다.
- Web–Host 독립 근거, Host–Outbound socket/flow 대응의 필요한 범위를 Lab과 검토한다. 부족한 자료에는 review 또는 NAT validity interval을 발행하지 않는다.

### 완료 확인 항목

- [ ] 실제 제한된 operation-time 수집이 승인된 범위에서 동작한다.
- [ ] Process/FD/Cookie/Tuple/Clock의 대응을 독립적으로 검증했다.
- [ ] 누락·오류·경쟁·실패 시 결과가 잘못된 증거로 승격되지 않는다.
- [ ] 현장 G1~G4의 시험 결과와 남은 제한이 기록되었다.
- [ ] PR #184의 exact-head CI 및 공통 통합 회귀를 확인했다.

### 산출물

Collector 코드 및 테스트, 관측 데이터 계약, 비공개 원본 보존 절차, 집계 결과, 현장 Gate 검토표.

## 5. Phase 15 — 실제 Scenario B 분석 및 인수 (P0)

### 목적

기존 Phase 8·9·10의 실제 Run 검증 범위를 충족한다. 승인된 하나의 Run에서 생성된 로그와 독립 자료만 사용한다.

### 수행 작업

- Lab Phase 13~14와 I2 승인 완료 후 현장 실행서에 따른 단일 Run을 수행한다. Kali 실험이 필요한 작업을 지원하되 Lab의 독립 증거·정답 확정을 대체하지 않는다.
- 실제 원본 export와 hash, UTC Run/capture-end, 회전/누락/지원 밖 기록, Witness 자료를 인수한다. 기존 intake → prepare → review → analyze → replay 계약을 사용한다.
- DET-001~004, Recon–Web, Web–Host, Host–Outbound, Incident membership을 검증한다. 동일 IP·시간 또는 개별 probe만으로 인과관계를 확정하지 않는다. complete, partial, inconclusive 및 Noise를 구분한다.
- 실제 labels는 예측 열람 전 독립적으로 고정한다. DB에는 직접 저장하지 않고 persistence plan을 Backend에 전달한다. complete/unblocked 및 별도 격리 DB 승인 시에만 저장을 협의한다.

### 완료 확인 항목

- [ ] 동일 Run 원본, 독립 검토 근거 및 정규화 대응이 확인되었다.
- [ ] replay의 입력/결과 대조, 단계·참조·Reason 및 Noise 배제 여부가 기록되었다.
- [ ] 검증 가능한 연결과 미확인 연결이 분리되었다.
- [ ] Backend/Frontend 인수 대상의 계약 및 저장 허용 여부가 기록되었다.

### 산출물

비공개 Run 분석 결과, 재실행 대조, 승인된 저장 계획(가능한 경우), 익명 집계와 실패/한계 기록.

## 6. Phase 16 — 독립 평가 및 최종 기술 정리 (P0 평가 결과·한계 / P1 추가 반복)

### 수행 작업

- 기존 Phase 11과 평가 체크시트에 따라 8개 target별 exact-match 대조를 수행한다. TP/FP/TN/FN, 제외/미대응, 분모, Precision/Recall/F1/FPR/FNR을 가능한 범위에서 산출한다. 산출 불가 시 N/A 및 이유를 기록한다.
- 정상/Noise 및 오탐·미탐·잘못된 관계 사례를 정리한다. 규칙을 수정하면 이전 평가 입력과 결과를 보존하고 재평가 조건을 구분한다.
- Backend/Frontend와 동일 Incident, Reason, Timeline/Path, Evidence 참조를 대조한다. 실제 시연 가능 범위, 미지원 프로토콜/환경/수명/관계의 한계를 정리한다.

### 완료 확인 항목

- [ ] 독립 labels 및 분석 결과의 대응 근거가 있다.
- [ ] 실제 지표 또는 N/A 사유와 평가 조건이 기록되었다.
- [ ] 합성 검증, 격리 실측, 동일 Run 검증을 구분한다.
- [ ] 최종 보고서에 재현 절차, 설계 설명 및 알려진 한계를 제공했다.

### 산출물

Detection/Correlation Evaluation, Rule Change History, Known Limitations, 시연·발표용 검증 자료.

## 7. 참고 자료

- [공통 통합 지침](README.md)
- [Witness field gates](../../technical/2026-11-27/scenario-b-witness-field-gates.md)
- [Acquisition 실측 문서 (Detection 기준)](https://github.com/psalms5110/2026-fall-semester-capstone/blob/078e2a6df137df7b4b92bc4d7b9e3d835fde1236/docs/technical/2026-12-01/conntrack-acquisition-foundation.md)
- [현장 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-runbook.md)
- [독립 평가 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-evaluation-checksheet.md)
