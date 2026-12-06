# Development Log — YYYY-MM-DD

> 이 문서는 공통 템플릿이다. 새 기록을 만들 때 복사하고 안내 문구를 실제 내용으로 교체한다. 확인되지 않은 내용은 사실처럼 기재하지 않는다.

## 1. General Information

| Field | Value |
| --- | --- |
| Date | YYYY-MM-DD |
| Author | 지정된 작성자 표기 (예: L_kkkxn) |
| Work Area | Telemetry / Lab · Backend / Data · Detection / Correlation · Frontend / Visualization · Shared 중 하나 |
| Task | 작업명 및 식별자(있는 경우) |
| Status | Completed / In Progress / Blocked |
| Related Issue | 링크 또는 N/A |
| Related PR / Commit | 링크 또는 N/A |

## 2. Objective

이번 작업의 목적, 필요한 이유, 완료 조건을 간결하고 구체적으로 작성한다.

## 3. Work Performed

실제로 수행한 작업을 실행 순서 또는 기능 단위로 작성한다.

- 수행한 작업:
- 주요 설정·명령·입력값(보안상 공개 가능한 범위):
- 관련 기술 문서 및 코드 위치:

변경 이유와 실제 핵심 코드(경로·함수명·의미), 필요한 수식/불변 조건을 기술한다. 단순 작업에 억지로 코드나 수식을 추가하지 않는다. 장문의 명령어·설정 파일은 기능별 기술 문서 또는 `docs/technical/YYYY-MM-DD/`에 두고 이 문서에서는 링크로 연결한다. 같은 날짜·작성자의 관련 작업은 기존 기록에 통합하며 PR마다 새 로그를 만들지 않는다.

## 4. Verification & Results

무엇을 어떤 방법으로 확인했으며, 결과는 무엇인지 분리하여 작성한다. 실제 실행 환경, 정확한 커밋, 입력/출력, 종료 코드 및 수치가 있는 경우 기록하고 결과가 의미하는 범위를 설명한다. 예상값을 실측값으로 기재하지 않는다.

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 검증 항목 | 검증 방법 또는 결과물 경로 | Passed / Failed / Not Tested |

검증하지 않은 항목에는 `Not Tested`를 사용한다. 단순히 프로그램을 실행했다는 사실만으로 정상 동작을 단정하지 않는다.

## 5. Deliverables

- 생성/수정한 파일: `[경로](상대경로)`
- 데이터셋 / 테스트 결과 / 문서:
- PR / Commit (없다면 `N/A`):

## 6. Issues & Limitations

- Issue: 발생한 문제, 관찰한 현상 또는 `특이사항 없음`
- Resolution: 해결 방법 또는 `미해결`
- Limitation: 현재 범위에서 검증하지 못한 내용, 남은 제약 사항

## 7. Next Steps & Dependencies

- 다음 작업:
- 다른 담당 영역에 필요한 전달 사항:
- 선행 조건 또는 차단 요인(없으면 `없음`):

## 8. References

- 프로젝트 내부 문서, 설계 문서, 실험 시나리오, 공식 참고자료 등

---

기록을 완료한 뒤 [`docs/progress/README.md`](README.md)의 Index에도 날짜·영역·작업자·상태를 반영하고 Log 열에는 `[View log]` 링크 하나만 둔다. 날짜별 하위 디렉터리에 복사한 기록이라면 Index 링크는 `../README.md`를 사용한다.
