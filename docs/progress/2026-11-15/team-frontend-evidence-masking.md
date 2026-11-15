# Development Log — 2026-11-15 / Frontend Evidence Display Masking

## 기본 정보

| Field | Value |
| --- | --- |
| Date | 2026-11-15 (KST) |
| Work Area | Frontend / Visualization, Team-lead QA support |
| Contributor | L_kkkxn (팀장 지원), 기존 Frontend 담당: nagyeong-lee |
| Status | Completed — CI verified; end-to-end and complete security review pending |
| PR | [#48](https://github.com/psalms5110/2026-fall-semester-capstone/pull/48) |
| CI | [GitHub Actions #43712529648](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43712529648) |

## 문제 분석

기존 Frontend `maskSensitive()`는 객체의 민감 Key와 `token=value` 문자열을 일부 처리했지만, 실제 EVE처럼 직렬화된 JSON 문자열 안의 `"token": "value"` 쌍은 키 기반 마스킹이 적용되지 않을 수 있었다. Event 목록의 HTTP URL 및 Hover Tooltip, Evidence 상세 URL·Reason·Source Fields·Matched Fields에서도 표시 단계에 추가 마스킹이 없었다.

이는 **Frontend 표시 방어의 결함**이다. 실제 서버의 민감정보 유출 사건이나 운영 API의 결함이 발견됐다는 의미는 아니다. Backend에서 응답을 정제하는 정책이 우선한다.

## 작업

- `frontend/src/utils/maskSensitive.js`: 직렬화된 JSON 객체/배열을 파싱 후 중첩 Key를 재귀적으로 마스킹. 일반 평문 Key/Value 및 Authorization·Cookie 헤더도 가림.
- `frontend/src/utils/maskSensitive.test.js`: JSON 문자열, 배열, HTTP Query, Header, 중첩 필드, 입력 불변성과 일반 문자열 유지 관련 신규 테스트 5개.
- `frontend/src/components/EventTable.jsx`: HTTP URL 표시 및 Tooltip 마스킹.
- `frontend/src/components/EvidencePanel.jsx`: 원본 Event, HTTP URL, Source Fields, Detection Reason/Matched Fields 및 Raw Reference 표시의 보조 마스킹.
- `frontend/README.md`: Frontend 마스킹의 기능과 한계 명시.

## 검증 결과

| Check | Result |
| --- | --- |
| Frontend Node tests | 9 passed (신규 5개 포함) |
| Frontend lint / Vite build | Passed |
| Backend API/Parser/Normalizer/Ingestion | 33 passed (warning 1) |
| GitGuardian Security Checks | Passed |
| 실제 서버 API 응답 / 브라우저 E2E | Not verified |

## 한계 / 다음 단계

- 마스킹은 알려진 민감 Key 이름과 일부 문자열 패턴을 처리하는 **표시 보조 수단**일 뿐, 비밀정보 식별·데이터 접근권한·서버 응답 정제·감사 로그를 보장하지 않는다.
- 새 화면/데이터 계약이 연동될 때 실제 Evidence API의 `redacted_raw_event` 자료가 UI에 어떻게 매핑되는지 확인해야 한다. 현재 Dashboard는 Mock만 사용한다.
- 누락된 Key, 비정형 자유 텍스트, 내부 인프라 관련 비공개 정보는 별도 운영 정책이 필요하다.
- 팀원 기존 구현이나 Draft 브랜치 및 Backend/Lab 실제 환경은 변경하지 않았다.
- 전체 55%, Frontend 40% 추정치는 표시 보안 강화만으로 즉시 올리지 않는다.
