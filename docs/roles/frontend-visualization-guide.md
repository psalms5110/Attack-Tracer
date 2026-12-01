# Frontend / Visualization 담당자 진행 지침서

> v0.7 통합 이후에는 [후속 Phase 지침](v07-followup/frontend-visualization.md) 및 [공통 통합 지침](v07-followup/README.md)을 참고한다. 기존 Phase와 미완료 검증은 유지한다.

## 1. 문서 목적

본 문서는 「침해사고 로그 분석 및 공격 추적 플랫폼」 프로젝트에서 Frontend / Visualization 담당자가 분석 결과를 사용자가 이해하고 검토할 수 있는 화면으로 구현하기 위한 기준을 정리한 지침서이다.

Frontend의 목적은 단순히 보기 좋은 Dashboard를 만드는 것이 아니다. Event, Detection, Incident, Correlation Reason, Evidence와 같은 분석 결과를 사용자가 한 흐름으로 이해하고, 최종 판단의 근거까지 추적할 수 있도록 시각화하는 것이 핵심이다.

본 문서는 특정 React 문법이나 UI 라이브러리 사용법을 설명하는 실행 매뉴얼이 아니라, 각 단계에서 어떤 화면과 데이터 구조를 설계해야 하는지, Backend 및 Detection 담당자와 무엇을 합의해야 하는지, 어떤 결과물을 남겨야 하는지를 정의한다.

---

## 2. Frontend / Visualization 담당자의 역할

전체 Pipeline에서 Frontend는 최종 분석 결과를 사용자에게 전달하는 영역이다.

```text
Raw Logs
   ↓
Backend / Data
   ↓
Detection / Correlation
   ↓
Incident
   ↓
FastAPI
   ↓
Frontend / Visualization
   │
   ├─ Event
   ├─ Detection
   ├─ Incident
   ├─ Timeline
   ├─ Attack Path
   └─ Evidence
```

주요 책임은 다음과 같다.

```text
1. Event와 Detection 조회 화면 구현
2. Incident 목록 및 상세 화면 구현
3. Attack Timeline 시각화
4. Reconstructed Attack Path 시각화
5. Correlation Reason / Confidence 표현
6. Evidence 확인 기능 구현
7. Backend API와 데이터 계약 유지
```

---

## 3. 핵심 설계 원칙

### 3.1 분석 흐름을 우선한다

화면 수를 늘리는 것보다 다음 흐름이 자연스럽게 이어져야 한다.

```text
Incident 확인
    ↓
Timeline 확인
    ↓
Attack Path 확인
    ↓
Detection / Correlation 근거 확인
    ↓
Raw Evidence 확인
```

### 3.2 Observed와 Inferred를 구분한다

직접 관찰된 Event와 Correlation으로 추론한 관계를 동일하게 표현하지 않는다.

```text
Observed
→ 실제 Log에 존재하는 Event

Inferred
→ Correlation 결과로 재구성한 관계
```

색상, 선 형태, Label, Badge 등 구체적인 표현 방법은 구현 과정에서 결정하되 사용자가 구분할 수 있어야 한다.

### 3.3 공격 성공을 과장하지 않는다

Web Attack Attempt가 존재한다는 이유만으로 UI에서 “Server Compromised”처럼 표현하지 않는다.

Detection과 Evidence의 의미를 그대로 반영한다.

### 3.4 Evidence 접근성을 우선한다

그래프나 Timeline의 각 요소에서 가능하면 관련 Event 또는 Raw Evidence로 이동할 수 있어야 한다. 연결 정보가 없는 경우 근거가 있는 것처럼 보이게 하지 않는다.

### 3.5 API Contract와 분석 의미를 일치시킨다

Backend의 공통 Event·Detection·Incident·Evidence 식별자 및 참조 규칙을 기준으로 화면을 구현한다. UI에 필요한 필드가 아직 제공되지 않는다면 임의의 보안 판단 값을 만들지 말고 Backend·Detection 담당자와 계약을 조정한다.

---

