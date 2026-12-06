# Development Log — 2026-12-06

> 후속 상태(2026-12-06): 이 문서는 최초 Cookie/컴파일 진단 당시의 차단 및 제한 성공 이력을 보존한다. 이후 로컬 S1 FD 전체 고정 workload가 제한 실측 PASS한 결과는 [후속 체크포인트](detection-s1-fd-validation-checkpoint.md)를 참조한다. 일반 현장 승인 및 독립 검증은 계속 대기.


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


### 3.4 최소 빌드 환경 준비 및 패치 빌드

운영자 보고 기준: 설치 후보 0.27.1-1 동일, clang/LLVM 21.1.8 계열, g++ 16.2.0, 가용 메모리 5.8 GiB. 최초 apt 시뮬레이션은 26 upgrade/28 new/0 remove (systemd, udev, D-Bus 포함)로 보류했다. 선택적 pcap 등 의존성을 제외한 두 번째 시뮬레이션은 0 upgrade/17 new/0 remove. 설치 후 CMake 4.3.4, Ninja 1.13.2, llvm-config 21.1.8, Bison 3.8.2 확인. 실제 apt 전체 transaction log는 미제공. 시스템 bpftrace 교체 없이 별도 checkout에 정식 v0.27.1 (24e9fe60faffcbed50b44428067fcd9b03770584) 기반 PR #5470의 type_resolver.cpp와 type_checker.cpp diff만 적용했다. 운영자 diff stat 2 files +17/-6, diff --check 출력 없음. CMake Release, BUILD_TESTING=OFF, ENABLE_MAN/SYSTEMD/SKB_OUTPUT=OFF, USE_SYSTEM_LIBBPF=ON, LLVM_REQUESTED_VERSION=21.1.8, LLVM_DIR=/usr/lib/llvm-21/cmake. 초기 LLVM_REQUESTED_VERSION=21 요청은 실제 21.1.8 config와 불일치하여 실패, 정확한 버전 지정 후 재설정 성공 보고. parallel 2, bpftrace target 446/446 link, unused 및 maybe-uninitialized C++ 경고 발생. 전체 upstream 테스트 미실행. 빌드 결과 version v0.27.1-24e9fe6, 11M, ldd not found 출력 없음. 운영자 보고 original SHA256 8943b55eb5c2c4d5d9c0d630954b81a60605eb9e06021020f559697499aacf5f, patched SHA256 4c88c5ec6f43ff868e495c7e3f4bd7c604e5cf3e65547e05ef92d20307411cdf. 기존 원본 버전 v0.27.1 유지 확인, 변경 전 원본 해시 비교는 없음.

### 3.5 동일 probe 비교 및 실제 Cookie 검증

고정 child 범위에서 기존/패치 바이너리 dry-run을 비교했다. 양쪽 모두 exit 0. 원본은 level, optname, length 비교에서 Addrspace mismatch 및 서로 다른 pointer type의 logical AND 경고 발생. 패치 바이너리는 Addrspace mismatch 3개 위치 제거, pointer type 경고만 잔존. 실제 실행은 이 단계에서 중단했다. 이어서 optval/optlen의 독립 nested non-null 검사로 변경하고, level/optname 및 반환 길이 8 조건을 유지했다. root-private 임시 복사본 SHA256 일치 확인 후 fixed child에 한하여 patched dry-run 및 live 실행. 운영자 보고:

```text
BINARY_HASH_MATCH: True
[COMPILE CHECK]
EXIT_CODE: 0
STDERR: (empty)
[LIVE CAPTURE]
EXIT_CODE: 0
STDERR: (empty)
KERNEL_RECORD_COUNT: 1
USER_RECORD_COUNT: 1
FD_MATCH: True
COOKIE_MATCH: True
LENGTH_MATCH: True
FINAL_STATUS: PASS
```

이 결과는 동일한 SO_COOKIE 반환값의 kernel tracepoint 관측과 user-space getsockopt 대조가 제한적으로 성공했음을 의미한다. 독립적인 sk_cookie 원본 증명, 일반적인 FD 소유권, capture completeness, 전체 S1 lifecycle, G3/G4 또는 I2 통과는 아니다. 기존 producer는 여전히 /usr/bin/bpftrace 및 inline child를 사용하므로 별도 검증된 binary와 private script 연결을 검토해야 한다. 실제 producer 소스는 이 문서 커밋에서 변경하지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Kali 재개 기준 | 운영자 HEAD/status/버전 출력 | Passed |
| 최초 Cookie dry-run | exit 0, Addrspace warning | Failed |
| A–D 비교식 | accepted 0/4, 모든 stderr 경고 | Failed |
| upstream 관련 수정 | PR #5470 병합/diff/CHANGELOG 확인 | Passed (자료 검토) |
| Patched Cookie compile/live | stderr empty, 1 kernel + 1 user, FD/Cookie/length match | Passed (제한적 운영자 보고) |
| S1 FD 전체 | 별도 producer integration 필요 | Pending |
| I2 실제 Run / G3–G4 | 독립 관측·승인 미충족 | Not Tested |

## 5. Deliverables

- [실측 재개 지침](../../evaluation/v08-detection-resume-and-handoff.md)
- [이전 개발 기록](../2026-12-05/shared-lab-backend-stabilization.md)
- [공식 upstream 수정](https://github.com/bpftrace/bpftrace/pull/5470)

## 6. Issues & Limitations

컴파일 exit 0을 성공으로 판단하지 않는다. 경고 무시 옵션이나 안전 검사 제거를 사용하지 않는다. 패치 바이너리의 제한적 attach/Cookie 일치는 운영자 보고로 확인했으나 전체 upstream 테스트, C++ 경고의 영향, 전체 S1 및 다른 환경은 미검증이다. 본 커밋은 문서만 변경한다. 운영자 로컬에 빌드 의존성 및 별도 소스/바이너리가 추가되었으며 원본 시스템 바이너리는 교체하지 않았다. 프로젝트 실행 코드·AWS·공유 DB·팀원 브랜치는 변경하지 않는다.

## 7. Next Steps & Dependencies

별도 patched binary 및 private child script로 전체 S1 FD producer compile/run을 검토한다. 기존 strict parser, stderr rejection, scope, time and cleanup checks 유지. 이후 S1 TCP / same-child / coordinated 순서로 진행한다. 실제 Run 및 I2는 계속 Pending 유지한다.

## 8. References

- [Development Log Index](../README.md)
- [bpftrace 0.27 language](https://bpftrace.org/docs/release_027/language)
- [공식 CHANGELOG](https://github.com/bpftrace/bpftrace/blob/master/CHANGELOG.md)
- [Upstream #5470](https://github.com/bpftrace/bpftrace/pull/5470)
