# Development Log — 2026-11-28 v0.6 Phase 03: DET-002 입력 경계 안정화

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | v0.6 Phase 03: DET-002 입력 경계 안정화 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #166](https://github.com/psalms5110/2026-fall-semester-capstone/pull/166) · [`499a5a5`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/499a5a5ef829bd00ab3a7e1018d18a3072187b59) |
| Base | `integration/scenario-b-v06-main-sync-20261128` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

DET-002 독립 배치에서 비정상 자료형과 URL 파서의 원문 변형으로 발생할 수 있는 분석 오류를 줄인다.

## 3. Work Performed

비문자열 source_type을 제외하고 요청 대상 원문의 ASCII 제어문자/공백을 먼저 검사한다. 정상 퍼센트 인코딩, 1회 디코딩, Detection ID와 출력 비노출 정책은 유지한다.

2026-11-28 KST · Detection / 검토 후보

### 기준 및 기존 검증

#165 `1b9366cc1eae9717deb5a7196544e08263818034` 기준. main `be537793b1a0eabf87d0d38d667503fb5fb75ff3` 대비 ahead 84 / behind 0 (조회 시). #165의 세 workflow 모두 성공. [Detection job log](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939948/job/141012490696)에서 610 + 11 + 8 tests OK 및 신규 DET-001 locator 회귀 통과 확인. [Phase 02 기록](v06-main-sync-det001-traceability.md).

### 문제 및 변경

- DET-002 source_type set membership은 JSON 배열·객체에 TypeError를 발생시켜 독립 CLI/배치 처리를 중단시킬 수 있다. 문자열 여부를 먼저 검사해 지원하지 않는 자료형을 후보에서 제외한다. 전체 reviewed-run schema 검증은 그대로 유지한다.
- Python urlsplit은 탭·CR·LF 등을 제거하고 버전에 따라 선행 제어문자/공백도 제거한다. 원문에 없던 정확한 경로가 파서의 문자 제거로 만들어져도 기존 규칙이 일치할 수 있었다. 원문 요청 대상에 ASCII 0x00–0x20 또는 0x7F가 있으면 후보에서 제외한다. 정상적인 HTTP 요청 대상의 퍼센트 인코딩은 변경하지 않는다. 이는 malformed Common Event의 보수적 처리이지 일반 URL 정규화나 공격 판정 개선 수치가 아니다.
- 기존 경로, GET, id, 한 번 디코딩 정책, 중복 파라미터 정책, Detection ID/version, confidence, severity 및 출력 구조 유지. 이전에 수용한 malformed 입력의 결과는 달라질 수 있다. 정상 Event의 결과는 유지하는 것이 목표이다.
- 독립 DET-002의 raw_ref 검증 통일은 후속 검토로 남긴다. 기존 Handoff/Incident 테스트에 부분 Event fixture가 있어 계약 변경과 fixture 영향을 별도 확인해야 한다. 상위 reviewed-run은 이미 traceability 검증을 수행한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 46156365526](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46156365526) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46156365554](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46156365554) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

Detection job 141013792022: 613 + 11 + 8 tests OK; 신규 3개 통과.

### 회귀

3개 신규 합성 메서드: 비문자열 source_type 7가지와 다음 정상 Event 처리, ASCII 제어문자/공백 7종 × 3 위치, 퍼센트 인코딩된 공백 보존 및 출력 비노출. 실제 실행 결과가 아니라 신규 CI에 제출할 검증 조건이다. 기존 정상·음성·BASE-001·통합 테스트도 유지한다. 새로운 정확한 head의 CI 및 독립 로컬 실행은 미확인.

실제 공격 판정/정확도 개선, Witness 수집, AWS/Kali 접근, 공용 DB, main 병합 및 팀 승인 없음. 기존 PR은 변경하지 않는다.

### 2026-11-29 후속 CI 확인

#166 `499a5a5ef829bd00ab3a7e1018d18a3072187b59`의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46156365526) 및 [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46156365554) completed/success. Detection job 141013792022 로그에서 613 + 11 + 8 tests OK 및 추가한 3개 테스트 모두 ok 확인. 별도 Quality 실행은 관측되지 않았다. 실제 평가 및 팀 승인 상태는 변경하지 않는다.

### 재현 방법 (저장소 루트, 개발 의존성 설치 후)

```bash
PYTHONPATH=backend:detection-correlation python -m unittest discover -s detection-correlation/tests -p 'test_det002.py' -v
```

이 명령은 재현 안내이며 이번 문서 정리에서 로컬 실행하지 않았다.

## 5. Deliverables

- [`detection-correlation/detection_engine/rules.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/499a5a5ef829bd00ab3a7e1018d18a3072187b59/detection-correlation/detection_engine/rules.py)
- [`detection-correlation/tests/test_det002.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/499a5a5ef829bd00ab3a7e1018d18a3072187b59/detection-correlation/tests/test_det002.py)
- [PR #166 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/166/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

일반 SQLi 분류기가 아니며 독립 raw_ref 검증은 별도다.

## 7. Next Steps & Dependencies

기존 부분 Event fixture와 원본 참조 계약을 검토한다.

## 8. References

- [PR #166 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/166)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/499a5a5ef829bd00ab3a7e1018d18a3072187b59)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/v06-det002-input-boundary.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
