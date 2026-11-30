# Development Log — 2026-11-28 v0.6 Phase 02: main 동기화 및 DET-001 추적 가능성

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Shared Integration |
| Task | v0.6 Phase 02: main 동기화 및 DET-001 추적 가능성 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #165](https://github.com/psalms5110/2026-fall-semester-capstone/pull/165) · [`1b9366c`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/1b9366cc1eae9717deb5a7196544e08263818034) |
| Base | `main` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

#164의 Lab 재점검 기록을 최신 main에서 실제 merge하고 DET-001의 원본 참조 불일치를 해소한다.

## 3. Work Performed

두 부모 merge와 Lab blob 일치를 확인한다. 누락·비문자열·공백 locator는 Flow 집계에서 제외하고 정상 대체 Flow의 정확한 Event membership을 검사한다.

2026-11-28 KST · Detection / Shared Integration · 검토 후보

### 통합 기준 및 확인 결과

#163 `3e3086cee46b808e3d2f51c4dcca460550a7b755`와 #164가 병합된 main `be537793b1a0eabf87d0d38d667503fb5fb75ff3`의 실제 두 부모 merge `2dd954333899dd6a29effdf6587cc0ddbe837d7b`를 신규 브랜치에 생성했다. 이전 공통 기준 `75a3382`에서 main의 독립 변경은 Lab 문서 한 개였다. #163과 merge tree 비교 결과도 해당 문서 하나뿐이며, Lab blob `4cb1ffd0e37b346aadbcedc552d1f134d743dc1c`는 main과 동일하다. merge 직후 main 대비 ahead 83 / behind 0. #163 기능 파일은 이 merge에서 변경되지 않았다.

Lab 담당자의 EC2 재점검·계약/Preflight 결과는 [원본 기록](../../progress/2026-11-27/telemetry-lab-readiness-and-handoff.md)을 따른다. 실제 Witness 수집, UTC 구간 및 단일 Scenario B 실측은 여전히 대기 상태이다. #162 기능 head의 2 workflows / 4 jobs 성공 기록은 [중간 개발 보고서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-28.md)에 보존한다. 새 통합 head의 CI는 별도이다.

### DET-001 입력 경계 결함

Common Event schema v0.1.0은 raw_ref에 source_id와 record_locator를 요구한다. Recon-Web의 _traceable은 두 값의 비어 있지 않은 문자열을 검사한다. 기존 독립 detect_det001의 _flow_record는 source_id만 검사했기 때문에 다른 조건을 만족하는 Flow에 record_locator가 없어도 포트 집계에 참여할 수 있었다. 상위 reviewed-run 검증은 이미 이 입력을 거부하므로 전체 pipeline이 원본 없이 통과했다는 주장은 아니다.

record_locator가 누락·null·비문자열·빈 문자열·공백 문자열인 경우 해당 Flow를 집계하지 않도록 최소 변경한다. 정상 입력의 탐지 ID, 시간창, 포트 임계값, greedy 선택 및 성능 최적화는 변경하지 않는다. 잘못된 독립 입력에 한해 결과가 달라질 수 있다. 기존 Rule version과 schema를 유지하는 계약 보완으로 제안하며 실제 원본 확인이나 독립 검토를 대체하지 않는다.

### #165 CI 후속 확인

정확한 head `1b9366cc1eae9717deb5a7196544e08263818034`의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939948), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939954), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939963) 모두 completed/success. Detection job 141012490696의 로그에서 610 + 11 + 8 tests OK 및 `test_untraceable_flow_cannot_supply_fourth_port ... ok` 확인. 실제 Lab·독립 평가·팀 승인 상태는 변경되지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 46155939948](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939948) | Passed |
| Frontend and Backend API Quality Checks | [Run 46155939954](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939954) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46155939963](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939963) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

Detection job 141012490696: 610 + 11 + 8 tests OK; 신규 locator 회귀 통과.

### 검증 계획

합성 회귀 1개 메서드에서 네 잘못된 locator 값 및 키 누락으로 4번째 포트가 집계되지 않음을 확인하도록 작성했다. 정상 locator의 대체 Flow가 추가되면 정확한 Event membership을 가진 후보가 생성되어야 한다. 기존 단위/차등/계약 및 PostgreSQL/API/Chromium 통합 CI를 신규 정확한 head에서 확인해야 한다. 이 변경 시점의 로컬 Python 실행 및 새 CI 결과는 미확인이다.

이 작업은 제한된 DET-001 입력 검토이며 DET-002~004 전수 감사가 아니다. Kali/AWS 접근, 실제 공격 실행, 팀 DB 쓰기, 배포, 기존 PR 변경 및 main 병합 없음. 팀 승인 전 이전 누적 PR을 개별 병합/종료하지 않는다.

### 재현 방법 (저장소 루트, 개발 의존성 설치 후)

```bash
PYTHONPATH=backend:detection-correlation python -m unittest discover -s detection-correlation/tests -p 'test_recon.py' -v
```

이 명령은 재현 안내이며 이번 문서 정리에서 로컬 실행하지 않았다.

## 5. Deliverables

- [`detection-correlation/detection_engine/recon.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/1b9366cc1eae9717deb5a7196544e08263818034/detection-correlation/detection_engine/recon.py)
- [`detection-correlation/tests/test_recon.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/1b9366cc1eae9717deb5a7196544e08263818034/detection-correlation/tests/test_recon.py)
- [PR #165 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/165/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

참조 문자열 존재는 원본 진위나 수집 완전성의 증명이 아니다.

## 7. Next Steps & Dependencies

후속 규칙의 경계를 검토하고 실제 Run 준비를 진행한다.

## 8. References

- [PR #165 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/165)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/1b9366cc1eae9717deb5a7196544e08263818034)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/v06-main-sync-det001-traceability.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
