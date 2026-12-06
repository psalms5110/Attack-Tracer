# Frontend 시연 가이드 (합성 데이터 Local Demo)

## 1. 목적과 범위

발표·검토에서 Frontend 필수 기능을 같은 순서로 보여주기 위한 가이드다. [v0.7 후속 지침](../roles/v07-followup/frontend-visualization.md) Phase 15의 시연 순서 산출물이다.

- 데이터: `demo/compose.yaml`의 **합성 데이터**만 사용한다. 실제 Lab Run 결과가 아니다.
- 실제 Scenario B 데이터(Phase 11-2)는 아직 검증 전이다. 실데이터 시연이 추가되면 이 가이드와 **별도 절**로 구분한다.
- 시연 중 합성 데이터를 실제 침해 결과처럼 설명하지 않는다.

## 2. 사전 준비

개인 PC에서만 실행한다. 포트를 LAN·공개로 바꾸지 않는다.

```powershell
docker compose -f demo/compose.yaml down
docker compose -f demo/compose.yaml up --build --force-recreate -d --wait --wait-timeout 180
docker compose -f demo/compose.yaml ps
```

- db / api / web 모두 `healthy`인지 확인한다.
- 브라우저 창을 최대화하고 `http://127.0.0.1:18080/?source=local`을 연다.
- 데모 API는 `stop` 후 `start`로 재시작되지 않는다 (seed 안전장치: "Demo schema is not empty"). 문제가 생기면 `down` 후 `up --build --force-recreate`로 다시 시작한다.

## 3. 시연 순서 (약 5~7분)

| # | 화면 | 동작 | 확인할 값 | 설명 포인트 |
| --- | --- | --- | --- | --- |
| 0 | Header | `Sample` ↔ `Local API` 전환 | `Data Mode: Local API (read-only)` | 합성 데이터로 DB·API·화면을 연결한 데모임을 먼저 밝힌다 |
| 1 | Dashboard | Analysis Pipeline 확인 | Events 8 → Detections 5 → Incident Records 1, 칩(Network 6 / Web 1 / Host 1, DET-001~004, Candidate 1) | 수집 → 룰 탐지 → 상관분석 흐름. Incident Records는 후보이며 확정 공격 수가 아니다 |
| 2 | Dashboard 차트 | Detection Rule Distribution에서 `DET-002` 선택 | 필터된 Detections 2건 | 차트에서 근거 목록으로 바로 이동한다 |
| 3 | Incident 상세 · Overview | Incidents → Incident 선택 | Correlation Reasons (4), Reason별 `↳ <event_id>` 링크 | 묶인 이유와 근거 Event. "Compromise is not established" 등 단정하지 않는 표현 |
| 4 | Timeline 탭 | 탭 선택 | 8개 항목, 서버 순서 | 순서만으로 인과관계를 말하지 않는다 |
| 5 | Attack Path 탭 | 노드 하나 선택 | 9 Nodes / 11 Edges, 실선 초록(Observed) 8 / 점선 보라(Inferred) 3 | 관측된 관계와 추론된 관계를 구분한다. 배치는 시간 순서나 인과 증명이 아니다 |
| 6 | Event 상세 · Evidence | Reason 링크로 Event 이동 → `Load evidence metadata` | Event matched / Source / Raw reference exists 등 메타데이터만, Full Evidence 없음 | 원본 로그는 서버 권한 없이 화면에 표시되지 않는다 |

## 4. 시연 중 주의

- 숫자·관계는 화면에 보이는 값만 설명한다. 증감률·위험 점수·실시간 상태를 말하지 않는다.
- `Candidate`, `Not scored`, `Inferred`를 확정·점수·사실로 바꿔 말하지 않는다.
- 오류 상황(`Unavailable` + `Try again`, Sample 대체 없음)은 시연에서 제외하고 [Phase 13·14 기록](../progress/2026-12-05/ui-stability-verification.md)의 확인 결과로 대신한다.

## 5. 화면 자료

- 위 순서 0~6의 화면을 한 장씩 보관한다. 합성 데이터이지만 주소창 외 개인 정보(다른 탭, 계정, 바탕화면)가 나오지 않게 자른다.
- 화면 자료는 Git에 올리지 않고 개인 보관한다. 공개 자료 사용은 팀 합의 후 결정한다.
- 변경 전 자료는 [Phase 11-1 기록](../progress/2026-12-01/local-demo-verification.md) 당시 화면을 사용한다.

## 6. 변경 이력

| 날짜 | 변경 | 작성 |
| --- | --- | --- |
| 2026-12-05 | 초안 (합성 데이터 Local Demo, 시연 순서 0~6) | Frontend |
