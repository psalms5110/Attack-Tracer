# Development Log — 2026-12-06

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-06 KST |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Backend 성능 검증 결과 확정 및 API 입력 경계 안정화 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194), [이전 검증 6c73288](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6c73288ce295e229aa8ae9a25ad40f69b865396f) |

운영자의 GitHub 연동을 이용한 AI 지원 작업이며 Backend 담당자 원본 Phase 13~15 일지를 변경하지 않는다.

## 2. Objective

동시 저장·조회 성능 측정 결과를 실제 CI 로그에 근거하여 확정한다. 기존 API 보안 검토 및 Evidence 접근 게이트를 다시 검토하고, 정상 API 계약을 변경하지 않는 범위에서 검색 파라미터의 해석 모호성을 줄인다. 실제 Phase 16 저장 및 운영 인증 도입은 별도 선행 조건과 팀 검토가 필요하다.

## 3. Work Performed

### 3.1 성능 검증 결과 인수

6c73288의 전체 5개 CI 및 PG/API 세 job이 성공했다. performance job의 PERF_CONCURRENT 결과에서 저장 1,024건·조회 192건 성공, 오류 0, 기존 행 보존, 읽기 전후 DB 동일을 확인했다. 전체 측정값과 환경은 실제 실행 날짜인 12월 5일 [PROGRESS](../2026-12-05/shared-lab-backend-stabilization.md) 및 [기술 문서](../../technical/2026-12-05/backend-concurrent-workload.md)에 보완했다. 새 실행을 했다는 의미가 아니다.

### 3.2 API 접근 경계 재검토

- main.py: v1 성공/처리된 오류 no-store, 예상하지 못한 응답 전 오류 고정 JSON 500. 명시적 HTTP 오류 메시지는 기존 계약 유지.
- evidence_access.py: 설정 32~512자 ASCII bearer grammar, 중복 Authorization 거부, compare_digest, 미설정 503/잘못된 인증 401, DB 증거 조회 전 차단. 공유 토큰은 사용자 인증/객체별 인가/RBAC가 아니다.
- routes.py: EventView의 원본 내부 필드 제외, controlled display, metadata-only 응답, Full Evidence 분리, detail identity 검사, 시간/offset 경계가 존재. 일반 조회는 인증되지 않으며 자유 텍스트·원본 참조의 일부 보호는 heuristic이다. Metadata 응답이 제한돼도 내부적으로 원본을 읽고 정제한다. API 자체를 공개 환경에 배포하지 않는다.
- 남은 문제: 단일 값으로 정의된 목록 query parameter의 중복을 API에서 명시적으로 거부하지 않았다. 다중 입력 중 하나를 선택하는 해석은 UI의 중복 필터 거부 정책과 불일치할 수 있다. 이번 검토에서 실제 인증 우회 또는 정보 유출을 확인한 것은 아니다.

### 3.3 목록 query parameter 해석 경계 보완

세 목록 경로에 Request 기반 helper를 적용한다. Event의 source_type/from/to/src_ip/limit/offset, Detection의 rule_id/severity/limit/offset, Incident의 severity/status/limit/offset만 대상으로 한다. Starlette의 decoded query getlist로 개수를 검사해 같은 값 반복도 422로 거부한다. 입력값을 오류 메시지에 반영하지 않으며 기존 no-store 정책이 적용된다. Repository 조회 전에 차단하지만 FastAPI dependency resolution 자체가 실행되지 않는다는 보장은 아니다. 기존 정상 단일 값 요청, 알 수 없는 key 처리, 응답 모델, 저장 로직은 유지한다.

신규 회귀 두 메서드: 모든 14개 알려진 key에 대한 동일 값 중복, percent-encoded 이름 및 상충 입력, Repository 호출 차단, 422/no-store/민감 marker 비노출 확인; 정상 단일 값 및 기존 unknown key 동작 유지. API contract에도 해당 제한을 기록했다. 신규 exact-head CI 전에는 통과로 기록하지 않는다.

### 3.4 실제 입력 검증 코드

```python
def _reject_duplicate_query_values(request: Request, names: tuple[str, ...]) -> None:
    """Do not silently choose between multiple values for a scalar filter."""
    if any(len(request.query_params.getlist(name)) > 1 for name in names):
        raise HTTPException(422, "Duplicate request parameters")
```

[API 구현](../../../backend/app/api/routes.py). 각 목록 endpoint는 자신의 scalar 필터 이름만 전달한다. 예를 들어 limit 값이 두 번 주어지면 두 값이 같더라도 HTTP 422를 반환한다. 입력값을 메시지에 반영하지 않으며 URL decoding 후의 key를 검사한다. 이는 사용자별 인가나 SQL injection 방어 전체를 대신하는 기능이 아니다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 이전 exact 6c73288 통합 검증 | [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803247), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803217), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803231), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803207), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803257) | Passed |
| 이전 성능 workload | PERF_CONCURRENT, 1,024 저장 + 192 조회, 0 오류 | Passed |
| API 접근 경계 | 소스/기존 테스트 검토, 토큰·응답·오류 경계 확인 | Reviewed (정적 범위) |
| 신규 중복 query 회귀 | 신규 exact CI | Not Tested |
| 실제 Run, 운영 인증/RBAC, 공개 환경 | 별도 승인 필요 | Not Tested |

## 5. Deliverables

- [API routes](../../../backend/app/api/routes.py), [API 회귀 테스트](../../../backend/tests/test_api.py)
- [API 계약](../../specs/api-contract.md), [성능 기술 문서](../../technical/2026-12-05/backend-concurrent-workload.md)
- [12월 5일 개발 일지](../2026-12-05/shared-lab-backend-stabilization.md)

## 6. Issues & Limitations

신규 중복 거부는 잘못된 입력의 의도적인 호환성 변경이다. 정상 요청에는 변경 없음. 요청 전체 크기/rate limit, 대규모 OFFSET 비용, HTTP proxy 해석 차이, 사용자/객체별 인증·인가, 서버 로그의 비밀값 통제, TLS 및 운영 배포는 이 변경으로 해결되지 않는다. API가 승인된 폐쇄 환경에 있다는 전제를 유지한다. 단회 합성 성능 측정은 운영 SLA 또는 병목 원인 증명이 아니다.

## 7. Next Steps & Dependencies

신규 exact CI 검증 후 실제 결과와 변경 SHA를 기록한다. 중복 필터 외 새로운 인증 정책은 팀의 요구/승인 없이 추가하지 않는다. Backend 지원 범위의 최종 검토 이후 Frontend 요청 경쟁 및 오류 복구의 남은 결함을 확인한다. 실제 Run/독립 labels/격리 DB 승인 대기 유지. main/develop 또는 담당자 브랜치, AWS/공유 DB 변경 없음.

## 8. References

- [Development Log Index](../README.md)
- [Phase 15](../2026-12-03/backend-data-phase15-api-performance-review.md)
- [기존 Reason/API 경계 검토](../../technical/2026-12-03/reason-event-api-boundary-review.md)
- [통합 검증 기록](../../evaluation/v07-integrated-validation.md)
