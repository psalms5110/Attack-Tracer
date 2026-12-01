# Detection / Correlation 담당자 진행 지침서

> v0.7 통합 이후에는 [후속 Phase 지침](v07-followup/detection-correlation.md) 및 [공통 통합 지침](v07-followup/README.md)을 참고한다. 기존 Phase와 미완료 검증은 유지한다.

## 1. 문서 목적

본 문서는 「침해사고 로그 분석 및 공격 추적 플랫폼」 프로젝트에서 Detection / Correlation 담당자가 프로젝트 시작 단계부터 탐지 규칙을 설계하고, 정규화된 Event를 연관 분석하여 Incident로 재구성하며, 정상·잡음 데이터와 Scenario 기반으로 결과를 검증하기 위한 기준을 정리한 지침서이다.

본 문서는 세부 구현 명령이나 특정 라이브러리 사용법을 설명하는 실행 매뉴얼이 아니라, 각 단계에서 무엇을 정의하고 검증해야 하는지, 다른 담당자와 어떤 내용을 합의해야 하는지, 어떤 결과물을 남겨야 하는지를 제시한다.

프로젝트의 핵심 방향은 단순히 공격 패턴을 많이 탐지하는 것이 아니라, 서로 다른 로그에서 관찰된 Event를 설명 가능한 근거를 바탕으로 연결하여 하나의 Incident 흐름으로 재구성하는 것이다.

---

## 2. Detection / Correlation 담당자의 역할

Detection / Correlation 담당자는 정규화된 Event를 보안적으로 해석하고, 서로 관련된 Event를 연결하여 Incident를 구성하는 역할을 담당한다.

전체 흐름에서의 위치는 다음과 같다.

```text
Raw Logs
   ↓
Parsing / Normalization
   ↓
Normalized Events
   │
   ▼
Detection / Correlation
   │
   ├─ Rule-based Detection
   ├─ Correlation
   ├─ Correlation Reason
   ├─ Confidence
   └─ Incident Reconstruction
   │
   ▼
Backend API / Frontend
```

주요 책임은 다음과 같다.

```text
1. 어떤 Event를 보안 이벤트로 볼 것인지 정의
2. Detection Rule과 탐지 근거 설계
3. 서로 다른 Event를 연결할 Correlation 기준 설계
4. 같은 Incident로 묶인 이유를 설명 가능한 형태로 기록
5. 정상·잡음 데이터를 이용한 False Positive 검증
6. Ground Truth와 결과를 비교하여 Rule을 개선
```

---

## 3. 핵심 설계 원칙

### 3.1 Observed와 Inferred를 구분한다

로그에서 직접 확인되는 사실과 Correlation을 통해 추론한 관계를 구분한다.

```text
Observed
→ 실제 로그에서 직접 확인된 Event 또는 관계

Inferred
→ 여러 Event의 시간·IP·Host·순서 등을 바탕으로 재구성한 관계
```

시스템이 로그에 없는 사실을 확정적으로 표현하지 않도록 한다.

### 3.2 Web Attack Attempt와 침해 성공을 구분한다

Nginx에서 공격성 Request가 관찰되었다고 해서 서버 침해가 성공했다고 판단하지 않는다.

```text
Web Attack Attempt
     ↓
Host Evidence 존재 여부 확인
     ↓
Incident 내 의미 결정
```

실제 Host Activity가 auditd에서 별도로 관찰되는지 확인한다.

### 3.3 하나의 조건만으로 Correlation하지 않는다

동일 IP라는 이유만으로 Event를 같은 Incident로 묶지 않는다.

다음과 같은 여러 요소를 조합한다.

```text
Time
Source / Destination IP
Target Host
User
Process
Flow / Session
Detection Type
Event Order
```

### 3.4 설명 가능성을 우선한다

각 Detection과 Correlation 결과는 다음 질문에 답할 수 있어야 한다.

```text
왜 탐지되었는가?
왜 같은 Incident로 연결되었는가?
어떤 Raw Evidence가 근거인가?
```

---

# 4. Phase 1 — 분석 대상과 Scenario 이해

## 4.1 목적

Detection Rule을 만들기 전에 프로젝트에서 실제로 어떤 행위와 로그를 다룰 것인지 이해한다.

대표 검증 흐름은 Scenario B를 기준으로 한다.

```text
Network Recon
      ↓
Web Attack Attempt
      ↓
Suspicious Host Activity
      ↓
Outbound Network Event
      ↓
Incident Reconstruction
```

