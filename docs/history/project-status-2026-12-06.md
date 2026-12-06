# Capstone 중간 개발 현황 및 제출 준비 — 2026-12-06 (KST)

> Historical record — 작성 당시의 개발·검증 근거다. 현재 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

팀 검토용 최신 체크포인트. v0.9는 현재 Detection 작업 구분이며 공식 릴리스 버전이 아니다. 아래 GitHub 상태는 조회 시점 기준, Kali 결과는 작업자 제공 출력에 근거한다. 현장 실행 또는 병합 승인 기록이 아니다.

## 1. 현재 검증 기준

| 구분 | 정확한 기준 | 결과 |
| --- | --- | --- |
| main | `ec0a6650679cf0bf33d8ba0b2971b9b68a2a1aa1` | Lab #196 병합 포함; 최종 전체 기능 통합 아님 |
| 공통 develop/v0.7 | `377f652193f5b033e0178191e8739c058e1b4f83` | CI 4/4 성공 |
| Detection #184 / #198 | `9d0a71292880c4be864e64070d2b67ddd48c29f9` | #198 병합 완료; #198 head `96b9b72` CI 3/3 성공; #184 자체는 Draft |
| 통합 후보 #194 | `5b969e058ca8ce7669f9ec13e30c2db35ee7096a` | CI 5/5 성공; Draft |
| Kali Witness 소스 | `4f71b93bae5f491fcb2f06f80010d2e907f46210` | 제한 로컬 9/9, Detection 777/777 PASS (작업자 보고) |
| Kali 검증 기록 | `96b9b72ce7b2ba77d4f607068c78a5436fe394b9` | 원격 반영 및 #198 병합 완료; #199 신규 통합 PR Draft |

#194 exact-head workflow: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195021), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195018), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195052), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195022), [Lab BASE-001](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47629195012). 조회한 workflow 결론은 모두 success. 신규 문서 및 FD 수정의 CI로 간주하지 않는다. [이전 통합 상세 기록](../evaluation/v07-integrated-validation.md).

공통 develop exact-head CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47516330766), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47516330721), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47516330646), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47516330689). Detection #184 exact-head CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47123785792), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47123785594), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47123785543).

## 2. 기능 및 검증 범위

| 영역 | 확보한 기능과 근거 | 남은 검증 |
| --- | --- | --- |
| Telemetry / Lab | Nginx, Suricata, auditd 개별 실제 관측, BASE-001 정제 입력 및 CI | 동일 승인 Run, 센서 coverage/clock, 원본 경계, 독립 정답 |
| Detection / Correlation | DET-001~004, 관계 후보, Incident/Attack Path, RAW/replay/evaluation 계약; 합성 통합 및 Recon–Web 부분 실측; 제한 로컬 Witness 9/9 | 실제 Web–Host/Host–Outbound, 동일 Run 독립 평가 |
| Backend / Data | PostgreSQL, FastAPI, 참조·rollback·backup/restore·응답 경계 검증; 격리 합성 환경 | 실제 Run 인수 및 readback, 별도 DB 승인, 운영 인증/인가 |
| Frontend / Visualization | Dashboard, 목록/상세, Evidence metadata, Timeline/Path, 합성 Compose/브라우저 검증 | 승인된 실제 데이터 대조, 최종 리허설 |
| 통합 | #194 기존 후보 CI 및 독립 합성 Demo; #198 Detection 병합 완료 | #199 및 갱신 #197 반영, 신규 통합 CI, 팀 검토 |

이전 6c73288의 합성 동시성 실험은 저장 1,024건/조회 192건/오류 0 및 보존 검사를 기록했다. #194 최신 head의 전체 workflow success는 확인했지만 해당 실행의 개별 성능 수치를 재추출하지 않았다. [기술 기록](../technical/2026-12-05/backend-concurrent-workload.md). 실제 운영 SLA 또는 실제 공격 성공률이 아니다.

## 3. Kali Witness 현황

[12월 6일 FD 검증 체크포인트](../progress/2026-12-06/detection-s1-fd-validation-checkpoint.md), [기존 재개 지침](../evaluation/v08-detection-resume-and-handoff.md)을 함께 참조한다.

