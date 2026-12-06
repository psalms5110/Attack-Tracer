# Attack Tracer — Local Demo (독립 합성 시연 환경)

## 목적 및 범위

개인 PC에서 AWS, Tailscale, SSH, 팀 PostgreSQL 비밀번호 없이 현재 통합 후보를 실행한다. 실제 DB에 합성 데이터를 넣지 않는다. Python/Node는 이미지 내부에 설치된다. Docker Engine + Compose v2 (Linux containers) 또는 Docker Desktop이 필요하다. Windows/macOS/Linux에서 사용할 수 있도록 구성했지만 각 OS 실사용 검증은 별도다. 로컬 개인 PC 전용; 공유 PC, 공개 서버, 원격 Docker context에 실행하지 않는다.

## 실행

Attack-Tracer의 main을 새로 clone하여 실행한다. 2026-12-07 원본 기능 통합 기준 `439b98b`는 [과거 검증 기록](../docs/project-status-2026-12-07.md)에 보존되어 있으며 정제된 저장소의 SHA와 다르다. 기존 작업 트리는 변경하지 않는다.

Git과 Docker Desktop(Windows/macOS, Linux containers 모드) 또는 Docker Engine + Compose v2(Linux)를 설치하고 Docker를 시작한다. 저장소가 비공개 상태인 경우 접근 권한이 있는 본인 계정으로 인증한다. 비밀번호나 토큰을 명령어 또는 저장소에 기록하지 않는다.

```bash
git clone --branch main https://github.com/psalms5110/Attack-Tracer.git attack-tracer
cd attack-tracer
git rev-parse HEAD
docker context show
docker compose version
docker compose -f demo/compose.yaml config --quiet
```

위 명령의 SHA와 Docker context를 먼저 확인한 뒤 실행한다. config 오류, 기존 동일 프로젝트, 포트 충돌이 있으면 중단하고 담당자와 협의한다.

```bash
docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180
docker compose -f demo/compose.yaml ps
```

Docker context가 개인 PC의 로컬 엔진임을 먼저 확인한다. 프로젝트 이름 capstone-local-demo는 고정이므로 한 PC에서 한 스택만 실행한다. 기존 같은 이름의 스택이 있거나 18080 포트가 사용 중이면 임의 종료하지 말고 소유자를 확인한다. 이미지 다운로드 및 빌드에는 인터넷이 필요하다. 정상 준비 후 브라우저에서 http://127.0.0.1:18080/?source=local 접속. Sample로 전환할 수도 있다. Local은 같은 origin의 실제 FastAPI/PostgreSQL 조회이지만 데이터와 검토 근거 자체는 합성이다.

## 시연 순서

2026-12-07 최종 통합 이후 [최종 검증 현황](../docs/project-status-2026-12-07.md)과 [사용자 가이드](../USER_GUIDE.md)를 따른다. 실제 단일 Run 자료가 없어도 합성 시연은 가능하며 실제 공격 검증으로 표현하지 않는다.

1. Dashboard의 Events 8, Detections 5, Incidents 1 및 Rule 분포 1/2/1/1을 확인한다.
2. DET-002 분포를 선택하여 필터된 2개 Detection으로 이동하고 상세 및 관련 Event를 확인한다.
3. Incidents에서 candidate를 열어 4 Reasons, 8 Events, 5 Detections, Timeline, Attack Path(9 Nodes, 11 Edges)를 확인한다. 관계는 관측/추론으로 구분한다.
4. Event 상세에서 HTTP method/status 또는 관측 유형을 확인하고 Evidence Metadata를 명시적으로 조회한다. Full Evidence는 미설정 token으로 차단된다.

기대 수치는 기존 ScenarioBRunnerTests의 합성 normalized Event 및 fabricated review를 통해 실제 탐지·상관분석·원자적 저장·readback을 수행한 결과의 계약이다. 이번 환경은 RAW 수집·실제 Witness·실측 정확도·운영 인가의 검증이 아니다.

## 종료 및 재실행

```bash
docker compose -f demo/compose.yaml down
```

DB의 PGDATA는 tmpfs이므로 컨테이너 종료 시 모든 합성 레코드가 사라진다. 소스·팀 DB·기존 Docker 볼륨은 삭제하지 않는다. 이미지 캐시는 남는다. API만 다시 시작하면 기존 schema가 존재하여 초기화가 거부될 수 있으므로 전체 스택을 down한 후 up한다. 기존 CI seed guard를 변경하거나 GITHUB_ACTIONS를 위조하지 않는다. 오류 시 `docker compose -f demo/compose.yaml logs --tail 40`으로 확인하고 새 스택으로 재시도한다.

## 격리

DB 및 API에는 host port를 게시하지 않고 웹만 127.0.0.1:18080에 게시한다. Docker 네트워크 data는 internal, API만 DB 네트워크에 연결한다. 실제 DB 환경 변수나 host 파일/소켓을 컨테이너에 전달하지 않는다. 고정 DB 비밀번호는 임시 합성 환경 전용이며 실제 비밀값으로 재사용하지 않는다. 웹 UI/API에는 사용자별 인증이 없으므로 LAN/public 포트로 변경하지 않는다. 최신 Docker Engine을 사용하고 방화벽 정책과 실제 port binding을 확인한다. Docker build는 태그 기반이므로 완전한 이미지 digest 고정은 아니다.

## 검증

새 Compose 전용 GitHub Actions에서 이미지 빌드, 실제 포트 노출 검사, 합성 DB/API 및 Chromium 화면·필터·그래프·새로고침·Evidence gate를 검사하도록 구성했다. 신규 exact-head CI 결과는 PR에서 확인한다. #181 exact head에서 네 CI가 통과했고 Kali 개인 PC에서 db/api/web healthy 및 주요 UI 8/8 표시가 작업자 보고로 확인됐다. 차트 수치·필터·참조 수동 검증과 다른 OS는 별도다. 최종 #194 및 #183 각각 CI 5/5 성공, main 병합 및 동일 소스 트리 확인. 최종 Kali 리허설의 기대 결과는 실행자 보고로 확인했다.

## 담당자별 개발 브랜치

기준 Demo 확인 후 [팀 작업 요청서](../docs/roles/v07-team-handoff-20261130.md)의 본인 브랜치로 이동한다. 작업 트리가 깨끗하고 기존 Demo 스택을 정상 종료했는지 먼저 확인한다. 기존 작업 디렉터리나 다른 프로젝트의 Docker 리소스는 삭제하지 않는다. 코드 변경 후 같은 Compose 명령으로 재빌드하여 확인한다.
