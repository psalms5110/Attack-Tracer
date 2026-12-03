# v0.7 최종 통합·시연 준비 현황 — 2026-12-03 KST

팀 검토용 / 실제 최종 승인 및 리허설 기록 아님. 조회한 공통 develop SHA: `614acd1a5d12e1306235b66a81c5b46ae0a814a1`. 이 문서의 시점 이후 변경은 별도 확인한다.

## 1. 정확한 검증 기준

| 대상 | 실행 근거 | 결과 및 한계 |
| --- | --- | --- |
| 공통 develop 614acd1 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47054181868), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47054182054), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47054181863), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47054181905) | 4개 성공. #189–192 Backend 병합 포함 |
| Detection #184 7098088 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46937158888), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46937159504), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46937158859) | 3개 성공. 후속 99390ec 문서 checkpoint의 CI는 별도 |
| Backend 지원 #187 d7726a9 | [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920633899), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920633562), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920633579) | 3개 성공. 새 복구 DB 10개 테이블, 247행 전체 비교, 21 API 응답 일치; 회귀 6개 성공. 합성 전용 |
| Frontend 지원 #188 2af1d65 | [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920852049), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920852189), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46920852180) | 3개 성공. Reason 링크, invalid reference/retry, 키보드 조작, 60/120 및 61/121 fallback 확인. 합성 전용 |

지원 PR들은 아직 Draft / 미병합이다. 1c32c6b 공통 조상 대비 최신 공통 10커밋/10파일, Detection 44커밋/54파일, 백업 지원 3커밋/4파일, UI 지원 2커밋/6파일이다. GitHub compare 결과의 변경 파일 경로 교집합은 각 쌍에서 0개였으나 통합 실행이나 의미적 호환성을 증명하지 않는다. PR base SHA 표기가 이전 기준과 차이 나는 경우 최신 develop로 재확인한다. 정확한 통합 head의 CI와 팀 검토 전 병합하지 않는다.

## 2. 역할별 인수와 중복 방지

