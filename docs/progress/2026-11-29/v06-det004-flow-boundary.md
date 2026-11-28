# v0.6 Phase 05 — DET-004 Flow ID 및 식별자 경계

2026-11-29 KST · Detection / review candidate

## 기준

#167 `6ed53591b42aa78090bfbf829ed9b1f2104825cc`, main `be537793b1a0eabf87d0d38d667503fb5fb75ff3` 대비 ahead 86 / behind 0. 이전 두 workflow 성공 및 616 + 11 + 8 tests OK, DET-003 신규 3개 회귀 통과 확인. [Phase 04](v06-det003-identity-text.md).

## 검토 및 변경

- DET-004의 Flow ID는 기존에 양의 int 또는 ASCII 십진 문자열이면 상한 없이 수용했다. 독립 Socket–Flow 검증은 process_socket_mapping._uint의 양의 uint64 범위를 요구한다. 탐지 단계에서도 1~2^64-1을 요구한다. int 및 기존 십진 문자열(선행 0 포함)은 유지한다. 문자열은 선행 0을 제거한 임시 비교값의 길이/사전순으로 범위를 검사하여 큰 문자열의 int 변환을 피한다. Event 원본을 변경하지 않는다.
- DET-003의 검증된 문자열 함수를 identity_text.valid_identity_text로 추출하고 두 모듈의 기존 _text 이름을 alias로 유지한다. DET-004의 잘못된 설정 및 matching Event ID는 ValueError, 잘못된 locator는 no-match로 처리한다. NUL/고립 surrogate 제외, 정상 Unicode 및 내부 공백 보존. DET-003의 정책은 바꾸지 않는다.
- IP canonicalization, 기존 방향/주소 제외 조건, TCP/UDP, 포트 1~65535, rule version 및 정상 Detection ID/출력은 유지한다. DET-004 자체는 Event별 탐지이며 동일 Flow 중복을 제거하지 않는다. 기존 Host–Outbound의 선행 0 정규화 및 중복 차단을 변경하지 않는다. 실제 원본 증거 및 독립 review는 별도이다.

## 회귀 및 제한

신규 합성 메서드 3개: uint64 최솟값/최댓값 및 초과·긴 십진 문자열·선행 0·비ASCII, 잘못된 문자열 설정/참조, 정상 Unicode 및 포트 경계. 기존 DET-003 테스트와 Host–Outbound 중복 Flow 테스트 유지. 새 정확한 head CI와 독립 로컬 실행 미확인. DET-001의 Flow ID 정책 통일은 별도 계약/기존 차등 fixture 검토 대상으로 남긴다. 실제 정확도 개선이나 데이터 오염을 관측했다는 주장은 아니다.

Kali/AWS 접근, 실제 Run, 공용 DB, 배포, main 병합, 기존 PR 변경 없음. 
