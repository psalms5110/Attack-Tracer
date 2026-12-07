# v0.8 Detection — 실측 재개 및 최종 인수 지침

> 최신 재개 지점: [11. 통합 및 실제 Run 준비](#11-2026-12-06--completed-local-witness-and-remote-integration). 아래 1~10절은 진단 이력으로 보존한다.


2026-12-02 KST / 구현 후보 및 실측 준비 / 팀 승인 또는 실제 전체 검증 기록 아님.

## 1. 재개 기준

담당자 지침의 Phase 12–16을 유지한다. v0.8 개발 일지의 세부 Phase는 구현 작업 단위이며 역할 문서 번호를 대체하지 않는다. PR #184는 develop/v0.7 대상 draft. Kali 마지막 확인 HEAD d22f0c8, Lifecycle 11/11 OK (0.006s, 운영자 보고). 수정 후 실제 Lifecycle replay는 2026-12-03 운영자 보고로 제한적 성공 확인. 최신 통합 후보 76c8416 CI 세 가지 모두 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889177), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889202), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889232). CLI 커밋 4002a44도 Detection/Local Demo/PostgreSQL API CI 성공 확인 (개발 기록 3.65).

| 역할 Phase | 확인된 상태 | 남은 검증 |
| --- | --- | --- |
| 12 Mixed | Kali 격리 TCP/UDP 통신·CLI counts·TCP tuple 일치, UDP 제외 확인 | 독립 digest/UDP tuple, AWS mixed 범위 |
| 13 Lifecycle | 수정 후 격리 실측 NEW 1/UPDATE 5/DESTROY 1, 동일 tuple pair 1 성공 | 경쟁/손실 범위, 자연 만료 |
| 14 Witness | 별도 P1 및 user FD smoke 실측; U1 connect/S1/동일 child/동시 수집 후보 구현, 이전 head CI 성공 | 실제 BTF/attach/cleanup, 동일 child/동시 수집, audit/EVE 및 NAT 경계 |
| 15 Actual Run | 기존 RAW/mapping/replay/plan 구현 및 합성 CI | 승인된 동일 Run 원본/독립 검토 및 Backend/Frontend 인수 |
| 16 Evaluation | 기존 8개 target 평가/다중 Run 코드 구현 | 독립 labels, 실제 metrics 또는 N/A, 최종 UI/보고 |

## 2. Kali 복귀 시

별도 worktree 사용. 기존 main 작업 트리를 변경하지 않는다. 아래 SHA는 실행 전 검토한 승인된 실제 SHA로 설정한다. 미커밋 변경이 있으면 중단하고 보존한다.

```bash
cd ~/Projects/capstone-v08-witness
git status --short
git fetch origin refs/heads/work/v07-detection
git log -1 --oneline origin/work/v07-detection
# 팀이 검토한 exact SHA만 detached checkout
git switch --detach "${APPROVED_SHA:?}"
git rev-parse HEAD
git status --short
cd detection-correlation
python3 -B -m unittest discover -s tests -p 'test_conntrack_lifecycle.py' -v
```

기존 Phase 15D Lifecycle 수정 후 재실측은 제한적 성공했다(2026-12-03). 환경 또는 코드 변경 시 필요한 범위에서 재실행한다. 격리된 Network Namespace, namespace-local ct rule, 정확한 test tuple의 명시적 삭제에 대한 별도 승인이 필요하다. 기존 [Listener 기술 기록](../technical/2026-12-02/conntrack-notification-listener.md) 및 [개발 기록](../progress/2026-11-30/shared-frontend-local-integration.md)의 진단 이력을 따른다. NEW/DESTROY 각 1, 같은 tuple pair 1, scope stable, loss none_reported가 목표. UPDATE 수는 환경 의존적. 자연 만료나 완전성 증명이 아니다.

## 3. 독립 단계 Smoke CLI

새 CLI는 하나의 명시적 stage만 수행한다. 관리자 권한을 자동 요청하지 않으며, root로 실행할 경우 신뢰할 수 있는 정확한 체크아웃과 이미 승인된 권한만 사용한다. 실제 tracer 실행 전 바이너리/BTF/tracepoint/fexit 환경과 승인 범위를 검토한다. 일반 계정 stage와 tracing stage를 분리한다. 실패 시 즉시 중단하고 원인을 진단한다. 모든 명령을 한꺼번에 연결하지 않는다.

```bash
python3 -B -m detection_engine.witness_smoke_cli user-fd --approve-local-smoke
python3 -B -m detection_engine.witness_smoke_cli user-connect --approve-local-smoke
```

커널 추적은 별도 승인된 환경에서만 다음 중 해당 단계를 한 개씩 실행한다. 아래 sudo는 기존 승인된 권한이 있는 경우의 예시이며 권한 부여 지침이 아니다.

```bash
sudo /usr/bin/python3 -B -m detection_engine.witness_smoke_cli p1 --approve-local-smoke --approve-kernel-trace
sudo /usr/bin/python3 -B -m detection_engine.witness_smoke_cli s1-fd --approve-local-smoke --approve-kernel-trace
sudo /usr/bin/python3 -B -m detection_engine.witness_smoke_cli s1-connect --approve-local-smoke --approve-kernel-trace
sudo /usr/bin/python3 -B -m detection_engine.witness_smoke_cli same-child --approve-local-smoke --approve-kernel-trace
```

| stage | 최소 기대 집계 |
| --- | --- |
| user-fd | operation_count 9, fd_reused 관측값 (재사용 보장 아님) |
| user-connect | operation_count 4, peer_tuple_match true |
| p1 | exec_record_count 1, tracer_exit_code 0 |
| s1-fd | operation_count 9, fd_reused 관측값 |
| s1-connect | operation_count 4, peer_tuple_match true |
| same-child | operation_count 4, process_reference_match/socket_operations_match/peer_tuple_match true |

Exit 0은 제한 진단 성공, 2는 잘못된 요청/환경, 3은 진단 차단. stdout은 집계만 반환하며 원본이나 증거 파일을 영구 저장하지 않는다. 실제 독립 검토에 사용할 원본은 별도 승인된 비공개 수집 절차가 필요하다. CLI는 실제 Ground Truth·audit serial·NAT lifetime·ownership을 생성하지 않는다. raw stdout, private tuple, PID, hash, 비공개 경로는 공개 로그에 넣지 않는다.

## 4. Coordinated field gate

위 독립 단계 성공 이후 [통합 수집 계약](../technical/2026-12-02/coordinated-witness.md)에 따라 별도의 승인된 disposable loopback-only Namespace에서만 `capture_coordinated_connect`를 검토·실행한다. outside_scope는 Namespace 진입 전 직접 확보하며, 내부 scope와 구분한다. 별도 ct 활성화, 빈 baseline, 명시적 test tuple 삭제 승인 필요. 신규 CLI에는 삭제를 포함하지 않는다. 목표는 연결 유지 중 snapshot, 동일 child의 P1/S1/U1 대응, NEW/DESTROY pair 및 blockers 없음이다. 실제 통합 실행은 아직 미검증이며 실패하면 승인/저장/리뷰로 승격하지 않는다. 강제 종료 후 임시 파일과 소유한 프로세스 정리 여부는 별도 확인한다.

## 5. Scenario B 실제 Run 인수

공식 [현장 실행서](scenario-b-field-runbook.md), [독립 평가 체크시트](scenario-b-field-evaluation-checksheet.md), [역할 지침](../roles/v07-followup/detection-correlation.md)의 G0–G6을 유지한다. 로컬 smoke를 실제 AWS/Docker Run으로 재사용하지 않는다.

| 단계 | 담당 / 인수 대상 | 통과 기준 |
| --- | --- | --- |
| I2 / G0 | Lab + Detection | 실제 승인 범위, 현재 sensor coverage, UTC/clock, 원본 경계 |
| G1–G4 | Lab + Detection | 실제 대상의 독립 process/socket/tuple 및 NAT/clock 근거, 경쟁/손실 검토 |
| G5 | Lab + Detection / 독립 검토자 | 동일 Run의 RAW auditd serial/physical line, EVE flow/physical line, 원본 해시, Web–Host 및 Host–Outbound 대응 |
| Intake / prepare | Detection | 기존 RAW intake 및 prepare, 오류/누락/범위 확인 |
| Preview / review / analyze / replay | Detection + 독립 검토자 | [기존 mapping workflow](../technical/2026-11-27/scenario-b-mapping-workflow-cli.md), 정확한 membership와 별도 승인. partial 보존 |
| G6 / evaluate | 독립 평가자 + Detection | 예측 열람 전 고정 labels, 8개 target exact-match, excluded/unmatched/분모 확인 |
| Plan / DB / UI | Backend + Frontend | complete/unblocked plan, 별도 승인 격리 DB, readback와 동일 Incident/Timeline/Path 대조 |

기존 process/flow witness 스키마에 local diagnostic을 자동 변환하지 않는다. actual mapping에는 별도 실제 원본/독립 검토 근거가 필요하다. 실측 불가 시 partial/inconclusive 및 N/A. 합성 Local Demo의 시연 범위와 실제 성과를 구분한다.

## 6. 최종 보고

기록할 내용: exact SHA/CI, 실제 성공과 실패, raw provenance의 비공개 보존, Run 경계, 독립 평가의 대상별 결과 및 제외 사유, Backend/Frontend 인수 여부. 미확인 사항은 미확인으로 남긴다. 실제 Scenario B 및 독립 Ground Truth는 현재 미확보. 이 문서만으로 Phase 15–16 완료, PR 병합 또는 팀 인수를 선언하지 않는다.

## 7. Kali pause checkpoint — 2026-12-03 KST

Operator pauses before executing the minimal bpftrace A–D comparison. Last reported detached witness worktree head 7098088dc556b68d80bd06d816d8033347501e18; source tests 5/5 passed (0.006s), S1 FD smoke still blocked. First unsigned FD warnings were replaced in the diagnostic output by Addrspace mismatch warnings on args.ret comparisons and args.level/optname/cmd predicates. Diagnostic truncated to 1024 bytes; no complete compiler output or proof that all previous warnings disappeared. Strict stderr rejection remains enabled. U1 standalone connect at 4002a44 passed; corrected Lifecycle at d22f0c8 passed within isolated direct explicit deletion scope. Exact 7098088 CI [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46937158888), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46937158859), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46937159504) success. No live S1 success.

