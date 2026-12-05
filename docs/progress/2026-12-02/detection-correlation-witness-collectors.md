# Development Log — 2026-12-02

> 2026-12-05 KST에 기존 개발 기록·기술 문서·정확한 커밋/CI를 대조하여 소급 정리한 기록이다. 신규 실행이나 과거 시각의 직접 검증을 주장하지 않는다. GitHub 연동을 통한 AI 지원 작업과 운영자 보고를 구분한다.

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-02 KST |
| Author | psalms5110 |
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
