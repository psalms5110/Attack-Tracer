# Development Log — 2026-11-24 DET-003 Host 실행 및 DET-004 Outbound 탐지

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-24 (KST, 관련 PR 생성일 기준) |
| Work Area | Detection / Correlation |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87), [PR #88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

기존 DET-001/002 이후 단계의 Host/Outbound 관측에 대한 제한적 규칙을 추가한다.

## 3. Work Performed

- #87: auditd/host/process_exec에서 검토된 source/host/non-root EUID, execve 또는 execveat, 실제 success=true, 지정된 shell executable 경로가 일치하는 경우만 탐지. uid/auid/argv로 대체하지 않는다.
- #88: Suricata Flow에서 검토된 수집 구획, 출발·목적 IP, protocol/port 및 Flow ID의 명시적 조건을 검사한다. 방향과 관심 목적지를 주소의 public/private 여부만으로 추정하지 않는다.
- 각각 10개 합성 테스트와 결정적 Detection ID, low severity, null confidence, suspicious_activity를 사용한다.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87) | `7df622f` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45402818982) |
| [PR #88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) | `a7cd80b` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45404810023) |

## 5. Deliverables

- [docs/detection/host-det003.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/7df622fe18008035bc9cf6e7e33bfe834bd1fd51/docs/detection/host-det003.md)
- [docs/detection/outbound-det004.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/a7cd80b0fd6f5761d4dca9ca880d3a25ae1f90af/docs/detection/outbound-det004.md)

## 6. Issues & Limitations

정상 활동도 규칙에 일치할 수 있다. Host 규칙은 초기 입력 계약을 사용했으며 실제 RAW auditd 입력은 후속 #96에서 독립 구현했다. Outbound Flow는 연결 성공, C2, 유출 또는 특정 프로세스 소유권을 입증하지 않는다.

## 7. Next Steps & Dependencies

검토 기반 Web-Host와 Host-Outbound 연관 규칙, 실측 Host 및 네트워크 증거 검증.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
