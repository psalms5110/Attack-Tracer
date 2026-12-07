# v0.7 사용자 가이드 — 침해사고 로그 분석 및 공격 추적 플랫폼

> Historical record — 작성 당시의 개발·검증 근거다. 현재 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

2026-12-07 KST / main 기능 통합 #183 `439b98b`. #194·#183 각각 CI 5/5 통과 및 최종 Kali Local Demo 실행자 확인. [최종 검증 현황](project-status-2026-12-07.md).

## 1. 무엇을 사용할 수 있는가

플랫폼은 Web/Network/Host 로그를 공통 Event로 정규화하고 규칙 기반 Detection 및 근거에 따른 Correlation을 통해 Incident 후보를 구성한다. UI는 저장된 분석 결과를 조회하고 관련 Event와 근거를 추적하는 읽기 전용 화면이다. 실시간 관제, 공격 성공 확정, 자동 차단, 사용자별 운영 인증·인가를 제공하는 완성형 SIEM이 아니다.

| 데이터 모드 | 의미 | 주의 |
| --- | --- | --- |
| Sample | 화면 내 예제(Mock) | 실제 수집·분석 또는 DB 결과가 아님 |
| Local API | FastAPI와 저장된 DB 결과 조회 | 데이터 종류는 실행 환경에 따라 달라짐 |
| 독립 Compose | Local API + 격리 PostgreSQL의 합성 fixture | 실제 서버/공격/독립 Ground Truth가 아님 |
| 실제 Field Run | 별도 승인·검토·저장된 동일 Run | 현재 완전한 실제 결과 미확보 |

Local API라는 표시만으로 실측 데이터라고 판단하지 않는다. Sample로 자동 대체하는 동작은 없으며, 상세에서 모드 전환 시 ID가 다르므로 해당 목록으로 이동한다.

## 2. 독립 합성 환경 실행

필수: Git, 개인 PC Docker Engine + Compose v2 또는 Docker Desktop(Linux containers), 저장소 접근 권한, 이미지 다운로드 인터넷. Windows/macOS/Linux 사용을 고려했으나 모든 OS에서 수동 검증한 것은 아니다. Python/Node/별도 PostgreSQL 설치, AWS/Tailscale 또는 팀 DB 비밀값은 이 경로에 필요하지 않다.

[Local Demo 원본 실행 가이드](../../demo/README.md)를 우선한다. 아래는 최종 main을 사용하는 별도 clone 예시다. 기존 작업 폴더를 초기화하지 않는다.

```bash
git clone --branch main https://github.com/psalms5110/2026-fall-semester-capstone.git capstone-review-demo
cd capstone-review-demo
git rev-parse HEAD
git status --short
docker context show
docker compose version
docker compose -f demo/compose.yaml config --quiet
docker compose -f demo/compose.yaml ps -a
```

HEAD가 팀 승인 SHA인지 직접 확인한다. Docker context가 개인 PC 로컬 엔진인지, 기존 capstone-local-demo 스택 및 18080 포트 충돌이 없는지 확인한 후 다음을 실행한다. 기존 스택의 소유자가 불명확하면 중단한다. 원격 Docker context/공유 PC/공개 서버는 사용하지 않는다.

```bash
docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180
docker compose -f demo/compose.yaml ps
```