FD Lifecycle P1 1/S1 9/REJECT 0 및 FD 재사용 PASS; TCP Connect 6 records/REJECT 0/4 operations/peer tuple 일치; Same-child 독립 P1/S1/U1 대조 PASS (최대 lag 14556 ns); Coordinated Witness 격리 loopback snapshot 1, notifications 8, lifecycle pair 1, direct mapping, blockers 0, 명시적 test tuple 삭제 및 외부 scope 유지 PASS. 모두 작업자 보고, 패치 bpftrace와 고정 child 실행 환경에 한정. 관측 완전성, 일반 소켓 소유권, NAT validity, 자연 만료, stock CLI, 실제 Scenario B/DB 미검증. [FD 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-fd-lifecycle-live-validation.md) · [TCP/Same-child/Coordinated 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-tcp-same-child-coordinated-live-validation.md).

| 로컬 v0.9 작업 단위 | 완료 | 전체 |
| --- | ---: | ---: |
| S1 FD Lifecycle | 6 | 6 |
| S1 TCP Connect | 5 | 5 |
| Independent Same-child | 4 | 4 |
| Coordinated Witness | 4 | 4 |
| 최종 회귀 및 문서화·통합 | 3 | 4 |
| 합계 | 22 | 23 |

v0.9 작업 관리 집계 22/23 (95.7%, 최종 통합 잔여), Kali 진단 gate 9/9 (100%, 제한 로컬 범위). 현장 G0~G6 또는 팀 I0~I5 통과율과 같지 않다. README의 2026-11-15 약 60%와 이후 Draft 포함 약 80~85%는 각 시점의 추정치로 보존한다. 대화의 91%는 가중치 미확인 개발 추정이며 공식 진행률로 사용하지 않는다.

## 4. 우선순위와 종료 기준

1. #198 병합 완료. [#199](https://github.com/psalms5110/2026-fall-semester-capstone/pull/199)으로 Detection 수정 6파일을 #194 후보에 반영하고 갱신된 #197 문서를 통합한 뒤 최신 정확한 SHA의 CI를 확인한다.
2. 공통 기준과 #194의 최신 상태를 다시 대조하고 정확한 변경 범위·전체 회귀·CI 및 팀 검토 확보. #183/#184/#187/#188/#193/#194는 의존 관계를 고려하여 병합 경로를 하나로 결정한다. 중복 병합하지 않는다.
3. Lab과 I2 승인 및 G0~G4 충족 후 동일 Run 원본과 독립 Ground Truth 인수. G5/G6, replay 및 평가. 승인된 complete/unblocked 후보만 별도 DB에서 readback 후 UI 대조. 자료가 부족하면 partial/inconclusive, 지표 N/A 및 이유 기록.
4. 제출 전에 [사용자 가이드](user-guide-v07.md), [재현 가이드](reproduction-guide.md), [발표 실행서](../evaluation/scenario-b-demo-runbook.md)에 따라 합성 Demo 리허설 및 실패 대체안, 최종 SHA/CI/한계 문서화. 실제 전체 Run을 확보하지 못하면 합성 시연과 개별 실측을 분리해 설명한다.

새로운 기능 범위 확장은 우선 보류한다. 현장 Gate, 역할별 Phase 12~16 및 팀 I0~I5는 기존 [팀 후속 지침](../roles/v07-followup/README.md), [현장 실행서](../evaluation/scenario-b-field-runbook.md), [독립 평가 체크시트](../evaluation/scenario-b-field-evaluation-checksheet.md)를 따른다. 이 체크포인트 자체는 승인, 배포 또는 실제 운영 변경이 아니다.

## 5. 후속 원격 검증 기록

#198 exact-head CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47656411514), [Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47656411552), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47656411661) 모두 success. #198 병합 커밋 `9d0a712`. #199 생성 당시 head `9d0a712`, base `5b969e0`, Draft. 신규 통합 CI는 이 성공을 상속하지 않는다. #197 이전 head `956de51` CI 4/4 성공은 본 갱신의 CI가 아니다. main/develop 최종 병합 또는 현장 승인 없음.
