# Development Log — 2026-11-15 / Cross-team Frontend & Backend QA

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-15 (KST) |
| Work Area | Team Integration / Frontend QA / Backend API regression |
| Responsible / Support | L_kkkxn (팀장 지원), Frontend: nagyeong-lee, Backend: somm3122 |
| Status | Completed — PR CI 통과 / E2E 미검증 |
| Related PR | [#47](https://github.com/psalms5110/2026-fall-semester-capstone/pull/47) |
| CI | [GitHub Actions run #43711898300](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43711898300) |

## 2. 확인된 문제

- Frontend `severity.js`는 공식 v0.1.0 Severity 중 `critical` 및 `informational`을 명시적으로 스타일링하지 않아 미분류와 같은 중립 스타일로 표시했다. 보안 분석 UI에서 Critical을 알아보기 어려운 결함이다.
- Frontend/Backend API는 코드가 있어도 기존 자동 검사 범위가 Detection 중심이라 변경에 따른 회귀를 PR에서 놓칠 수 있었다.
- Backend README는 FastAPI 조회 Router를 미구현으로 설명했으나, 실제 `backend/app/api/routes.py`와 `test_api.py`는 이미 존재했다.
- 처음 추가한 Backend CI는 `jsonschema` 테스트 전용 패키지 누락으로 수집 단계에서 실패했다. 해당 오류는 Backend 구현의 테스트 실패가 아니라 CI 의존성 설치 문제로 확인 후 보완했다.

## 3. 이번 수정

1. `frontend/src/utils/severity.js`: 공식 5단계(`informational`, `low`, `medium`, `high`, `critical`) 스타일 명시. 알 수 없는 값, Null, Object 프로토타입 키(`constructor`, `__proto__`)는 중립적으로 표시한다.
2. `frontend/src/utils/severity.test.js`, `frontend/package.json`: Node 내장 test runner로 색상 매핑·오류 입력 등 테스트 4개와 `npm test` 추가.
3. `.github/workflows/team-quality-tests.yml`: PR에서 Frontend unit test, lint, build 및 Backend API/Parser/Normalizer/Ingestion 테스트를 자동 실행한다. 외부 DB·AWS는 사용하지 않는다.
4. Frontend/Backend README의 테스트 방법, API 구현 상태 및 검증 한계 정정.

## 4. 결과

| 검증 | 결과 |
| --- | --- |
| Frontend Node tests | 4 passed |
| Frontend lint | Passed |
| Frontend Vite build | Passed |
| Backend API / Parsing / Normalization / Ingestion | 33 passed, warning 1 |
| AWS/실제 PostgreSQL/API→React | Not run |
| UI 브라우저 E2E·접근성 | Not run |

CI 결과는 [run #43711898300](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43711898300)에서 확인했다. Backend의 Starlette/httpx 사용 관련 deprecation 경고는 후속 의존성 호환성 점검 대상으로 남긴다.

## 5. 열려 있는 기존 Draft PR 확인

- [#13](https://github.com/psalms5110/2026-fall-semester-capstone/pull/13) NOISE 실험, [#20](https://github.com/psalms5110/2026-fall-semester-capstone/pull/20) BASE-001 비교, [#21](https://github.com/psalms5110/2026-fall-semester-capstone/pull/21) WEB 샘플, [#14](https://github.com/psalms5110/2026-fall-semester-capstone/pull/14) Backend 초기 Parser는 오래된 Draft이며 현재 main과 이력이 분기되어 있다.
- 기존 코드와 중복/충돌 가능성이 있으므로 해당 PR을 자동 병합하거나 담당자 브랜치를 수정하지 않았다. 각 파일별 최신 구현과 비교하여 재사용 가능 여부를 결정한다.

## 6. 다음 단계 및 제한

Severity 표시 보정 및 CI 구축은 독립적으로 확인됐지만, **Frontend 40%, Backend 65%, 전체 55% 추정치**를 즉시 높일 수준의 실제 통합 완료를 의미하지 않는다.

다음 우선순위는 Frontend Mock→Read-only API 연결의 에러/로딩/결측 처리 계약, Backend API 응답의 민감정보 마스킹, 실제 Incident Data→Timeline→Attack Path 경로의 격리 통합 검증이다. 실제 서버와 운영 DB, 오래된 Lab 기록에는 접근·변경하지 않았다.
