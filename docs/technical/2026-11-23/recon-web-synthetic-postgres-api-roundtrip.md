# Recon→Web 합성 산출물 PostgreSQL/FastAPI Round-trip 검증

> **문서 통합 주석 (2026-11-25 KST):** [PR #78](https://github.com/psalms5110/2026-fall-semester-capstone/pull/78)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/d2477fef5a0ba649b5221f8916d1f2be59083410/docs/progress/2026-11-23/recon-web-synthetic-postgres-api-roundtrip.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45146703041)는 성공했다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 후속 #86/#94에서 저장·조회 검증이 확장됐다.


- 작성일: 2026-11-23 (KST)
- 범위: Detection / Correlation ↔ Backend / Data ↔ FastAPI
- 상태: 테스트 코드 및 CI 작업 경로 추가. CI 결과는 PR에서 별도 확인
- 증거 수준: 합성 데이터 전용. RECON-WEB 실측 Run 검증 또는 운영 DB 통합을 의미하지 않음

## 목적

기존 일회용 PostgreSQL CI는 테스트가 직접 만든 Detection/Incident 데이터의 Repository·API 동작을 확인했다. 이번에는 기존 합성 단일 Run 테스트가 DET-001/DET-002와 Recon→Web Correlation으로 생성한 실제 **코드 산출물**을 그대로 PostgreSQL Repository에 저장하고 조회하는 경로를 확인한다.

### 검사 흐름

```text
Synthetic Suricata TCP Flow + Suricata/Nginx HTTP Events (6)
        ↓ actual DET-001 and DET-002 generators
Detection Results (3)
        ↓ actual Recon→Web & paired HTTP Correlation
Incident candidate (1) / Correlation Reasons (2)
        ↓ existing PostgreSQL Event / Detection / Incident repositories
Persist & fetch by ID
        ↓ provenance sidecar consistency check (not persisted)
GET /api/v1/incidents/{id}
GET /api/v1/incidents/{id}/timeline
```

## 검사할 불변조건

- Event 6건, Detection 3건, Incident 후보 1건, Reason 2건.
- 모든 Detection이 자신을 생성한 Event의 ID를 참조하고 재조회 시 보존.
- Incident 멤버 Event/Detection ID 집합과 Reason의 Event 참조 보존.
- Backend의 조회 정렬이 바뀌어도 보관하지 않은 원래 Provenance sidecar와 저장된 Reason의 정합성 확인.
- Candidate 상태, 미산정 Severity/Confidence(`null`) 유지. 공격 성공이나 Incident 확정을 가정하지 않음.
- FastAPI 상세 응답에 `raw_event`, `raw_ref`, 미영속화 Provenance가 포함되지 않음.
- Timeline이 실제로 저장된 Event 6건의 ID와 UTC 관측 시각을 반환.
- Attack Path를 생성하지 않았다면 `404` 반환 (경로를 자동 추정하지 않음).

## 실험·보안 경계

- 기존 `backend/tests/test_ci_postgres_api_integration.py`에 합성 테스트를 추가했다.
- `GITHUB_ACTIONS=true`, `RUN_EPHEMERAL_PG_API_TESTS=1`, 로컬 루프백 접속, 전용 CI DB/User가 일치하지 않으면 이 테스트 Fixture 자체가 Skip 한다.
- `metadata.create_all()`은 최초 빈 일회용 DB에만 적용. 개인·팀·운영 DB에는 적용하지 않는다.
- 위 테스트가 만든 식별자의 레코드만 역참조 순서대로 제거하며, 기존 CI Fixture 데이터는 유지한다. 외부 Lab 원본·비공개 Run은 전혀 사용하지 않는다.
- `.github/workflows/ephemeral-postgres-api.yml`의 첫 번째 job에 Detection 패키지·테스트 fixture 경로만 추가했고, 기존 브라우저 job 환경은 변경하지 않았다.
- 실제 `RECON-WEB-20261118T092900Z`의 Event 7건(Incident 소속 6건) 저장·조회, 미영속화 Sidecar 저장 정책, Host/Outbound, 실제 Attack Path, 인증/권한, 운영 배포는 이번 변경으로 해결되지 않는다.

## 다음 실측 전환 시점

1. 실제 입력 파일의 원본/정제 해시, Run 범위, 관계 및 Lab 승인 재확인.
2. 개인용 격리 DB에 기존 결과가 있는지 조회하고 중복 ID·충돌 정책 확정.
3. 실측 Event 7건을 입력한 뒤 Detection 3건과 Incident 후보 1건을 저장, Reason 2건과 Incident 소속 Event 6건 재조회.
4. Sidecar의 별도 저장 계약이 정해지면 변형 검출과 접근 권한 테스트 추가.
5. API/React 화면 확인은 별도 단계로 기록.

CI 성공 여부는 GitHub Actions 실행 로그 및 PR 댓글에 기록하고, 단순히 테스트 코드가 존재한다는 이유로 성공 처리하지 않는다.