이 순서를 코드에 고정하는 것이 아니라, 실제 로그에서 관찰되는 Event를 기준으로 분석한다.

---

## 4.2 수행 작업

- Scenario B의 각 단계가 무엇을 의미하는지 정의한다.
- 각 단계에서 예상되는 Log Source를 정리한다.
- Lab 담당자가 확보한 실제 Sample Log를 확인한다.
- 공격 데이터와 정상·잡음 데이터의 차이를 확인한다.
- 탐지 대상으로 삼을 Event의 범위를 팀과 합의한다.
- MVP에서 제외할 공격 유형을 명확히 한다.

---

## 4.3 협업 지점

### Telemetry / Lab

실제 행위가 어떤 로그와 Field로 남는지 함께 확인한다.

### Backend / Data

Detection Engine이 사용할 Common Event Schema의 Field를 확인한다.

---

## 4.4 완료 확인 항목

- [ ] Scenario B 각 단계의 의미가 정의되어 있다.
- [ ] 각 단계별 Log Source가 정리되어 있다.
- [ ] 실제 Sample Log를 확인했다.
- [ ] 정상·공격 데이터 차이를 확인했다.
- [ ] MVP Detection 범위를 합의했다.

---

## 4.5 산출물

```text
- Detection 대상 Event 목록
- Scenario B 분석 관점 문서
- Log Source ↔ Detection 후보 매핑
- MVP / 제외 범위 정리
```

권장 문서:

```text
detection/README.md
docs/detection/detection-scope.md
```

---

# 5. Phase 2 — Detection Event 정의

## 5.1 목적

단순한 Raw Log 패턴이 아니라 프로젝트에서 의미 있게 사용할 Security Event를 정의한다.

초기 후보는 다음과 같다.

```text
Port Scan / Network Recon
SSH Brute Force
Suspicious Login Success
Web Attack Attempt
Suspicious Host Activity
Outbound Network Event
```

Scenario B에서는 특히 다음 Event를 우선한다.

```text
Network Recon
Web Attack Attempt
Suspicious Host Activity
Outbound Network Event
```

---

## 5.2 수행 작업

각 Detection Event마다 다음 내용을 정의한다.

```text
Event 이름
설명
사용하는 Log Source
필요한 Event Field
탐지 조건
Severity
탐지 근거
False Positive 가능성
Evidence 참조 방식
```

각 Event 이름은 공격 성공 여부를 과장하지 않도록 관찰 가능한 사실 중심으로 정의한다.

---

## 5.3 주의 및 검토 사항

- Nginx Request만으로 침해 성공이라고 명명하지 않는다.
- Suricata Alert만으로 모든 Network Event를 공격으로 확정하지 않는다.
- Host Activity가 실제 공격과 무관하게 정상적으로 발생할 수 있는 가능성을 검토한다.
- Rule 이름과 Event Category를 일관되게 사용한다.
- Severity는 근거가 불명확한 임의 점수화로 사용하지 않는다.

---

## 5.4 협업 지점

### Backend / Data

Detection 결과 저장 구조와 필요한 Field를 합의한다.

예:

```text
detection_id
rule_id
event_id
detection_type
severity
reason
evidence_reference
created_at
```

정확한 필드는 팀의 데이터 모델에 맞춰 공동 확정한다.

---

## 5.5 완료 확인 항목

- [ ] 각 Detection Event의 정의가 존재한다.
- [ ] Log Source와 필요한 Field가 명확하다.
- [ ] 공격 성공 여부를 과장하는 명칭이 없다.
- [ ] Detection 결과 저장 구조가 Backend와 합의되어 있다.
- [ ] 각 Rule의 Evidence 연결 방식이 정의되어 있다.

---

## 5.6 산출물

```text
- Detection Event Catalog
- Detection Rule Specification
- Event Naming / Severity 기준
```

권장 문서:

```text
rules/README.md
docs/detection/event-catalog.md
```

---

# 6. Phase 3 — Rule-based Detection 구현

## 6.1 목적

정규화된 Event를 대상으로 재현 가능하고 설명 가능한 탐지 규칙을 구현한다.

---

## 6.2 수행 작업

- Detection Rule을 코드 또는 설정 형태로 구현한다.
- Rule마다 고유한 식별자를 부여한다.
- 탐지 결과가 원본 Event와 연결되도록 한다.
- 시간 Window가 필요한 Rule은 Window 기준을 명확히 한다.
- 동일 Rule의 중복 탐지 처리 방식을 정한다.
- 정상 Sample과 공격 Sample을 이용하여 동작을 확인한다.

