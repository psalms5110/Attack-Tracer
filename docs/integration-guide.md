# Attack Tracer — Integration Guide

독립 실행 환경에서 프로그램의 통합 동작을 확인하기 위한 가이드다. 화면별 사용법은 [User Guide](../USER_GUIDE.md), Compose 구성은 [Local Demo](../demo/README.md), 구현 및 검증 범위는 [Validation](validation.md)을 참고한다.

## 1. Setup

Git, Docker Engine + Compose v2 또는 Docker Desktop(Linux containers) 및 의존성 다운로드 인터넷이 필요하다. 독립 실행에는 AWS/Tailscale, 팀 DB, 별도 Python/Node 설치가 필요하지 않다. 모든 OS에서 수동 실행을 검증한 것은 아니다.

개인 PC의 로컬 Docker 엔진에서만 실행한다. 공유 PC, 공개 서버, 원격 Docker context에서는 실행하지 않는다. 기존 동일 스택 및 포트 18080의 충돌 여부를 확인한다.

```bash
git clone --branch main https://github.com/psalms5110/Attack-Tracer.git attack-tracer
cd attack-tracer
git rev-parse HEAD
docker context show
docker compose version
docker compose -f demo/compose.yaml config --quiet
docker compose -f demo/compose.yaml ps -a
```

기존 스택이 없고 로컬 context임을 확인한 후 실행한다.

```bash
docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180
docker compose -f demo/compose.yaml ps
```

db/api/web이 healthy이면 [Local Dashboard](http://127.0.0.1:18080/?source=local)를 열고 Local API (read-only) 모드를 확인한다. 웹만 loopback 18080에 게시되며 DB/API의 호스트 포트는 게시되지 않는다.

## 2. Integration check

| Stage | Expected result |
| --- | --- |
| Dashboard | Events 8 / Detections 5 / Incidents 1 |
| Detections | DET-001/002/003/004 = 1/2/1/1; DET-002 필터 2건 |
| Incident Detail | Candidate, 4 Reasons, 8 Events, 5 Detections |
| Timeline | 8 Events |
| Attack Path | 9 Nodes / 11 Edges; Observed와 Inferred 구분 |
| Evidence | Load evidence metadata; 미설정 Full Evidence 차단 |

Sample은 Mock 데이터, Local API는 DB 조회 결과다. 독립 Compose의 Local API도 합성 fixture이며 실제 공격 성공이나 인과관계를 증명하지 않는다.

## 3. Troubleshooting & shutdown

```bash
docker compose -f demo/compose.yaml ps
docker compose -f demo/compose.yaml logs --tail 40
```

Local API 오류는 스택 건강 상태·URL·모드를 확인한다. 데이터가 없다고 임의 생성하거나 Evidence 접근 제한을 우회하지 않는다. 공유 로그에서 민감정보를 제외한다. 자신이 시작한 스택만 종료한다.

```bash
docker compose -f demo/compose.yaml down
```

DB tmpfs의 합성 데이터는 종료 시 소멸한다. 다른 프로젝트의 컨테이너·볼륨은 삭제하지 않는다.

## 4. Development & validation

[Backend](../backend/README.md) · [Detection / Correlation](../detection-correlation/README.md) · [Frontend](../frontend/README.md) · [Specifications](specs/README.md) · [Field Runbook](evaluation/scenario-b-field-runbook.md). 실제 데이터 평가에는 승인된 격리 환경 및 독립 Ground Truth가 필요하다. 자동 검증은 [GitHub Actions](https://github.com/psalms5110/Attack-Tracer/actions)에서 해당 커밋 기준으로 확인한다.
