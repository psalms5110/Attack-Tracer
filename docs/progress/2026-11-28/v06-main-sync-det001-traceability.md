# v0.6 Phase 02 — main 동기화 및 DET-001 근거 참조 안정화

2026-11-28 KST · Detection / Shared Integration · 검토 후보

## 1. 통합 기준 및 확인 결과

#163 `3e3086cee46b808e3d2f51c4dcca460550a7b755`와 #164가 병합된 main `be537793b1a0eabf87d0d38d667503fb5fb75ff3`의 실제 두 부모 merge `2dd954333899dd6a29effdf6587cc0ddbe837d7b`를 신규 브랜치에 생성했다. 이전 공통 기준 `75a3382`에서 main의 독립 변경은 Lab 문서 한 개였다. #163과 merge tree 비교 결과도 해당 문서 하나뿐이며, Lab blob `4cb1ffd0e37b346aadbcedc552d1f134d743dc1c`는 main과 동일하다. merge 직후 main 대비 ahead 83 / behind 0. #163 기능 파일은 이 merge에서 변경되지 않았다.

Lab 담당자의 EC2 재점검·계약/Preflight 결과는 [원본 기록](../2026-11-27/telemetry-lab-readiness-and-handoff.md)을 따른다. 실제 Witness 수집, UTC 구간 및 단일 Scenario B 실측은 여전히 대기 상태이다. #162 기능 head의 2 workflows / 4 jobs 성공 기록은 [중간 개발 보고서](../../project-status-2026-11-28.md)에 보존한다. 새 통합 head의 CI는 별도이다.

## 2. DET-001 입력 경계 결함

Common Event schema v0.1.0은 raw_ref에 source_id와 record_locator를 요구한다. Recon-Web의 _traceable은 두 값의 비어 있지 않은 문자열을 검사한다. 기존 독립 detect_det001의 _flow_record는 source_id만 검사했기 때문에 다른 조건을 만족하는 Flow에 record_locator가 없어도 포트 집계에 참여할 수 있었다. 상위 reviewed-run 검증은 이미 이 입력을 거부하므로 전체 pipeline이 원본 없이 통과했다는 주장은 아니다.

record_locator가 누락·null·비문자열·빈 문자열·공백 문자열인 경우 해당 Flow를 집계하지 않도록 최소 변경한다. 정상 입력의 탐지 ID, 시간창, 포트 임계값, greedy 선택 및 성능 최적화는 변경하지 않는다. 잘못된 독립 입력에 한해 결과가 달라질 수 있다. 기존 Rule version과 schema를 유지하는 계약 보완으로 제안하며 실제 원본 확인이나 독립 검토를 대체하지 않는다.

## 3. 검증 계획

합성 회귀 1개 메서드에서 네 잘못된 locator 값 및 키 누락으로 4번째 포트가 집계되지 않음을 확인하도록 작성했다. 정상 locator의 대체 Flow가 추가되면 정확한 Event membership을 가진 후보가 생성되어야 한다. 기존 단위/차등/계약 및 PostgreSQL/API/Chromium 통합 CI를 신규 정확한 head에서 확인해야 한다. 이 변경 시점의 로컬 Python 실행 및 새 CI 결과는 미확인이다.

이 작업은 제한된 DET-001 입력 검토이며 DET-002~004 전수 감사가 아니다. Kali/AWS 접근, 실제 공격 실행, 팀 DB 쓰기, 배포, 기존 PR 변경 및 main 병합 없음. 팀 승인 전 이전 누적 PR을 개별 병합/종료하지 않는다.

## 4. #165 CI 후속 확인

정확한 head `1b9366cc1eae9717deb5a7196544e08263818034`의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939948), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939954), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46155939963) 모두 completed/success. Detection job 141012490696의 로그에서 610 + 11 + 8 tests OK 및 `test_untraceable_flow_cannot_supply_fourth_port ... ok` 확인. 실제 Lab·독립 평가·팀 승인 상태는 변경되지 않는다.
