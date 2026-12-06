# Development Log — 2026-11-29

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-29 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | DET-003/004 식별자 및 Flow ID 입력 경계 안정화 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [#167](https://github.com/psalms5110/2026-fall-semester-capstone/pull/167) · [#168](https://github.com/psalms5110/2026-fall-semester-capstone/pull/168) |

> 동일 날짜의 관련 작업을 통합한 개발 기록이다. PR별 상세 구현, 실행 명령, 검증 시점 및 정확한 head는 아래 연결된 원본 기록에서 확인할 수 있다. 다른 작성자의 기록은 합치지 않는다.

## 2. Objective

서비스 식별자·원본 참조와 Flow ID의 유효 범위를 명확히 하여 잘못된 입력의 분석 결과 편입을 방지한다.

## 3. Work Performed

### 3.1. DET-003/004 안정화

- v0.6 Phase 04 — DET-003 서비스 계정·원본 참조의 NUL/UTF-8 검증, UID 경계 회귀 3개 (#167; [상세 기록](../../technical/2026-11-29/v06-det003-identity-text.md))
- v0.6 Phase 05 — DET-004 uint64 Flow ID 경계, DET-003/004 식별자 검증 공통화 및 회귀 3개 (#168; [상세 기록](../../technical/2026-11-29/v06-det004-flow-boundary.md))

### 3.2. Flow ID 입력 계약

후속 Socket–Flow 검증이 양의 uint64를 요구하는데 DET-004가 그보다 큰 정수나 십진 문자열을 허용하면, 앞 단계에서 생성된 Detection을 뒤 단계가 정상적으로 연결할 수 없다. 유효 범위를 1 ≤ Flow ID ≤ 2^64−1(18,446,744,073,709,551,615)로 일치시켰다. ASCII 십진 문자열은 선행 0을 비교에만 제거하고 길이와 사전순 비교로 상한을 검사하므로 지나치게 긴 문자열을 int로 변환할 필요가 없다. 원본 Event의 표현, Rule version, 기존 유효 Detection ID는 유지한다.

공통 문자열 검증은 NUL·고립 surrogate를 거부하고 유효한 Unicode를 유지한다. #168의 회귀 3개는 경계값 및 초과, 긴 문자열과 선행 0, 비ASCII, 잘못된 참조 및 정상 Unicode를 포함한다. Detection 619개 및 Backend 계약 11+8개 OK. [DET-004 상세 구현·재현 명령](../../technical/2026-11-29/v06-det004-flow-boundary.md). 실제 Flow 소유권 또는 악성 여부를 새로 입증한 변경은 아니다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| DET-003 식별자·원본 참조 검증 | PR #167의 Detection 및 격리 PG/API/Chromium CI | Passed |
| DET-004 uint64 Flow ID 및 공통 검증 | PR #168의 Detection 및 격리 PG/API/Chromium CI; Detection 619건 | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

개별 검증의 정확한 커밋·CI 링크·실패 및 수정 이력은 3절의 상세 기록에 남아 있다. 이번 통합 기록 작성 과정에서 테스트를 재실행하지 않았다.

## 5. Deliverables

- DET-003/004 입력 경계 검증 및 합성 회귀

구현 파일·재현 명령과 정확한 변경 범위는 3절의 상세 기록 및 1절의 PR을 참조한다.

## 6. Issues & Limitations

#168 기능 후보의 합성 CI 범위이며 실제 전체 Scenario B, 독립 평가 및 팀 승인은 별도다. 이후 Kali 현장 점검은 별도 작업 기록으로 작성한다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-29)
- [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
