# Frontend / Visualization — v0.7 후속 진행 지침서

담당: nagyeong-lee | 브랜치: `work/v07-frontend` | PR 대상: `develop/v0.7`  
작성 기준: 2026-12-01 KST / 팀 검토용

## 1. 목적과 현재 상태

[기존 Phase 1~12 지침](../frontend-visualization-guide.md)의 후속 업무를 정의한다. Phase 11-1 Local Demo 검증 및 Phase 12 사용성 개선은 PR #185/#186으로 병합되었다. Analysis Pipeline, 펼침형 Sidebar, Log Source 분류, 표 가독성 및 Attack Path의 상자 맞춤/교차 감소가 반영되었다. 합성 그래프 9 Nodes/11 Edges의 교차 6→0은 해당 데이터의 검증 결과이며 임의의 대규모 그래프에 대한 보장은 아니다.

최신 공통 head `e6310bb` CI 4종 및 Chromium Job이 성공했다. 기존 개발 일지 작성 당시 신규 CI는 미실행이었으나 이후 병합 head에서 실행되었다. Phase 11-2 실제 데이터 검증은 미완료이고, 전체 접근성·해상도·오류 화면 수동 검증이 남아 있다. 새 디자인 제작보다 분석 의미와 신뢰성 검증을 우선한다.

[공통 지침 I0](README.md)에 따라 새 작업 전 최신 공통 기준을 반영한다. 기존 화면의 변경 전 합성 기준을 확인한다.

## 2. Phase 13 — 화면 연결 및 오류 경계 안정화 (P0)

### 목적

Local API 결과가 화면에 정확하게 전달되고 사용자가 분석 근거까지 이동할 수 있도록 기존 기능을 검증한다.

### 수행 작업

1. Phase 11-1 기록에서 Correlation Reason 아래 Event 링크가 표시되지 않았던 사례를 동일한 합성 조건에서 재현한다. `LocalIncidentDetail.jsx`에 `reason.event_ids` 링크 렌더링이 존재하므로 코드 부재를 원인으로 단정하지 않는다.
2. Incident detail의 `reasons`/`event_ids`와 display API의 안전한 reason code 응답, 링크 렌더링 및 URL 파라미터를 확인한다. Backend Phase 13과 함께 데이터 누락, 표시 조건, 화면 버전 차이, API 계약 중 실제 원인을 찾는다. 존재하지 않는 Event ID를 생성하거나 무관한 Detection을 원인으로 표시하지 않는다.
3. Dashboard → Incident → Detection/Event → Evidence Metadata, Timeline → Event, Rule/Severity 필터 및 초기화, pagination, 새로고침과 뒤로가기를 확인한다. `?source=local` 유지 및 Sample/Local 명확한 구분을 검증한다.
4. 로딩 지연, 빈 결과, 실패 응답, Retry, null/미산정 Confidence, Evidence 없음 및 Full Evidence 차단의 화면 동작을 별도 합성 환경에서 확인한다. Local 실패 시 Sample로 자동 대체하지 않는다. 실패한 통계를 임의 0으로 표시하지 않는다.
5. 기존 `incidentStatusCounts.js`의 부분 실패 시 칩 전체 숨김 정책과 통계 요청 상태를 확인한다. Backend와 통계 API 필요 여부를 협의하되 신규 API를 선행 필수 조건으로 두지 않는다.

### 완료 확인 항목

- [ ] Reason→Event 링크 문제를 재현하고 원인/수정 또는 보류 이유를 기록했다.
- [ ] 존재하는 참조만 탐색 가능하며 누락·오류 상태가 정확히 표시된다.
- [ ] 기존 Local Demo 기준(8/5/1, Rules 1/2/1/1, Reasons 4, Timeline 8, Path 9/11)이 유지된다.
- [ ] Loading/Empty/Error/Retry 및 모드 유지 테스트가 실행되었다.
- [ ] Backend와 표시 경계 및 API 변경 여부를 합의했다.

### 산출물

재현 절차, UI/API 계약 확인표, 필요한 수정 코드 및 테스트, 안전한 화면 기록.

## 3. Phase 14 — 사용성·접근성 및 그래프 규모 검증 (P1; 분석 불가능한 오류는 P0)

### 목적

Phase 12의 개선 효과를 유지하면서 다양한 화면과 복잡한 Incident에서도 분석할 수 있는지 검증한다.

### 수행 작업

- 데스크톱의 여러 해상도에서 Sidebar 펼침, 표 가로 스크롤, 잘린 ID의 전체 값 접근, Timeline의 시각, 그래프의 자동 맞춤을 확인한다. 검증한 브라우저와 해상도를 기록한다.
- 키보드 Tab/Focus/Enter, 메뉴 이동, 확대·축소/Reset 및 접근 가능한 링크 이름을 검증한다. 터치 장치 미검증 또는 펼침 제한은 한계로 남긴다.
- 합성 그래프를 사용해 작은 그래프, 교차 감소 적용 경계(24 Nodes), 기존 상한(60 Nodes/120 Edges) 및 초과 시 목록 대체 동작을 확인한다. 저장된 Edge 방향·시간 순서·Observed/Inferred 관계를 변경하지 않는다. 간선 교차 수 감소가 의미 변경을 수반하지 않는지 확인한다.
- Event/Detection/Incident/Severity/Confidence/Reason 용어와 실제 분석 의미를 대조한다. 웹 공격 시도를 침해 성공으로 표시하거나 근거 없는 위험 점수·실시간 추세를 추가하지 않는다.
- UI 수정 후 `npm --prefix frontend test`, `npm --prefix frontend run lint`, `npm --prefix frontend run build` 및 관련 Chromium/Local Demo CI를 확인한다. 기존 lint 경고와 신규 오류를 구분한다.

