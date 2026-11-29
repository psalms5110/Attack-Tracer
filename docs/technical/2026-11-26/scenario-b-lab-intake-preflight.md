# Development Log — 2026-11-26 RAW 자료 인수 읽기 전용 preflight

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Telemetry handoff |
| Task | RAW 자료 인수 읽기 전용 preflight |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #122](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122) · [`eea0b30`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/eea0b30ab3be5fb4b69583263196d6302753489d) |
| Base | `test/scenario-b-raw-browser-e2e-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

기존 review 및 Recon-Web preflight보다 앞선 비공개 RAW 자료 인수 경계를 마련한다.

실행 계약은 [RAW intake 기술 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-lab-intake-preflight.md)에 유지한다. 이 기록은 #122 도입 작업과 후속 변경의 구분을 위한 개발 이력이다.

## 3. Work Performed

POSIX private workspace, 고정된 세 RAW 파일, 서로 다른 source ID, UTC 범위 및 정규화/관측 구조 집계 검사를 수행하는 읽기 전용 도구와 여섯 합성 회귀를 추가했다.

- workspace/파일 권한, 심볼릭 링크 및 UTC/소스 경계 확인; stdout 집계만 출력하고 파일을 생성하지 않는다.
- 이후 #141에서 Flow interval과 capture-end가 추가되었으므로 최초 #122의 도입 기록과 현재 실행 계약을 구분한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45667329515](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329515) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45667329544](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329544) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #122 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).
- [RAW intake 기술 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-lab-intake-preflight.md).

## 6. Issues & Limitations

자동 자료 선택·review flag·labels·DB 쓰기를 수행하지 않는다. 현재 intake 문서는 후속 #141의 capture-end 변경을 포함한다.

## 7. Next Steps & Dependencies

실제 Lab 자료의 인수 준비를 점검하고 별도 검토로 연결한다.

## 8. References

- [PR #122 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/eea0b30ab3be5fb4b69583263196d6302753489d)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/evaluation/scenario-b-lab-intake-preflight.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

