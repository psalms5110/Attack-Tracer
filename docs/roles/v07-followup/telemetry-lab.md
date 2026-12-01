# Telemetry / Lab — v0.7 후속 진행 지침서

담당: kimmi | 브랜치: `work/v07-lab` | PR 대상: `develop/v0.7`  
작성 기준: 2026-12-01 KST / 팀 검토용

## 1. 목적과 현재 상태

[기존 Phase 0~12 지침](../telemetry-lab-guide.md)에 이어 실제 실험 환경, 관측 범위, 동일 Run 증거 및 독립 Ground Truth를 준비한다. 기존 AWS, Docker/DVWA, Nginx, Suricata, auditd, Tailscale 구성 및 단계별 실측 기록을 활용하되 과거 정상 상태를 현재 정상 상태로 간주하지 않는다. 기존 Phase 9~12의 실제 통합 실험과 인수는 미완료다.

작성 시 담당 브랜치 `001b75c`는 공통 대비 15커밋 뒤에 있었다. 신규 미푸시 작업을 확인하여 보존한 후 [공통 지침 I0](README.md)를 적용한다. Kali에서 필요한 실습은 Detection 담당자가 지원하되 Lab이 센서/실험 기록과 독립 증거 확보를 주도한다.

## 2. Phase 13 — AWS 및 센서 관측 범위 검증 (P0)

### 목적

실제 Scenario B에 필요한 Web, Host, Network 이벤트가 어느 경로에서 관측 가능한지 확인하고 누락 위험을 줄인다.

### 수행 작업

1. 승인된 개인 계정으로 기존 [현장 실행서 1절](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-runbook.md)의 조회 절차를 적용한다. NTP/UTC, 서비스 상태, Disk/Memory, 로그 존재/갱신/회전, auditd lost/backlog, Suricata 통계 및 보고 지연을 기록한다. 권한 부족 시 관리자에게 요청하며 임의 권한 확대는 금지한다.
2. 실제 Suricata 수집 인터페이스와 방향을 확인한다. 이전 점검에서 `tailscale0`만 확인되었으나 현재 상태 및 실험 대상 Outbound 경로를 다시 조사한다. Docker namespace/bridge, host egress, NAT 전후 관측 위치 및 HTTP/Flow 로그 생성 가능성을 정리한다.
3. 실제 승인된 목적지에 대한 경로와 sensor mapping을 검토한다. 별개 경로 조회 결과만으로 실제 패킷이 관측되었다고 단정하지 않는다. 필요시 승인 후 제한된 benign 관측으로 교차 대조한다.
4. 인터페이스 추가 또는 audit rule 수정이 필요하면 현재 설정, 필요한 이유, 수집 방향, 중복 Flow 가능성, 자원/저장공간 영향, 중단·복구 방법을 문서로 제안한다. 승인 전 설정 변경·서비스 재시작을 하지 않는다.
5. 각 센서의 실제 관측·미관측 범위와 시간 기준을 Detection에 전달한다. 센서가 보지 못한 행위를 정상(음성)으로 분류하지 않는다.

### 완료 확인 항목

- [ ] 최신 서버 상태, NTP, 로그 갱신/회전/손실 및 관측 권한이 확인되었다.
- [ ] 승인된 Web/Host/Outbound 경로와 센서 관측 위치가 정의되었다.
- [ ] 미관측·중복·시간 차이 위험 및 필요한 변경의 승인/보류 상태가 기록되었다.
- [ ] 변경했다면 별도 승인, 변경 전후 검증 및 복구 절차가 기록되었다.

### 산출물

AWS 및 센서 점검표, 관측 범위 표 또는 도식, 변경 제안/복구 계획, G0 관련 기록.

## 3. Phase 14 — Run 수집 및 독립 평가 준비 (P0)

### 목적

실험 결과를 사전에 예측하지 않고 동일 Run의 원본과 독립 정답을 확보할 준비를 한다. 실제 실행 전 필수 인수 기준을 확정한다.

### 수행 작업

- [현장 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-runbook.md) 및 [실측 인수 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-evaluation-checksheet.md)의 빈 사본을 접근 제한된 Git 외부 작업 공간에 준비한다. 기존 계약을 변경하지 않는다.
- 고유 Run ID, 승인된 대상·행위 범위, UTC 시작/종료, 별도 capture-end, 예상 로그 소스와 관측 위치, 권한, 실행/중단/복구 담당자를 확정한다. 지연 Flow의 보고 시각과 실제 Run membership을 구별한다.
- Nginx Access, Suricata EVE, RAW auditd의 실제 원본 export 절차를 정리한다. 파일별 device/inode/byte 범위·hash, 회전·절단·누락 기록, 정제 대응 및 Witness 참조를 비공개로 보존한다. private RUN_DIR 0700, regular export 0600/0400 등 기존 실행서 기준을 따른다.
- 정상 Baseline, Noise, 양성 및 음성 평가 기회를 사전에 정의한다. 기존 Ground Truth 7컬럼 행위 기록과 실제 정규화 Event를 기준으로 하는 독립 labels 계약을 구별하여 유지한다.
- 8개 평가 target별 독립 근거 확보 방법을 Detection과 합의한다. DET-001 정확한 Flow 집합(4개 이상), DET-002 HTTP Event(센서 단위), DET-003 exec, DET-004 Flow, Recon–Web, Web–Host, Host–Outbound, 전체 후보 membership을 구별한다. 실제 값은 실행 후 독립 자료로 확정한다.
- Detection Phase 12~14와 함께 G1~G4 제한적 관측 및 연결 가능성 검토 결과를 확인한다. 필요한 경우 승인된 시험을 수행한다. 성공한 개별 probe로 전체 현장 Gate를 통과시켜서는 안 된다.

