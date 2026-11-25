"""Map supported RAW audit execution observations into Common Event v0.1.0."""
from typing import Any
from app.normalizers.common_event import NormalizationError, _base_event, _normalize_timestamp
from app.parsers.auditd import _EXEC, _PATH

def normalize_auditd(parsed: dict[str, Any], *, event_id: str, source_id: str,
                     record_locator: str, host: str) -> dict[str, Any]:
    """Caller supplies a reviewed host; no username or network inference."""
    expected = {"timestamp", "audit_serial", "node", "arch", "syscall_number",
                "syscall", "success", "euid", "exe"}
    if not isinstance(parsed, dict) or set(parsed) != expected:
        raise NormalizationError("Invalid auditd parsed fields")
    if not isinstance(host, str) or not host.strip() or host != host.strip():
        raise NormalizationError("Explicit reviewed auditd host required")
    if parsed["node"] is not None and parsed["node"] != host:
        raise NormalizationError("Audit node differs from reviewed host")
    arch, number = parsed["arch"], parsed["syscall_number"]
    if (not isinstance(arch, str) or arch not in _EXEC or type(number) is not int
            or number not in _EXEC[arch] or _EXEC[arch][number] != parsed["syscall"]
            or type(parsed["success"]) is not bool
            or type(parsed["euid"]) is not int or not 0 <= parsed["euid"] < 2**32 - 1
            or type(parsed["audit_serial"]) is not int or not 0 <= parsed["audit_serial"] < 2**64
            or not isinstance(parsed["exe"], str) or not _PATH.fullmatch(parsed["exe"])):
        raise NormalizationError("Invalid audit execution observation")
    try:
        timestamp = _normalize_timestamp(parsed["timestamp"], "auditd")
    except NormalizationError as exc:
        raise NormalizationError("Invalid audit timestamp") from exc
    return _base_event(
        event_id=event_id, timestamp=timestamp, source_type="auditd",
        event_category="host", event_action="process_exec", source_id=source_id,
        record_locator=record_locator, host=host, user=None, process=parsed["exe"],
        src_ip=None, src_port=None, dst_ip=None, dst_port=None, http=None,
        source_fields={key: parsed[key] for key in (
            "audit_serial", "arch", "syscall_number", "syscall", "success", "euid")},
        # Arguments, raw lines, PROCTITLE, environment and other free text
        # are intentionally omitted; retain a restricted source locator only.
        raw_event=None,
    )