### 완료 확인 항목

- [ ] 해상도 및 키보드 검증 결과와 미지원 환경이 기록되었다.
- [ ] 그래프 상한과 대체 목록, 확대/초기화, 저장 방향 및 관계 의미가 유지된다.
- [ ] 실제 의미를 바꾸지 않고 사용성 문제가 개선되었다.
- [ ] 단위 테스트·lint·build 및 정확한 head CI 결과가 기록되었다.

### 산출물

접근성/화면 검증표, 안전한 전후 화면 자료, 그래프 테스트와 개선 기록.

## 4. 기존 Phase 11-2 — 실제 Scenario B UI 재검증 (P0)

### 선행 조건

I3 완료 및 I4 인수: Lab·Detection의 실제 동일 Run 검토, Backend의 별도 격리 DB 승인 및 readback. 실제 데이터가 확보되기 전에는 Phase 13·14를 진행하고 대기한다. 합성 데이터를 실제 데이터처럼 표시하지 않는다.

### 수행 작업

- Backend와 승인된 API 환경, 저장된 Incident/Detection/Event 참조 및 표시 범위를 확인한다. 실제 사용자별 인증이 없는 Demo를 공개 배포하지 않는다.
- 실제 API 수치와 Dashboard, Incidents, Detections, Events를 대조한다. 실제 Run은 합성 기준 8/5/1을 맞출 필요가 없다.
- Incident 상세에서 Reason, Candidate 상태, 미산정 Confidence, Timeline 순서, Attack Path의 Observed/Inferred 관계 및 방향, Evidence Metadata를 분석 결과와 비교한다. Noise와 무관한 Event를 임의로 포함시키지 않는다.
- 실제 complete 후보가 없으면 이를 명시하고 부분 결과의 표시 가능 범위를 협의한다. 존재하지 않는 공격 단계·연결·원본 근거를 보완하여 보여주지 않는다.
- 화면 캡처 시 실제 IP, 계정, 세션, 식별자, 원문, 토큰 등은 비공개로 관리하고 공개 자료에는 허용된 익명 집계만 포함한다.

### 완료 확인 항목

- [ ] 같은 Run/Incident의 저장·API·화면 데이터가 일치한다.
- [ ] 순서, 방향, 참조 및 Reason 표시가 실제 분석과 일치한다.
- [ ] 미검증 관계와 Evidence 부재가 안전하게 표시된다.
- [ ] 실제 UI 검증 기록과 비공개/공개 자료 구분이 완료되었다.

### 산출물

실제 Scenario B UI 검증표, 허용된 시연 화면, 불일치 수정 기록 또는 보류 사유.

## 5. Phase 15 — 최종 시연 및 UI 문서 정리 (P0)

### 수행 작업

- Phase 11-2와 Phase 13·14의 결과를 기준으로 필수 기능 시연 순서를 정리한다. 실제 완전한 Run이 없으면 합성 Demo와 부분 실측을 별도로 표시한다.
- `docs/frontend/` 및 `frontend/README.md`, 사용자 가이드의 화면/용어/링크를 최신 구현과 대조한다. `docs/progress/README.md` 및 Phase 12 기록에 남은 `phase11-local-demo-verification.md` 링크를 실제 `local-demo-verification.md` 경로에 맞게 수정한다. 변경 전 해당 경로를 다시 확인한다.
- 최종 exact head에서 Local Demo, 화면 이동, 기본 그래프 조작, Evidence gate를 재확인하고 화면 자료와 알려진 한계를 정리한다. 기능 추가나 디자인 전면 개편을 우선하지 않는다.

### 완료 확인 항목

- [ ] 시연에 필요한 필수 화면이 최신 기준에서 동작한다.
- [ ] 시연 자료와 가이드가 현재 화면을 반영한다.
- [ ] 실제/합성 데이터 구분 및 제한이 시연 자료에 명시된다.
- [ ] PR과 개발 일지, CI 및 실제 확인 결과가 연결되었다.

### 산출물

최종 UI 검증 기록, 사용자/시연 가이드, 발표용 안전한 화면 자료, 변경 및 제한 목록.

## 6. 참고 자료

- [공통 통합 지침](README.md)
- [Phase 11-1 검증 기록](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/progress/2026-12-01/local-demo-verification.md)
- [Phase 12 개선 기록](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/progress/2026-12-01/phase12-usability-improvements.md)
- [API Contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/specs/api-contract.md)
- [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/demo/README.md)
- [Frontend README](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/frontend/README.md)
