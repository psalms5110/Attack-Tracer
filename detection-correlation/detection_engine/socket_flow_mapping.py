"""Private socket -> sensor Flow comparison; no NAT collection or review flags."""
from __future__ import annotations

from collections import Counter
import hashlib
import ipaddress
import json

from .audit_socket_evidence import read_audit_observations
from .host_outbound import _flow_stamp
from .process_socket_mapping import compare_process_socket, _text, _uint, _time
from .scenario_b_runner import _strict_json

LIMIT = 1024 * 1024
_SCOPE = {"schema_version", "run_id", "audit_source_id", "host", "audit_sha256",
          "process_evidence_sha256", "flow_source_id", "flow_sha256", "sensor_interface",
          "mappings"}
_MAPPING = {"connect_serial", "boot_id", "network_namespace", "socket_cookie",
            "observed_at", "socket_tuple", "socket_ref", "nat"}
_NAT = {"boot_id", "network_namespace", "zone", "original", "reply",
        "valid_from", "valid_until", "evidence_ref"}


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _object_digest(value):
    return _digest(json.dumps(value, sort_keys=True, ensure_ascii=False,
                              allow_nan=False, separators=(",", ":")).encode("utf-8"))


def _ip(value):
    if not isinstance(value, str):
        raise ValueError("IPv4 address required")
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError as exc:
        raise ValueError("Invalid IPv4 address") from exc
    if address.is_unspecified or address.is_multicast or address.is_loopback or str(address) == "255.255.255.255":
        raise ValueError("Unsupported endpoint")
    return str(address)


def _tuple(value):
    fields = {"src_ip", "src_port", "dst_ip", "dst_port", "protocol"}
    if (not isinstance(value, dict) or set(value) != fields
            or value["protocol"] != "TCP"
            or any(not _uint(value[k], 65535, positive=True) for k in ("src_port", "dst_port"))):
        raise ValueError("Exact IPv4 TCP tuple required")
    return (_ip(value["src_ip"]), value["src_port"],
            _ip(value["dst_ip"]), value["dst_port"], "TCP")


def _reverse(value):
    return (value[2], value[3], value[0], value[1], value[4])


def _flows(data, interface):
    """Read complete supplied EVE partition, retaining physical line references."""
    if not isinstance(data, bytes) or not 0 < len(data) <= LIMIT:
        raise ValueError("Bounded Flow export required")
    flows, ignored, ids = [], 0, set()
    for line, text in enumerate(data.decode("utf-8").split("\n"), 1):
        if not text.strip():
            continue
        row = _strict_json(text)
        if not isinstance(row, dict) or not _text(row.get("event_type")):
            raise ValueError("Invalid EVE record")
        if row["event_type"] != "flow":
            ignored += 1
            continue
        flow_id = row.get("flow_id")
        if not _uint(flow_id, positive=True) or flow_id in ids:
            raise ValueError("Invalid or duplicate Flow identity")
        ids.add(flow_id)
        if row.get("in_iface") != interface:
            raise ValueError("Unexpected Flow sensor interface")
        if row.get("proto") != "TCP" or row.get("ip_v") == 6:
            ignored += 1
            continue
        if row.get("ip_v") != 4:
            raise ValueError("Explicit IPv4 Flow required")
        key = _tuple(dict(src_ip=row.get("src_ip"), src_port=row.get("src_port"),
                          dst_ip=row.get("dest_ip"), dst_port=row.get("dest_port"),
                          protocol=row["proto"]))
        interval = row.get("flow")
        if not isinstance(interval, dict):
            raise ValueError("Flow interval required")
        start, end, report = (_flow_stamp(x) for x in (
            interval.get("start"), interval.get("end"), row.get("timestamp")))
        if not start <= end <= report:
            raise ValueError("Invalid Flow interval")
        flows.append(dict(flow_id=flow_id, line=line, key=key, start=start, end=end))
    return flows, ignored


