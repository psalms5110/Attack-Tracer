# Backend / Data — v0.7 후속 진행 지침서

담당: somm3122 | 브랜치: `work/v07-backend` | PR 대상: `develop/v0.7`  
작성 기준: 2026-12-01 KST / 팀 검토용

## 1. 목적과 현재 상태

[기존 Phase 1~12 지침](../backend-data-guide.md)을 이어서 데이터 저장과 조회의 안전성, 무결성 및 실제 Run 인수 능력을 검증한다. 기존 Parser, Common Event, PostgreSQL Repository, FastAPI 목록/상세, Detection Rule/Severity 통계, 필터 및 표시 API는 공통 브랜치에 구현되어 있다. 기존 기능을 새로 만들기보다 현재 코드를 검토하고 필요한 부분만 수정한다.

작성 시 담당 브랜치 `001b75c`는 공통 브랜치보다 15커밋 뒤에 있었다. 신규 담당 업무의 결과는 GitHub에서 미확인 상태다. 미푸시 작업을 보존하고 [공통 지침 I0](README.md)부터 진행한다. 기존 Phase 11의 실제 전체 Pipeline과 Phase 12의 최신 기준 성능 검증은 남아 있다.

## 2. Phase 13 — API 응답 보안 및 접근 경계 검증 (P0)

### 목적

UI의 표시 제한만으로 보호되지 않는 API 응답을 검토하고, 폐쇄형 MVP에서 필요한 최소한의 접근·표시 경계를 확보한다. 기존 임시 Evidence 토큰은 운영 인증 또는 RBAC가 아니다.

### 수행 작업

1. `backend/app/api/routes.py`, `backend/app/main.py`, Repository와 응답 모델, [API Contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/specs/api-contract.md)를 대조한다.
2. Event/Detection/Incident 목록 및 상세, Timeline, Path, 통계, Evidence Metadata, Full Evidence, 표시 전용 응답을 구분하여 접근 조건·허용 필드·민감 필드·오류·캐시 정책을 표로 정리한다.
3. 합성 민감값을 가진 테스트 fixture로 응답과 오류 경로를 확인한다. 실제 계정, URL query, 인증값, 세션, 원문 로그는 사용하지 않는다. 임의의 ID, 잘못된 필터/페이지, 참조 불일치, 미설정/잘못된 Evidence 토큰을 검사한다. 실제 정보 유출은 확인한 근거 없이 주장하지 않는다.
4. 불필요한 자유 텍스트, 원본 필드, 내부 식별자 등 검토 결과에 따라 응답 최소화 또는 접근 경계 수정을 제안한다. 기존 응답 계약과 화면 영향이 있다면 Frontend와 사전 협의 후 수정 및 회귀 테스트를 작성한다. 인증 전체 재구축, 공개 배포는 별도 범위로 둔다.
5. 기존 `no-store` 및 일반화된 오류 응답, 페이지 제한과 입력 검증을 재확인한다. Full Evidence 차단과 Metadata 접근을 구별한다.

### 협업 지점

Frontend Phase 13: Correlation Reason의 Event 링크가 실제 `reason.event_ids` 및 허용된 display 응답과 일치하는지 확인한다. 임의로 Event 참조를 채우거나 보호 대상 원문을 노출하지 않는다. Local 자유 텍스트 표시 범위도 합의한다.

### 완료 확인 항목

- [ ] 엔드포인트별 접근 및 필드 경계 검토표가 있다.
- [ ] 합성 민감값, 오류·캐시·참조 및 Evidence 경계 테스트가 실행되었다.
- [ ] 발견된 문제와 수정/보류 이유, API 변경 영향이 기록되었다.
- [ ] 수정한 경우 정확한 head의 Backend 및 Frontend 회귀 CI가 통과했다.

### 산출물

API 응답 보안 검토표, 테스트 및 결과, 변경된 API 계약(필요한 경우), 알려진 접근 제한.

## 3. Phase 14 — DB 무결성 및 백업·복구 (P0)

### 목적

실제 데이터 인수 전 격리 PostgreSQL에서 저장 과정의 무결성과 실패 후 복구 가능성을 검증한다.

### 수행 작업

- 개인 PC 또는 별도 승인된 격리 DB를 사용한다. 기존 팀 DB, 운영 DB, Demo 이외 Docker 볼륨에 직접 작업하지 않는다. DB 대상, 권한, 초기 상태, 사용한 migration 및 스키마 버전을 기록한다.
- 기존 합성 fixture 및 통합 테스트를 재사용하여 Event → Detection → Incident → Reason/Timeline/Path/Evidence 참조가 일치하는지 확인한다. 기존 중복 처리 및 원자적 Transaction 정책을 검증한다.
- 중복 입력, 참조 없는 ID, 불완전한 Incident, 중간 저장 실패를 테스트하고 실패 전후 레코드/참조를 비교한다. 기존 계약이 금지하는 partial/blocked 후보를 insert하지 않는다.
- 별도의 지속성 있는 격리 테스트 DB에서 백업을 생성하고 새 격리 DB에 복구한다. 스키마, 건수, 대표 참조 및 API readback을 원본과 비교한다. 백업에 실제 비밀값 또는 로그를 포함하지 않는다. 공유 DB 복구로 검증하지 않는다.
- 백업·복구 절차, 실패 시 중단 조건 및 재실행 조건을 기록한다. 기존 Demo DB는 tmpfs이므로 `down` 시 합성 데이터가 사라진다는 점을 구별한다.

