# Development Log — 2026-11-26 실제 개별 센서 자료 정규화 및 탐지 실측

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 실제 개별 센서 자료 정규화 및 탐지 실측 |
| Status | Completed (운영자 보고 정상 probe; 전체 Run 미검증) |
| Related Issue | N/A |
| Related PR / Commit | [PR #129](https://github.com/psalms5110/2026-fall-semester-capstone/pull/129) · [`6bd6e0d`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6bd6e0d08011a95a4ae0dd96d96b4bf6373d20af) |
| Base | `test/scenario-b-private-probes-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

서로 독립적인 정상 센서 관측 자료가 현재 정규화 및 탐지 계약에 맞는지 확인한다.

## 3. Work Performed

#128 기준 운영자 실행 결과를 정리했다. 5개 파일·29줄·10 Common Events·19개 지원 범위 외 관측, DET-003/004 각 1건 및 Flow 보고 지연을 각각 보존한다.

2026-11-26 KST / Detection & Correlation. 실행자 제공 터미널 출력에 근거한 기록이며, 작성자가 원본 파일을 독립 열람하거나 실행한 것은 아니다. 검증 코드: [PR #128](https://github.com/psalms5110/2026-fall-semester-capstone/pull/128) `338471e32f394895bc81814374a936827f6ba3c3`. 해당 head [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45735847431), [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45735847413) completed/success (합성 CI 별도).

### 환경 및 절차

AWS Lab의 별개 정상 센서 관측 자료 다섯 파일과 SHA256SUMS를 승인된 Tailscale SSH 연결로 Kali에 복사했다. 처음 IP 직접 지정 SCP는 공개키 인증 실패; 기존 SSH alias로 해결했다. 별도 detached Git worktree의 정확한 #128 head와 jsonschema 의존성 확인. 파일은 Git 외부 owner-only 디렉터리/0600에 보존. 서버 설정 변경 없음. [검증 도구 실행서](scenario-b-private-probe-validation.md). 출력은 집계만 기록하고 개인키, 주소, 파일 경로, 원본 ID, 해시 및 원본 로그는 포함하지 않는다.

### 실제 출력 (실행자 보고)

| 파일 역할 | 원본 줄 | 정규화 | 지원 밖 | 수집 오류 | 스키마 오류 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nginx inbound | 1 | 1 | 0 | 0 | 0 |
| Suricata inbound | 4 | 4 | 0 | 0 | 0 |
| Suricata outbound | 3 | 3 | 0 | 0 | 0 |
| auditd host | 14 | 2 | 12 | 0 | 0 |
| auditd outbound | 7 | 0 | 7 | 0 | 0 |
| 합계 | 29 | 10 | 19 | 0 | 0 |

| 규칙 | 예상 | 실제 |
| --- | ---: | ---: |
| DET-001 | 0 | 0 |
| DET-002 | 0 | 0 |
| DET-003 | 1 | 1 |
| DET-004 | 1 | 1 |

checksum_files_verified=5, expected_shape_matched=true, status=expected_probe_results, exit=0. 관측 검사 5종 true: 정상 inbound Nginx/Suricata HTTP, 정상 outbound Suricata HTTP, shell 및 id 실행, outbound Flow interval. 보고 지연 65.800035초. ENRICHED 실행 투영과 Flow interval helper가 실제 파일에서 동작했다. 정상 실행 및 목적지 기반 규칙 일치이며 공격 성공/악성 판정이 아니다. 19개 지원 밖 레코드는 파싱 오류나 손실로 간주하지 않으며 socket/connect 및 보조 Audit record를 포함한다.

### 남은 검증 경계

capture_completeness_verified=false, ground_truth_verified=false, incident_created=false, database_written=false. Host–Outbound 상관분석 전체 호출, request-process 및 process-socket-flow 연결은 검증되지 않았다. 별개 정상 관측을 하나의 Run으로 합치지 않는다. DET-001/002의 0건은 이 정상 표본에서만 유효하며 양성 실측·정량 성능을 대체하지 않는다. 실제 단일 Run 이전에는 팀 승인 범위, process/request 식별, PID/socket/NAT 관측 및 독립 검토·레이블을 확보하고 불충분한 링크는 비워 둔다. 팀 DB, main 병합, 실측 전체 E2E/정량 평가 및 공식 진행률 변경 없음.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| PR-triggered workflow | 조회한 목록에 정확한 head의 별도 기록 없음 | Not Tested / 확인 불가 |
| 독립 정상 probe | 운영자 기록 #128 head, 5개 SHA 확인 / 29 lines / 10 Events / 19 outside projection | Passed (운영자 보고) |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #129 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/129/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

독립 정상 probe는 전체 Scenario B 또는 인과관계의 증거가 아니다. 규칙 일치를 실제 공격 성공으로 해석하지 않는다.

## 7. Next Steps & Dependencies

새로운 단일 Run의 원본 증거와 Witness를 별도로 수집한다.

## 8. References

- [PR #129 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/129)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6bd6e0d08011a95a4ae0dd96d96b4bf6373d20af)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-real-probe-results.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

