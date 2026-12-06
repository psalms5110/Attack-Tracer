# Development Log — 2026-12-06

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-06 KST |
| Author | psalms5110 |
| Work Area | Detection / Correlation |
| Task | Socket Cookie 독립 관측 진단 및 bpftrace 호환성 원인 조사 |
| Status | Blocked |
| Related Issue | [bpftrace #3829](https://github.com/bpftrace/bpftrace/issues/3829) |
| Related PR / Commit | [PR #184](https://github.com/psalms5110/2026-fall-semester-capstone/pull/184), [통합 지원 #194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194), [로컬 기준 7098088](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7098088dc556b68d80bd06d816d8033347501e18) |

운영자가 Kali에서 실행한 결과를 GitHub 연동을 이용한 AI 지원 문서 작업으로 기록한다. 실제 커널 관측 결과를 독립적으로 수집한 것은 아니다.

## 2. Objective

S1 FD producer의 엄격한 stderr 차단 정책을 유지하면서, 고정된 benign child의 사용자 공간 SO_COOKIE 값과 syscall tracepoint에서 관측한 값을 대조할 수 있는지 확인한다. 비교식 경고가 재현되면 원인을 조사하고 해결 전에는 G3 또는 전체 Witness 검증을 통과로 처리하지 않는다.

## 3. Work Performed

### 3.1 로컬 환경 재확인

| Item | Operator-reported value |
| --- | --- |
| HEAD | 7098088dc556b68d80bd06d816d8033347501e18 |
| Git status | clean detached HEAD |
| Kernel | 7.2.15+kali-amd64 |
| Python | 3.14.8 |
| bpftrace | 0.27.1 |
| conntrack-tools | 1.4.9 |

### 3.2 Socket Cookie 컴파일 진단

임시 Python child는 연결하지 않은 TCP socket 하나에 대한 SO_COOKIE를 읽는 고정된 테스트다. sys_enter_getsockopt에서 FD, level, optname 및 출력 포인터를 보존하고 sys_exit_getsockopt에서 성공 여부와 반환 길이 8을 검사한 후 값을 비교하는 진단을 준비했다. 최초 dry-run은 exit 0이나 `if ($len == 8)`에서 Addrspace mismatch 경고가 나와 실제 capture 전에 중단됐다. 이후 네 가지 동등 조건의 dry-run도 같은 경고를 재현했다. 정상 capture는 실행하지 않았으며 kernel/user cookie 일치 결과는 없다.

| Case | Condition | Exit | Warning | Result |
| --- | --- | ---: | --- | --- |
| Original | `$len == 8` | 0 | Addrspace mismatch | Failed |
| A | `$len == (uint32)8` | 0 | 동일 경고 2회 | Failed |
| B | `(uint64)$len == 8` | 0 | 동일 경고 | Failed |
| C | `!($len - 8)` | 0 | 동일 경고 | Failed |
| D | `!($len ^ 8)` | 0 | 동일 경고 | Failed |

A–D accepted 0/4, FINAL_STATUS BLOCKED. 기존 진단은 고정 child의 제한된 시험으로만 사용했으며 일반 수집기의 사용자 메모리 접근 검증을 대체하지 않는다. 임의 메모리 읽기나 비교 제거를 통한 강제 통과는 하지 않는다.

### 3.3 Upstream 원인 조사

공식 bpftrace [PR #5470](https://github.com/bpftrace/bpftrace/pull/5470)의 병합 상태 및 diff를 확인했다. 2026-12-03 08:05:28 UTC 병합, merge SHA `9a799201c77163d79bfc9f76a5661aa26e63acfd`. type_resolver.cpp에서 Boolean 결과를 주소 공간 결합 전 반환하도록 수정하며, 비교·논리 AND 회귀는 경고 없음, 덧셈은 경고 유지가 계약이다. 조회한 공식 master CHANGELOG에서는 Unreleased 항목이고 0.27.1 배포 항목에는 포함되지 않는다. 따라서 현재 경고는 알려진 upstream 유형과 일치하는 유력한 가설이다. 해당 수정이 우리 환경과 전체 producer를 해결한다는 것은 미검증이다. 패키지 변경 전에 설치 후보 및 빌드 환경을 읽기 전용으로 확인한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Kali 재개 기준 | 운영자 HEAD/status/버전 출력 | Passed |
| 최초 Cookie dry-run | exit 0, Addrspace warning | Failed |
| A–D 비교식 | accepted 0/4, 모든 stderr 경고 | Failed |
| upstream 관련 수정 | PR #5470 병합/diff/CHANGELOG 확인 | Passed (자료 검토) |
| Cookie live capture / S1 FD | 실제 실행 전 차단 | Not Tested (이번 진단) |
| I2 실제 Run / G3–G4 | 독립 관측·승인 미충족 | Not Tested |

## 5. Deliverables

- [실측 재개 지침](../../evaluation/v08-detection-resume-and-handoff.md)
- [이전 개발 기록](../2026-12-05/shared-lab-backend-stabilization.md)
- [공식 upstream 수정](https://github.com/bpftrace/bpftrace/pull/5470)

## 6. Issues & Limitations

컴파일 exit 0을 성공으로 판단하지 않는다. 경고 무시 옵션이나 안전 검사 제거를 사용하지 않는다. 수정 버전 배포·설치 가능 여부, 정확한 패치 적용 binary의 실제 attach, Cookie 일치 및 전체 S1 단계는 미확인이다. 본 커밋은 문서만 변경하며 로컬 패키지·커널·프로젝트 실행 코드·AWS·공유 DB·팀원 브랜치는 변경하지 않는다.

## 7. Next Steps & Dependencies

현재 패키지 후보 및 빌드 도구를 확인하고, 공식 수정 포함 버전이 있는지 검증한다. 필요시 별도 승인된 격리된 도구 검증을 검토한다. 동일 minimal dry-run 및 benign child live test가 경고 없이 통과한 이후에만 S1 FD / TCP / same-child / coordinated 순서로 재개한다. 실제 Run 및 I2는 계속 Pending 유지한다.

## 8. References

- [Development Log Index](../README.md)
- [bpftrace 0.27 language](https://bpftrace.org/docs/release_027/language)
- [공식 CHANGELOG](https://github.com/bpftrace/bpftrace/blob/master/CHANGELOG.md)
- [Upstream #5470](https://github.com/bpftrace/bpftrace/pull/5470)
