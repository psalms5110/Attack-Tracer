# Development Log — 2026-11-27 안정화 Phase 08: witness field verification gates

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Lab |
| Task | 안정화 Phase 08: witness field verification gates |
| Status | Completed (문서 작성; 팀 검토·현장 확인 대기) |
| Related Issue | N/A |
| Related PR / Commit | [PR #146](https://github.com/psalms5110/2026-fall-semester-capstone/pull/146) · [`ca57df0`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ca57df0248fc0ca60f97e82381cf07473ecd8ba0) |
| Base | `test/scenario-b-mapping-integration-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

검증된 합성 mapping 경로와 실제 현장 수집의 차이를 명확히 한다.

## 3. Work Performed

#145의 DB rollback·Chromium 결과를 정리하고 Tracepoint attach, 독립 시계, 프로세스/소켓 identity, NAT 대응 및 검토 게이트를 문서화했다.

2026-11-27 KST. Baseline #145 `3717fafb734552d5d958c8ccfc1436da81435646`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600480), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600495), [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600391) completed/success. Both new mapping rollback and browser steps success. No change to this validated code snapshot.

### Evidence boundary

Operator-reported AWS metadata: x86_64 AWS kernel 7.0.0-1014-aws, bpftrace 0.25.0, bpftool 7.7.0/libbpf 1.7, readable BTF and 13/13 fixed tracepoint formats with sudo, loaded conntrack/NAT modules, no conntrack userspace package. These are metadata observations, not instrumentation or capture verification. Earlier benign network/host probes were separate and cannot be combined into a complete scenario. No actual smoke output received as of this record.

```mermaid
flowchart TD
  A[Verified synthetic CLI DB browser] --> B[Reviewed AWS metadata]
  B --> C{Lab owner approves bounded smoke}
  C -->|Yes| D[Single exec tracepoint load and attach]
  D --> E{Clean exit and benign child count}
  E -->|Yes| F[Design next narrow field test]
  C -->|No| G[Keep field gate pending]
  E -->|No| G
  F --> H[Process identity and clock]
  H --> I[Socket identity and lifecycle]
  I --> J[Tuple and NAT lifetime]
  J --> K[Independent audit and EVE review]
```

| Gate | Current status | Minimum acceptance |
| --- | --- | --- |
| Synthetic integration | CI verified | Same synthetic candidate through database and browser |
| Kernel metadata | Operator reported | Available tools, BTF and fixed format readability |
| Basic attach/exec count | Pending | Clean exit 0 on each approved test; positive child count |
| Process/clock observation | Pending | Actual operation-time identities and measured clock conversion |
| Socket/FD lifecycle | Pending | Actual cookie and descriptor association, account for reuse and competing events |
| Tuple/NAT | Pending | Reviewed direction, namespace and validity interval; no inference from a snapshot |
| Independent review | Pending | Original same-Run raw evidence, exact membership and separately reviewed associations |

Follow the exact bounded commands in [previous smoke plan](../2026-11-26/scenario-b-witness-collector-preflight.md#proposed-narrow-smoke-test-not-executed-separate-lab-owner-approval-required). Stop after load/attach failure, warning or timeout. Only after clean result run fixed benign child test. No install, broad trace, service changes or full conntrack dump. Report exit code and aggregate count only. No kernel policy weakening. Smoke success is not evidence of cookie, FD, lineage, NAT or clock alignment. Next implementation choices depend on actual output; provisional clock envelopes from Phase 04 are not measured accuracy.

No AWS command was executed by this documentation change. No team DB or main changes, no new collector or claims of actual acquisition. Separate Lab owner authorization is required for attachment.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| PR-triggered workflow | 조회한 목록에 정확한 head의 별도 기록 없음 | Not Tested / 확인 불가 |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #146 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/146/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 attach나 수집기를 실행했다는 기록이 아니다. Lab 승인과 관측이 필요하다.

## 7. Next Steps & Dependencies

별도 승인된 bounded smoke 및 실제 Witness 확인을 진행한다.

## 8. References

- [PR #146 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/146)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ca57df0248fc0ca60f97e82381cf07473ecd8ba0)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-witness-field-gates.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

