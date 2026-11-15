# Development Log — 2026-11-15 / Disposable PostgreSQL → FastAPI Integration

## 기본 정보

| 항목 | 내용 |
| --- | --- |
| 날짜 | 2026-11-15 (KST) |
| 영역 | Team Integration / Backend API / Frontend Contract |
| 작업자 | L_kkkxn (팀장 지원); Backend·Frontend 담당자의 기존 코드 유지 |
| PR | [#52](https://github.com/psalms5110/2026-fall-semester-capstone/pull/52) |
| 결과 | Completed — CI 임시 PostgreSQL→Repository→FastAPI 계약 검증 / 실제 Lab·브라우저 E2E 미검증 |
| 관련 CI | [PostgreSQL Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43718156075), [Frontend/Backend Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43718156047) |

## 작업 배경

기존 Backend는 실제 PostgreSQL Repository 구현과 API가 따로 있었지만, API 자동 테스트는 Mock Repository를 주입했다. Frontend의 선택적 API Preview는 별도 Mock 응답 기반 테스트로만 검증했다. 따라서 PostgreSQL에 저장한 Event가 FastAPI 응답에서 실제로 정렬·필터링·페이지네이션되는지 한 번에 확인하는 경로가 없었다.

## 작업 내용

- 신규 `backend/tests/test_ci_postgres_api_integration.py`: 합성 Common Event 5건을 기존 `PostgresEventRepository.save()`로 PostgreSQL에 저장하고 `create_app(repositories=...)`의 `TestClient`로 실제 목록/상세/Evidence 응답을 검증.
- 신규 `.github/workflows/ephemeral-postgres-api.yml`: GitHub-hosted Runner의 일회용 PostgreSQL 16 서비스. 외부 접속을 공개하지 않도록 `127.0.0.1:5432`에만 바인딩하고 실행별 임시 DB 인증 문자열을 사용함.
- DB를 변경하는 테스트는 GitHub Actions 실행 여부, 별도 명시적 환경변수, 고정된 CI DB 이름·유저·호스트 일치를 요구. 공개 스키마가 비어 있지 않으면 테이블 생성 전에 실패함.
- 해당 빈 임시 DB에서만 기존 SQLAlchemy `metadata.create_all()`로 테스트 테이블을 준비함. 운영 DB의 마이그레이션을 구현하거나 대체한 것은 아님.
- 기존 Backend/Frontend의 Repository, Router, DB 모델, Component, Lab 데이터와 선행 Draft PR은 변경하지 않음.

## 자동 검증

| 검사 | 확인한 결과 |
| --- | --- |
| 임시 PostgreSQL → 실제 Repository → FastAPI | 6건 통과 (경고 1건) |
| Frontend 전체 단위 테스트 | 24건 통과 |
| Frontend Lint/Build | 통과 |
| 기존 Backend API·파일 Ingestion | 33건 통과 (경고 1건) |
| GitGuardian Security Checks | 통과, 새 브랜치 3 Commit 검사에서 발견 0건 |
| 실제 AWS/Lab, 배포 PostgreSQL, React 브라우저 E2E | 수행하지 않음 |

### 주요 검증 내용

- 동일 시각 이벤트의 `event_id` 오름차순 및 `timestamp` 내림차순 정렬, `limit`·`offset`·`total` 값
- `source_type`, `src_ip`, UTC 시간 구간 필터 조합
- 빈 검색 결과, 범위를 벗어난 페이지, 잘못된 Query의 422와 존재하지 않는 ID의 404
- Event 목록/상세 API의 `raw_event`, `raw_ref`, `source_fields` 제외
- 별도 Evidence API에서 민감 필드의 `[REDACTED]` 처리

## 보안 검사 관련 기록

선행 [#51](https://github.com/psalms5110/2026-fall-semester-capstone/pull/51)은 실제 비밀정보가 아닌 합성 테스트 고정 문자열을 GitGuardian이 Credential로 식별해 자동 검사가 실패했다. 해당 PR은 병합하지 않고 닫았으며, 기존 커밋을 섞지 않는 새 브랜치 #52에서 민감해 보이는 리터럴을 사용하지 않도록 수정했다. #52의 GitGuardian 검사는 통과했다. 실제 DB 비밀번호·토큰·Lab 자격증명은 사용하지 않았다.

## 한계 및 다음 단계

이번 통합은 **PostgreSQL 서비스→SQLAlchemy Repository→FastAPI TestClient**에 한한다. 실제 Uvicorn 네트워크 서버, React 브라우저에서의 UI 상호작용, 사용자 인증·접근 권한, 실습 서버의 로그 파이프라인과 Incident 시각화는 검증하지 않았다. CI DB와 합성 Event는 실행 후 제거되는 임시 자원이다.

다음에는 별도의 격리된 테스트 환경에서 Frontend Sample→Local API 전환, Filter/Previous/Next 클릭·빈 결과·오류의 브라우저 수준 E2E를 추가한다. Frontend/Backend 담당자의 구현 범위는 유지하며 계약 오류가 확인된 부분만 수정한다.
