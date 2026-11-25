"""Temporary opt-in gate for full Evidence reads.

A shared development token is NOT user identity, RBAC, or production-grade
authorization. It prevents anonymous evidence reads while the team designs
proper authentication, authorization, and access auditing.
"""
from __future__ import annotations

import os
from hmac import compare_digest

from fastapi import Header, HTTPException


def require_evidence_access(authorization: str | None = Header(default=None)) -> None:
    """Fail closed without an explicitly configured long bearer token."""
    configured = os.getenv("EVIDENCE_READ_TOKEN")
    if configured is None or len(configured) < 32 or configured.strip() != configured:
        raise HTTPException(
            status_code=503,
            detail="Evidence access is disabled",
        )
    if (
        authorization is None
        or not authorization.startswith("Bearer ")
        or not compare_digest(authorization[7:], configured)
    ):
        raise HTTPException(
            status_code=401,
            detail="Evidence authorization required",
            headers={"WWW-Authenticate": "Bearer"},
        )