def compare_socket_flow(audit_data, flow_data, *, source_id, host, process_evidence, evidence):
    """Replay phase 2 and compare independent socket tuple/NAT observations.

    Source NAT only, or direct unchanged tuple; all inputs are private and
    externally scoped. No descendant mapping, address inference or authority.
    """
    if not isinstance(audit_data, bytes) or not isinstance(flow_data, bytes):
        raise ValueError("Original export bytes required")
    phase2 = compare_process_socket(audit_data, source_id=source_id, host=host,
                                    evidence=process_evidence)
    if (not isinstance(evidence, dict) or set(evidence) != _SCOPE
            or evidence["schema_version"] != "1.0"
            or evidence["run_id"] != phase2["run_id"]
            or evidence["audit_source_id"] != source_id or evidence["host"] != host
            or evidence["audit_sha256"] != _digest(audit_data)
            or evidence["process_evidence_sha256"] != _object_digest(process_evidence)
            or evidence["flow_sha256"] != _digest(flow_data)
            or not _text(evidence["flow_source_id"]) or evidence["flow_source_id"] == source_id
            or not _text(evidence["sensor_interface"])):
        raise ValueError("Invalid Flow witness scope or digest")
    flows, ignored = _flows(flow_data, evidence["sensor_interface"])
    observations = {o["serial"]: o for o in read_audit_observations(
        audit_data, source_id=source_id, host=host)["observations"]}
    witnesses = {w["serial"]: w for w in process_evidence["witnesses"]}
    candidates = {c["connect_serial"]: c for c in phase2["candidates"]}
    mappings = evidence["mappings"]
    if not isinstance(mappings, list) or len(mappings) > len(witnesses):
        raise ValueError("Invalid Flow witness list")
    seen, refs, prepared = set(), {w["evidence_ref"] for w in witnesses.values()}, []
    for item in mappings:
        if not isinstance(item, dict) or set(item) != _MAPPING:
            raise ValueError("Invalid socket tuple witness fields")
        serial = item["connect_serial"]
        if (not _uint(serial) or serial in seen or serial not in observations
                or observations[serial]["kind"] != "connect"):
            raise ValueError("Invalid or duplicate connect serial")
        seen.add(serial)
        w, o = witnesses[serial], observations[serial]
        if (item["boot_id"] != w["boot_id"]
                or not _uint(item["network_namespace"], positive=True)
                or item["network_namespace"] != w["network_namespace"]
                or not _uint(item["socket_cookie"], positive=True)
                or item["socket_cookie"] != w["socket_cookie"]
                or not _text(item["socket_ref"]) or item["socket_ref"] in refs):
            raise ValueError("Socket tuple witness identity differs")
        refs.add(item["socket_ref"])
        original = _tuple(item["socket_tuple"])
        if original[2:4] != (o["destination_ip"], o["destination_port"]):
            raise ValueError("Socket tuple differs from audit destination")
        stamp = _time(item["observed_at"])
        connect_at = _time(o["timestamp"])
        if abs((stamp - connect_at).total_seconds()) > 2:
            raise ValueError("Socket tuple witness outside connect window")
        translated, interval = original, None
        nat = item["nat"]
        if nat is not None:
            if (not isinstance(nat, dict) or set(nat) != _NAT
                    or nat["boot_id"] != w["boot_id"]
                    or not _uint(nat["network_namespace"], positive=True)
                    or not _uint(nat["zone"], 65535)
                    or not _text(nat["evidence_ref"]) or nat["evidence_ref"] in refs):
                raise ValueError("Invalid NAT witness")
            refs.add(nat["evidence_ref"])
            if _tuple(nat["original"]) != original:
                raise ValueError("NAT original tuple differs")
            translated = _reverse(_tuple(nat["reply"]))
            if translated[2:] != original[2:] or translated == original:
                raise ValueError("Only explicit source NAT supported")
            begin, end = _time(nat["valid_from"]), _time(nat["valid_until"])
            if not begin <= stamp <= end:
                raise ValueError("NAT witness outside validity interval")
            interval = (begin, end)
        prepared.append((item, translated, connect_at, interval))
    # All supplied tuple observations compete, including non-phase2 connects.
    tuple_counts = Counter(p[1] for p in prepared)
    flow_counts = Counter(f["key"] for f in flows)
    by_tuple = {f["key"]: f for f in flows}
    blocked = Counter()
    results = []
    for item, key, connect_at, interval in prepared:
        serial = item["connect_serial"]
        if serial not in candidates:
            blocked["process_socket_candidate_missing"] += 1
            continue
        if tuple_counts[key] != 1 or flow_counts[key] > 1:
            blocked["competing_tuple_or_flow"] += 1
            continue
        flow = by_tuple.get(key)
        if flow is None:
            blocked["sensor_tuple_missing"] += 1
            continue
        if abs((flow["start"] - connect_at).total_seconds()) > 2:
            blocked["flow_start_outside_window"] += 1
            continue
        if interval is not None and not interval[0] <= flow["start"] <= flow["end"] <= interval[1]:
            blocked["nat_interval_not_covering_flow"] += 1
            continue
        results.append(dict(exec_serial=candidates[serial]["exec_serial"],
                            connect_serial=serial, flow_id=flow["flow_id"], flow_line=flow["line"],
                            socket_ref=item["socket_ref"],
                            nat_ref=None if item["nat"] is None else item["nat"]["evidence_ref"],
                            mapping_type="direct" if item["nat"] is None else "source_nat",
                            status="socket_flow_witness_match"))
    blocked["missing_tuple_witness"] += len(set(candidates) - seen)
    return {
        "schema_version": "1.0", "run_id": evidence["run_id"],
        "audit_source_id": source_id, "flow_source_id": evidence["flow_source_id"],
        "audit_sha256": evidence["audit_sha256"], "flow_sha256": evidence["flow_sha256"],
        "process_evidence_sha256": evidence["process_evidence_sha256"],
        "flow_observations": len(flows), "outside_projection": ignored,
        "candidates": sorted(results, key=lambda c: c["connect_serial"]),
        "blockers": {k: v for k, v in sorted(blocked.items()) if v},
        "external_witness_authenticated": False, "capture_completeness_verified": False,
        "socket_ownership_verified": False, "nat_mapping_verified": False,
        "flow_mapping_verified": False, "review_created": False, "database_written": False,
    }
