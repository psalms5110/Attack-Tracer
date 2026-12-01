# Development Log — 2026-12-01

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-01 |
| Author | nagyeong-lee |
| Work Area | Frontend / Visualization |
| Task | Phase 12 사용성 개선 (v0.7 Frontend P1) |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | `work/v07-frontend` 커밋 (아래 5절), PR `work/v07-frontend → develop/v0.7` 작성 예정 |

## 2. Objective

Phase 11-1 Docker 로컬 데모 검증([기록](phase11-local-demo-verification.md))에서 찾은 사용성 문제를 고치고, Dashboard를 분석 흐름이 한눈에 보이도록 개선한다.

완료 조건:

- 검증 기록 6절의 개선 후보를 해결하거나 해결하지 않는 이유를 남긴다.
- 기존 표시 규칙(없는 값을 만들지 않음, Observed/Inferred·Severity 색 의미, Local 오류 시 Mock 대체 금지)을 유지한다.
- 팀 E2E가 확인하는 testid·문구(`local-total-*`, `Zoom in`/`125%`/`100%`, `Reset graph`, 링크 이름)를 바꾸지 않는다.

## 3. Work Performed

| 영역 | 변경 | 관련 파일 |
| --- | --- | --- |
| Sidebar | 고정 사이드바 → 아이콘 레일. 평소 아이콘만, 마우스 올림·Tab 시 본문 위로 펼침. 펼친 패널은 불투명 배경 | `components/Layout.jsx`, `Sidebar.jsx`, `Header.jsx` |
| 아이콘 | `@phosphor-icons/react` 추가. Dashboard `Gauge`, Incidents `Siren`, Detections `ShieldWarning`, Events `Scroll` (duotone, 글자색 따름) | `package.json`, `package-lock.json` |
| Attack Path 그래프 | 100% 줌 = 상자에 맞춤(스크롤 없음), 확대 시에만 스크롤. 원 위 자리 배정으로 선 교차 감소(번호는 ID 순서 유지, 24노드 이하, 결정적) | `components/AttackPathGraph.jsx`, `utils/attackPathLayout.js`, `utils/attackPathSeats.test.js` |
| 표 | 긴 ID는 CSS로만 줄이고 툴팁·실제 글자는 전체 유지, Incident/Detection 표 최소 너비 축소, Type·Rule 한 줄 | `LocalIncidentList.jsx`, `LocalDetectionList.jsx`, `EventTable.jsx` |
| 스타일 | 어두운 스크롤바(`color-scheme: dark`), 본문과 함께 스크롤되는 배경 그라데이션(짙은 검푸른색 → 남색 → 청록), 하늘색 네온 유리 테두리 | `index.css`, `Layout.jsx` |
| Dashboard | 요약 카드 3개 → Analysis Pipeline(`Events → Detections → Incidents`). 칩·비율 막대는 저장된 데이터로 센 값만 표시 | `AnalysisPipeline.jsx`, `DashboardContent.jsx`, `LocalDashboard.jsx` |
| Local Incident 상태별 수 | Incident 통계 API가 없으므로 Incidents 목록 API 상태 필터 `total`(`limit=1`)로 조회. 하나라도 실패하면 칩 전체 숨김 | `utils/incidentStatusCounts.js` |
| Log Source 표기 | 분류(Network/Web/Host) 먼저, 저장된 `source_type` 값을 그대로 함께 표시. 링크 이름(접근성·E2E)은 유지 | `LogSourceChart.jsx` |
| 문서 | ui-naming 8장·12.1~12.3, screen-flow 이동 규칙, wireframes Layout·Dashboard·Component 구조, frontend README | `docs/frontend/*.md`, `frontend/README.md` |

Phase 11-1 개선 후보 처리:

| # | 항목 | 결과 |
| --- | --- | --- |
| 1~3 | Attack Path 노드 잘림, 선 교차, 빈 공간 | 해결 (상자 맞춤, 합성 데이터 교차 6 → 0) |
| 4 | Recent Incidents 시간 범위 줄바꿈 | 해결 (레이아웃 폭 증가로 한 줄 표시) |
| 5 | Log Source 이름 대소문자 | 해결 (분류 + 저장값 표기) |
| 6 | Nginx 행 배경 | 버그 아님 (마우스 올림 효과) |
| 7 | 흰 가로 스크롤바, 표 넓이 | 해결 (어두운 스크롤바, 최소 너비 축소) |
| 8 | Type 세 줄 줄바꿈 | 해결 |
| 9 | Path Preview 내부 스크롤·노드 잘림 | 해결 (1~3과 같은 변경) |

검토 후 적용하지 않은 것:

