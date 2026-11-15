# Development Log — 2026-11-15 / Run Evidence Scope Preflight

## 1. 기본 정보

| 항목 | 내용 |
| --- | --- |
| Date | 2026-11-15 (KST) |
| Work Area | Detection / Correlation |
| Responsible Area | L_kkkxn |
| Status | Completed — 오프라인 구조 검사·합성 테스트 / 실제 단일 Run 검증 미완료 |
| Related PR | [#46](https://github.com/psalms5110/2026-fall-semester-capstone/pull/46) |
| CI | [GitHub Actions — 43710130004](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43710130004) |

## 2. 목적

실제 Scenario B의 Recon → Web 연결 전, Lab 담당자의 단일 Run Manifest에 기재한 Event를 모두 로드했는지 확인하고, 그 Run의 Event와 다른 Run의 Event를 동시에 참조하는 Detection을 **자동으로 거부**한다. 기존 함수가 생성하는 `inferred` 후보 건수를 노출하되, 외부 증거 검토 결과를 코드가 인증한 것처럼 표현하지 않는다.

## 3. 변경 내용

- `detection-correlation/detection_engine/run_preflight.py`: Manifest 필드 및 검토 주장, Event 로드 완전성, UTC 시간, `raw_ref`, 지원 Detection의 Run 경계를 점검. 범위 밖 기록을 제외하고 기존 `correlate_recon_web()` 검증을 재실행해 안전한 요약만 출력한다.
- `detection-correlation/tests/test_run_preflight.py`: 합성 Fixture 기반 17개 테스트. 정상 입력/순서 독립성/누락·중복/불완전 참조/타 Run 탐지/CLI 민감정보 비출력 검사.
- `docs/correlation/run-evidence-preflight.md`: 비공개 Lab 자료 준비 및 실행 명령, 검증 조건, 미검증 영역 설명.
- `detection-correlation/README.md`: 기능 소개와 이전 상태 설명 정정.
- 메인 `README.md`: 착수/완료 기록과 다음 검증 작업 갱신. 진행도는 실제 Run 미검증을 이유로 기존 추정치를 유지한다.

## 4. 자동 검증

GitHub Actions PR #46 첫 구현 버전에서 다음을 확인했다.

| 검사 | 결과 |
| --- | --- |
| Detection 회귀 테스트 | 282건 통과 (신규 Preflight 테스트 17건 포함) |
| Backend Repository 관련 테스트 | 16건 통과 (9+7) |
| GitGuardian Security Checks | 통과 |
| 실제 Lab 원본 검토 또는 단일 Run 재현 | 미수행 |
| DB·API·Frontend End-to-End | 미수행 |

CI가 수행한 것은 독립된 Runner에서의 합성·계약 테스트다. 최종 PR 헤드에 문서만 추가된 경우 별도 코드 변경 여부와 최종 Checks 상태도 확인해야 한다.

## 5. 미검증 조건 / 위험

1. `identity_mapping_checked=true` 및 `clock_alignment_checked=true`는 **Manifest 제출자의 주장**이다. 실제 원본 Hash, 센서 시간 동기화, 익명화 전후 IP 대응의 정확성을 코드가 증명하지 않는다.
2. Manifest에 누락된 Event 자체를 코드가 알아낼 수 없으므로 외부 Lab 검토가 필요하다.
3. `recon_web_candidate_count`는 탐지 조건을 만족한 연관 **후보 수**이며 Incident/공격 성공 확정이 아니다.
4. Lab의 RECON-001과 WEB-001은 별도 실행이고 결합하지 않았다. Host/Outbound 및 전체 Attack Path 연결은 구현 완료가 아니다.
5. 메인 README 진행률 추정치(전체 약 55%, Detection 약 70%)는 그대로 유지한다.

## 6. 다음 작업

Lab 담당자에게서 **하나의 연속 Run**에 관한 비공개 정규화 Event/Detection, Raw Ref, 실험 순서 및 검토 결과를 인계받아 Preflight를 실행한다. 구조 검사 통과 시 기존 Recon→Web Incident 후보에 연결하고, 이 결과가 실제 로그에 근거한 것인지 검토한다. 필요시 Backend 저장/조회는 담당 영역의 협의를 거쳐 별도 PR로 진행한다.
