# Scenario B v0.5 — 설치 및 실행 재현 가이드

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

> 2026-12-07 최종 기능 통합: main `439b98b`에 #183 병합 완료. 현재 합성 실행은 [사용자 가이드](user-guide-v07.md) 및 [Local Demo](../../demo/README.md), 정확한 검증 근거와 한계는 [최종 상태](project-status-2026-12-07.md)를 따른다. 아래 #159 기준 환경 및 명령은 2026-11-28 당시의 재현 기록이다. 합성 검증은 실제 동일 Run의 검증이 아니다.


2026-11-28 KST · Phase 07-I · 팀 검토용

검증된 기준: [PR #159](https://github.com/psalms5110/2026-fall-semester-capstone/pull/159), `113b4389719fd15e7976d8b82191d0123e8fe7bd`. main에 아직 병합하지 않았다. 정확한 head의 CI 3종 / 6 jobs 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194739) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194901) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915). 이 문서는 당시 통합 후보의 사용법을 기록하며 각 모듈 README의 날짜가 표시된 이전 기록을 대체하거나 삭제하지 않는다. 새 가이드 작성자가 로컬/Codespaces/Windows에서 명령을 재실행한 결과는 아니다.

> 2026-11-30 후속 후보: #176까지의 통합 CI 3종 성공. 독립 합성 DB/API/Frontend 실행은 신규 [Local Demo](../../demo/README.md) 가이드를 사용한다. 아래 #159 실행 기준은 역사적 검증 기록이며, 기존 CI seed guard는 변경하지 않는다. 신규 Compose CI 및 개인 PC 결과는 별도 확인한다.

## 1. 실행 목적에 따른 선택

| 목적 | 필요 환경 | DB / AWS | 검증 범위 |
| --- | --- | --- | --- |
| A. 화면 미리보기 | Node 24 / npm / browser | 불필요 | Mock 기반 Dashboard, 목록·상세 화면 |
| B. 코드 및 계약 테스트 | Linux/WSL, Python 3.11, Node 24 | 불필요 | 단위·계약·ingestion, Frontend test/lint/build |
| C. 전체 합성 통합 검증 | 기존 GitHub Actions | CI 전용 PG16; AWS 불필요 | 동일 합성 RAW/Mapping → DB → API → Chromium |
| D. 실제 Run 분석 및 시연 | 승인된 Lab, 원본·독립 review/labels, 별도 승인 DB | 필요 | 실제 수집, 관계 근거 및 정량 정확도 |

A/B는 Lab 접근이 없어도 가능하다. C의 seed는 CI 전용이며 로컬에서 guard를 해제하거나 GITHUB_ACTIONS 값을 위조하여 실행하지 않는다. D는 [Field runbook](../evaluation/scenario-b-field-runbook.md)과 [팀 인수 보고서](../evaluation/scenario-b-consolidated-validation-20261128.md)를 따르며 현장 승인 전 진행하지 않는다.

## 2. 검증된 도구 및 의존성

| 항목 | CI에서 확인된 값 | 관리 방식 |
| --- | --- | --- |
| Runner / architecture | Ubuntu 24.04 / x86_64 | Workflow 선언 및 성능 결과 |
| Python | 3.11.18 | CI selects 3.11 |
| Node / npm | 24.22.3 / 11.19.1 | CI selects 24 |
| React / React Router | 19.3.1 / 7.18.6 | package-lock.json v3 |
| Vite / Tailwind plugin / oxlint | 8.3.4 / 4.3.3 / 1.88.0 | package-lock.json |
| SQLAlchemy / Psycopg | 2.1.9 / 3.3.9 | requirements 범위 설치 결과 |
| FastAPI / Uvicorn / HTTPX | 0.165.0 / 0.54.0 / 0.29.0 | requirements 범위 설치 결과 |
| pytest / jsonschema | 9.2.0 / 4.26.0 | 검증용 설치 결과 |
| PostgreSQL | 16.16 | CI postgres:16-alpine; 실제 성능 job version |
| Playwright / Chromium | 1.56.1 / 141.0.7390.37 | browser job 전용 설치 |

Frontend는 lockfile blob `7d8141c40d6a7d2357d87fc858246ce1332d1a0c`의 `npm ci`를 사용한다. Python requirements는 범위 지정이므로 위 수치는 실제 CI 설치 관측값이지 완전한 lockfile이나 앞으로 설치될 버전의 보장이 아니다. 패키지 버전 변경, OS 차이, 공급망 및 설치 오류 발생 시 기록 후 검토한다. 팀 승인 없이 요구사항을 pin/upgrade하지 않는다.

## 3. 준비 및 정확한 코드 기준

개인/승인된 개발 환경에서만 새 작업 공간을 만든다. private repo 읽기 권한이 필요하다. 기존 팀원 작업 트리를 강제 초기화하지 않는다. 인증정보를 명령이나 문서에 넣지 않는다. 아래는 새 디렉터리에만 실행한다.

```bash
git clone --branch release/scenario-b-v05-final-review-20261128 --single-branch https://github.com/psalms5110/2026-fall-semester-capstone.git capstone-review
cd capstone-review
git checkout --detach 113b4389719fd15e7976d8b82191d0123e8fe7bd
git rev-parse HEAD
git status --short
```

출력이 지정 SHA와 같고 작업 트리가 clean인지 확인한다. 이후 branch가 갱신될 수 있으므로 SHA를 고정한다. 피시방 등 공유 PC에서는 로컬 clone, 토큰, DB 비밀값, 실제 로그 복사를 피하고 허용된 private Codespaces의 Sample 화면만 사용한다.

## 4. A — Frontend 화면 미리보기

Node 24와 npm이 준비된 승인된 환경에서 실행한다. 실제 DB 설정이나 Python 설치가 필요하지 않다. Bash/PowerShell 모두 다음 명령을 사용한다.

```bash
node --version
npm --version
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

브라우저에서 http://127.0.0.1:5173/ 로 접속. Codespaces에서는 해당 branch로 생성하고 터미널에서 SHA를 확인한 후 실행한다. Ports의 5173을 Private으로 유지하고 Open in Browser를 사용한다. 호스트/포워딩 문제로 접속되지 않으면 실제 오류를 확인하고 허용 호스트를 전부 해제하거나 public 포트를 만들지 않는다. 사용 후 Ctrl+C, Codespaces stop, 공유 PC 로그아웃. 사용량 한도 및 비용을 확인한다.

| 화면 | Sample 모드 | Local API 모드 |
| --- | --- | --- |
| Dashboard | 요약 카드/Recent/Relationships = Mock | 별도 Load local results 패널만 실제 목록 |
| Events | Sample 목록·상세 | Load local API, 필터/페이지·Local 상세 |
| Detections | Sample 목록·상세 | Dashboard 별도 Local 요약; 상세 페이지는 Sample |
| Incidents | Sample 목록·Overview | Local 상세·Timeline·Attack Path (DB/API 필요) |
| Evidence | Sample 마스킹 | Local Event metadata-only |
| Attack Path | Sample 탭에 미구현 안내가 나올 수 있음 | Local Incident에서 저장 그래프, 확대/축소/선택/목록 |

Mock 화면의 수치나 내용은 실측 결과가 아니다. API 없이 Local 버튼을 누르면 오류가 나오는 것이 정상이며 Sample로 조용히 대체하지 않는다. Dashboard의 전면 실데이터 집계/추가 차트는 담당자 별도 검토 중인 범위로 남긴다. 그래프를 보려면 C의 브라우저 검증 또는 D의 승인된 DB/API가 필요하다. 기본 Sample 화면에 실제 그래프가 있다고 보장하지 않는다.

## 5. B — 데이터베이스 없는 회귀 검증

Linux/WSL Bash와 Python 3.11을 기준으로 한다. Python/Node 설치 자체는 환경 관리자 또는 개인 개발 환경의 기존 도구를 사용한다. 프로젝트 루트의 새로운 전용 venv에서 실행한다. 실제 DB 비밀값을 상속하지 않는 별도 shell에서 진행한다.

```bash
python3.11 --version
python3.11 -m venv .venv
. .venv/bin/activate
unset DB_USER DB_PASSWORD DB_HOST DB_PORT DB_NAME EVIDENCE_READ_TOKEN
unset RUN_EPHEMERAL_PG_API_TESTS RUN_CI_PERFORMANCE_BENCHMARK
export RUN_POSTGRES_TESTS=0
python -m pip install -r backend/requirements.txt -r detection-correlation/requirements-dev.txt pytest
python -m pip check
```

패키지 설치 실패 또는 의존성 충돌 시 중단. 기존 운영 Python 또는 전역 패키지를 변경하지 않는다. 다음은 기존 CI의 검증 명령과 동일한 경로를 사용한다.

```bash
python -m compileall -q detection-correlation/detection_engine detection-correlation/tests
PYTHONPATH=backend:detection-correlation python -m unittest discover -s detection-correlation/tests -v
PYTHONPATH=backend python -m unittest discover -s backend/tests -p test_incident_repository.py -v
PYTHONPATH=backend python -m unittest discover -s backend/tests -p test_result_repository.py -v
python docs/specs/scripts/validate_contracts.py
PYTHONPATH=backend python -m pytest -q \
  backend/tests/test_api.py \
  backend/tests/test_parsers.py \
  backend/tests/test_normalizers.py \
  backend/tests/test_ingestion_pipeline.py \
  backend/tests/test_ingestion_cli.py
```

Frontend 검증은 프로젝트 루트에서:

```bash
cd frontend
npm ci
npm test
npm run lint
npm run build
```

기대값은 CI 기준이며 로컬 결과는 따로 기록한다. #159 Detection 608 tests + Repository validation 11 + 8 tests; Backend API/ingestion 64 passed, 1 warning; Frontend 68 tests passed, 0 failed, lint 3 warnings / 0 errors, build success. Lint의 synchronous setState in effect 경고 3건(LocalResultsApiPreview 2, EventsApiPreview 1)은 알려진 잔여 검토 항목이다. 이번에는 담당자 코드 수정 없이 기록한다. npm/Actions deprecation warning도 성공과 구분한다. 이 절차만으로 PG 및 실제 브라우저 통합이 검증되는 것은 아니다.

## 6. C — 전체 합성 통합 검증 (기존 CI)

[정확한 #159 전체 workflow](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915). 기존 CI가 실제 disposable PostgreSQL을 만들고 schema/seed 및 loopback API·Vite를 시작한 후 Chromium에서 Event pagination, Local 결과, generated Recon-Web graph, full Scenario B, RAW CLI, mapping same-process/direct-child를 검증했다. 기존 CI의 database/performance/Chromium 세 job이 각각 성공했다. 새로운 비용을 발생시키는 재실행은 팀이 필요할 때만 결정한다.

- [DB/API job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915/job/140601530742)
- [Performance job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915/job/140601531206)
- [Chromium job](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915/job/140601822436)

CI의 DB 이름/계정/환경변수 guard 및 empty schema 정책은 운영용 설치 방법이 아니다. seed_ci_* 및 benchmark_ci_*를 일반 로컬 DB에서 실행하지 않는다. CI runner는 종료되므로 해당 주소를 방문하여 웹사이트를 볼 수 없으며, 현재 공개 시연 서버나 브라우저 스크린샷 artifact는 제공되지 않는다.

## 7. D — 승인된 별도 DB와 API 연동

Backend 담당자가 승인된 격리 DB와 스키마 상태, migration/backup/restore, DB 권한, 실제 목적지를 확인하고 승인된 데이터 적재 절차를 수행한 경우에만 적용한다. DB_HOST가 loopback이어도 터널을 통해 다른 DB일 수 있으므로 실제 목적지를 따로 확인한다. 환경 변수 DB_USER/DB_PASSWORD/DB_HOST/DB_PORT/DB_NAME은 비공개 방식으로 전달한다. 새 DB를 만들거나 팀 DB를 수정하는 자동 명령은 이 가이드에 포함하지 않는다. `metadata.create_all()`로 기존 DB를 migration하지 않는다.

프로젝트 루트 및 기존 venv에서 별도 terminal로:

```bash
PYTHONPATH=backend python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

다른 terminal에서 A의 Frontend 실행. Vite의 /api proxy는 같은 개발 환경 127.0.0.1:8000을 대상으로 한다. API의 /openapi.json 응답만으로 DB 연결 성공을 판단하지 않는다(Repository는 실제 조회 시 lazy 생성). 승인된 DB가 준비된 후 다음 GET으로 조회를 확인한다.

```bash
curl -f 'http://127.0.0.1:8000/api/v1/events?limit=1&offset=0'
```

결과는 승인 환경에서만 비공개 확인한다. 전체 Evidence에 대한 임시 token 설정은 기본 미사용으로 유지한다. 읽기 전용 preview의 모든 API가 사용자 인증으로 보호되는 것이 아니므로 public port/운영 배포 금지. 실제 전체 Scenario B 결과는 Field runbook에 따라 독립 증거/검토/labels가 있을 때만 생성 및 적재한다.

## 8. 문제 대응 및 최종 인수

| 증상 | 우선 확인 |
| --- | --- |
| npm ci / engine 불일치 | Node 24, lockfile과 정확한 SHA; 임의 npm install/lock 변경 금지 |
| 5173/8000 사용 중 | 기존 서비스 확인, 임의 kill 금지; Vite proxy 및 포트 동시 검토 |
| Sample만 표시 | 정상 기본 모드; 승인된 DB/API가 없으면 Local 모드 실행하지 않음 |
| API 404/500/연결 오류 | 정확한 ID, API/DB 상태 및 계약; Mock으로 대체하지 않음 |
| PostgreSQL schema 불일치 | 승인된 migration/restore 계획, 담당자 확인 |
| Evidence 401/503 | 임시 gate 정상 거부일 수 있음; token 노출/guard 우회 금지 |
| CI와 로컬 차이 | OS, exact SHA, runtime, 설치 패키지, command, exit code, 경고 기록 |

인수 기록: 실행자 / UTC / OS / exact SHA / Node·Python 버전 / 설치 성공 여부 / 테스트·빌드 결과 / Sample 또는 Local 구분 / DB·실험 승인 여부 / 미검증 항목. 실제 실행 결과가 없는 항목은 미확인으로 유지한다. 새로운 PC/Windows/Codespaces 및 독립 재현은 아직 확인하지 않았다. Main 병합, production auth/RBAC/TLS, 실제 Lab 검증은 별도.


## 9. 발표 시연 연결 (Phase 07-J)

[최종 시연 실행서](../evaluation/scenario-b-demo-runbook.md)에서 A/B/C/D의 발표 흐름, no-DB 최소 회귀, Local 클릭 경로, 성공/중단 조건을 확인한다. CI seed guard는 변경하지 않는다. 실제 시연 DB 및 리허설은 별도 승인 후 진행하며 기존 #159 CI를 live 시연 성공으로 간주하지 않는다.