---

## 6.3 Rule 설계 기준

Rule은 가능한 한 다음 구조를 설명할 수 있어야 한다.

```text
Input Event
    ↓
Condition
    ↓
Detection
    ↓
Reason
    ↓
Evidence
```

예를 들어 Port Scan이라면 단순히 “Suricata Alert가 있었음”으로 끝내지 않고, 어떤 Source가 어떤 시간 범위에 어떤 Destination Port에 접근했기 때문에 탐지되었는지를 설명할 수 있어야 한다.

---

## 6.4 주의 및 검토 사항

- 실제 Sample Log에 존재하지 않는 Field를 가정하지 않는다.
- Rule Threshold를 처음부터 고정된 정답처럼 취급하지 않는다.
- Scenario B에 맞추기 위해 Event 순서를 억지로 하드코딩하지 않는다.
- 공격 데이터 하나만 보고 Rule을 완성하지 않는다.
- 정상 데이터에서 반복적으로 발생하는 패턴을 먼저 확인한다.

---

## 6.5 협업 지점

### Lab

Rule에 필요한 Field가 실제 로그에 존재하는지 확인한다.

### Backend

Detection Engine 입력 형식과 결과 저장 흐름을 맞춘다.

---

## 6.6 완료 확인 항목

- [ ] MVP Detection Rule이 구현되어 있다.
- [ ] 각 Rule은 Detection Reason을 생성한다.
- [ ] Detection이 원본 Event와 연결된다.
- [ ] 공격 Sample에서 기대한 결과가 발생한다.
- [ ] 정상 Sample에서도 결과를 확인했다.
- [ ] Threshold 및 Time Window의 근거가 문서화되어 있다.

---

## 6.7 산출물

```text
- Detection Rule 구현
- Rule별 Test Case
- Threshold / Time Window 기준
- Rule 동작 예시
```

권장 구조:

```text
rules/
backend/app/detection/
tests/detection/
```

---

# 7. Phase 4 — Detection 평가

## 7.1 목적

“탐지된다”는 시연만으로 끝내지 않고 정상 데이터와 공격 데이터를 이용해 Rule의 품질을 평가한다.

---

## 7.2 수행 작업

Ground Truth가 있는 데이터를 이용해 다음을 구분한다.

```text
True Positive
False Positive
True Negative
False Negative
```

가능한 범위에서 다음 지표를 계산한다.

```text
Precision
Recall
F1-score
False Positive
False Negative
```

---

## 7.3 주의 및 검토 사항

대규모 상용 IDS 수준의 성능을 주장하는 것이 목적이 아니다.

평가 대상 데이터의 규모와 구성을 명확히 기록하고, 프로젝트 Lab에서 확보한 범위 안에서 결과를 해석한다.

---

## 7.4 협업 지점

### Lab

Ground Truth와 정상·잡음 데이터를 제공한다.

### Backend

평가에 필요한 Detection 결과를 조회할 수 있도록 지원한다.

---

## 7.5 완료 확인 항목

- [ ] 평가용 Ground Truth가 존재한다.
- [ ] 정상 데이터가 포함되어 있다.
- [ ] False Positive를 확인했다.
- [ ] False Negative를 확인했다.
- [ ] Rule 조정 전후 결과를 비교할 수 있다.

---

## 7.6 산출물

```text
- Detection 평가 결과
- Rule별 TP / FP / FN 분석
- Rule 조정 기록
- 알려진 한계
```

권장 문서:

```text
docs/evaluation/detection-evaluation.md
```

---

# 8. Phase 5 — Correlation Model 설계

## 8.1 목적

개별 Detection Event를 서로 관련 있는 Incident 후보로 연결하기 위한 기준을 정의한다.

---

## 8.2 주요 연관 요소

```text
Temporal Proximity
Source IP
Destination IP
Target Host
User
Process
Flow / Session
Detection Type
Event Order
```

하나의 조건만 사용하는 것이 아니라 여러 조건을 조합한다.

---

## 8.3 수행 작업

- 어떤 Detection Event끼리 연관 후보가 될 수 있는지 정의한다.
- Time Window 기준을 정한다.
- Source / Target 관계를 정의한다.
- Host, User, Process 등 보조 연결 조건을 정의한다.
- Event Order가 의미 있는 경우 이를 조건으로 사용한다.
- Correlation Reason 구조를 정의한다.
- Confidence 표현 방식을 결정한다.