# 4. Phase 1 — 사용자 흐름과 화면 범위 정의

## 4.1 목적

코드를 작성하기 전에 사용자가 어떤 순서로 분석 결과를 확인할지 정의한다.

---

## 4.2 기본 사용자 흐름

권장 흐름은 다음과 같다.

```text
Dashboard / Incident List
          ↓
Incident Detail
          ↓
 ┌────────┼─────────┐
 │        │         │
Timeline  Attack    Detection
          Path
 │        │         │
 └────────┼─────────┘
          ↓
       Evidence
```

---

## 4.3 MVP 화면 범위

초기에는 다음 화면을 우선 검토한다.

```text
Event List / Detail
Detection List / Detail
Incident List
Incident Detail
Attack Timeline
Reconstructed Attack Path
Evidence Detail
```

Dashboard는 프로젝트 진행 상황에 따라 요약 지표를 제공하는 수준으로 구성한다.

---

## 4.4 주의 및 검토 사항

- 화면부터 만들고 나중에 API를 맞추는 방식을 피한다.
- 상용 SIEM의 모든 기능을 복제하려 하지 않는다.
- 검색, 필터, 통계 화면을 지나치게 확장하지 않는다.
- Scenario B를 설명하는 핵심 분석 흐름을 우선한다.

---

## 4.5 협업 지점

### Backend / Data

각 화면에서 필요한 API와 Field를 초기 단계에 합의한다. 최소한 Event·Detection·Incident의 ID, 시간, 관련 Evidence 참조, 목록/상세 응답의 관계, 선택 Field의 `null` 처리 방식을 Mock Data 작성 전에 협의한다.

### Detection / Correlation

Reason, Confidence, Observed / Inferred 표현을 합의한다.

---

## 4.6 완료 확인 항목

- [ ] 주요 사용자 흐름이 정의되어 있다.
- [ ] MVP 화면 목록이 정해져 있다.
- [ ] 각 화면의 목적이 정의되어 있다.
- [ ] Backend와 필요한 데이터 목록을 합의했다.

---

## 4.7 산출물

```text
- Screen Map
- User Flow
- MVP 화면 목록
- 화면별 데이터 요구사항
```

권장 문서:

```text
docs/frontend/screen-flow.md
```

---

# 5. Phase 2 — 정보 구조 설계

## 5.1 목적

Event, Detection, Incident 등 서로 다른 정보를 사용자가 혼동하지 않도록 화면의 정보 구조를 정의한다.

---

## 5.2 주요 개념 구분

### Event

정규화된 개별 관측 정보.

### Detection

Rule에 의해 보안적으로 의미가 있다고 판단된 결과.

### Incident

관련 Detection / Event가 Correlation을 통해 하나의 분석 단위로 재구성된 결과.

### Evidence

Detection 또는 Correlation 판단을 뒷받침하는 실제 Event / Raw Data.

이 개념을 UI에서도 분명하게 구분한다.

---

## 5.3 수행 작업

- 목록과 상세 정보의 우선순위를 정한다.
- 공통 Field 표현을 정한다.
- Timestamp 표기 기준을 정한다.
- Source / Destination 표현을 정한다.
- Severity / Confidence 표현을 정한다.
- Evidence 표시 범위를 정한다.
- Severity는 사건 또는 탐지의 심각도, Confidence는 해당 분석 관계의 신뢰 수준으로 구분한다.
- Confidence가 계산되지 않았거나 Field가 없는 경우 임의 수치를 생성하지 않고 `미산정` 또는 합의된 결측 표현을 사용한다.

---

## 5.4 완료 확인 항목

- [ ] Event / Detection / Incident가 화면에서 구분된다.
- [ ] 공통 Timestamp 표기 기준이 있다.
- [ ] Source / Target 표현이 일관된다.
- [ ] Severity와 Confidence가 혼동되지 않는다.
- [ ] 미산정 Confidence와 선택 Field의 결측 상태가 일관되게 표현된다.
- [ ] Evidence 표시 기준이 있다.

---