### 완료 확인 항목

- [ ] 정확한 스키마 및 migration 조건에서 합성 저장/조회가 성공한다.
- [ ] 중복/참조/부분 저장 실패의 기존 정책과 결과가 일치한다.
- [ ] 별도 격리 DB 백업 및 복구, readback을 비교했다.
- [ ] 실패 상태 및 복구 절차가 문서화되었다.

### 산출물

DB 검증 체크시트, 회귀 테스트, 백업·복구 기록, 데이터 무결성 결과표.

## 4. Phase 15 — 데이터 품질·성능 및 API 계약 최신화 (P1, 보안/무결성 우선)

### 목적

기존 Phase 12 평가를 최신 공통 기준에서 갱신하고 화면과 저장 구조의 실제 계약을 일치시킨다.

### 수행 작업

- 기존 synthetic benchmark와 ingestion/Repository/API 테스트를 찾아 재사용한다. exact SHA, Python/PostgreSQL 환경, 자원, 입력 종류/건수, 동시성, 반복 조건, 성공/실패 건수, 처리량 및 지연을 기록한다. 합성 성능을 실제 운영 성능으로 일반화하지 않는다.
- Parser 미지원·오류, 필수 필드 누락, 중복, 참조, 저장/조회 오류를 구분한다. 성능 개선은 측정 근거가 있는 경우만 수행하며 변경 전후 동일 조건으로 비교한다.
- API 응답, 필터, null, 정렬/페이지, 오류, Evidence 경계 문서를 구현과 대조한다. 실제로 지원하지 않는 항목은 명시한다.
- Frontend `incidentStatusCounts.js`는 상태별 `limit=1` 목록 요청의 total을 조회한다. 호출 비용과 데이터 일관성 문제를 측정하고 전용 통계 API의 필요성을 협의한다. 기존 Rule/Severity 통계 API를 중복 개발하지 않는다. 신규 API는 P1 후보이며 최종 실측을 지연시키지 않는다.

### 완료 확인 항목

- [ ] 최신 정확한 SHA의 측정 조건 및 실제 결과가 있다.
- [ ] 오류·누락·중복과 성능 지표의 분모/단위가 정의되었다.
- [ ] API 계약이 실제 응답과 일치한다.
- [ ] Incident 통계 개선의 필요 여부 및 합의가 기록되었다.

### 산출물

Data Quality/Performance 결과, API Contract 변경 기록, 통계 API 검토 및 필요시 구현/테스트.

## 5. Phase 16 — 실제 Run 저장·API·Frontend 인수 (P0)

### 선행 조건

Lab의 동일 Run 원본과 독립 검토, Detection의 분석/replay 및 complete/unblocked persistence plan, 별도 격리 DB 쓰기 승인. I2~I3 및 기존 현장 실행서의 중단 기준을 충족하지 않으면 진행하지 않는다.

### 수행 작업

- 인수 Run/입력 hash/분석 결과의 참조 및 계약을 검토한다. 같은 Run의 원본, 분석 및 저장 ID 대응을 확인한다. 실제 로그와 fixture를 섞지 않는다.
- 승인된 격리 DB에서 기존 persistence workflow의 plan과 명시적 insert/verify 절차를 사용한다. exit 3/4 등의 실패를 자동 재시도하지 않는다. 공유 DB 쓰기는 별도 승인 전 금지한다.
- 실제 readback 결과에서 Event/Detection/Incident/Reason/Timeline/Path와 Evidence Metadata를 대조한다. 건수, ID 참조, 관계 및 시각이 분석 결과와 일치하는지 확인한다.
- 승인된 환경에서 Frontend Phase 11-2로 인계한다. 실제 원문, 접근 토큰 및 식별자 노출을 막고 허용된 표시 범위만 공유한다.
- 실패·미승인·partial 결과는 비공개 분석 기록으로 남기고 실제 complete Incident 저장을 주장하지 않는다.

### 완료 확인 항목

- [ ] 승인 근거 및 동일 Run 저장 계획이 확인되었다.
- [ ] 저장 성공 또는 중단 결과 및 이유가 기록되었다.
- [ ] 저장한 경우 API readback과 분석/화면 참조가 일치한다.
- [ ] 실제 데이터 보안 경계 및 복구/종료 조건이 확인되었다.

### 산출물

Pipeline 인수·저장·API 검증 기록, 승인된 응답 계약, 익명 집계, 최종 시연 지원 자료.

## 6. 참고 자료

- [공통 통합 지침](README.md)
- [기존 v0.7 요청서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/roles/v07-team-handoff-20261130.md)
- [API Contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/specs/api-contract.md)
- [실제 Run 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-runbook.md)
- [Persistence workflow](../../technical/2026-11-26/scenario-b-persistence-workflow.md)
- [Backend README](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/backend/README.md)