---

## 8.4 Correlation Reason

Incident에 포함된 Event는 왜 연결되었는지 확인할 수 있어야 한다.

예:

```text
same_source_ip
same_target_host
within_time_window
same_user
related_process
expected_event_sequence
same_flow
```

Reason은 Frontend에서 Evidence와 함께 설명할 수 있는 수준으로 구성한다.

---

## 8.5 Confidence

Confidence는 머신러닝 확률처럼 표현하지 않는다.

프로젝트에서는 Rule 기반의 점수 또는 등급으로 사용할 수 있다.

예:

```text
low
medium
high
```

또는 단순 점수 기반으로 구성할 수 있다.

중요한 것은 점수 자체보다 어떤 조건 때문에 해당 Confidence가 계산되었는지를 설명할 수 있어야 한다는 점이다.

---

## 8.6 완료 확인 항목

- [ ] Correlation에 사용할 Field가 정의되어 있다.
- [ ] Time Window 기준이 정의되어 있다.
- [ ] 하나의 조건만으로 Incident를 생성하지 않는다.
- [ ] Correlation Reason 구조가 정의되어 있다.
- [ ] Confidence 표현 방식이 정의되어 있다.
- [ ] Observed / Inferred 구분 기준이 있다.

---

## 8.7 산출물

```text
- Correlation Model
- Correlation Condition Matrix
- Reason 목록
- Confidence 기준
```

권장 문서:

```text
docs/correlation/correlation-model.md
```

---

# 9. Phase 6 — Correlation Engine 구현

## 9.1 목적

Detection Event의 관계를 실제로 분석하고 Incident 후보를 구성한다.

---

## 9.2 수행 작업

- Detection Event 조회 단위를 정한다.
- Correlation Rule을 구현한다.
- 연결된 Event의 Reason을 저장한다.
- Confidence를 계산한다.
- 이미 존재하는 Incident에 Event를 추가할 조건을 정한다.
- 서로 무관한 Event가 잘못 합쳐지는 상황을 테스트한다.

---

## 9.3 중요한 검증 사례

```text
같은 IP + 매우 먼 시간
→ 같은 Incident인가?

같은 Host + 서로 다른 사용자
→ 같은 Incident인가?

시간은 가깝지만 Source가 다름
→ 같은 Incident인가?

Web Attack Attempt는 존재하지만 Host Evidence가 없음
→ Incident 표현을 어떻게 할 것인가?

정상 요청이 공격 Event 사이에 존재
→ 잘못 연결되는가?
```

이와 같은 경계 사례를 테스트해야 한다.

---

## 9.4 협업 지점

### Backend / Data

Incident, Correlation Reason, Evidence 저장 모델을 공동 검토한다.

### Lab

Scenario Ground Truth와 실제 Event 발생 순서를 확인한다.

---

## 9.5 완료 확인 항목

- [ ] 관련 Event가 동일 Incident 후보로 연결된다.
- [ ] 무관한 Event가 분리된다.
- [ ] Correlation Reason이 저장된다.
- [ ] Confidence가 저장된다.
- [ ] Ground Truth와 결과를 비교할 수 있다.
- [ ] Event 추가 및 Incident 갱신 기준이 정의되어 있다.

---

## 9.6 산출물

```text
- Correlation Engine
- Correlation Test Case
- Edge Case Test
- Correlation 결과 Sample
```

권장 구조:

```text
backend/app/correlation/
tests/correlation/
```

---

# 10. Phase 7 — Incident Reconstruction

## 10.1 목적

연관된 Event를 사용자가 이해할 수 있는 하나의 Incident 단위로 재구성한다.

---

## 10.2 Incident에 포함할 정보

프로젝트 기준으로 다음 정보가 필요하다.

```text
Incident ID
Start / End Time
Source Entity
Target Host
Related Detection Events
Severity
Correlation Confidence
Correlation Reasons
Attack Timeline
Evidence References
```

정확한 Schema는 Backend 담당자와 함께 확정한다.

---

## 10.3 수행 작업

- Incident 생성 기준을 정한다.
- Incident 시작/종료 시간 계산 기준을 정한다.
- 대표 Source / Target을 결정하는 기준을 정한다.
- Detection Event 목록을 연결한다.
- Timeline 정렬 기준을 정한다.
- Evidence 참조 구조를 정의한다.
- Incident 상태 또는 Severity가 필요한지 검토한다.

---