## 5.5 산출물

```text
- UI Data Dictionary
- 화면별 Field Priority
- Label / Naming 기준
```

---

# 6. Phase 3 — Wireframe 및 Mock Data

## 6.1 목적

Backend API가 완성되기 전에도 화면 구조를 검증할 수 있도록 Wireframe과 Mock Data를 준비한다.

---

## 6.2 수행 작업

- Incident List Wireframe 작성
- Incident Detail Wireframe 작성
- Timeline 구조 작성
- Attack Path 구조 작성
- Evidence Panel 구조 작성
- Backend와 초기 합의한 API Response Schema를 기준으로 Mock Data 작성
- 필드가 없거나 `null`인 Event·Detection·Incident와 Evidence가 비어 있는 상태도 Mock으로 구성

---

## 6.3 중요한 원칙

Mock Data를 Frontend 편의에 맞춰 임의의 별도 Schema로 만들지 않는다.

API 구현 전에 Backend와 Response의 최소 계약(ID·참조 관계·필드 타입·필수/선택 여부)을 문서로 합의하고, Mock Data도 동일한 구조를 사용한다. 초기 계약이 변경되면 변경 사유와 영향을 양쪽 모듈에서 확인한다.

Mock Data는 화면 동작 검증을 위한 가상 자료이며 실제 수집·탐지·침해 성공의 증거로 제시하지 않는다.

---

## 6.4 협업 지점

### Backend

Mock Data와 API Response Contract를 맞춘다.

### Detection

Scenario B Event와 Incident Sample을 제공받아 현실적인 Mock Data를 구성한다.

---

## 6.5 완료 확인 항목

- [ ] 주요 화면 Wireframe이 존재한다.
- [ ] Mock Data가 Backend와 합의한 최소 API Contract와 일치한다.
- [ ] 결측 Field·빈 목록·미산정 Confidence를 처리한다.
- [ ] Scenario B의 전체 Event 흐름을 Mock으로 표현할 수 있다.
- [ ] Evidence까지 화면 흐름이 연결된다.

---

## 6.6 산출물

```text
- Wireframe
- Mock Data
- Component 구조 초안
```

권장 문서:

```text
docs/frontend/wireframes.md
```

---

# 7. Phase 4 — 공통 UI 구조 구현

## 7.1 목적

분석 화면에서 반복적으로 사용하는 공통 Layout과 Component를 구성한다.

---

## 7.2 수행 작업

다음과 같은 공통 요소를 검토한다.

```text
Navigation
Page Layout
Event Table
Filter
Badge
Timestamp
Entity Label
Evidence Panel
Loading / Error State
Empty State
```

---

## 7.3 주의 및 검토 사항

UI Component 수를 과도하게 늘리지 않는다.

정보 표현의 일관성과 분석 흐름을 우선한다.

---

## 7.4 완료 확인 항목

- [ ] 공통 Layout이 존재한다.
- [ ] Table / Detail 표현이 일관된다.
- [ ] Loading / Error / Empty 상태가 처리된다.
- [ ] Timestamp와 Entity 표현이 통일되어 있다.

---

## 7.5 산출물

```text
- 공통 Component
- Layout
- UI Naming 기준
```

---

# 8. Phase 5 — Event / Detection 조회 화면

## 8.1 목적

Incident로 재구성되기 전의 원본 분석 단위를 확인할 수 있도록 한다.

---

## 8.2 Event 화면

주요 정보 예:

```text
Timestamp
Source Type
Host
Source / Destination
User
Event Category
Event Action
Raw Evidence Link
```

---

## 8.3 Detection 화면

주요 정보 예:

```text
Detection Type
Rule
Severity
Detection Reason
Related Event
Timestamp
Evidence
```

---

## 8.4 주의 및 검토 사항

Raw Event와 Detection을 같은 목록처럼 보이게 만들지 않는다.

Detection은 어떤 Rule에 의해 생성되었는지 설명할 수 있어야 한다.

---

## 8.5 완료 확인 항목

