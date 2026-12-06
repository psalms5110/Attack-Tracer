# Development Log — 2026-12-06 · S1 FD Lifecycle checkpoint

| Field | Value |
| --- | --- |
| Date | 2026-12-06 KST |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Status | In Progress — scoped FD validation passed locally; integration pending |
| Related | [#184](https://github.com/psalms5110/2026-fall-semester-capstone/pull/184), [#194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194) |

## Objective and observed defect

[선행 Socket Cookie 진단](detection-correlation-socket-cookie-diagnostic.md)에 이어 기존 S1 FD producer를 고정 benign child에서 검증했다. 기존 Probe가 실험 대상이 아닌 AF_UNIX socket을 첫 추적 소켓으로 등록했고, 종료 후에도 추적 FD가 유지되면서 재사용된 번호에 대한 CLOSE 및 SOCKET 상태 전이가 잘못되었다. 36개 레코드 중 26 REJECT (SOCKET 2, CLOSE 24)가 발생했고 기존 Decoder가 Unexpected P1/S1 transport records로 거부했다.

## Correction and verification

작업자는 IPv4 TCP SOCK_STREAM (SOCK_CLOEXEC 허용) 필터와 optval/optlen nested pointer guard를 적용하고 기존 Decoder와 REJECT 정책을 유지했다. 로컬 소스 커밋 `1cd15d58df775fe89b0c4fab2c85db263fea90cf` 및 로컬 기술 문서 커밋 `8d0c514`를 생성했다고 보고했다. 원격 브랜치는 조회 당시 확인되지 않았다. 이 기록은 해당 로컬 파일을 직접 읽거나 커널 관측을 독립적으로 수행한 것이 아니다.

| Check | Operator-reported result |
| --- | --- |
| Guarded compile | Exit 0, stderr empty |
| Targeted offline regression | 9/9, failures/errors/skipped 0 |
| Committed live transport | P1 1, S1 9, REJECT 0, nonempty 10 |
| Replay | 9 operations, fd_reused true, PASS |
| Runtime Probe / Decoder patch | False / False |
| TCP Connect baseline | 5/5 offline, live pending |
| Local worktree | Clean after documentation commit |

패치된 bpftrace 0.27.1과 private fixed child 실행 명령 조정을 사용한 제한 검증이다. 원본 시스템 bpftrace 교체나 일반 배포 CLI 검증으로 해석하지 않는다. capture completeness, independent child match, socket ownership은 false이며 DB 기록과 전체 Scenario B 검증도 없다. 원본 로그와 비공개 식별 정보는 이 문서에 추가하지 않는다.

## 핵심 Probe 수정

```text
tracepoint:syscalls:sys_enter_socket
/pid == cpid &&
 args.family == 2 &&
 args.protocol == 6 &&
 (args.type == 1 || args.type == 524289)/
```

[실제 Probe](../../../detection-correlation/detection_engine/socket_observation_producer.py)의 socket 진입 predicate다. AF_INET=2, IPPROTO_TCP=6, SOCK_STREAM=1, Linux SOCK_CLOEXEC를 포함한 값 524289를 대상으로 고정한다. FD는 signed int64로 통일하고 SO_COOKIE의 optval/optlen은 각각 non-null 검사 후 성공한 반환의 길이가 8바이트인지 검사한다. 이로써 startup AF_UNIX socket을 실험용 FD 상태 머신에 포함하는 문제를 방지한다. 수집 범위를 제한하는 수정이며 일반 socket 수집기의 coverage를 늘리는 변경은 아니다.

후속 실측은 [FD 기술 기록](../../technical/2026-12-06/s1-fd-lifecycle-live-validation.md) 및 [TCP·Same-child·Coordinated 기술 기록](../../technical/2026-12-06/s1-tcp-same-child-coordinated-live-validation.md)에 상세히 남겼다.

## Next steps

TCP Connect guarded compile/live → independent same-child → coordinated field gate → 전체 회귀/CI 및 인수. 기존 엄격한 검증 경계와 별도 현장 승인 유지. 자세한 전체 상태는 [2026-12-06 중간점검](../../history/project-status-2026-12-06.md).

## Follow-up — same day

Kali 제한 로컬 Witness 9/9 및 Detection 777/777 PASS(작업자 보고, `4f71b93`); #198 `96b9b72` CI 3/3 성공 및 Detection 병합 `9d0a712`. #199 통합 후보 반영/신규 CI 대기. 실제 동일 Run, 독립 Ground Truth, DB/UI 인수, 운영 배포는 미검증. 위 FD checkpoint는 당시 기록으로 보존한다. [FD 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-fd-lifecycle-live-validation.md) · [TCP/Same-child/Coordinated 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-tcp-same-child-coordinated-live-validation.md).