## 10.4 주의 및 검토 사항

Incident는 “실제 공격 인과관계가 완전히 증명되었다”는 의미가 아니다.

본 프로젝트의 Incident는 관측된 로그와 Correlation Rule을 이용해 재구성한 분석 단위이다.

이 관점을 문서와 UI 모두에서 유지한다.

---

## 10.5 완료 확인 항목

- [ ] Incident 생성 규칙이 정의되어 있다.
- [ ] Event 목록이 Incident에 연결된다.
- [ ] Start / End Time을 계산할 수 있다.
- [ ] Reason / Confidence가 함께 조회된다.
- [ ] Evidence까지 역추적할 수 있다.
- [ ] Timeline용 Event 순서를 제공할 수 있다.

---

## 10.6 산출물

```text
- Incident Model 요구사항
- Incident Reconstruction 기능
- Incident Sample
- Evidence 연결 구조
```

권장 문서:

```text
docs/correlation/incident-reconstruction.md
```

---

# 11. Phase 8 — Scenario B Correlation 검증

## 11.1 목적

Scenario B의 전체 흐름이 실제로 하나의 Incident로 재구성되는지 확인한다.

```text
Network Recon
      ↓
Web Attack Attempt
      ↓
Suspicious Host Activity
      ↓
Outbound Network Event
```

---

## 11.2 수행 작업

- Lab Ground Truth와 Detection 결과를 비교한다.
- 필요한 Event가 모두 생성되었는지 확인한다.
- 관련 Event가 동일 Incident에 포함되는지 확인한다.
- Event 순서가 올바른지 확인한다.
- 무관한 Noise Event가 포함되지 않는지 확인한다.
- Correlation Reason이 실제 Rule과 일치하는지 확인한다.

---

## 11.3 완료 확인 항목

- [ ] 필요한 Detection Event가 생성된다.
- [ ] 관련 Event가 하나의 Incident에 포함된다.
- [ ] 무관한 Event가 제외된다.
- [ ] Event 순서가 Ground Truth와 일치한다.
- [ ] Reason과 Confidence가 설명 가능하다.
- [ ] Evidence가 원본 Event까지 연결된다.

---

## 11.4 산출물

```text
- Scenario B Correlation 결과
- Ground Truth 비교 결과
- 잘못 연결된 Event 분석
- 누락 Event 분석
- Rule 보완 내역
```

권장 문서:

```text
docs/evaluation/correlation-evaluation.md
```

---

# 12. Phase 9 — 정상·잡음 Correlation 검증

## 12.1 목적

정상 Event 또는 서로 무관한 Event가 잘못 하나의 Incident로 묶이는 문제를 확인한다.

---

## 12.2 수행 작업

다음과 같은 데이터를 섞어서 테스트한다.

```text
정상 Web Request
정상 로그인
일반 Network Connection
다른 Source IP의 요청
시간적으로 떨어진 Event
Scenario B Event
```

---

## 12.3 완료 확인 항목

- [ ] 정상 Event가 불필요하게 Detection되지 않는다.
- [ ] 다른 Source의 Event가 잘못 연결되지 않는다.
- [ ] 시간적으로 무관한 Event가 분리된다.
- [ ] 동일 IP만으로 Incident가 생성되지 않는다.
- [ ] Correlation Rule 조정 근거가 기록되어 있다.

---

## 12.4 산출물

```text
- Noise Correlation Test
- False Correlation 사례
- Rule 수정 결과
```

---

# 13. Phase 10 — Backend / Frontend 연동

## 13.1 목적

Detection과 Incident 결과를 사용자 화면에서 설명 가능한 형태로 제공할 수 있도록 Backend와 Frontend 계약을 검토한다.

---

## 13.2 Backend와 합의할 정보

```text
Detection 목록
Detection Detail
Incident 목록
Incident Detail
Correlation Reason
Confidence
Timeline Event
Evidence
Attack Path Node / Edge 정보
```

---

## 13.3 Frontend와 합의할 표현

Frontend에서는 다음을 구분해서 표현할 수 있어야 한다.

```text
Observed Event
Inferred Relationship
Detection
Correlation Reason
Confidence
Evidence
```

그래프가 단순히 예쁘게 연결되는 것보다 “왜 연결되었는가”를 사용자가 확인할 수 있어야 한다.

---

## 13.4 완료 확인 항목