db/api/web이 healthy인 상태에서 브라우저 [Local Dashboard](http://127.0.0.1:18080/?source=local)를 연다. 상단 Data Mode: Local API (read-only)를 확인한다. 실제 DB/API의 host 포트는 게시되지 않으며 웹만 loopback 18080에 게시한다.

## 3. 화면별 사용 방법

| 화면 | 주요 동작 | 결과의 해석 |
| --- | --- | --- |
| Dashboard | Analysis Pipeline 단계, Recent 항목, Log Source / Rule / Severity 분포 선택 | 저장된 레코드 집계, 실시간 공격 수 아님 |
| Events | Source type, from/to, source IP 조건 적용 및 Reset; Previous/Next | 정규화된 관측 단위, 원본 전체 아님 |
| Detections | Rule / Severity filter, Clear filters, 목록에서 상세 선택 | 규칙 일치, 공격 성공 판정 아님 |
| Incidents | Severity / Status filter, Clear filters, 상세 선택 | Candidate 등 저장 상태; 미산정 Confidence 가능 |
| Incident Detail | Overview / Timeline / Attack Path 전환 | 관련 Event, Detection 및 Reason의 정확한 참조 확인 |
| Event Detail | Event summary, 허용된 관측 설명, Load evidence metadata | 원본 존재/정제 상태 등의 metadata; 원문 접근 아님 |

왼쪽 아이콘 레일에 마우스를 올리거나 Tab으로 접근하면 메뉴명이 표시된다. 목록 필터 변경 시 첫 페이지로 이동한다. Local 상세 링크는 URL의 source=local을 유지한다. 오류 또는 잘못된 필터를 수정하지 않고 전체 자료를 정상 조회한 것으로 해석하지 않는다.

### 3.1 분석 경로 예시

Local Dashboard → DET-002 분포 선택 → 필터된 Detection 목록 → Detection 상세 → Related Event → Event 상세. Rule/Version/Severity/Assessment와 관련 Event를 확인한다.

Incident 목록 → Candidate → Overview → Correlation Reasons의 개별 Event 링크 → Event 상세 → 브라우저 뒤로가기 → Timeline → Attack Path. Timeline의 관측 시각과 정렬은 응답 기준이다. 그래프의 원형 배치는 시간 순서가 아니다.

### 3.2 Attack Path

Observed는 관측 근거가 참조된 관계, Inferred는 분석에서 추론된 관계다. 방향 화살표는 저장된 관계를 나타내며 인과관계나 공격 성공을 확정하지 않는다. Node/Edge를 선택하거나 키보드로 포커스 후 Enter/Space를 사용한다. 그래프 선택 상세의 Event 링크로 이동하고 Zoom in / Zoom out / Reset graph를 활용한다. 60 Nodes 또는 120 Edges를 초과하면 그래프 대신 관계 목록을 유지한다. 목록의 참조 ID가 모두 클릭 가능한 링크라는 의미는 아니다. 임의 원문 라벨을 복원하지 않는다.

### 3.3 Evidence와 해석

Load evidence metadata 버튼으로 metadata-only 조회를 요청한다. Raw reference exists는 원본 참조의 존재에 대한 정보이지 원본의 진위·전체 수집·공격 성공을 보장하지 않는다. Full Evidence는 독립 Compose에서 토큰이 설정되지 않아 API가 503으로 차단된다. 토큰 설정/공개 포트 변경으로 우회하지 않는다. Severity는 위험도, Confidence는 별개 신뢰 표시이며 Not scored는 수치가 산정되지 않았다는 뜻이다.

## 4. 합성 시연의 기대 결과

| 확인 항목 | Compose fixture 기대값 |
| --- | --- |
| Events / Detections / Incidents | 8 / 5 / 1 |
| DET-001 / 002 / 003 / 004 | 1 / 2 / 1 / 1 |
| DET-002 필터 | 2건 |
| Incident | Candidate, 4 Reasons, 8 Events, 5 Detections |
| Timeline | 8 Events |
| Attack Path | 9 Nodes / 11 Edges |

다른 RAW/mapping fixture 또는 실제 Run에는 이 수치를 적용하지 않는다. [실제 CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47130493059)는 Compose 및 Chromium 자동 검증이다. 리허설 결과는 별도 기록한다.

## 5. 오류 대응과 종료

| 증상 | 확인 / 대응 |
| --- | --- |
| Docker 실행 실패 | Docker 엔진/로컬 context, compose version, config 및 포트 확인 |
| 시작 후 unhealthy | 본인 스택의 ps 및 logs --tail 40 확인, 공유 DB/다른 컨테이너 수정 금지 |
| Local API Unavailable | db/api/web 건강 상태, URL과 모드 확인; Try again 사용 |
| 빈 목록 | 조건 및 데이터 존재 확인; Sample 대체 또는 임의 데이터 생성 금지 |
| Invalid filters / references | Clear filters 또는 담당자에게 오류 재현 조건 전달; 불일치 결과는 중단 |
| Attack Path 없음/초과 | 저장 여부와 관계 목록 확인; 없는 연결 생성 금지 |
| Evidence 접근 차단 | 독립 합성 환경의 의도된 경계; 권한 우회 금지 |

```bash
docker compose -f demo/compose.yaml logs --tail 40
```

로그는 비공개로 확인하고 공유할 때 민감한 값을 제외한다. 자신이 시작한 독립 스택임을 확인하고 종료한다.

```bash
docker compose -f demo/compose.yaml down
```

DB tmpfs의 합성 데이터는 종료 시 사라지고 이미지 캐시는 남는다. 다른 프로젝트의 컨테이너/볼륨, 소스, 팀 DB는 삭제하지 않는다. 재실행 시 전체 스택 down/up을 사용하며 seed guard를 변경하지 않는다.

## 6. 실제 데이터 분석은 별도 경로

이 가이드는 수집 명령, 실제 공격 실행, DB insert 또는 승인 절차를 대체하지 않는다. [현장 실행서](../evaluation/scenario-b-field-runbook.md), [RAW 인수 체크표](../evaluation/v07-lab-sensor-intake-checksheet.md)와 [역할 지침](../roles/v07-followup/README.md)을 따른다. 동일 Run의 원본 및 독립 증거가 부족하면 partial/inconclusive로 유지한다. 실제 성능/정확도와 전체 현장 실행은 합성 CI로 확정하지 않는다.
