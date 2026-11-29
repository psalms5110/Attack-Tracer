# Development Log — 2026-11-24 Web-Host 및 Host-Outbound 증거 기반 상관분석

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-24 (KST, 관련 PR 생성일 기준) |
| Work Area | Detection / Correlation |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89), [PR #90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

시간 근접성만으로 관계를 생성하지 않고 검토된 동일 Run과 연결 증거를 요구한다.

## 3. Work Performed

- #89: Suricata HTTP와 auditd 실행의 명시적 요청-프로세스 검토, snapshot SHA-256 일치, DET-002/003 재실행, 시간 순서와 유일 연결 조건을 검사한다.
- #90: process→socket 및 socket→flow 검토, DET-003/004 재실행, 중복 Flow와 경쟁 연결까지 검사. 모호한 후보를 보류한다. #88의 DET-004 파일을 재사용한다.
- 두 단계 각각 12개 합성 테스트. 초기 60초 창 및 일대일 연결 정책, inferred 후보만 반환.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89) | `2cdd250` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45408532517) |
| [PR #90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) | `4950dc7` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45409388957) |

## 5. Deliverables

- [docs/correlation/web-host-evidence-gate.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/2cdd25029df9912844daf28eb2817fa116e2025e/docs/correlation/web-host-evidence-gate.md)
- [docs/correlation/host-outbound-evidence-gate.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/4950dc70e8cebb6f92a3fc280273996bd64bf7c0/docs/correlation/host-outbound-evidence-gate.md)

## 6. Issues & Limitations

검토 플래그와 hash는 내용 정합성 확인이며 외부 원본 진위 또는 인과관계 인증이 아니다. PID lifetime/namespace, NAT와 방향, 실제 소켓 근거 및 수집 지연은 Lab 검토가 필요하다.

## 7. Next Steps & Dependencies

Recon-Web의 기존 연결과 공유 Web/Host 앵커를 기준으로 하나의 후보를 구성한다.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
