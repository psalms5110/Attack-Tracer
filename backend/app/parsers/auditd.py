"""Conservative native RAW/ENRICHED Linux Audit execution reader."""
from datetime import datetime, timedelta, timezone
import re
from typing import Any

class AuditdParseError(ValueError):
    """Unsupported or malformed audit record; messages omit raw values."""

_HEADER = re.compile(
    r'(?:(?:node=(?P<node>[A-Za-z0-9_.-]+)) )?type=(?P<kind>[A-Z0-9_]+) '
    r'msg=audit\((?P<seconds>[0-9]{1,12})(?:\.(?P<fraction>[0-9]{1,6}))?'
    r':(?P<serial>[0-9]{1,20})\):(?: (?P<body>.*))?'
)
_FIELD = re.compile(r'([A-Za-z0-9_]+)=("[^"\r\n]*"|[^"\s]+)(?: |$)')
_PATH = re.compile(r'/[A-Za-z0-9_./+@-]+')
# Linux audit arch values and ABI-specific syscall tables. No guess for
# compat/x32 or unknown architectures.
_EXEC = {
    "c000003e": {59: "execve", 322: "execveat"},
    "c00000b7": {221: "execve", 281: "execveat"},
}

def _uint(value, field, limit):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,20}", value):
        raise AuditdParseError("Invalid " + field)
    number = int(value)
    if number > limit:
        raise AuditdParseError("Out-of-range " + field)
    return number

_ENRICHMENT_PREFIX = re.compile(r" *[A-Z][A-Z0-9_]*=")


def _raw_prefix(line: str) -> str:
    """Accept one native group separator; enrichment is opaque, never evidence."""
    raw, separator, enrichment = line.partition("\x1d")
    if separator:
        if not _ENRICHMENT_PREFIX.match(enrichment) or not enrichment.strip():
            raise AuditdParseError("Invalid audit enrichment boundary")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in enrichment):
            raise AuditdParseError("Unsupported audit enrichment control character")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        raise AuditdParseError("Unsupported audit control character")
    return raw


def parse_auditd_line(line: str) -> dict[str, Any] | None:
    """Parse the RAW prefix of one native RAW/ENRICHED record.

    None means outside projection, not benign. Enrichment is discarded;
    no interpreted-only input, CSV, multi-record reconstruction or socket ownership.
    """
    if not isinstance(line, str) or len(line) > 65536:
        raise AuditdParseError("Invalid audit record length/type")
    line = _raw_prefix(line.removesuffix("\n").removesuffix("\r"))
    header = _HEADER.fullmatch(line)
    if header is None:
        raise AuditdParseError("Expected RAW audit header")
    if header["kind"] != "SYSCALL":
        return None
    fields = {}
    body = header["body"] or ""
    position = 0
    while position < len(body):
        match = _FIELD.match(body, position)
        if match is None or match[1] in fields:
            raise AuditdParseError("Malformed or duplicate SYSCALL field")
        fields[match[1]] = match[2]
        position = match.end()
    arch = fields.get("arch")
    if arch not in _EXEC:
        raise AuditdParseError("Unsupported audit architecture")
    number = _uint(fields.get("syscall"), "syscall", 2**32 - 1)
    syscall = _EXEC[arch].get(number)
    if syscall is None:
        return None
    success = fields.get("success")
    if success not in ("yes", "no"):
        raise AuditdParseError("Missing or invalid success flag")
    euid = _uint(fields.get("euid"), "euid", 2**32 - 2)
    executable = fields.get("exe", "")
    if executable.startswith('"') and executable.endswith('"'):
        executable = executable[1:-1]
    elif re.fullmatch(r"(?:[0-9A-Fa-f]{2})+", executable):
        try:
            executable = bytes.fromhex(executable).decode("ascii")
        except (ValueError, UnicodeError) as exc:
            raise AuditdParseError("Unsupported encoded executable") from exc
    else:
        raise AuditdParseError("Missing or unsupported executable")
    if not _PATH.fullmatch(executable):
        raise AuditdParseError("Unsupported executable path")
    try:
        timestamp = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(
            seconds=int(header["seconds"]),
            microseconds=int((header["fraction"] or "").ljust(6, "0")),
        )
    except (ValueError, OverflowError) as exc:
        raise AuditdParseError("Invalid audit timestamp") from exc
    serial = _uint(header["serial"], "audit serial", 2**64 - 1)
    return {
        "timestamp": timestamp.isoformat().replace("+00:00", "Z"),
        "audit_serial": serial, "node": header["node"],
        "arch": arch, "syscall_number": number, "syscall": syscall,
        "success": success == "yes", "euid": euid, "exe": executable,
    }