- [ ] Frontend가 필요한 Detection Field를 제공할 수 있다.
- [ ] Incident Detail에서 Reason / Confidence를 조회할 수 있다.
- [ ] Timeline에 Event 순서를 제공할 수 있다.
- [ ] Attack Path Edge에 근거를 제공할 수 있다.
- [ ] Evidence까지 Drill-down이 가능하다.

---

## 13.5 산출물

```text
- Detection / Incident API 요구사항
- Timeline Data 요구사항
- Attack Path Data 요구사항
- Frontend 표시 기준
```

---

# 14. Phase 11 — 평가 및 문서화

## 14.1 목적

최종 시연에서 탐지 및 연관 분석의 결과뿐 아니라 한계와 검증 과정까지 설명할 수 있도록 한다.

---

## 14.2 수행 작업

- Detection 평가 결과를 정리한다.
- Correlation 평가 결과를 정리한다.
- False Positive / False Correlation 사례를 기록한다.
- Rule 조정 과정을 기록한다.
- 현재 구조에서 해결하지 못한 한계를 정리한다.
- 선택적으로 향후 확장 방향을 정리한다.

---

## 14.3 완료 확인 항목

- [ ] Detection 평가 결과가 존재한다.
- [ ] Correlation 평가 결과가 존재한다.
- [ ] 정상 데이터 검증 결과가 존재한다.
- [ ] Rule 변경 근거를 설명할 수 있다.
- [ ] 알려진 한계가 문서화되어 있다.

---

## 14.4 산출물

```text
- Detection Evaluation
- Correlation Evaluation
- Known Limitations
- Rule Change History
```

---

# 15. Git / GitHub 운영 방향

Git 사용법과 세부 Workflow는 별도 문서에서 관리한다.

Detection / Correlation 영역에서는 작업 단위 Branch를 사용하고 다음 결과를 Repository에 남기는 것을 기본 방향으로 한다.

```text
- Detection Rule
- Correlation Rule
- Test Code
- Rule Specification
- Evaluation 결과
- Incident / Correlation 관련 문서
```

예시 작업 단위:

```text
feat/port-scan-detection
feat/web-attack-detection
feat/correlation-engine
feat/incident-reconstruction
test/detection-evaluation
test/correlation-evaluation
```

실제 공격 Payload, 인증 정보 또는 민감한 환경 값은 Repository에 포함하지 않는다.

---

# 16. 역할 간 협업 흐름

```text
Telemetry / Lab
      │
      │ Raw Log / Ground Truth
      ▼
Backend / Data
      │
      │ Normalized Event
      ▼
Detection / Correlation
      │
      ├─ Detection
      ├─ Correlation
      └─ Incident
      │
      ├──────────────→ Backend API
      │
      └──────────────→ Frontend Visualization
```

특히 다음 두 협업을 중요하게 본다.

```text
Lab ↔ Detection
→ 실제 로그가 공격 행위를 설명할 수 있는지 검증

Backend ↔ Detection
→ Event / Detection / Incident Schema와 저장 구조 합의
```

---

# 17. 단계별 진행 흐름

```text
[1. Scenario / Log 이해]
        ↓
[2. Detection Event 정의]
        ↓
[3. Rule-based Detection]
        ↓
[4. Detection 평가]
        ↓
[5. Correlation Model]
        ↓
[6. Correlation Engine]
        ↓
[7. Incident Reconstruction]
        ↓
[8. Scenario B 검증]
        ↓
[9. Normal / Noise 검증]
        ↓
[10. Backend / Frontend 연동]
        ↓
[11. 평가 및 문서화]
```

---

# 18. 최종 산출물

프로젝트 종료 시 최소 다음 결과물이 확보되어 있어야 한다.

```text
01. Detection Event 정의
02. Rule-based Detection 구현
03. Detection Rule Specification
04. Detection Test Case
05. Detection 평가 결과
06. Correlation Model
07. Correlation Engine
08. Correlation Reason / Confidence 기준
09. Incident Reconstruction 기능
10. Scenario B Correlation 검증
11. 정상·잡음 검증
12. Evidence 연결 구조
13. Frontend 표시용 분석 결과 구조
14. 알려진 한계 및 Rule 보완 기록
```

최종적으로 다음 질문에 답할 수 있어야 한다.

```text
무엇이 탐지되었는가?
      ↓
어떤 Rule 때문에 탐지되었는가?
      ↓
왜 다른 Event와 연결되었는가?
      ↓
왜 하나의 Incident로 구성되었는가?
      ↓
그 판단의 Raw Evidence는 무엇인가?
```
