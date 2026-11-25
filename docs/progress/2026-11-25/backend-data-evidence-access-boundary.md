# Backend — Evidence API 접근 경계 보강

- **Date:** 2026-11-25
- **Work Area:** Backend / Data
- **Author:** somm3122
- **Status:** Completed (임시 Evidence 접근 게이트 및 로컬 테스트; 운영 인증·인가 미완료)

## 1. 목적

전체 Evidence 응답의 비인가 접근을 제한하고, 최소 메타데이터를 별도 API로 제공한다.

## 2. 변경 파일

- `backend/app/api/evidence_access.py`: EVIDENCE_READ_TOKEN 기반 Bearer 토큰 검증
- `backend/app/api/routes.py`: 전체 Evidence 인증 적용 및 metadata API 추가
- `backend/app/api/schemas.py`: EvidenceMetadataView 응답 스키마 추가
- `backend/app/main.py`: HTTP 예외 응답의 인증 헤더 보존
- `backend/tests/test_api.py`: 인증 및 metadata 테스트 추가

## 3. 접근 정책

| 요청 | 결과 |
| --- | --- |
| 토큰 미설정 또는 부적합 | 503 |
| 인증 누락 또는 불일치 | 401 |
| 유효한 Bearer 토큰 | 200 |
| metadata 조회 | 최소 정보만 반환 |
| 존재하지 않는 Event | 404 |

metadata 응답은 event_id, source_type, has_raw_reference, has_redacted_record, redacted로 제한한다. 원본 Locator와 Event 본문은 포함하지 않는다. Evidence 및 metadata 응답에는 Cache-Control: no-store를 적용한다.

## 4. 검증 결과

Backend 디렉터리에서 실행:

`python -m pytest tests/test_api.py -q`

결과: 18 passed

`python -m pytest tests/ -q -rs`

결과: 126 passed, 28 skipped, 28 subtests passed.

28 skipped는 GitHub Actions 전용 Ephemeral PostgreSQL 테스트 및 별도 PostgreSQL 통합 테스트다. Starlette/httpx deprecation warning 1건이 발생했다.

저장소 루트에서 실행한 `git diff --check`도 통과했다.

## 5. 보안 한계 및 미완료 사항

공유 Bearer 토큰은 임시 개발 접근 게이트이며 사용자별 인증, RBAC, 객체 단위 권한 또는 접근 감사 로그를 제공하지 않는다. HTTPS 및 운영 비밀 관리도 별도로 필요하다.

이번 로컬 테스트는 실제 Lab Scenario B 원본 증거의 end-to-end 검증을 의미하지 않는다. 따라서 Phase 9 전체 완료나 운영 수준의 인증·인가 완료로 간주하지 않는다.
