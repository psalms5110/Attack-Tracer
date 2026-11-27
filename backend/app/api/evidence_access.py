"""Temporary opt-in gate for full Evidence reads.

A shared development token is NOT user identity, RBAC, or production-grade
authorization. Restrict the entire API to an approved private environment.
"""
from __future__ import annotations

import os
import re
from hmac import compare_digest

from fastapi import Header, HTTPException, Request

# Bounded ASCII bearer-token grammar. Length is a configuration requirement,
# not proof of entropy. Never log the configured or presented credential.
_TOKEN = re.compile(r"[A-Za-z0-9._~+/-]+={0,2}", re.ASCII)
_MIN_LENGTH = 32
_MAX_LENGTH = 512


def _valid_token(value: str | None) -> bool:
    return (isinstance(value, str)
            and _MIN_LENGTH <= len(value) <= _MAX_LENGTH
            and _TOKEN.fullmatch(value) is not None)


def _denied() -> HTTPException:
    return HTTPException(
        status_code=401, detail="Evidence authorization required",
        headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
    )


def require_evidence_access(
    request: Request, authorization: str | None = Header(default=None),
) -> None:
    """Fail closed on invalid config or ambiguous/malformed credentials."""
    configured = os.getenv("EVIDENCE_READ_TOKEN")
    if not _valid_token(configured):
        raise HTTPException(
            status_code=503, detail="Evidence access is disabled",
            headers={"Cache-Control": "no-store"},
        )
    # Retain the single string header in the OpenAPI contract, but inspect
    # the raw header list so a proxy/client cannot supply two credentials.
    values = request.headers.getlist("authorization")
    if (len(values) != 1 or authorization is None
            or not authorization.startswith("Bearer ")):
        raise _denied()
    presented = authorization[7:]
    if not _valid_token(presented):
        raise _denied()
    # Both values are validated ASCII before constant-time comparison.
    if not compare_digest(presented.encode("ascii"), configured.encode("ascii")):
        raise _denied()
