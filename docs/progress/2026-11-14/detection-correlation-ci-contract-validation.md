# Development Log — 2026-11-14

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-14 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | PR 자동 회귀 테스트 및 Incident v0.1.0 계약 검증 워크플로 도입 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | 선행 [PR #38](https://github.com/psalms5110/2026-fall-semester-capstone/pull/38), [PR #39](https://github.com/psalms5110/2026-fall-semester-capstone/pull/39) (Draft) |

## 2. Objective

Kali 및 AWS Lab에 접속할 수 없을 때도 Detection/Correlation 변경을 실제 GitHub 체크아웃에서 재현 가능한 방식으로 검증한다. 기존 Phase 7 두 경로(PR #33과 PR #34~37)가 결합된 [PR #38](https://github.com/psalms5110/2026-fall-semester-capstone/pull/38)의 전체 코드 테스트를 수동 부분 체크아웃의 불완전성 없이 실행할 수 있는 독립적인 기준을 마련한다.

이번 완료 조건은 자동화 워크플로 작성, 테스트 범위·미검증 범위 문서화 및 실제 실행 결과 확인이다. **워크플로 파일 작성 자체는 테스트 통과가 아니다.**

## 3. Work Performed

1. `.github/workflows/detection-correlation-tests.yml` 추가. Pull Request에서 Detection 코드, Backend Repository, 공식 Contract, 워크플로 변경을 감지하면 최소 권한으로 Ubuntu 24.04·Python 3.11 검증을 실행하도록 구성했다.
2. Backend 및 Detection 개발 의존성 목록을 재사용하도록 설정하고 Python 컴파일, Detection 전체 `unittest`, Backend Incident/Detection Repository 인메모리 Validator 테스트, `docs/specs/scripts/validate_contracts.py` 실행을 각각 분리했다.
3. 최초 CI Run #43597029420에서 Detection 테스트 169개, Backend 검증 테스트 16개 및 계약 정합성 검사가 통과한 사실을 GitHub Actions 로그로 확인했다.
4. GitHub Actions의 Node 20 사용 경고를 확인해 checkout/setup-python을 공식 최신 `v7`으로 변경했고, Run #43597249043에서 동일한 테스트가 재통과함을 확인했다.
5. `detection-correlation/GETTING_STARTED.md`에 PR Checks와 로컬 재현 절차, 이 테스트가 실제 AWS·Kali·PostgreSQL 검증을 대신하지 못한다는 점을 명시했다.
6. GitHub의 사설 실습 로그·실제 접속 키를 CI 환경에 주입하지 않도록 했다. `contents: read`만 허용한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 워크플로 및 안내 파일 커밋 | GitHub 해당 작업 브랜치 파일 조회 | Implemented |
| GitHub Actions 최초 PR 검사 실행 | [Run #43597029420](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43597029420) (초기 checkout v4/setup-python v5 구성) | **Passed** (모든 작업 Step success) |
| Detection 전체 회귀 | Run #43597029420 로그의 `python -m unittest discover -s detection-correlation/tests -v` | **169 tests / OK**, 실패·Skip 없음 |
| Backend Incident/Detection Repository Validator | Run #43597249043, `backend/tests/test_incident_repository.py` 및 `test_result_repository.py` | **9 tests / OK**, **7 tests / OK** |
| Common Event/Detection/Incident JSON Schema 예시 정합성 | Run #43597249043, `docs/specs/scripts/validate_contracts.py` | **Passed** (예시 5개 + 정적 참조 검사) |
| GitHub Actions v7 전환 후 PR 검사 | [Run #43597249043](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43597249043) | **Passed** (컴파일, 169+16 테스트 및 스키마 검사 모두 성공) |
| AWS/Kali 실측 및 단일 Scenario B Ground Truth | 네트워크·원본 Evidence 접근 없음 | Not Tested |

## 5. Deliverables

- [GitHub Actions Workflow](../../../.github/workflows/detection-correlation-tests.yml)
- [Detection 실행 및 CI 재현 안내](../../../detection-correlation/GETTING_STARTED.md)
- [PR #38 통합 결과](../../../docs/correlation/incident-integration.md)
- [PR #39 — Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/pull/39) (Draft)

## 6. Issues & Limitations

- Issue: 기존 로컬 테스트는 PR #33 일부 의존 코드를 현지에 재구성한 환경으로 수행되어, GitHub 통합 브랜치 전체 코드의 정확한 회귀 테스트가 아니었다.
- Resolution: GitHub 체크아웃 및 명시된 Python 의존성을 사용하는 CI를 별도 PR로 제안했다. 최초 GitHub Actions Run #43597029420에서 Detection 169건, Backend Validator 16건, 정적 계약 검사가 모두 통과했다. 후속 v7 워크플로 Run #43597249043에서도 동일한 테스트가 통과했다. 자동화 검증 구성과 실행은 완료됐지만 실측 데이터·PostgreSQL 통합 검증은 미완료다.
- Limitation: GitHub Actions 실행 가능 여부는 저장소의 Actions 허용 설정·분당 사용량·러너 가용성의 영향을 받을 수 있다.
- Limitation: 검증 작업은 합성 데이터와 코드 계약만 대상으로 하며 DB 저장·실제 로그 무결성·원본 추적을 검증하지 않는다.
- Limitation: 워크플로가 추후 `main`에 병합되기 전에는 다른 Draft PR 모두에서 자동 실행된다고 보장하지 않는다.

## 7. Next Steps & Dependencies

1. 이후 Detection/Contract 변경 PR에서 CI 검사 결과를 확인하고 실패 시 소스·계약 오류와 환경/의존성 문제를 구분하여 수정한다.
2. 선행 PR #38과 본 CI PR의 리뷰·병합 순서를 협의하고, main에 Workflow 반영 후 후속 PR에 대한 자동 검사를 확인한다.
3. 코드 검토와 전체 회귀 통과 후 선행 PR #30/#33, #34~38의 병합 순서와 Backend 증거 보존 정책을 검토한다.
4. Lab 단일 Run의 EVE/auditd/Outbound 원본 및 Ground Truth 검증은 별도 실습으로 진행한다.

## 8. References

- [Detection / Correlation 역할 가이드](../../roles/detection-correlation-guide.md)
- [Development Progress Template](../TEMPLATE.md)
- [Incident v0.1.0](../../specs/incident-model.md)
- [Shared JSON Schema Check](../../specs/scripts/validate_contracts.py)
- [Phase 7 Incident 통합 설계](../../correlation/incident-integration.md)

---

## 9. CI 워크플로 재현·실패 진단 (2026-11-16 보강)

### 현재 main의 자동 검사 구성

`.github/workflows/detection-correlation-tests.yml`은 PR에서 Detection 코드·Backend Result Repository·공유 계약 등이 변경될 때 실행되는 워크플로다. 최소 권한 `contents: read`, Ubuntu 24.04, Python 3.11을 사용한다. PR 화면의 Checks가 성공인지 확인하지 않고 워크플로 파일이 존재한다는 이유만으로 CI가 통과했다고 주장하지 않는다.

### 개발 환경에서 동일한 단위·계약 확인

아래 명령은 프로젝트용 Python 가상환경에서 저장소 루트 기준으로 실행한다. 새 환경에 패키지를 설치하기 전 영향 범위와 버전을 확인한다.

```bash
cd ~/Projects/2026-fall-semester-capstone
python3 -m pip install -r backend/requirements.txt \
  -r detection-correlation/requirements-dev.txt
python3 -m compileall -q detection-correlation/detection_engine \
  detection-correlation/tests
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -v
PYTHONPATH=backend python3 -m unittest discover \
  -s backend/tests -p test_incident_repository.py -v
PYTHONPATH=backend python3 -m unittest discover \
  -s backend/tests -p test_result_repository.py -v
python3 docs/specs/scripts/validate_contracts.py
```

`compileall`은 Python 문법을 확인하지만 함수의 동작은 검증하지 않는다. Backend Repository의 위 테스트는 인메모리 Validator/계약 확인이며 실제 PostgreSQL 서비스 통합 결과와 구별한다.

### 과거 오류와 실행 조건

초기 CI에서는 GitHub Actions Checkout/Python Action 런타임 관련 경고를 확인했고, 워크플로 Action 버전을 조정한 뒤 재실행했다. 문서의 과거 169 Detection + 16 Backend 테스트는 **당시 PR HEAD**에서 확인한 수이며 현재 main의 통과 건수는 달라질 수 있다.

실패 시에는 (1) 환경 설치 실패, (2) Python 컴파일, (3) unittest 실패, (4) JSON Schema 계약 실패를 나눠 확인한다. 비밀 Lab 로그와 자격증명을 CI에 주입하지 않는다. [현재 Getting Started](../../../detection-correlation/GETTING_STARTED.md)의 테스트 절차와 함께 관리한다.
