# 실제 Lab 개별 정상 관측 검증 결과

2026-11-26 KST / Detection & Correlation. 실행자 제공 터미널 출력에 근거한 기록이며, 작성자가 원본 파일을 독립 열람하거나 실행한 것은 아니다. 검증 코드: [PR #128](https://github.com/psalms5110/2026-fall-semester-capstone/pull/128) `338471e32f394895bc81814374a936827f6ba3c3`. 해당 head [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45735847431), [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45735847413) completed/success (합성 CI 별도).

## 환경 및 절차

AWS Lab의 별개 정상 센서 관측 자료 다섯 파일과 SHA256SUMS를 승인된 Tailscale SSH 연결로 Kali에 복사했다. 처음 IP 직접 지정 SCP는 공개키 인증 실패; 기존 SSH alias로 해결했다. 별도 detached Git worktree의 정확한 #128 head와 jsonschema 의존성 확인. 파일은 Git 외부 owner-only 디렉터리/0600에 보존. 서버 설정 변경 없음. [검증 도구 실행서](scenario-b-private-probe-validation.md). 출력은 집계만 기록하고 개인키, 주소, 파일 경로, 원본 ID, 해시 및 원본 로그는 포함하지 않는다.

## 실제 출력 (실행자 보고)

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

## 남은 검증 경계

capture_completeness_verified=false, ground_truth_verified=false, incident_created=false, database_written=false. Host–Outbound 상관분석 전체 호출, request-process 및 process-socket-flow 연결은 검증되지 않았다. 별개 정상 관측을 하나의 Run으로 합치지 않는다. DET-001/002의 0건은 이 정상 표본에서만 유효하며 양성 실측·정량 성능을 대체하지 않는다. 실제 단일 Run 이전에는 팀 승인 범위, process/request 식별, PID/socket/NAT 관측 및 독립 검토·레이블을 확보하고 불충분한 링크는 비워 둔다. 팀 DB, main 병합, 실측 전체 E2E/정량 평가 및 공식 진행률 변경 없음.
