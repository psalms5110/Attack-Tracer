"""Shared text boundary for identifiers used by detection and correlation."""

def valid_identity_text(value):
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
