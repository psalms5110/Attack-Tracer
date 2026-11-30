# Development Log — 2026-11-29 v0.6 Phase 05: DET-004 Flow ID·식별자 경계

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-29 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | v0.6 Phase 05: DET-004 Flow ID·식별자 경계 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #168](https://github.com/psalms5110/2026-fall-semester-capstone/pull/168) · [`f5c1fc9`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248) |
| Base | `fix/v06-det003-identity-text-20261129` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

DET-004가 후속 Socket–Flow 검증에서 사용할 수 없는 Flow ID를 인정하지 않도록 입력 범위를 일치시킨다.

### 기준

#167 `6ed53591b42aa78090bfbf829ed9b1f2104825cc`, main `be537793b1a0eabf87d0d38d667503fb5fb75ff3` 대비 ahead 86 / behind 0. 이전 두 workflow 성공 및 616 + 11 + 8 tests OK, DET-003 신규 3개 회귀 통과 확인. [Phase 04](v06-det003-identity-text.md).

## 3. Work Performed

양의 uint64 범위를 정수 및 ASCII 십진 문자열에 적용한다. 선행 0은 비교에만 제거하고 무제한 정수 변환을 피한다. DET-003의 문자열 검증을 공통 모듈로 추출해 NUL과 고립 surrogate를 거부한다.

### 검토 및 변경

- DET-004의 Flow ID는 기존에 양의 int 또는 ASCII 십진 문자열이면 상한 없이 수용했다. 독립 Socket–Flow 검증은 process_socket_mapping._uint의 양의 uint64 범위를 요구한다. 탐지 단계에서도 1~2^64-1을 요구한다. int 및 기존 십진 문자열(선행 0 포함)은 유지한다. 문자열은 선행 0을 제거한 임시 비교값의 길이/사전순으로 범위를 검사하여 큰 문자열의 int 변환을 피한다. Event 원본을 변경하지 않는다.
- DET-003의 검증된 문자열 함수를 identity_text.valid_identity_text로 추출하고 두 모듈의 기존 _text 이름을 alias로 유지한다. DET-004의 잘못된 설정 및 matching Event ID는 ValueError, 잘못된 locator는 no-match로 처리한다. NUL/고립 surrogate 제외, 정상 Unicode 및 내부 공백 보존. DET-003의 정책은 바꾸지 않는다.
- IP canonicalization, 기존 방향/주소 제외 조건, TCP/UDP, 포트 1~65535, rule version 및 정상 Detection ID/출력은 유지한다. DET-004 자체는 Event별 탐지이며 동일 Flow 중복을 제거하지 않는다. 기존 Host–Outbound의 선행 0 정규화 및 중복 차단을 변경하지 않는다. 실제 원본 증거 및 독립 review는 별도이다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 46162627630](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46162627630) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46162627657](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46162627657) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

Detection job [141033138220](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46162627630/job/141033138220): 619 + 11 + 8 tests OK; 신규 회귀 3개 통과.

### 회귀 및 제한

신규 합성 메서드 3개: uint64 최솟값/최댓값 및 초과·긴 십진 문자열·선행 0·비ASCII, 잘못된 문자열 설정/참조, 정상 Unicode 및 포트 경계. 기존 DET-003 테스트와 Host–Outbound 중복 Flow 테스트 유지. 해당 head CI는 4절에서 성공을 확인했으며 독립 로컬 실행은 별도로 수행하지 않았다. DET-001의 Flow ID 정책 통일은 별도 계약/기존 차등 fixture 검토 대상으로 남긴다. 실제 정확도 개선이나 데이터 오염을 관측했다는 주장은 아니다.

Kali/AWS 접근, 실제 Run, 공용 DB, 배포, main 병합, 기존 PR 변경 없음.

### 재현 방법 (저장소 루트, 개발 의존성 설치 후)

```bash
PYTHONPATH=backend:detection-correlation python -m unittest discover -s detection-correlation/tests -p 'test_outbound_det004.py' -v
```

이 명령은 재현 안내이며 이번 문서 정리에서 로컬 실행하지 않았다.

## 5. Deliverables

- [`detection-correlation/detection_engine/outbound.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/detection-correlation/detection_engine/outbound.py)
- [`detection-correlation/detection_engine/identity_text.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/detection-correlation/detection_engine/identity_text.py)
- [`detection-correlation/detection_engine/host.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/detection-correlation/detection_engine/host.py)
- [`detection-correlation/tests/test_outbound_det004.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/detection-correlation/tests/test_outbound_det004.py)
- [PR #168 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/168/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 Flow 소유권·통신 성공·악성 여부를 입증하지 않으며 DET-001의 Flow ID 계약은 별도다.

## 7. Next Steps & Dependencies

DET-001/002와 입력 계약을 대조하고 기존 Host–Outbound의 중복 Flow 차단을 보존한다.

## 8. References

- [PR #168 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/168)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-29/v06-det004-flow-boundary.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
