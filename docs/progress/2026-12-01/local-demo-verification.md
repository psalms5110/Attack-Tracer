# Development Log — 2026-12-01

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-01 |
| Author | nagyeong-lee |
| Work Area | Frontend / Visualization |
| Task | Phase 11-1 Local Demo UI 검증 (v0.7 Frontend P0) |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | 검증 기준 `develop/v0.7` @ `073aa2be02d4c93b4e4d513916e403417e66adec` |

## 2. Objective

`develop/v0.7`의 Docker 로컬 데모(합성 데이터)에서 Frontend Local API 모드가 기대한 값과 흐름대로 동작하는지 확인한다. Phase 12에서 개선할 사용성 문제도 함께 수집한다.

## 3. Work Performed

- Windows에 Docker Desktop을 설치했다 (WSL 활성화 후 재설치).
- 기존 작업 폴더와 분리된 새 폴더에 `develop/v0.7`을 clone했다.
- `demo/README.md` 절차에 따라 데모를 실행했다.
  - `docker compose -f demo/compose.yaml config --quiet`
  - `docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180`
  - `docker compose -f demo/compose.yaml ps`
- `http://127.0.0.1:18080/?source=local`에서 화면별로 체크리스트를 확인했다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 실행 환경 | Windows, Docker 29.10.1, SHA `073aa2b` | Passed |
| 컨테이너 상태 | `compose ps`: db, api, web 모두 healthy, web은 `127.0.0.1:18080`에만 바인딩 | Passed |
| 데이터 모드 표시 | 헤더 `Local API (read-only)`, 페이지 배지 | Passed |
| Dashboard 합계 | Events 8 / Detections 5 / Incident Records 1 | Passed |
| Recent Incident | Candidate 배지, `8 events · 5 detections · 4 reasons`, Confidence Not scored | Passed |
| Log Source 분포 | Suricata 6 (75.0%) / Nginx 1 (12.5%) / auditd 1 (12.5%), 합계 8 | Passed |
| Rule 분포 | Dashboard `Detection Rule Distribution`: DET-001 1 / DET-002 2 / DET-003 1 / DET-004 1 / Other 0 (합계 5), Detections Rule 필터 개수와 일치 | Passed |
| Severity 분포 | Dashboard `Detection Severity Distribution`: Low 5 (100.0%), 그 외 0 | Passed |
| DET-002 필터 | `Showing 1–2 of 2 detections` | Passed |
| Incident 상세 | Correlation Reasons (4), Detections (5), Events 8, Timeline 8 | Passed |
| Attack Path | 9 Nodes / 11 Edges (Observed 실선 8, Inferred 점선 3), 번호·타입 별칭 표시 | Passed |
| Incident → Event 이동 | Events 목록 / Timeline의 이벤트 링크 | Passed |
| Evidence | Evidence Metadata 표시, Full Evidence 차단 | Passed |
| 모드 유지 | 링크, 새로고침, 뒤로가기 후 `?source=local` 유지 | Passed |
| Reason → Event 링크 | Correlation Reasons 항목 아래 `↳ event` 링크 | 화면에 표시되지 않음 (확인 필요) |

## 5. Deliverables

- 생성 파일: 이 검증 기록
- 코드 변경: 없음 (검증만 수행)

## 6. Issues & Limitations

Phase 12 개선 후보 (이번에는 수정하지 않음):

1. Attack Path: 아래쪽 노드(5, 6)가 그래프 영역 하단에서 잘린다.
2. Attack Path: 중앙 노드(3, 5, 6) 사이 간선 교차가 많아 읽기 어렵다.
3. Attack Path: 그래프가 왼쪽에 몰려 있어 박스 너비를 다 쓰지 못한다.
4. Dashboard Recent Incidents: 시간 범위가 `–` 뒤에서 줄바꿈된다.
5. Log Source: `Suricata` / `Nginx` / `auditd` 대소문자 표기가 섞여 있다 (auditd는 원래 소문자 표기).
6. Log Source: Nginx 행에만 배경이 진하게 표시된다 (hover 여부 확인 필요).
7. Detections 표: 가로 스크롤바가 흰색이라 다크 테마와 맞지 않고, 표가 컨테이너보다 넓다.
8. Detections 표: Type 값("Web Attack Attempt")이 세 줄로 줄바꿈된다.
9. Dashboard Attack Path Preview: 그래프 영역 안에 세로·가로 스크롤바(흰색)가 생기고 일부 노드가 잘린다. 미리보기는 영역에 맞춰 전체가 보이는 편이 좋다.

- Limitation: 합성 데이터로만 검증했다. 실제 AWS 로그 검증(Phase 11-2)은 아직 하지 않았다.
- Limitation: 해상도별, 키보드 조작, 오류·빈 상태·Retry 동작은 이번 범위에서 따로 확인하지 않았다 (Not Tested).

## 7. Next Steps & Dependencies

- 다음 작업: 위 목록을 Phase 12에서 개선하고 before/after 스크린샷을 남긴다.
- 전달 사항: Reason → Event 링크가 보이지 않는 원인(데이터에 이벤트 ID가 없는지, 통합 과정에서 바뀌었는지)을 팀장과 확인한다.
- 선행 조건: Phase 11-2는 팀장의 실제 로그 검증이 끝난 뒤 진행한다.

## 8. References

- `demo/README.md`, `demo/compose.yaml`
- `docs/frontend/ui-naming.md`, `docs/frontend/screen-flow.md`

---

기록을 완료한 뒤 [`docs/progress/README.md`](../README.md)의 Index에도 반영한다.