- [ ] Event 목록 / 상세를 조회할 수 있다.
- [ ] Detection 목록 / 상세를 조회할 수 있다.
- [ ] Detection Reason을 확인할 수 있다.
- [ ] Related Event로 이동할 수 있다.
- [ ] Evidence를 확인할 수 있다.

---

## 8.6 산출물

```text
- Event List / Detail
- Detection List / Detail
```

---

# 9. Phase 6 — Incident 목록 및 상세 화면

## 9.1 목적

사용자가 개별 Alert가 아니라 하나의 침해사고 후보 흐름을 중심으로 분석할 수 있도록 한다.

---

## 9.2 Incident List

주요 정보 예:

```text
Incident ID
Start / End Time
Source Entity
Target Host
Severity
Confidence
Detection Count
```

---

## 9.3 Incident Detail

Incident 상세 화면은 다음 정보를 한 곳에서 연결한다.

```text
Incident Summary
        │
        ├─ Detection
        ├─ Correlation Reasons
        ├─ Confidence
        ├─ Timeline
        ├─ Attack Path
        └─ Evidence
```

---

## 9.4 주의 및 검토 사항

Confidence를 공격 성공 확률처럼 오해하게 표현하지 않는다.

Incident가 Correlation 기반 재구성 결과라는 점을 유지한다. Confidence는 반드시 Backend / Detection에서 정의된 의미와 산정 근거에 따라 표시하며, 결과에 포함되지 않은 수치를 화면에서 자체 계산해 보충하지 않는다.

분석 근거가 부족한 경우에는 `미산정` 또는 `근거 확인 필요` 등 합의된 표현을 사용하고, 공격 단계나 관계를 확정된 사실처럼 단정하지 않는다.

---

## 9.5 완료 확인 항목

- [ ] Incident 목록을 조회할 수 있다.
- [ ] Incident 상세로 이동할 수 있다.
- [ ] Correlation Reason을 확인할 수 있다.
- [ ] Confidence 또는 미산정 상태를 정확하게 확인할 수 있다.
- [ ] 관련 Detection과 Event를 확인할 수 있다.

---

## 9.6 산출물

```text
- Incident List
- Incident Detail
- Incident Summary UI
```

---

# 10. Phase 7 — Attack Timeline

## 10.1 목적

Incident에 포함된 Event를 시간 순서대로 보여주어 공격 진행 흐름을 이해할 수 있도록 한다.

---

## 10.2 기본 구조

```text
14:01  Network Recon
14:04  Web Attack Attempt
14:06  Suspicious Host Activity
14:08  Outbound Network Event
```

---

## 10.3 수행 작업

- Event 정렬 기준을 정한다.
- 동일 시각 또는 근접 Event 표현을 정한다.
- Event Type을 구분할 방법을 정한다.
- 각 Timeline Item에서 상세 Event / Evidence를 확인할 수 있도록 한다.
- Observed Event와 분석 결과를 혼동하지 않도록 한다.

---

## 10.4 주의 및 검토 사항

Timeline은 Scenario B의 정해진 네 단계를 하드코딩해서 보여주는 기능이 아니다.

Incident에 실제 포함된 Event 데이터를 시간 순서대로 표현해야 한다. 누락된 단계가 있어도 Scenario B의 전체 단계를 채우기 위해 Event를 임의로 생성하지 않는다.

---

## 10.5 협업 지점

### Backend

Timeline API의 정렬 및 Response 구조를 합의한다.

### Detection

Event Label과 의미를 검토한다.

---

## 10.6 완료 확인 항목

- [ ] Incident Event가 시간 순서대로 표시된다.
- [ ] 실제 Event 데이터에 따라 Timeline이 생성된다.
- [ ] Event Detail을 확인할 수 있다.
- [ ] Evidence로 이동할 수 있다.
- [ ] Scenario B 외 Event가 추가되어도 구조가 유지된다.

---

## 10.7 산출물

```text
- Attack Timeline Component
- Timeline Data Contract
- Scenario B Timeline Example
```

---