Resume on the same clean detached worktree; confirm exact SHA and bpftrace version first. No fetch or package change required for this diagnostic. Run the pending four-case test below, capture exit code and stderr for each case; the empty branch is only a minimal compiler probe, not a real capture. If dry-run unsupported or the compiler optimizes away the comparison, record that limitation and design a second controlled diagnostic before any source changes. Do not suppress warnings or treat dry-run success as live witness proof.

```bash
sudo /usr/bin/python3 -I -B - <<'PY'
import subprocess
cases = {
    "A_original": "args.ret >= 0",
    "B_cast_argument": "(int64)args.ret >= 0",
    "C_cast_constant": "args.ret >= (int64)0",
    "D_cast_both": "(int64)args.ret >= (int64)0",
}
for name, expression in cases.items():
    probe = ("tracepoint:syscalls:sys_exit_socket /pid == cpid/ "
             "{ if (" + expression + ") { } }")
    print("\\n[TEST]", name, flush=True)
    print("EXPRESSION:", expression, flush=True)
    try:
        result = subprocess.run(
            ["/usr/bin/bpftrace", "-q", "-k", "--dry-run", "-e", probe,
             "-c", "/usr/bin/true"],
            capture_output=True, text=True, timeout=10)
        print("EXIT_CODE:", result.returncode)
        print("STDERR:", result.stderr.strip() or "(empty)")
    except subprocess.TimeoutExpired:
        print("STATUS: TIMEOUT")
PY
```

