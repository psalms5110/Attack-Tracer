"""Private audit execution/socket observations, not Common Events or review flags."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import ipaddress
import json
import re
import sys

from app.parsers.auditd import (
    AuditdParseError, _HEADER, _FIELD, _EXEC, _PATH, _raw_prefix, _uint,
    parse_auditd_line,
)
from .scenario_b_probe_validation import _read_inputs

LIMIT = 1024 * 1024
# Explicit native x86_64 and AArch64 syscall numbers; no compat/x32 guessing.
_NETWORK = {"c000003e": {41: "socket", 42: "connect"},
            "c00000b7": {198: "socket", 203: "connect"}}
_HEX = re.compile(r"[0-9a-fA-F]{1,16}")
_SIGNED = re.compile(r"-?[0-9]{1,19}")


def _fail(message):
    raise AuditdParseError(message)


def _fields(body):
    values = {}
    pos = 0
    while pos < len(body):
        match = _FIELD.match(body, pos)
        if match is None or match[1] in values:
            _fail("Malformed or duplicate audit field")
        values[match[1]] = match[2]
        pos = match.end()
    return values


def _hex(value):
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        _fail("Invalid audit syscall argument")
    return int(value, 16)


def _exit(value):
    if not isinstance(value, str) or not _SIGNED.fullmatch(value):
        _fail("Invalid audit syscall return")
    result = int(value)
    if not -(2**63) <= result < 2**63:
        _fail("Out of range audit syscall return")
    return result


def _stamp(header):
    try:
        stamp = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(
            seconds=int(header["seconds"]),
            microseconds=int((header["fraction"] or "").ljust(6, "0")))
    except (ValueError, OverflowError):
        _fail("Invalid audit timestamp")
    return stamp.isoformat().replace("+00:00", "Z")


def _exe(value):
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    elif re.fullmatch(r"(?:[0-9A-Fa-f]{2})+", value):
        try:
            value = bytes.fromhex(value).decode("ascii")
        except (ValueError, UnicodeError):
            _fail("Invalid audit executable")
    else:
        _fail("Invalid audit executable")
    if not _PATH.fullmatch(value):
        _fail("Invalid audit executable")
    return value


def _sockaddr(value):
    """Only native little-endian sockaddr_in; never use enriched SADDR text."""
    if not isinstance(value, str) or not re.fullmatch(r"(?:[0-9A-Fa-f]{2}){2,128}", value):
        _fail("Invalid audit sockaddr")
    data = bytes.fromhex(value)
    family = int.from_bytes(data[:2], "little")
    if family != 2:
        return None
    if len(data) != 16:
        _fail("Invalid IPv4 sockaddr length")
    port = int.from_bytes(data[2:4], "big")
    if not port:
        _fail("Invalid IPv4 destination port")
    return str(ipaddress.IPv4Address(data[4:8])), port


def classify_audit_observations(data, *, source_id, host):
    """Diagnostic classification only: incomplete groups are never observations.

    Corrupt fields/conflicting records still raise. Missing partners are
    counted without assuming why they are absent. The strict mapping entry
    point below rejects all incomplete groups. Private observations contain
    identities and locators; never argv or enriched text.
    """
    if (not isinstance(data, bytes) or not 0 < len(data) <= LIMIT
            or any(not isinstance(v, str) or not v.strip() or v != v.strip()
                   for v in (source_id, host))):
        _fail("Explicit bounded audit export and source required")
    groups = {}
    ignored = 0
    for line_number, line in enumerate(data.decode("utf-8").split("\n"), 1):
        if not line.strip(" \t\r"):
            continue
        if len(line) > 65536:
            _fail("Audit record too long")
        raw = _raw_prefix(line.removesuffix("\r"))
        header = _HEADER.fullmatch(raw)
        if header is None or header["node"] not in (None, host):
            _fail("Invalid audit header or host")
        kind = header["kind"]
        if kind not in ("SYSCALL", "SOCKADDR"):
            ignored += 1
            continue
        serial = _uint(header["serial"], "serial", 2**64 - 1)
        stamp = _stamp(header)
        group = groups.setdefault(serial, {"timestamp": stamp, "node": header["node"]})
        if group["timestamp"] != stamp or group["node"] != header["node"] or kind in group:
            _fail("Conflicting or duplicate audit record")
        group[kind] = (_fields(header["body"] or ""), line_number, raw)
    observations = []
    outside = ignored
    incomplete = Counter()
    for serial, group in sorted(groups.items()):
        if "SYSCALL" not in group:
            # Validate the available address even when its syscall is absent.
            _sockaddr(group["SOCKADDR"][0].get("saddr"))
            incomplete["orphan_sockaddr"] += 1
            continue
        fields, line, raw = group["SYSCALL"]
        arch = fields.get("arch")
        if arch not in _EXEC:
            _fail("Unsupported audit architecture")
        number = _uint(fields.get("syscall"), "syscall", 2**32 - 1)
        kind = _EXEC[arch].get(number) or _NETWORK[arch].get(number)
        if kind is None:
            outside += 1 + int("SOCKADDR" in group)
            continue
        success = fields.get("success")
        if success not in ("yes", "no"):
            _fail("Invalid audit success")
        result = _exit(fields.get("exit"))
        if (success == "yes") != (result >= 0):
            _fail("Inconsistent audit return")
        pid = _uint(fields.get("pid"), "pid", 2**31 - 1)
        if not pid:
            _fail("Invalid audit pid")
        item = {
            "source_id": source_id, "host": host, "timestamp": group["timestamp"],
            "serial": serial, "kind": kind, "pid": pid,
            "ppid": _uint(fields.get("ppid"), "ppid", 2**31 - 1),
            "euid": _uint(fields.get("euid"), "euid", 2**32 - 2),
            "exe": _exe(fields.get("exe", "")), "arch": arch,
            "success": success == "yes", "return_value": result,
            "record_lines": [line],
        }
        if kind in ("execve", "execveat"):
            if "SOCKADDR" in group or (result != 0 and success == "yes"):
                _fail("Unexpected exec evidence")
            parse_auditd_line(raw)
        elif kind == "socket":
            if "SOCKADDR" in group:
                _fail("Unexpected socket address")
            family, socktype, protocol = (_hex(fields.get(k)) for k in ("a0", "a1", "a2"))
            # SOCK_STREAM plus Linux NONBLOCK/CLOEXEC; protocol 0 or TCP.
            if family != 2 or socktype & ~0x80800 != 1 or protocol not in (0, 6):
                outside += 1
                continue
            if success == "yes" and result > 2**31 - 1:
                _fail("Invalid socket descriptor")
            item.update(protocol="TCP", fd=result if success == "yes" else None)
        else:
            if "SOCKADDR" not in group:
                # Failed calls can have invalid FD/address arguments; do not
                # infer a destination, protocol, or cause of the missing row.
                fd, _, _length = (_hex(fields.get(k)) for k in ("a0", "a1", "a2"))
                if (success == "yes" and result != 0
                        or (success == "yes" or result == -115) and fd > 2**31 - 1):
                    _fail("Invalid connect return or descriptor")
                if success == "no" and result != -115:
                    incomplete["failed_connect_without_sockaddr"] += 1
                else:
                    incomplete["success_or_pending_connect_without_sockaddr"] += 1
                continue
            address, addr_line, _ = group["SOCKADDR"]
            target = _sockaddr(address.get("saddr"))
            if target is None:
                outside += 2
                continue
            fd = _hex(fields.get("a0"))
            if fd > 2**31 - 1 or _hex(fields.get("a2")) != 16:
                _fail("Invalid IPv4 connect arguments")
            if success == "yes" and result != 0:
                _fail("Invalid connect return")
            item.update(fd=fd, destination_ip=target[0], destination_port=target[1],
                        outcome="returned_success" if success == "yes" else
                        "in_progress" if result == -115 else "returned_error")
            item["record_lines"].append(addr_line)
        observations.append(item)
    return {"observations": observations, "outside_projection": outside,
            "incomplete_groups": dict(sorted(incomplete.items()))}


def read_audit_observations(data, *, source_id, host):
    """Strict mapping entry point: reject incomplete groups, as before."""
    classified = classify_audit_observations(data, source_id=source_id, host=host)
    if classified["incomplete_groups"]:
        _fail("Incomplete audit socket evidence")
    return {"observations": classified["observations"],
            "outside_projection": classified["outside_projection"]}


def tentative_socket_pairs(observations):
    """Same-export PID/FD observations only; unobserved FD/PID reuse is possible."""
    sockets = [o for o in observations if o["kind"] == "socket" and o["success"]]
    connects = [o for o in observations if o["kind"] == "connect"]
    def identity(o):
        return tuple(o[k] for k in ("source_id", "host", "arch", "pid", "ppid", "euid", "exe", "fd"))
    # Count every competing socket/connect, including outside the time window.
    socket_counts = Counter(identity(o) for o in sockets)
    connect_counts = Counter(identity(o) for o in connects)
    connect_index = {identity(o): o for o in connects}
    pairs = []
    for socket in sockets:
        key = identity(socket)
        if socket_counts[key] != 1 or connect_counts[key] != 1:
            continue
        connect = connect_index[key]
        if connect["outcome"] not in ("returned_success", "in_progress"):
            continue
        gap = (datetime.fromisoformat(connect["timestamp"].replace("Z", "+00:00")) -
               datetime.fromisoformat(socket["timestamp"].replace("Z", "+00:00"))).total_seconds()
        if socket["serial"] < connect["serial"] and 0 <= gap <= 60:
            pairs.append({"socket_serial": socket["serial"], "connect_serial": connect["serial"],
                          "source_id": socket["source_id"], "gap_seconds": gap,
                          "ownership_verified": False})
    return pairs


def inspect_preserved_probes(directory, *, host):
    """Inspect the two audit exports independently; no private fields in result."""
    _, snapshots, manifest = _read_inputs(directory)
    output = {}
    for key in ("audit_host", "audit_outbound"):
        report = classify_audit_observations(snapshots[key], source_id="probe-" + key, host=host)
        observations = report["observations"]
        output[key] = {
            "observations": dict(Counter(o["kind"] for o in observations)),
            "connect_outcomes": dict(Counter(o["outcome"] for o in observations if o["kind"] == "connect")),
            "outside_projection": report["outside_projection"],
            "incomplete_groups": report["incomplete_groups"],
            # Never hide a potential competitor by omitting an incomplete group.
            "tentative_socket_pairs": 0 if report["incomplete_groups"] else
                len(tentative_socket_pairs(observations)),
        }
    _, after, after_manifest = _read_inputs(directory)
    if snapshots != after or manifest != after_manifest:
        _fail("Probe input changed")
    attention = any(value["incomplete_groups"] for value in output.values())
    return {"schema_version": "1.1",
            "status": "needs_attention" if attention else "inspection_completed",
            "files": output, "checksum_files_verified": 5,
            "process_lifetime_verified": False, "socket_ownership_verified": False,
            "nat_mapping_verified": False, "flow_mapping_verified": False,
            "review_created": False, "database_written": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Inspect private preserved audit probe observations")
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--auditd-host", required=True)
    args = parser.parse_args(argv)
    try:
        result = inspect_preserved_probes(args.evidence_dir, host=args.auditd_host)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 3 if result["status"] == "needs_attention" else 0
    except (OSError, ValueError, TypeError, KeyError):
        print("Audit evidence inspection failed: invalid or unreadable input.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
