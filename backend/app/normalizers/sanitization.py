
import json
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


SENSITIVE_KEYS = {
    "password",
    "passwd",
    "token",
    "access_token",
    "refresh_token",
    "id_token",
    "api_key",
    "x_api_key",
    "x_auth_token",
    "x_access_token",
    "client_secret",
    "secret",
    "session",
    "sessionid",
    "session_id",
    "authorization",
    "proxy_authorization",
    "cookie",
    "set-cookie",
    "pass",
    "pwd",
}

REDACTED = "[REDACTED]"


def _is_sensitive_key(key: str) -> bool:
    normalized = re.sub(r"[-\s]", "_", key.strip().lower())

    if normalized in SENSITIVE_KEYS:
        return True

    sensitive_pattern = (
        r"(?:^|_)"
        r"(?:pass(?:word)?|passwd|pwd|token|secret|cookie|"
        r"authorization|session(?:id)?|api_key)"
        r"(?:_|$)"
    )
    return re.search(sensitive_pattern, normalized) is not None


def sanitize_url(value: str) -> str:
    """URL의 민감한 쿼리 파라미터 값만 정제한다."""
    try:
        parts = urlsplit(value)
        query_items = parse_qsl(parts.query, keep_blank_values=True)

        sanitized_items = [
            (key, REDACTED if _is_sensitive_key(key) else item_value)
            for key, item_value in query_items
        ]

        return urlunsplit((
            parts.scheme,
            parts.netloc,
            parts.path,
            urlencode(sanitized_items),
            parts.fragment,
        ))
    except (ValueError, TypeError):
        return value


def sanitize_text(value: str) -> str:
    url_pattern = re.compile(
        r'(?<![A-Za-z0-9])(?:https?://[^\s"<>]+|/[^\s"<>]*)'
    )
    value = url_pattern.sub(
        lambda match: sanitize_url(match.group(0)), value,
    )

    header_pattern = re.compile(
        r'(?im)^(\s*(?:authorization|proxy-authorization|'
        r'cookie|set-cookie|x-api-key|x-auth-token|'
        r'x-access-token)\s*:\s*).+$'
    )
    value = header_pattern.sub(
        lambda match: match.group(1) + REDACTED, value,
    )

    bearer_pattern = re.compile(
        r'(?i)(\bBearer\s+)[A-Za-z0-9._~+/-]+=*'
    )
    value = bearer_pattern.sub(
        lambda match: match.group(1) + REDACTED, value,
    )

    pair_pattern = re.compile(
        r"""(?ix)
        (?<![A-Za-z0-9_.-])
        (?:[A-Za-z0-9]+[-_])*
        (?:pass(?:word)?|passwd|pwd|token|secret|
           cookie|set[-_]cookie|
           authorization|proxy[-_]authorization|
           session(?:id)?|
           api[_-]?key|access_token|refresh_token|id_token|
           client_secret|
           x[-_]api[-_]key|
           x[-_]auth[-_]token|
           x[-_]access[-_]token)
        (?:[-_][A-Za-z0-9]+)*
        (\s*[=:]\s*)
        (?:
            "[^"\r\n]*"
            | '[^'\r\n]*'
            | [^\s&;,]+
        )
        """
    )
    value = pair_pattern.sub(
        lambda match: match.group(0).split(
            match.group(1), 1
        )[0] + match.group(1) + REDACTED,
        value,
    )

    return value


def sanitize_data(value: Any) -> Any:
    """중첩된 JSON 객체와 배열을 재귀적으로 정제한다."""
    if isinstance(value, dict):
        sanitized = {}

        for key, item in value.items():
            if isinstance(key, str) and _is_sensitive_key(key):
                sanitized[key] = REDACTED
            else:
                sanitized[key] = sanitize_data(item)

        return sanitized

    if isinstance(value, list):
        return [sanitize_data(item) for item in value]

    if isinstance(value, str):
        return sanitize_text(value)

    return value


def sanitize_raw_event(value: Any) -> Any:
    """원본 로그 복사본을 정제한다."""
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return sanitize_text(value)

        return json.dumps(
            sanitize_data(parsed),
            ensure_ascii=False,
        )

    return sanitize_data(value)
