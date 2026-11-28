# Development Log — 2026-11-25

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 |
| Author | kimmi |
| Work Area | Telemetry / Lab |
| Task | Incident v0.1.0 계약 매퍼 점검 및 계약·Preflight 검증 실행 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | N/A |

## 2. Objective

Incident v0.1.0 계약 기준에 맞춘 `incident_contract_mapper.py` 매핑 로직을 점검하고, 저장소 계약 검증 스크립트 및 관련 테스트를 실행해 현재 검증 상태를 확인한다.

## 3. Work Performed

- 수행한 작업:
  - `incident_contract_mapper.py`의 Incident v0.1.0 매핑 구조(11개 필드, UTC `Z` 정규화 함수, 중복 문자열 검증, `correlation_reasons` 검증, 결정론적 SHA-256 `incident_id` 생성, `candidate` 상태 및 `severity`/`confidence` 기본값 `None` 유지, Fail-Closed `ValueError` 발생) 점검
  - 환경에 `jsonschema` 설치 후 계약 검증 스크립트 및 관련 단위 테스트 실행
- 주요 설정·명령·입력값(보안상 공개 가능한 범위):
  - `py -m pip install jsonschema`
  - `py docs\specs\scripts\validate_contracts.py`
  - `py -m unittest detection-correlation.tests.test_raw_log_to_incident -v`
  - `py -m unittest discover -s detection-correlation/tests -p "test_run_preflight.py" -v`
- 관련 기술 문서 및 코드 위치:
  - `detection-correlation/detection_engine/incident_contract_mapper.py`
  - `docs/specs/schemas/incident.schema.json`
  - `docs/specs/scripts/validate_contracts.py`
  - `detection-correlation/tests/test_raw_log_to_incident.py`
  - `detection-correlation/tests/test_run_preflight.py`

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| `validate_contracts.py` 실행 | `py docs\specs\scripts\validate_contracts.py` (5개 예제 및 정적 교차참조 일관성 확인) | Passed |
| `test_raw_log_to_incident` 실행 | `py -m unittest detection-correlation.tests.test_raw_log_to_incident -v` (6 tests) | Passed |
| `test_run_preflight` 실행 | `py -m unittest discover -s detection-correlation/tests -p "test_run_preflight.py" -v` (43 tests) | Passed |
| `incident_contract_mapper.py` 전용 단위 테스트 및 실측 `auditd`/Scenario B 로그 검증 | 미실행 | Not Tested |

## 5. Deliverables

- 생성/수정한 파일: `docs/progress/2026-11-25/telemetry-lab-contract-and-preflight-check.md`, `docs/progress/README.md`
- 데이터셋 / 테스트 결과 / 문서: 계약 및 Preflight 검증 명령 출력 확인
- PR / Commit (없다면 `N/A`): N/A

## 6. Issues & Limitations

- Issue: `jsonschema` 미설치 상태에서 `validate_contracts.py` 및 `test_synthetic_pair_traverses_raw_ingestion_to_incident_contract` 실행 시 `ModuleNotFoundError: No module named 'jsonschema'` 발생; `test_run_preflight` 단일 모듈 지정 실행 시 `No module named 'test_recon_web'` 발생
- Resolution: `jsonschema` 설치 후 재실행하여 `validate_contracts.py`와 `test_raw_log_to_incident` 통과 확인; `unittest discover -p "test_run_preflight.py"` 방식으로 실행해 43개 테스트 통과 확인
- Limitation: `incident_contract_mapper.py` 전용 단위 테스트는 아직 추가·실행하지 않았으며, 실제 서버 로그(`auditd`, Nginx, Suricata) 대조 및 Scenario B 연속 재현 검증은 별도 진행 필요

## 7. Next Steps & Dependencies

- 다음 작업: `incident_contract_mapper.py` 전용 단위 테스트 작성 및 `Draft202012Validator` 스키마 검증 확인; 공유된 UTC 시간대 기준 서버 로그(`auditd`, Nginx, Suricata) 확인
- 다른 담당 영역에 필요한 전달 사항: 시나리오 실험 수행 시각(UTC) 및 요청/명령 조건 공유 필요
- 선행 조건 또는 차단 요인(없으면 `없음`): 없음

## 8. References

- `docs/specs/schemas/incident.schema.json`
- `docs/specs/scripts/validate_contracts.py`
- `docs/progress/README.md`
- `docs/progress/TEMPLATE.md`

### 후속 확인 (2026-11-28, 별도 작업)

[Lab 준비 및 인수 기록](../2026-11-27/telemetry-lab-readiness-and-handoff.md)과 [PR #164](https://github.com/psalms5110/2026-fall-semester-capstone/pull/164)에서 기준 `75a3382`의 mapper 전용 테스트 6건, RAW→Incident 6건, Preflight 43건 및 계약 검증 재실행 결과를 확인할 수 있다. 이는 11월 25일 당시 미실행 항목의 후속 검증이며 당시 결과나 실제 전체 Run의 검증 상태를 소급 변경하지 않는다.
