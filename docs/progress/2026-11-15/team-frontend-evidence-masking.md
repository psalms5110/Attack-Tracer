# Development Log — 2026-11-15 / Frontend Evidence Display Masking

## 기본 정보

| Field | Value |
| --- | --- |
| Date | 2026-11-15 (KST) |
| Work Area | Frontend / Visualization |
| Author | L_kkkxn |
| Frontend 담당 | nagyeong-lee |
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

---

## 표시 계층 마스킹의 실제 경로와 재현 (2026-11-16 보강)

### 데이터 형태별 방어 순서

`frontend/src/utils/maskSensitive.js`는 다음 두 흐름을 구별한다.

1. 입력이 Object/Array면 Key 이름을 검사하고 중첩 요소에 재귀적으로 마스킹을 적용한다.
2. 입력이 `"{...}"` 또는 `"[...]"`처럼 JSON으로 직렬화된 문자열이면 파싱 후 위 규칙을 적용하고 JSON 문자열로 다시 만든다.
3. 일반 텍스트는 `token=value` 등의 Key/Value 패턴과 `Authorization:`, `Cookie:`, `Set-Cookie:` HTTP Header를 가린다.

**Backend가 먼저 정제해야 하며, Frontend 처리는 2차 방어일 뿐이다.** 출처 불명의 자유 텍스트에서 모든 개인정보를 식별한다고 주장하지 않는다.

### 화면별 최소 변경과 위험

| 표시 위치 | 적용 대상 | 보존한 기존 구현 |
| --- | --- | --- |
| `EventTable.jsx` | HTTP URL 문자와 Hover Tooltip | 기존 테이블 레이아웃·행 구성 |
| `EvidencePanel.jsx` | HTTP URL·Raw Locator·Source Fields | 기존 Evidence 패널 구성 |
| `EvidencePanel.jsx` | Detection Reason·Matched Fields | 기존 설명·표시 UI |
| `maskSensitive.js` | JSON 문자열·객체·URL 쿼리·Header | 기존 Mask API 이름 |

**툴팁 역시 DOM에 문자열로 남는다.** 화면 텍스트만 가리고 `title` 속성에 민감값을 남기면 효과가 없으므로 둘 모두 같은 정제값을 사용한다.

### 로컬 재현 및 합성 예시

```bash
cd ~/Projects/2026-fall-semester-capstone/frontend
npm ci
node --test src/utils/maskSensitive.test.js
npm run lint
npm run build
```

합성 입력이 `{"headers":{"Authorization":"EXAMPLE_ONLY"}}`인 경우 서버의 실제 인증 헤더가 아니라 시험 데이터이며, 출력에서는 해당 Key의 값이 `[REDACTED]`여야 한다. `/?token=EXAMPLE_ONLY&id=1` 역시 토큰 값만 가리고 `id=1`은 유지해야 한다. 테스트는 중첩 객체, JSON 배열, 입력 객체 비변경성, 정상 HTTP 문자열의 유지도 점검한다.

### 남아 있는 보안 범위

본 수정은 저장된 원본을 정제하거나 접근권한을 부여하지 않는다. Browser JS, DevTools Network, 서버 로그에 이미 전달된 민감자료는 화면 마스킹만으로 보호되지 않는다. 실제 Evidence API와의 연동, 인가, 서버 응답 정제, 개인정보 정책은 별도 검증 대상이다. 작업 당시 신규 5건을 포함한 Frontend 총 9건의 단위 테스트 통과는 실 서버 침해 여부에 관한 검증 결과가 아니다.