# 11. Phase 8 — Reconstructed Attack Path

## 11.1 목적

Incident 내 주요 Entity와 Event의 관계를 Graph 형태로 보여준다.

---

## 11.2 Node 후보

```text
External IP
Host
User
Process
```

프로젝트 진행 결과에 따라 필요한 Entity만 사용한다.

---

## 11.3 Edge 후보

```text
Network Connection
Web Request
Process Execution
User Activity
Inferred Correlation
```

Observed 관계와 Inferred 관계를 구분한다.

---

## 11.4 기본 예

```text
Attacker IP
     │
     │ Web Request
     ▼
Web Server
     │
     │ Suspicious Process
     ▼
Process
     │
     │ Network Connection
     ▼
External IP
```

---

## 11.5 수행 작업

- Node Type을 정의한다.
- Edge Type을 정의한다.
- Observed / Inferred 표현을 구분한다.
- Node / Edge 선택 시 관련 Event를 확인할 수 있도록 한다.
- Edge의 Correlation Reason과 Evidence를 표시할 수 있게 한다.
- Node / Edge에서 참조하는 Event ID와 Evidence ID를 API Contract에 따라 보존한다.
- Graph가 복잡해질 경우 최소한의 정보만 우선 표시한다.

---

## 11.6 주의 및 검토 사항

Graph의 시각적 연결이 실제 인과관계를 확정하는 것처럼 보이지 않도록 한다.

특히 Inferred Edge는 Correlation에 의해 재구성된 관계임을 확인할 수 있어야 한다.

분석 모듈이 관계와 근거를 제공하지 않았다면 UI에서 확정적인 Edge를 임의로 생성하지 않는다. Mock 단계에서는 예시 데이터임을 구분하고, 실제 운영 화면에서는 근거가 없는 관계를 임의의 공격 경로로 표시하지 않는다.

---

## 11.7 협업 지점

### Detection / Correlation

Node / Edge의 의미와 Observed / Inferred 기준을 합의한다.

### Backend

Graph Data Response 구조를 합의한다.

---

## 11.8 완료 확인 항목

- [ ] 주요 Entity가 Node로 표시된다.
- [ ] 관계가 Edge로 표시된다.
- [ ] Observed / Inferred를 구분할 수 있다.
- [ ] Edge의 Reason과 Observed / Inferred 근거를 확인할 수 있다.
- [ ] 근거가 없는 관계를 확정된 공격 경로로 표시하지 않는다.
- [ ] Event 또는 Evidence로 이동할 수 있다.

---

## 11.9 산출물

```text
- Attack Path Component
- Node / Edge Model
- Graph Data Contract
- Scenario B Graph Example
```

권장 문서:

```text
docs/frontend/attack-path.md
```

---

# 12. Phase 9 — Evidence Review 기능

## 12.1 목적

사용자가 탐지 및 Correlation 결과의 실제 근거를 확인할 수 있도록 한다.

---

## 12.2 목표 흐름

```text
Incident
   ↓
Timeline / Attack Path
   ↓
Detection / Event
   ↓
Evidence
   ↓
Raw Event
```

---

## 12.3 수행 작업

- Evidence Summary를 제공한다.
- Log Source를 표시한다.
- 관련 Event Field를 표시한다.
- 필요한 경우 Raw Event를 별도 영역에서 확인할 수 있도록 한다.
- Raw Evidence가 없거나 접근이 제한된 경우에도 분석 결과와 결측 사유를 구분하여 표시한다.
- JSON이나 긴 Raw Log가 UI를 방해하지 않도록 구조화된 View와 Raw View를 구분하는 것을 검토한다.

---

## 12.4 주의 및 검토 사항

Evidence 화면에서 Password, Token, Cookie 등 민감정보가 노출되지 않도록 Sample 및 표시 데이터를 확인한다.

---

## 12.5 완료 확인 항목

- [ ] Incident에서 Evidence로 이동할 수 있다.
- [ ] Log Source를 확인할 수 있다.
- [ ] Detection 근거 Field를 확인할 수 있다.
- [ ] 필요한 경우 Raw Event를 확인할 수 있다.

