"""DET-003 preview: shell execution under an explicitly reviewed service identity.

Consumes a PROPOSED auditd Common Event mapping, not raw audit logs.
No default identity, UID inference, web-request linkage or compromise claim.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from typing import Any

from .recon import _event_time
from .rules import _utc_timestamp

RULE_ID = "DET-003"
RULE_VERSION = "0.1.0"
# Exact observed executable paths, not command substrings or argv.
SHELLS = frozenset({
    "/bin/sh", "/bin/bash", "/bin/dash",
    "/usr/bin/sh", "/usr/bin/bash", "/usr/bin/dash",
})


def _text(value):
    # Identifiers must be usable as UTF-8 text in the downstream contract.
    # NUL cannot be stored in PostgreSQL text; lone surrogates cannot be
    # encoded as UTF-8. Never repair or silently replace identity data.
    if (not isinstance(value, str) or not value.strip()
            or value != value.strip() or "\x00" in value):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _uid(value):
    # Linux's unset UID sentinel must never match a service account.
    return type(value) is int and 0 < value < 4294967295


@dataclass(frozen=True)
class ServiceIdentity:
    """Caller-reviewed collection partition, host and effective service UID.

    This object is configuration, not proof of identity or evidence authenticity.
    """
    source_id: str
    host: str
    euid: int

    def __post_init__(self):
        if not _text(self.source_id) or not _text(self.host) or not _uid(self.euid):
            raise ValueError("invalid reviewed service identity")


def detect_det003(
    event: Mapping[str, Any], *,
    identity: ServiceIdentity,
    detected_at: datetime | None = None,
) -> dict[str, Any] | None:
    """Flag a successful shell exec under the reviewed non-root service UID.

    Missing or unrecognized observation fields produce no detection. Callers
    must distinguish absent coverage from a negative security finding.
    """
    if not isinstance(identity, ServiceIdentity):
        raise TypeError("explicit reviewed ServiceIdentity required")
    if not isinstance(event, Mapping):
        raise TypeError("event must be a mapping")
    if event.get("schema_version") != "0.1.0":
        raise ValueError("expected Common Event schema_version 0.1.0")
    if (event.get("source_type"), event.get("event_category"),
            event.get("event_action")) != ("auditd", "host", "process_exec"):
        return None
    ref = event.get("raw_ref")
    fields = event.get("source_fields")
    if not isinstance(ref, Mapping) or not isinstance(fields, Mapping):
        return None
    if (ref.get("source_id") != identity.source_id
            or not _text(ref.get("record_locator"))
            or event.get("host") != identity.host):
        return None
    # Proposed mapping: symbolic syscall, actual success boolean, numeric
    # effective UID, process = observed audit executable path. Never use
    # auid, user, comm, argv, audit key or HTTP parameters as substitutes.
    euid = fields.get("euid")
    process = event.get("process")
    if (fields.get("syscall") not in ("execve", "execveat")
            or fields.get("success") is not True
            or not _uid(euid) or euid != identity.euid
            or not isinstance(process, str) or process not in SHELLS):
        return None
    event_id = event.get("event_id")
    if not _text(event_id):
        raise ValueError("matching event must have a valid event_id")
    _event_time(event.get("timestamp"))
    key = json.dumps([RULE_ID, RULE_VERSION, event_id], ensure_ascii=False,
                     separators=(",", ":")).encode("utf-8")
    return {
        "schema_version": "0.1.0",
        "detection_id": "det_" + hashlib.sha256(key).hexdigest(),
        "rule_id": RULE_ID,
        "rule_version": RULE_VERSION,
        "detected_at": _utc_timestamp(detected_at),
        "detection_type": "suspicious_host_activity",
        "severity": "low",
        "confidence": None,
        "reason": (
            "검토된 서비스 실행 계정에서 셸 실행 성공 기록을 관측함. "
            "정상 서비스 동작일 수 있으며 웹 요청과의 인과관계나 침해 성공을 확정하지 않음."
        ),
        "event_ids": [event_id],
        "matched_fields": {
            "indicator": "reviewed_service_shell_execution",
            "successful_exec": True,
            "service_identity_matched": True,
        },
        "assessment": "suspicious_activity",
    }
