"""Read-only Linux witness collection feasibility inventory, not a collector.

Run as the existing unprivileged Lab operator on the actual AWS host.
No subprocess, trace attachment, socket creation, traffic, privilege escalation,
configuration writes or private identifiers in output. Standard library only.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import time
import uuid

TOOLS = ("bpftrace", "bpftool", "conntrack", "ss", "auditctl", "docker", "nsenter", "perf")
TRACEPOINTS = (
    "sched/sched_process_fork", "sched/sched_process_exec", "sched/sched_process_exit",
    "syscalls/sys_enter_socket", "syscalls/sys_exit_socket",
    "syscalls/sys_enter_connect", "syscalls/sys_exit_connect",
    "syscalls/sys_enter_close", "syscalls/sys_enter_dup", "syscalls/sys_enter_dup2",
    "syscalls/sys_enter_dup3", "syscalls/sys_enter_fcntl",
    "syscalls/sys_enter_close_range",
)
CAPABILITIES = {"net_admin": 12, "sys_ptrace": 19, "sys_admin": 21,
                "perfmon": 38, "bpf": 39}


def _read(path, limit=65536):
    try:
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit:
            return "oversized", None
        return "readable", raw.decode("utf-8")
    except FileNotFoundError:
        return "not_found", None
    except PermissionError:
        return "permission_denied", None
    except (OSError, UnicodeError):
        return "unavailable", None


def _regular_status(path):
    # Metadata only; deliberately never read BTF/conntrack tables.
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            return "unexpected_type"
        return "present" if os.access(path, os.R_OK) else "not_readable"
    except FileNotFoundError:
        return "not_found"
    except PermissionError:
        return "permission_denied"
    except OSError:
        return "unavailable"


def _namespace(path):
    try:
        return "available" if path.stat().st_ino > 0 else "invalid"
    except FileNotFoundError:
        return "not_found"
    except PermissionError:
        return "permission_denied"
    except OSError:
        return "unavailable"


def _start_ticks(text):
    # comm may contain spaces and parentheses; fields after the final ')' begin
    # with field 3 (state), so field 22 is index 19.
    if not re.match(r"^[1-9][0-9]* \(", text):
        raise ValueError("Invalid proc stat")
    tail = text.rsplit(")", 1)
    if len(tail) != 2 or not tail[1].startswith(" "):
        raise ValueError("Invalid proc stat")
    fields = tail[1].split()
    if len(fields) < 20 or not re.fullmatch(r"[0-9]+", fields[19]):
        raise ValueError("Invalid start ticks")
    return int(fields[19])


def _proc_checks(proc):
    boot_status, boot = _read(proc / "sys/kernel/random/boot_id", 128)
    if boot is not None:
        try:
            if str(uuid.UUID(boot.strip())) != boot.strip():
                raise ValueError("Noncanonical UUID")
            boot_status = "valid"
        except ValueError:
            boot_status = "invalid"
    start_status, process_stat = _read(proc / "self/stat")
    if process_stat is not None:
        try:
            _start_ticks(process_stat)
            start_status = "valid"
        except ValueError:
            start_status = "invalid"
    cap_status, status = _read(proc / "self/status")
    caps = None
    if status is not None:
        matches = re.findall(r"^CapEff:\s*([0-9a-fA-F]{1,16})\s*$", status, re.M)
        if len(matches) == 1:
            mask = int(matches[0], 16)
            caps = {name: bool(mask & (1 << bit)) for name, bit in CAPABILITIES.items()}
            cap_status = "valid"
        else:
            cap_status = "invalid"
    return {
        "boot_id_status": boot_status, "self_start_ticks_status": start_status,
        "self_pid_namespace_status": _namespace(proc / "self/ns/pid"),
        "self_network_namespace_status": _namespace(proc / "self/ns/net"),
        "effective_capabilities_status": cap_status, "effective_capabilities": caps,
    }


def _trace_checks(sys_root):
    # Check both customary mount paths. Visibility under this account is not
    # equivalent to kernel support or permission to load tracing programs.
    roots = {"tracefs": sys_root / "kernel/tracing",
             "debugfs_tracing": sys_root / "kernel/debug/tracing"}
    result = {}
    for name, root in roots.items():
        entries = {}
        for point in TRACEPOINTS:
            status, text = _read(root / "events" / point / "format")
            if text is not None and ("name:" not in text or "format:" not in text):
                status = "invalid"
            entries[point.replace("/", ".")] = status
        result[name] = entries
    return result


def inspect_host(*, proc=Path("/proc"), sys_root=Path("/sys"), which=shutil.which,
                 euid=os.geteuid, monotonic=time.monotonic_ns):
    """Inventory only. Injectable paths/functions are for offline tests."""
    proc, sys_root = Path(proc), Path(sys_root)
    start, end = monotonic(), monotonic()
    return {
        "schema_version": "1.0",
        "status": "inspection_completed",
        "effective_root": euid() == 0,
        "tools_on_path": {name: which(name) is not None for name in TOOLS},
        "proc": _proc_checks(proc),
        "monotonic_clock_nondecreasing": 0 <= start <= end,
        "kernel_btf_status": _regular_status(sys_root / "kernel/btf/vmlinux"),
        "conntrack_proc_table_status": _regular_status(proc / "net/nf_conntrack"),
        "tracepoint_format_access": _trace_checks(sys_root),
        "operation_time_capture_tested": False,
        "socket_cookie_capture_tested": False,
        "nat_capture_tested": False,
        "clock_alignment_verified": False,
        "collector_ready": False,
        "review_created": False,
        "database_written": False,
    }


def main():
    if sys.platform != "linux" or os.geteuid() == 0:
        print("Witness preflight requires an existing unprivileged Linux account.", file=sys.stderr)
        return 2
    print(json.dumps(inspect_host(), indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