### 완료 확인 항목

- [ ] 실행 전 승인 범위, Run/capture UTC 경계와 중단/복구 조건이 확정되었다.
- [ ] 원본·물리 참조·hash·손실 기록과 비공개 저장 절차가 준비되었다.
- [ ] 양성/음성/Noise 및 독립 평가자·근거 방법이 사전 정의되었다.
- [ ] G0~G4의 현재 Run 적용 가능 여부 및 제약이 검토되었다.
- [ ] 전체 실행 승인이 없으면 I2를 Pending으로 유지한다.

### 산출물

빈 인수 양식, 센서/Run 준비 체크시트, 사전 평가 기회 정의 및 승인 기록(비공개), 공유 가능한 준비 상태.

## 4. Phase 15 — 승인된 동일 Run 실행 및 원본 인수 (P0)

### 선행 조건

I2 승인과 현장 G0~G4의 필요한 검증 조건 충족. 프로젝트 소유 Lab에서 기존에 승인된 실험 절차만 사용한다. 외부 대상 실험, 임의 설정 변경, 불필요한 권한 확대는 금지한다.

### 수행 작업

- 실제 승인된 단일 Run에서 실험 행위와 시간을 독립적으로 기록한다. Kali 작업은 Detection과 협업한다. 정상/Noise 기회와 실제 관측 결과를 분리한다. 별도 Run 또는 과거 자료를 현재 Run에 합치지 않는다.
- 확정한 수집 경계에서 Nginx/EVE/RAW auditd 및 독립 Witness 원본을 인수한다. 지연 Flow를 위해 승인된 capture-end까지 필요한 보고를 확보하되 Run 범위를 임의 확장하지 않는다.
- 원본별 hash, 물리 참조, 회전/누락/손실, 수집 시작/종료 및 예상 관측 대비 실제 결과를 기록한다. 테스트용 자원 종료 및 서버 복구·상태 확인을 기록한다.
- Web–Host 및 Host–Outbound 관계의 독립 관측 자료를 확인한다. IP/시간 근접 또는 분석 결과만으로 연결을 승인하지 않는다. 자료가 부족하면 partial/inconclusive로 유지한다.
- 승인된 분석 PC에 비공개 원본과 근거를 인계하고, GitHub에는 익명 집계 및 제한만 기록한다.

### 완료 확인 항목

- [ ] 하나의 승인된 Run과 실제 capture 경계가 기록되었다.
- [ ] 원본 및 해시/물리 참조, 관측 누락 여부가 확인되었다.
- [ ] 독립 관계 검토 근거와 미확인 항목이 분리되었다.
- [ ] 실험 종료 후 복구/상태와 인수 결과가 기록되었다.

### 산출물

비공개 원본 export, Run manifest/행위 기록, 독립 Witness 및 회전/누락 기록, 익명 집계와 G5 검토 결과.

## 5. Phase 16 — 독립 Ground Truth 확정 및 최종 검증 지원 (P0)

### 수행 작업

- 사전 기회 정의와 실제 행위/관측 자료, RAW intake/prepare의 reviewed Event를 대조한다. Detection의 예측 결과를 열람하기 전에 독립 평가자가 실제 labels와 고정 시각, hash 및 근거를 확정한다.
- 기존 labels/prediction matching 계약에 따라 정확한 Event 참조와 target별 판정·제외 이유를 제공한다. 미관측, 실험 실패, 검토 불충분을 음성으로 계산하지 않는다. 정답을 먼저 채워 놓거나 임의 승인 플래그를 true로 작성하지 않는다.
- labels가 고정된 이후 Detection Phase 16의 예측 대조 및 지표를 함께 검토한다. 변경이 필요하면 변경 근거와 재평가 이력을 분리한다. 같은 Incident에 서로 다른 Run을 결합하지 않는다.
- Backend의 격리 저장 및 Frontend 실제 UI 인수에 필요한 승인된 자료를 제공한다. 시연용 합성/실측 구분, 실험 재현성 및 복구 절차를 최종 문서에 반영한다.

### 완료 확인 항목

- [ ] 독립 labels와 정답 근거가 예측 열람 전에 고정되었다.
- [ ] 제외·미대응·미관측 및 부족한 관계가 명시되었다.
- [ ] 승인된 동일 Run의 인수 및 평가 자료가 보존되었다.
- [ ] 최종 시연 범위 및 알려진 한계가 팀과 공유되었다.

### 산출물

비공개 Ground Truth/labels/검토 기록, 평가 인수 자료, 최종 Lab 구성·재현·복구 문서, 익명 집계.

## 6. 참고 자료

- [공통 통합 지침](README.md)
- [실제 Run 현장 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-runbook.md)
- [실측 인수 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-evaluation-checksheet.md)
- [Lab 인수 계약](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-lab-handoff.md)
- [Witness field gates](../../technical/2026-11-27/scenario-b-witness-field-gates.md)
- [Lab README](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/lab/README.md)