---

## 12.6 산출물

```text
- Evidence Panel / Detail
- Raw Event View
- Evidence Navigation Flow
```

---

# 13. Phase 10 — Backend API 연동

## 13.1 목적

Mock Data 기반 UI를 실제 Backend API와 연결한다.

---

## 13.2 수행 작업

- Event API 연결
- Detection API 연결
- Incident API 연결
- Timeline API 연결
- Attack Path API 연결
- Evidence API 연결
- Error / Loading 처리
- Pagination 및 Filtering 연동
- ID 참조 무결성, 필수/선택 Field 및 API 오류 응답을 계약에 맞춰 처리

---

## 13.3 주의 및 검토 사항

Frontend 내부에서 Backend Data를 과도하게 재해석하지 않는다.

보안적 의미와 Correlation 판단은 Backend / Detection 결과를 기준으로 한다.

---

## 13.4 완료 확인 항목

- [ ] Mock Data 의존성을 제거할 수 있다.
- [ ] 실제 API로 핵심 화면이 동작한다.
- [ ] API Error를 처리한다.
- [ ] Empty State를 처리한다.
- [ ] 동일 Incident를 여러 화면에서 일관되게 표현한다.
- [ ] API 응답의 `null`·미산정 Confidence·Evidence 부재를 안전하게 처리한다.

---

## 13.5 산출물

```text
- API Integration
- Integration Test
- Frontend API Adapter
```

---

# 14. Phase 11 — Scenario B UI 검증

## 14.1 목적

실제 Scenario B 데이터를 이용해 사용자가 전체 흐름을 이해할 수 있는지 확인한다.

---

## 14.2 검증 흐름

```text
Incident 선택
    ↓
Network Recon 확인
    ↓
Web Attack Attempt 확인
    ↓
Host Activity 확인
    ↓
Outbound Event 확인
    ↓
Correlation Reason 확인
    ↓
Evidence 확인
```

---

## 14.3 검토 사항

- Timeline이 Ground Truth 순서와 맞는가
- Attack Path가 실제 Entity 관계를 표현하는가
- Inferred 관계가 명확히 구분되는가
- Detection Reason이 보이는가
- Evidence까지 이동할 수 있는가
- 정상 / Noise Event가 Incident에 잘못 표시되지 않는가
- 실제 로그에 없는 공격 단계·관계가 UI에서 임의로 추가되지 않는가
- Confidence가 미산정일 때 임의 수치가 표시되지 않는가

---

## 14.4 완료 확인 항목

- [ ] Scenario B Incident가 정상 표시된다.
- [ ] Timeline 순서가 맞다.
- [ ] Attack Path 관계가 맞다.
- [ ] Reason / Confidence가 표시된다.
- [ ] Evidence가 연결된다.
- [ ] 사용자 화면에서 전체 공격 흐름을 설명할 수 있다.

---

## 14.5 산출물

```text
- Scenario B 화면 결과
- UI 검증 결과
- 발견된 데이터 / 표현 문제
```

---

# 15. Phase 12 — 사용성 및 표현 정리

## 15.1 목적

기능은 동작하지만 사용자가 분석 결과를 이해하기 어려운 부분을 개선한다.

---

## 15.2 검토 항목

```text
정보 우선순위
화면 이동 흐름
용어 일관성
Timestamp 가독성
Source / Target 구분
Severity / Confidence 구분
Graph 복잡도
Evidence 접근성
```

---

## 15.3 주의 및 검토 사항

디자인 효과를 추가하기 전에 정보 구조를 먼저 개선한다.

보안 분석 결과를 꾸미는 것이 목적이 아니라 정확하게 전달하는 것이 목적이다.

---

## 15.4 완료 확인 항목

- [ ] 주요 화면의 용어가 일관된다.
- [ ] Incident 분석 흐름이 자연스럽다.
- [ ] 과도한 시각 요소가 분석을 방해하지 않는다.
- [ ] Evidence 접근이 어렵지 않다.
- [ ] Empty / Error 상태가 이해 가능하다.

