
"""Standalone response guards for synthetic API benchmark fixtures."""


PRIVATE_KEYS = frozenset((
    "binding_sha256", "canonical_stage_records", "canonical_recon_provenance",
    "raw_event", "raw_ref", "redacted_raw_event", "record_locator",
    "mapping_preview_sha256", "approval_sha256", "process_evidence_sha256",
    "flow_evidence_sha256", "lineage_evidence_sha256", "socket_cookie",
    "witness_refs", "socket_ref", "nat_ref", "creation_ref", "boot_id",
    "monotonic_ns", "start_ticks", "network_namespace", "pid_namespace",
))

PRIVATE_MARKERS = (
    "PRIVATE-", "synthetic-independent-approval", "synthetic-ref-",
    "tuple-ref", "nat-ref", "synthetic-birth",
)

METADATA_KEYS = frozenset((
    "event_id", "source_type", "has_raw_reference",
    "has_redacted_record", "redacted",
))


def check_public_response(body, *, metadata=False):
    """Check fixture responses for private fields and synthetic markers."""
    if metadata:
        valid_metadata = (
            isinstance(body, dict)
            and set(body) == METADATA_KEYS
            and all(
                type(body[key]) is bool
                for key in (
                    "has_raw_reference",
                    "has_redacted_record",
                    "redacted",
                )
            )
        )
        if not valid_metadata:
            raise RuntimeError("Invalid Evidence metadata projection")

    pending = [body]
    while pending:
        value = pending.pop()

        if isinstance(value, dict):
            if PRIVATE_KEYS.intersection(value):
                raise RuntimeError("Private benchmark field in API response")
            pending.extend(value.values())

        elif isinstance(value, list):
            pending.extend(value)

        elif isinstance(value, str):
            if (
                any(marker in value for marker in PRIVATE_KEYS)
                or any(marker in value for marker in PRIVATE_MARKERS)
            ):
                raise RuntimeError("Private benchmark marker in API response")