Next: use actual output to isolate scalar address-space issue; then repeat S1 FD, S1 TCP Connect, Same-Child and coordinated capture individually. No source modifications while Kali unavailable for this issue. No shared DB/AWS, independent labels or actual Scenario B claim.

## 8. Subsequent minimal diagnostic checkpoint (recorded 2026-12-05 KST)

After the section 7 pause, operator-reported A–D and E–H (local variable, typed local, map, local zero) comparisons returned exit 0 with Addrspace warnings; do not treat compilation exit 0 as acceptance. Comparison-free syscall return probe dry-run exit 0 with empty stderr. First inline Python child live invocation produced SyntaxError and zero records despite tracer exit 0. Operator later reported expected PASS for the private temporary script child invocation; final stdout/HEAD not independently verified. A separate Socket Cookie comparison probe was supplied, result not reported. No S1 producer source changes. The exact local diagnostic SHA must be reconfirmed before resuming; S1 FD, S1 TCP, same-child, coordinated and real Run remain blocked or pending. Keep strict stderr rejection and independent evidence/approval requirements. See [dated development log](../progress/2026-12-05/shared-lab-backend-stabilization.md).

## 9. 2026-12-06 — Socket Cookie 재개 및 upstream 호환성 진단

운영자 보고 clean detached 7098088, kernel 7.2.15+kali-amd64, Python 3.14.8, bpftrace 0.27.1. 최초 Cookie dry-run exit 0이나 $len == 8 비교 경고로 차단; cast 두 종류, subtraction, XOR 네 조건 모두 같은 경고, accepted 0/4. Live 미실행. 공식 [bpftrace #5470](https://github.com/bpftrace/bpftrace/pull/5470) 2026-12-03 병합, Boolean 결과의 주소 공간 결합 전 반환 수정 및 회귀 확인. 조회한 master CHANGELOG에서 Unreleased, 0.27.1에 포함되지 않음. 실제 패치 바이너리 호환성 미검증. 패키지 후보/빌드 도구 조회 후 별도 검토; strict stderr 유지. S1/G3/G4 및 I2는 미완료. [상세 개발 일지](../progress/2026-12-06/detection-correlation-socket-cookie-diagnostic.md).

### 9.1 Patch build and limited live success

운영자 보고: 최소 apt simulation 0 upgrade/17 new/0 remove, CMake 4.3.4/Ninja 1.13.2/LLVM 21.1.8, v0.27.1 + PR #5470 2-file diff, separate Release binary SHA256 4c88c5ec6f43ff868e495c7e3f4bd7c604e5cf3e65547e05ef92d20307411cdf. Original/patched dry-run 차이에서 Addrspace warnings 3개 위치 제거, nested pointer checks 후 patched compile/live exit 0, stderr empty, one kernel/one user, FD/Cookie/length match true. 기존 producer 소스 미변경, 전체 S1 FD/TCP/same-child/coordinated 및 I2 pending. 상세 빌드 경고와 검증 한계는 [개발 일지](../progress/2026-12-06/detection-correlation-socket-cookie-diagnostic.md).

## 10. 2026-12-06 — S1 FD committed live checkpoint

작업자 보고: `fix/s1-fd-socket-scope` 로컬 소스 커밋 `1cd15d58df775fe89b0c4fab2c85db263fea90cf`, 문서 커밋 `8d0c514`, clean. AF_UNIX 혼입 및 FD 재사용으로 발생한 REJECT 26건을 IPv4 TCP scope filter와 pointer guard로 수정. 기존 Decoder 그대로 9/9 offline, 무경고 compile, P1 1/S1 9/REJECT 0, fd_reused true, live PASS. 검증된 별도 patched binary 및 fixed child script 실행 명령을 사용했다. 이전 detached `7098088`은 역사적 baseline으로 보존. 로컬 수정의 원격 반영과 exact-head CI는 아직 미확인.

다음은 TCP Connect: 기존 offline 5/5 PASS; guarded compile/live는 미수행. 기존 strict stderr, 원본 decoder, 제한 loopback/고정 child 및 승인 조건 유지. 이후 same-child, coordinated 순차 검증. 독립 child match, capture completeness, ownership, 실제 Run, G3/G4/I2 완료를 선언하지 않는다. [새 개발 기록](../progress/2026-12-06/detection-s1-fd-validation-checkpoint.md) · [중간점검](../history/project-status-2026-12-06.md).

## 11. 2026-12-06 — Completed local Witness and remote integration

Kali 제한 로컬 Witness 9/9 및 Detection 777/777 PASS(작업자 보고, `4f71b93`); #198 `96b9b72` CI 3/3 성공 및 Detection 병합 `9d0a712`. #199 통합 후보 반영/신규 CI 대기. 실제 동일 Run, 독립 Ground Truth, DB/UI 인수, 운영 배포는 미검증.

[FD 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-fd-lifecycle-live-validation.md) · [TCP/Same-child/Coordinated 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/96b9b72ce7b2ba77d4f607068c78a5436fe394b9/docs/technical/2026-12-06/s1-tcp-same-child-coordinated-live-validation.md).

로컬 실험을 반복할 필요는 없다. #199 및 갱신 #197의 exact-head CI와 통합 후 #194의 새 CI를 확인한다. actual Run의 I2/G0~G4 승인, sensor coverage/clock, private raw 자료 및 독립 정답 인수를 다음 작업으로 준비한다. 평가와 DB/UI 반영은 별도 승인·검증 기준을 따른다. 기존 strict stderr, 범위 제한, 원본 decoder 및 현장 승인 정책을 유지한다.
