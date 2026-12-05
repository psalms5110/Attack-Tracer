"""Private one-hop process creation witness comparison, not lineage authentication."""
from __future__ import annotations

from collections import Counter
import hashlib

from .audit_socket_evidence import read_audit_observations
from .process_socket_mapping import (
    _process_key, _text, _uint, _time, _clock_span_consistent, WITNESS_CLOCK_SPREAD_NS,
)
from .socket_flow_mapping import compare_socket_flow, _object_digest

_SCOPE = {"schema_version", "run_id", "audit_sha256", "process_evidence_sha256",
          "flow_evidence_sha256", "births"}
_BIRTH = {"parent_exec_serial", "child_exec_serial", "boot_id", "pid_namespace",
          "network_namespace", "parent_pid", "parent_start_ticks", "child_pid",
          "child_start_ticks", "observed_at", "monotonic_ns", "evidence_ref"}


def compare_child_flow(audit_data, flow_data, *, source_id, host, process_evidence,
                       flow_evidence, lineage_evidence):
    """Compare direct parent creation witnesses to replayed child-owned socket Flow.

    No inferred PPID links, grandchildren, inherited descriptors or namespace
    transitions. The caller supplies all relevant creation witnesses, tied to
    independently retained operation-time records. No collector or authority.
    """
    mapping = compare_socket_flow(audit_data, flow_data, source_id=source_id, host=host,
                                  process_evidence=process_evidence, evidence=flow_evidence)
    if (not isinstance(lineage_evidence, dict) or set(lineage_evidence) != _SCOPE
            or lineage_evidence["schema_version"] != "1.0"
            or lineage_evidence["run_id"] != mapping["run_id"]
            or lineage_evidence["audit_sha256"] != hashlib.sha256(audit_data).hexdigest()
            or lineage_evidence["process_evidence_sha256"] != _object_digest(process_evidence)
            or lineage_evidence["flow_evidence_sha256"] != _object_digest(flow_evidence)):
        raise ValueError("Invalid lineage scope or snapshot digest")
    audit = {o["serial"]: o for o in read_audit_observations(
        audit_data, source_id=source_id, host=host)["observations"]}
    witnesses = {w["serial"]: w for w in process_evidence["witnesses"]}
    births = lineage_evidence["births"]
    if not isinstance(births, list) or len(births) > len(witnesses):
        raise ValueError("Invalid process creation witness list")
    refs = {w["evidence_ref"] for w in witnesses.values()}
    for m in flow_evidence["mappings"]:
        refs.add(m["socket_ref"])
        if m["nat"] is not None:
            refs.add(m["nat"]["evidence_ref"])
    by_child, parents, child_keys = {}, Counter(), Counter()
    for b in births:
        if not isinstance(b, dict) or set(b) != _BIRTH:
            raise ValueError("Invalid process creation witness fields")
        ps, cs = b["parent_exec_serial"], b["child_exec_serial"]
        if (not _uint(ps) or not _uint(cs) or ps == cs
                or ps not in audit or cs not in audit or cs in by_child
                or any(audit[s]["kind"] not in ("execve", "execveat") for s in (ps, cs))
                or not _text(b["evidence_ref"]) or b["evidence_ref"] in refs):
            raise ValueError("Invalid creation witness reference")
        p, c = witnesses[ps], witnesses[cs]
        if (not _uint(b["parent_pid"], 2**31 - 1, positive=True)
                or not _uint(b["child_pid"], 2**31 - 1, positive=True)
                or not _uint(b["parent_start_ticks"]) or not _uint(b["child_start_ticks"])
                or not _uint(b["pid_namespace"], positive=True)
                or not _uint(b["network_namespace"], positive=True)
                or not _uint(b["monotonic_ns"], positive=True)
                or any(b[k] != p[k] or b[k] != c[k]
                       for k in ("boot_id", "pid_namespace", "network_namespace"))
                or b["parent_pid"] != p["pid"] or b["child_pid"] != c["pid"]
                or b["parent_start_ticks"] != p["start_ticks"]
                or b["child_start_ticks"] != c["start_ticks"]
                or p["pid"] == c["pid"] or c["ppid"] != p["pid"]
                or p["start_ticks"] > c["start_ticks"]):
            raise ValueError("Creation witness process identity differs")
        stamp = _time(b["observed_at"])
        if (not ps < cs or not p["monotonic_ns"] < b["monotonic_ns"] < c["monotonic_ns"]
                or not _time(audit[ps]["timestamp"]) <= stamp <= _time(audit[cs]["timestamp"])):
            raise ValueError("Invalid process creation order")
        refs.add(b["evidence_ref"])
        by_child[cs] = b
        parents[_process_key(p)] += 1
        child_keys[_process_key(c)] += 1
    # Observe all supported records, not just selected parent and child.
    groups = {}
    for serial, w in witnesses.items():
        groups.setdefault(_process_key(w), []).append(audit[serial])
    blocked = Counter(mapping["blockers"])
    # Birth witnesses must share the same wall/monotonic offset envelope
    # as every supplied operation witness, not just their selected parent.
    clock_ok = _clock_span_consistent(
        ((_time(w["observed_at"]), w["monotonic_ns"])
         for w in [*witnesses.values(), *births]), WITNESS_CLOCK_SPREAD_NS)
    if not clock_ok:
        blocked["clock_elapsed_mismatch"] = 1
    results = []
    for m in mapping["candidates"] if clock_ok else ():
        cs = m["exec_serial"]
        b = by_child.get(cs)
        if b is None:
            blocked["missing_creation_witness"] += 1
            continue
        ps = b["parent_exec_serial"]
        p, c, conn = witnesses[ps], witnesses[cs], witnesses[m["connect_serial"]]
        key = _process_key(p)
        # The narrow mode accepts a parent with only one supported operation
        # (its successful exec) and one observed child lifetime. A different
        # child exec in the same PID namespace with matching PPID competes,
        # even if no birth witness was supplied for that child.
        other_children = {
            _process_key(w) for w in witnesses.values()
            if w["boot_id"] == p["boot_id"] and w["pid_namespace"] == p["pid_namespace"]
            and w["ppid"] == p["pid"] and w["pid"] != p["pid"]
        }
        if (parents[key] != 1 or child_keys[_process_key(c)] != 1
                or other_children != {_process_key(c)} or len(groups[key]) != 1):
            blocked["competing_parent_or_child"] += 1
            continue
        if (not audit[ps]["success"] or p["euid"] != c["euid"]
                or audit[ps]["arch"] != audit[cs]["arch"]):
            blocked["parent_execution_or_identity_mismatch"] += 1
            continue
        gap = (_time(audit[m["connect_serial"]]["timestamp"]) -
               _time(audit[ps]["timestamp"])).total_seconds()
        if not 0 <= gap <= 60 or not 0 < conn["monotonic_ns"] - p["monotonic_ns"] <= 60_000_000_000:
            blocked["parent_connect_window_mismatch"] += 1
            continue
        results.append(dict(m, exec_serial=ps, connector_exec_serial=cs,
                            creation_ref=b["evidence_ref"],
                            lineage_type="direct_child", status="child_flow_witness_match"))
    return dict(mapping, candidates=sorted(results, key=lambda m: m["connect_serial"]),
                blockers=dict(sorted(blocked.items())),
                lineage_evidence_sha256=_object_digest(lineage_evidence),
                process_lineage_verified=False)
