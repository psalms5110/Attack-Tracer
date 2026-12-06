# Development Log — 2026-12-02

> 2026-12-05 KST에 기존 개발 기록·기술 문서·정확한 커밋/CI를 대조하여 소급 정리한 기록이다. 신규 실행이나 과거 시각의 직접 검증을 주장하지 않는다. GitHub 연동을 통한 AI 지원 작업과 운영자 보고를 구분한다.

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-02 KST |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 독립 Witness Collector 기반 및 제한된 Kali 진단 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #184](https://github.com/psalms5110/2026-fall-semester-capstone/pull/184) |

## 2. Objective

Conntrack 알림 수집, 독립 Process/Socket reference와 커널 관측 후보를 구현하고 각 단계의 제한된 실측을 구분한다.

## 3. Work Performed

- Notification Listener와 scope/clock/loss/size 검증, bounded Netlink 수신 및 offline replay.
- Process Identity 및 P1 exec, 독립 U1 FD/connect helper, S1 FD/TCP producer, same-child 및 coordinated loopback 수집 후보, 단일 단계 smoke CLI 구현. 상세 커밋과 실패·수정 이력은 원본 §3.49–3.64 및 기술 문서에 보존.
- Kali 운영자 보고: U1 FD smoke 9 operations 및 FD 재사용 true. P1 불필요한 cast 경고와 transport LF framing을 수정한 후 6ed9391에서 exec 1건, tracer exit 0 확인. 별개 관측이며 동일 child 검증 아님.
- Mixed loopback 최초 빈 snapshot 후 namespace-local ct rule을 적용한 격리 재시험에서 TCP/UDP 전송 성공, CLI 각 1건, 원본 payload 2건, TCP tuple match 1, UDP exclusion 1, scope/digest 일치 보고. 정확한 HEAD는 mixed 출력에서 재인쇄되지 않음.
- Lifecycle 알림 7개 중 DESTROY header port 예외를 진단·수정; 이후 실제 replay 성공은 12월 3일 기록에서 분리한다.

### 3.1 독립 관측 채널의 구성

```text
P1 : 고정 child EXEC 및 process identity
S1 : syscall 기반 socket/FD 관측
U1 : child 내부 독립 procfs 및 socket operation frame
CT : 동일 namespace 내 snapshot과 NEW/UPDATE/DESTROY
```

P1은 S1/U1이 참조하는 실행 기준이고, FD 번호 자체는 재사용될 수 있으므로 cookie와 operation sequence를 함께 검사한다. 독립 U1의 FD 예제는 SOCKET → COOKIE → DUP → COOKIE → CLOSE → SOCKET → COOKIE → CLOSE → CLOSE의 9개 연산을 사용한다. TCP 연결 예제는 SOCKET → COOKIE → CONNECT → CLOSE의 4개 연산이다. U1과 P1을 각각 성공시켰다는 사실만으로 동일 child에서 수집한 관측이 일치한다고 볼 수 없다.

### 3.2 동일 child 비교 및 coordinated 관측 설계

후속 구현이 요구하는 핵심 조건은 같은 process reference, 의미상 동일한 socket operation 목록, accepted peer tuple, 연결 수 1개, 종료 시 추적 FD 0개이다. 각 operation의 관측 시간은 동일하다고 가정하지 않는다.

```text
lag_i = t_user,i - t_kernel,i
0 <= lag_i <= 100,000,000 ns
```

100ms는 검사 정책의 상한이고 실제 시계 정확도나 평균 지연 측정값은 아니다. coordinated capture는 알림 listener를 먼저 시작하고 연결이 유지되는 동안 snapshot을 확보한 뒤 child를 종료하여 관측 순서를 검증하도록 구성했다. [Same-child 구현](../../../detection-correlation/detection_engine/same_child_connect.py) · [Coordinator](../../../detection-correlation/detection_engine/coordinated_witness.py). 12월 2일에는 이 통합 실행을 아직 검증하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| U1 FD | [60676cc Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46690598739); 운영자 9 operations, fd_reused true | Passed (제한 보고) |
| P1 exec | [6ed9391 Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46867356597); 운영자 exec 1건/exit 0 | Passed (제한 보고) |
| Mixed Conntrack | 운영자 격리 TCP/UDP 및 tuple/digest 집계 | Passed (제한 보고) |
| Coordinated candidate | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889177), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889202), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889232) exact 76c8416 | Passed (합성) |
| 실제 S1/same-child/coordinated | 미실행 또는 미검증 | Not Tested |

## 5. Deliverables

- [Listener](../../technical/2026-12-02/conntrack-notification-listener.md), [Process Identity](../../technical/2026-12-02/process-identity-foundation.md), [P1](../../technical/2026-12-02/process-observation-producer.md)
- [Witness foundations](../../technical/2026-12-02/witness-foundations-batch.md), [S1 FD](../../technical/2026-12-02/socket-observation-producer.md), [S1 TCP](../../technical/2026-12-02/socket-connect-producer.md)
- [Same-child](../../technical/2026-12-02/same-child-connect.md), [Coordinated](../../technical/2026-12-02/coordinated-witness.md), [재개 지침](../../evaluation/v08-detection-resume-and-handoff.md)

## 6. Issues & Limitations

로컬 격리 및 합성 결과다. 실제 원본을 독립 재검토하지 않았으며 kernel ownership, 수집 완전성, NAT 유효 기간, audit/EVE 대응을 증명하지 않는다. 원격 AWS나 공유 DB 변경 없음.

## 7. Next Steps & Dependencies

12월 3일 수정 Lifecycle 재시험 및 U1 connect; 이후 S1 FD/TCP, same-child, coordinated 검증 순서 유지.

## 8. References

- [원본 상세 기록 §3.49–3.64](../2026-11-30/shared-frontend-local-integration.md)
- [12월 3일 통합 기록](../2026-12-03/shared-witness-integration-validation.md)
- [Development Log Index](../README.md)
