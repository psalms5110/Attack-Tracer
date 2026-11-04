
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
    "api_key",
    "secret",
    "session",
    "sessionid",
    "session_id",
    "authorization",
    "cookie",
    "set-cookie",
}

REDACTED = "[REDACTED]"


def _is_sensitive_key(key: str) -> bool:
    normalized = re.sub(r"[-\s]", "_", key.strip().lower())
    return normalized in SENSITIVE_KEYS




def sanitize_url(value: str) -> str:
    """URL의 민감한 쿼리 파라미터 값만 정제한다."""
    try:
        parts = urlsplit(value)

        query_items = parse_qsl(
            parts.query,
            keep_blank_values=True,
        )

        sanitized_items = []

        for key, item_value in query_items:
            if _is_sensitive_key(key):
                item_value = REDACTED

            sanitized_items.append((key, item_value))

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
    """로그 문자열 안의 URL 쿼리와 인증 관련 헤더 값을 정제한다."""

    # 절대 URL과 상대경로 URL 모두 정제
    url_pattern = re.compile(
    r'(?<![A-Za-z0-9])(?:https?://[^\s"<>]+|/[^\s"<>]*)'
    )

    def replace_url(match: re.Match) -> str:
        return sanitize_url(match.group(0))

    value = url_pattern.sub(replace_url, value)


    # Authorization, Cookie, Set-Cookie 헤더 값 정제
    header_pattern = re.compile(
        r'(?im)^(\s*(?:authorization|cookie|set-cookie)\s*:\s*).+$'
    )
    value = header_pattern.sub(
        lambda match: match.group(1) + REDACTED,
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
    """Common Event에 저장할 원본 복사본을 정제한다."""
    if isinstance(value, str):
        # Suricata JSON 원본 문자열인 경우 JSON 구조를 유지하며 정제
        try:
            parsed = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return sanitize_text(value)

        return json.dumps(
            sanitize_data(parsed),
            ensure_ascii=False,
        )

    return sanitize_data(value)
