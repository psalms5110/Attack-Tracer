# Development Log — 2026-12-04

> 2026-12-05 KST에 기존 개발 기록·기술 문서·정확한 커밋/CI를 대조하여 소급 정리한 기록이다. 신규 실행이나 과거 시각의 직접 검증을 주장하지 않는다. GitHub 연동을 통한 AI 지원 작업과 운영자 보고를 구분한다.

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-04 KST |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | DET-002 및 교차 소스 Correlation 식별자 무결성 개선 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [PR #194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194), [b6888da](https://github.com/psalms5110/2026-fall-semester-capstone/commit/b6888dae9717d63f821a0046c614f15045b922a0) |

## 2. Objective

기존 HTTP 탐지/상관분석의 입력 식별자 일관성 결함을 보완하되 정상 입력의 계약과 판단 규칙은 유지한다.

## 3. Work Performed

- DET-002와 HTTP correlation의 Event/Detection/ref ID에 공통 UTF-8/NUL/trim 검증 적용.
- 교차 소스 Event ID 및 eligible Detection ID 중복 거부, 비객체 입력 오류 처리, 과대 정수 window 범위 검사 순서 수정.
- 정상 Unicode 및 기존 rule/version/hash/매칭·ambiguity 정책 유지. 신규 회귀 7개(DET-002 2, correlation 5).
- 별도 개발 사용자 가이드 유지; 발표 전용 자료는 사용자 범위 지정에 따라 제외. 실제 분석 결과나 평가값은 생성하지 않음.

### 3.1 공통 식별자 검증 구현

```python
def valid_identity_text(value):
    if (not isinstance(value, str) or not value.strip()
            or value != value.strip() or "\x00" in value):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True
```

[identity_text.py](../../../detection-correlation/detection_engine/identity_text.py)의 공통 검사다. 빈 문자열, 공백만 있는 문자열, 바깥 공백, NUL, UTF-8로 인코딩할 수 없는 고립 surrogate를 거부한다. 한글 등 유효한 Unicode는 허용한다. PostgreSQL text에 NUL을 저장할 수 없고, 원본 식별자를 자동 trim/replace하면 서로 다른 입력이 같은 참조로 합쳐질 수 있으므로 수정하지 않고 실패 처리한다. 개별 Detection ID와 Event ID의 중복 검사는 이 문자열 검증과 별개의 조건이다.

이 변경은 탐지 패턴, 후보 매칭 시간창, 탐지 점수를 조정하지 않는다. 신규 회귀는 기존 정상 계약을 보존하면서 잘못된 입력이 관계 생성 전에 거부되는지 확인한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| b6888da exact CI | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47144690978), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47144691014), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47144690996), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47144690942) | Passed |
| Detection test log | 782 test executions, 11 및 8 Backend contract tests | Passed |
| 실제 Scenario B | 별도 승인 및 실측 필요 | Not Tested |

## 5. Deliverables

- [rules.py](../../../detection-correlation/detection_engine/rules.py), [correlation.py](../../../detection-correlation/detection_engine/correlation.py), [identity_text.py](../../../detection-correlation/detection_engine/identity_text.py)
- [통합 검증 기록](../../evaluation/v07-integrated-validation.md), [개발 사용자 가이드](../../history/user-guide-v07.md)

## 6. Issues & Limitations

실제 탐지 성능/공격 성공/실측 검증이 아님. S1 커널 생산자나 실제 로그/DB에 변경 없음.

## 7. Next Steps & Dependencies

실제 Witness 검증 재개 및 Lab/Backend 지원 작업을 별도 날짜에 기록.

## 8. References

- [12월 3일 통합 기록](../2026-12-03/shared-witness-integration-validation.md)
- [12월 5일 후속 안정화](../2026-12-05/shared-lab-backend-stabilization.md)
- [Development Log Index](../README.md)
