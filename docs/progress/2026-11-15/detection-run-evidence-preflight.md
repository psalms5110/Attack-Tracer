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

---

## 7. Run Preflight CLI 재현 및 응답 해석 (2026-11-16 보강)

### 실행 입력과 준비 조건

현재 main의 `detection_engine.run_preflight`는 정규화 Event JSONL, DET-001/DET-002 Detection JSONL, 그리고 **외부에서 검토된 단일 Run Manifest JSON**을 각각 하나의 입력으로 받는다. 실제 Lab 원본과 익명화 매핑 검토가 끝나지 않았다면 '검증된 Run'이라는 이름으로 자료를 생성하면 안 된다.

```bash
cd ~/Projects/2026-fall-semester-capstone
umask 077
PYTHONPATH=detection-correlation python3 -m detection_engine.run_preflight \
  --events /PRIVATE/PATH/common-events.jsonl \
  --detections /PRIVATE/PATH/detections.jsonl \
  --verified-run /PRIVATE/PATH/reviewed-run.json
```

위 경로는 실제 파일이 **존재하는 비공개 환경에서만 교체**해 사용할 수 있다. CLI는 DB·Lab을 수정하지 않고, 승인된 Event와 탐지의 Run 경계·필수 Raw Ref·시간 필드·중복·결측을 점검한다.

### 출력의 의미

| 출력 키 | 해석 |
| --- | --- |
| `status=structural_preflight_only` | 입력 구조·참조 범위만 검사한 결과 |
| `manifest_event_count` | Manifest가 주장하는 Event ID 수 |
| `supplied_in_scope_event_count` | 전달된 Event 중 승인된 범위의 수 |
| `out_of_scope_event_count` | 범위 밖 Event 수; 후보 판단에서 제외 |
| `recon_web_candidate_count` | 내부 Replay로 생성한 **추론 후보** 수 |
| `external_run_review_verified_by_code=false` | 외부 검토가 코드로 인증되지 않았다는 명시적 표시 |

### 회귀 검사와 실패 분석

```bash
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_run_preflight.py' -v
```

원래 문서에 기록된 합성 17건은 누락 Event, 잘못된 Raw Ref, 범위 밖 Detection 참조, 혼합 Run, 오류시 비밀정보 비출력 등을 다룬다. 구조 테스트 17건 통과가 실제 단일 Run의 원본 검토 완료를 뜻하지 않는다. 문제를 재현할 때 원본 IP·URL·Verification Reference를 터미널 공유 로그나 GitHub Issue에 그대로 붙이지 않는다.