- Backend 담당자의 [Phase 14 기록](../progress/2026-12-03/backend-data-phase14-postgres-backup-restore.md)은 PostgreSQL 18.6 개인 DB의 10개 테이블, 18개 Event, 제약조건/인덱스 개수 및 ID 집합 비교를 확인했다. 전체 행 비교와 API readback은 미실행으로 명시되어 있다. #187 합성 CI 검증은 이를 보완하되 같은 환경/데이터의 결과가 아니다. 운영 재해복구를 증명하지 않는다.
- Backend [Phase 15 기록](../progress/2026-12-03/backend-data-phase15-api-performance-review.md)은 BASE-001 18개 입력, 200회 반복, 파싱 3,600건, 0 오류; 순차 단일 행 저장 180/180 및 정리 후 0건을 보고했다. 운영 SLA, 실제 Scenario B, API 부하 및 동시 쓰기 검증은 별도다. Incident 통계 API 신규 추가는 요구 확정 전 보류한다.
- Frontend #188은 기존 Reason 링크 구현을 다시 만들지 않고 합성 브라우저로 검증했다. 과거 링크 누락 원인 미재현; 전체 접근성 준수/실제 화면 검증은 별도다.
- Lab 최신 원격 브랜치 001b75c, Frontend 67351e3 확인. 원격에 없는 로컬 작업과 실제 AWS 상태는 미확인. 담당자 확인 전 브랜치를 변경하거나 센서를 재설정하지 않는다.
- Detection은 [Kali checkpoint](https://github.com/psalms5110/2026-fall-semester-capstone/blob/99390ecb22398bcf765a93a1f20ae56a142ceb95/docs/evaluation/v08-detection-resume-and-handoff.md#7-kali-pause-checkpoint--2026-12-03-kst)에서 재개한다. 실제 isolated conntrack 1 NEW/5 UPDATE/1 DESTROY, pair 1; U1 connect 4 operations/peer match 성공. S1 FD 5/5 단위 성공, live Addrspace mismatch 차단. A–D dry-run 미실행. 동일 child/동시 수집/실제 Run 및 독립 labels는 미완료.

## 3. Lab → Detection → Backend → Frontend 인수 상태

기존 [I0–I5 지침](../roles/v07-followup/README.md), [현장 G0–G6](scenario-b-field-runbook.md), [실측 체크시트](scenario-b-field-evaluation-checksheet.md)를 대체하지 않는다.

| Gate | 공유 가능한 확인 항목 | 현재 상태 |
| --- | --- | --- |
| I0 | 최신 common SHA, 개인 작업 보존, 정확한 CI | 공통 CI 확인 / 각 로컬 동기화 미확인 |
| I1 | 현재 센서 coverage/clock/loss, collector 승인 범위, DB/API/UI 경계 | Backend 및 합성 UI 검증 확보 / Lab 및 S1 실제 미완 |
| I2 | 승인 범위, Run/capture 경계, 독립 평가 기회, 복구/중단 책임 | Pending |
| I3 | 동일 Run RAW 3-source, 파일 해시·물리 참조, 독립 Witness/labels, replay | Pending |
| I4 | complete/unblocked 및 별도 격리 DB 승인, 저장·API·UI 정확한 참조 대조 | 실제 Pending / 합성 검증 별도 성공 |
| I5 | 통합 exact CI, 리허설, 한계/평가, 팀 승인 및 제출 | Pending |

실측 자료는 접근 제한된 Git 외부 공간에서만 관리한다. 이 표에는 비밀값, 원본, 실제 IP/계정, 식별자 또는 label을 기입하지 않는다. 기존 빈 양식과 인수 계약을 사용하고 실제 검토 후에만 체크한다. 관측되지 않은 기회는 TN으로 대체하지 않는다.

## 4. 최종 시연 기준

현 시점의 재현 가능한 기본 경로는 [Local Demo](../../demo/README.md)의 독립 합성 Compose 환경이다. 리허설 승인 SHA에서 다음을 확인한다.

1. Sample/Local 구분, Local Dashboard Events 8 / Detections 5 / Incidents 1, DET-001~004 분포 1/2/1/1.
2. DET-002 drill-down 2건, Detection/Event 참조, Candidate 및 미산정 Confidence.
3. Local Incident 4 Reasons / 8 Events / 5 Detections, Timeline 8, Path 9 Nodes / 11 Edges. 이유별 실제 참조, Observed/Inferred 및 방향을 설명한다.
4. Event metadata 조회, Full Evidence 토큰 미설정 차단. 실패 시 Sample 대체 금지.
5. #188 포함 승인 head에서 키보드/Reset/초과 목록 검증. 공통 기준에는 해당 지원 변경이 아직 병합되지 않았다.
6. 로컬 전용 Docker context와 포트 확인 후 시연 종료. 공유 DB/AWS/실제 로그 없이 가능하나 Docker와 이미지 다운로드가 필요하다.

실제 동일 Run이 확보되면 별도 Field Mode로 검증하며 합성 기대 수치를 강요하지 않는다. 실제 평가 지표 미확보 시 N/A, partial/inconclusive를 명시한다. 리허설 결과 및 최종 승인: 미확인.

## 5. 팀 검토 결정 사항

- [ ] #187 자동화 보완을 Backend 담당자와 검토.
- [ ] #188 합성 UI 회귀 결과와 실제 수동 검증 범위를 Frontend 담당자와 검토.
- [ ] #184 미검증 live collector 범위 및 통합 가능 여부 결정.
- [ ] Lab 현재 관측 범위/승인/원본 인수 준비 상태 확인.
- [ ] 최종 승인 head와 리허설 결과, 제출 범위 및 병합 결정 기록.

새 기능 구현이나 승인 플래그를 추가하지 않는 문서다. 실제 AWS/DB/로컬 Kali에는 접근하지 않았다.