- 레퍼런스식 증감률·추세선·점수: 계약에 없는 값이며 Dashboard는 실시간이 아니므로 제외.
- 카드 아이콘 워터마크: 형태를 알아보기 어려워 제거.
- Detection Rule 차트 막대 색 구분: 한 지표(건수)를 길이로 읽는 차트이므로 단색 유지 (팀 컴포넌트 변경 없음).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Lint | `npm --prefix frontend run lint` | Passed (오류 0, 기존 set-state-in-effect 경고 3건) |
| 단위 테스트 | `npm --prefix frontend test` (신규 `attackPathSeats.test.js` 3건 포함) | Passed |
| 교차 감소 | 합성 Incident(9 Node / 11 Edge) 기준 계산 및 화면 확인 | Passed (교차 6 → 0, Edge 11개·Observed 8·Inferred 3 유지) |
| Sample Dashboard | `npm run dev` 화면 확인 | Passed |
| Local Dashboard | Docker 로컬 데모 `?source=local` 화면 확인 | Passed (Events 8 = Network 6/Web 1/Host 1, Detections 5 = DET-001 1/002 2/003 1/004 1, Incident Records 1 = Candidate 1) |
| Attack Path (상세·미리보기) | Docker 로컬 데모 화면 확인 | Passed (스크롤 없이 전체 표시, 노드 잘림 없음) |
| 아이콘 레일 | 마우스 올림 펼침, 메뉴 이동 후 `?source=local` 유지 | Passed |
| E2E testid·문구 보존 | `frontend/e2e/*.mjs`에서 사이드바 메뉴 클릭·`local-total`·줌 문구 사용 여부 확인 | Passed (코드 확인. 사이드바 메뉴 클릭 테스트 없음) |
| Chromium E2E 실행 | — | Not Tested |
| 신규 CI | — | Not Tested |
| 해상도별·키보드 전체 확인, Loading/Error 상태 화면 | — | Not Tested (Error 상태는 코드로만 확인) |

## 5. Deliverables

- 커밋 (`work/v07-frontend`):
  - `feat: replace sidebar with hover-expand icon rail`
  - `feat: fit attack path graph to its frame and reduce edge crossings`
  - `fix: clip long IDs in tables and use dark scrollbars`
  - `style: add scrolling background gradient and neon glass edges`
  - `feat: show sample dashboard summary as analysis pipeline`
  - `feat: show local dashboard totals as analysis pipeline`
  - `fix: show log source category first with stored source type`
  - `docs: update frontend docs for phase 12 usability changes`
- 신규 파일: `frontend/src/components/AnalysisPipeline.jsx`, `frontend/src/utils/incidentStatusCounts.js`, `frontend/src/utils/attackPathSeats.test.js`
- 신규 의존성: `@phosphor-icons/react`

## 6. Issues & Limitations

- Issue: 사이드바 커밋 중 표·그래프 변경이 섞여 커밋됨.
- Resolution: 푸시 전 `git reset --soft`로 풀고 영역별 커밋으로 다시 나눔.
- Issue: Docker 데모가 이전 컨테이너로 떠서 변경이 보이지 않음.
- Resolution: `down` 후 `up --build --force-recreate`, 브라우저 강력 새로고침.
- Limitation: 아이콘 레일은 마우스·키보드 기준이다. 터치 기기에서는 펼쳐지지 않으며 아이콘 탭으로 이동만 가능하다.
- Limitation: Local Incident 상태별 수는 상태 개수만큼 `limit=1` 요청을 추가로 보낸다. 통계 API가 생기면 교체 대상이다.
- Limitation: 교차 감소 배치는 노드 24개 이하에서만 적용한다. 실데이터 규모의 그래프는 미확인이다.
- Limitation: 합성 데이터로만 확인했다. Chromium E2E와 신규 CI는 아직 실행하지 않았다.

## 7. Next Steps & Dependencies

- 다음 작업: PR `work/v07-frontend → develop/v0.7` 작성, CI 결과 확인.
- 다른 담당 영역에 필요한 전달 사항:
  - Correlation Reason 아래 Event 링크가 Local에서 보이지 않는 원인 확인 (Phase 11-1 기록).
  - Incident 상태·Severity 통계 API 필요 여부 (Backend 협의).
  - Local 자유 텍스트(title, reason 등) 표시 범위 합의.
- 선행 조건: Phase 11-2(실데이터 재검증)는 팀장 실데이터 검증 완료 후.

## 8. References

- [Phase 11-1 검증 기록](phase11-local-demo-verification.md)
- `docs/frontend/ui-naming.md` 8장, 12.1~12.3장
- `docs/frontend/screen-flow.md`, `docs/frontend/wireframes.md`, `frontend/README.md`

---

기록을 완료한 뒤 [`docs/progress/README.md`](../README.md)의 Index에도 반영한다.