# Development Log — 2026-11-29 v0.6 Phase 04: DET-003 식별자 문자열 검증

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-29 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | v0.6 Phase 04: DET-003 식별자 문자열 검증 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #167](https://github.com/psalms5110/2026-fall-semester-capstone/pull/167) · [`6ed5359`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6ed53591b42aa78090bfbf829ed9b1f2104825cc) |
| Base | `fix/v06-det002-input-boundary-20261128` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

auditd 서비스 계정·원본 참조·Event ID를 저장 및 UTF-8 처리 가능한 식별자로 제한한다.

### 기준

#166 `499a5a5ef829bd00ab3a7e1018d18a3072187b59`, main `be537793b1a0eabf87d0d38d667503fb5fb75ff3` 대비 ahead 85 / behind 0. 두 workflow 성공 및 Detection job에서 613 + 11 + 8 tests OK와 신규 DET-002 세 테스트 통과 확인. [Phase 03 기록](../2026-11-28/v06-det002-input-boundary.md).

## 3. Work Performed

기존 성공한 execve/execveat, exact shell, non-root EUID 정책을 유지하고 NUL/고립 surrogate를 거부한다. 잘못된 설정·ID는 ValueError, locator는 no-match로 처리한다.

### 검토 및 변경

DET-003은 검토된 source_id/host/euid 일치, 성공 boolean, 정확한 execve/execveat 및 지정 shell executable을 요구한다. 기존 정책의 변경 근거가 없어 유지한다. 기존 _text는 비어 있지 않고 경계 공백이 없는 문자열만 검사하여 내부 NUL 및 고립 surrogate를 수용했다. NUL이 포함된 Event ID는 Detection의 참조 목록으로 전달될 수 있고, 고립 surrogate가 포함된 matching Event ID는 UTF-8 digest 생성에서 인코딩 오류가 발생할 수 있다. 이러한 데이터는 PostgreSQL text 또는 UTF-8 계약에서 사용할 수 없다. 실제 원본 데이터 오염이나 저장 실패가 관측됐다는 주장은 아니다.

_text에서 NUL 및 UTF-8 인코딩 불가 문자열을 거부한다. 잘못된 ServiceIdentity 및 matching Event ID는 기존 ValueError 경로, locator는 기존 no-match 경로를 따른다. 정상 유니코드, 내부 공백, UID 1~4294967294, 탐지 ID/버전 및 출력 계약 유지. 다른 탐지 규칙의 공통 검증으로 확대하지 않는다. 기존에 허용된 비정상 입력의 동작만 변경한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 46157836771](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46157836771) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46157836773](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46157836773) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

Detection job 141018291677: 616 + 11 + 8 tests OK; 신규 3개 통과.

### 회귀 검증

합성 테스트 3개: 잘못된 설정 식별자, NUL/고립 surrogate locator 및 Event ID, 정상 유니코드·UID 경계·결정성. 기존 성공/실패 exec, auid/euid 및 원본 비노출 테스트 유지. 해당 head CI는 4절에서 성공을 확인했으며 독립 로컬 실행은 별도로 수행하지 않았다.

실제 auditd 관측 범위 및 서비스/컨테이너 identity, Web–Host 인과관계와 Witness 수집은 별도이다. 실제 정확도 개선, AWS/Kali 접근, 공용 DB 변경, 배포, main 병합 및 팀 승인 없음. 기존 PR 유지.

### 후속 CI 확인

#167 `6ed53591b42aa78090bfbf829ed9b1f2104825cc`의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46157836771), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46157836773) completed/success. Detection job 141018291677 로그에서 616 + 11 + 8 tests OK 및 추가한 세 테스트 모두 ok 확인. 별도 Quality 실행은 관측되지 않았다. 실제 현장 검증 및 팀 승인 상태는 변경하지 않는다.

### 재현 방법 (저장소 루트, 개발 의존성 설치 후)

```bash
PYTHONPATH=backend:detection-correlation python -m unittest discover -s detection-correlation/tests -p 'test_host_det003.py' -v
```

이 명령은 재현 안내이며 이번 문서 정리에서 로컬 실행하지 않았다.

## 5. Deliverables

- [`detection-correlation/detection_engine/host.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6ed53591b42aa78090bfbf829ed9b1f2104825cc/detection-correlation/detection_engine/host.py)
- [`detection-correlation/tests/test_host_det003.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6ed53591b42aa78090bfbf829ed9b1f2104825cc/detection-correlation/tests/test_host_det003.py)
- [PR #167 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/167/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 서비스/컨테이너 대응과 요청-프로세스 연결은 검증되지 않았다.

## 7. Next Steps & Dependencies

DET-004 식별자 경계를 검토하고 실제 Witness 확보를 진행한다.

## 8. References

- [PR #167 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/167)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/6ed53591b42aa78090bfbf829ed9b1f2104825cc)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-29/v06-det003-identity-text.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
