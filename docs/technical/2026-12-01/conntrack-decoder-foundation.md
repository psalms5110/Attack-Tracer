# v0.7 — Conntrack decoder foundation

2026-12-01 KST / Detection / Correlation / implementation candidate

## Objective

Extract the bounded IPv4/TCP record decoding and NAT direction checks from the
successful isolated eBPF / Conntrack experiment (operator report, section 3.44).
This is an offline component, not an operational collector.

## Design

```mermaid
flowchart LR
  A["CT_NEW payload"] --> B["Bounded attribute decoder"]
  B --> C["Original / Reply / Status / Zone"]
  C --> D["Direction and NAT flag consistency"]
  D --> E["Immutable snapshot record"]
  E -.-> F["Future independent lifetime / namespace / audit / EVE review"]
```

- The caller must supply exactly one CT_NEW payload, after validating transport
  framing, sender, sequence, dump completion and interruption. This module does
  not read Netlink or attach probes.
- Decode explicit IPv4/TCP, network byte order, positive ports, relevant nested
  fields, status and optional top-level zone. Preserve missing zone as None.
  Reject directional zone attrs, duplicate relevant attrs, malformed lengths,
  unsupported protocols and inconsistent address/port translation versus NAT bits.
- Classify direct, source NAT, destination NAT and combined NAT as **snapshot
  observations only**. Existing socket_flow_mapping accepts direct/source NAT
  for its reviewed witness contract; no production mapping behavior is changed.
- Loopback accepted for isolated tests only. No external evidence is authenticated.
  A snapshot does not establish validity interval, namespace equivalence, event
  completeness, process ownership or sensor Flow identity. Never synthesize those
  values or review flags from decoder output.
- No CLI, live socket, trace attachment, DB access or service configuration change.

## Verification

Synthetic unit tests cover direct/SNAT/DNAT/combined, port/address changes,
loopback, zone preservation, missing zone, unknown attributes, duplicate fields,
malformed frames, unsupported protocol and status inconsistency.
CI and actual host capture integration must be verified separately.

## References

- [Linux conntrack Netlink specification](https://docs.kernel.org/netlink/specs/conntrack.html)
- [Linux UAPI conntrack attribute definitions](https://github.com/torvalds/linux/blob/master/include/uapi/linux/netfilter/nfnetlink_conntrack.h)
- [Linux UAPI conntrack status bits](https://github.com/torvalds/linux/blob/master/include/uapi/linux/netfilter/nf_conntrack_common.h)
- [Integrated validation report](../../progress/2026-11-30/shared-frontend-local-integration.md#344-v07-ebpf-socket--conntrack-통합-대조)
- [Existing socket-flow mapping contract](../../../detection-correlation/detection_engine/socket_flow_mapping.py)

## Next gates

Bounded transport reader with explicit timeout/size/sequence/error and loss
handling, operation-time observations and clock/namespace binding; separate
authorized Docker path and sensor observations; independent Run review and
existing mapping contract integration only after sufficient evidence.