---

## 15.5 산출물

```text
- UI Review 결과
- Terminology 정리
- 최종 Screen Flow
```

---

# 16. Git / GitHub 운영 방향

Git 세부 사용법은 별도 Workflow 문서에서 관리한다.

Frontend 영역에서는 작업 단위 Branch를 사용하고 다음 결과를 Repository에 남긴다.

```text
- Frontend Source
- Component
- API Integration
- Visualization
- UI 문서
- 필요한 Test
```

예시 작업 단위:

```text
feat/incident-list
feat/attack-timeline
feat/attack-path
feat/evidence-view
feat/backend-api-integration
```

Generated Build File, Dependency Cache, Secret, `.env` 등은 Repository에 포함하지 않는다.

---

# 17. 권장 Repository 구조

```text
frontend/
├─ src/
│  ├─ components/
│  ├─ pages/
│  ├─ services/
│  ├─ types/
│  └─ utils/
└─ tests/

docs/
├─ frontend/
├─ api/
└─ progress/
```

Mock Data는 `docs/api/`의 공통 API Contract와 일치해야 하며, 실제 구현 결과와 검증 이력은 해당 구현 문서 및 `docs/progress/`에 기록한다. 본 가이드는 날짜별 작업 보고가 아니라 개발 방향과 완료 기준을 정의한다.

구체적인 Framework 구조는 실제 팀 구현 방식에 따라 조정한다.

---

# 18. 역할 간 협업 흐름

```text
Detection / Correlation
        │
        │ Incident / Reason / Confidence
        ▼
Backend / Data
        │
        │ API Contract
        ▼
Frontend / Visualization
        │
        ├─ Event
        ├─ Detection
        ├─ Incident
        ├─ Timeline
        ├─ Attack Path
        └─ Evidence
```

특히 다음 협업이 중요하다.

```text
Backend ↔ Frontend
→ API Contract 조기 합의

Detection ↔ Frontend
→ Observed / Inferred, Reason, Confidence 의미 합의

Lab ↔ Frontend
→ 실제 Scenario와 Evidence 예시 공유
```

---

# 19. 단계별 진행 흐름

아래 단계는 화면 개발의 기준 순서다. 다만 API Contract 초안은 Wireframe·Mock Data 작성 이전부터 Backend와 협의하고, UI 구현과 Backend 개발은 합의된 계약을 기준으로 병렬 진행한다.

```text
[1. User Flow / Screen Scope]
       ↓
[2. Information Architecture]
       ↓
[3. Wireframe / Mock Data]
       ↓
[4. Common UI]
       ↓
[5. Event / Detection]
       ↓
[6. Incident]
       ↓
[7. Attack Timeline]
       ↓
[8. Attack Path]
       ↓
[9. Evidence]
       ↓
[10. Backend API Integration]
       ↓
[11. Scenario B UI Test]
       ↓
[12. Usability / Final Review]
```

---

# 20. 최종 산출물

프로젝트 종료 시 최소 다음 결과물이 확보되어 있어야 한다.

```text
01. Screen Map / User Flow
02. Wireframe
03. API Contract 기반 Mock Data
04. Event List / Detail
05. Detection List / Detail
06. Incident List / Detail
07. Attack Timeline
08. Reconstructed Attack Path
09. Evidence Review
10. Correlation Reason / Confidence 표현
11. Backend API Integration
12. Scenario B UI 검증 결과
13. UI / Terminology 기준
```

최종적으로 사용자가 다음 흐름을 하나의 화면 경험 안에서 이해할 수 있어야 한다.

```text
Incident가 무엇인가?
       ↓
어떤 Event가 포함되어 있는가?
       ↓
시간 순서가 어떻게 되는가?
       ↓
어떤 Entity가 연결되어 있는가?
       ↓
왜 서로 연결되었는가?
       ↓
그 판단의 실제 Evidence는 무엇인가?
```
