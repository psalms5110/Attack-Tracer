
import re
from typing import Any


class LogParseError(ValueError):
    """로그 한 건을 파싱할 수 없을 때 발생하는 오류."""


# Nginx Combined Access Log 뒤에 추가 필드가 올 수 있다.
_NGINX_ACCESS_LOG_PATTERN = re.compile(
    r'^(?P<remote_addr>\S+) '
    r'(?P<remote_ident>\S+) '
    r'(?P<remote_user>\S+) '
    r'\[(?P<timestamp>[^\]]+)\] '
    r'"(?P<request>(?:\\.|[^"\\])*)" '
    r'(?P<status>\d{3}) '
    r'(?P<body_bytes_sent>\d+|-) '
    r'"(?P<http_referer>(?:\\.|[^"\\])*)" '
    r'"(?P<http_user_agent>(?:\\.|[^"\\])*)"$'
)

# 위 패턴은 기본 Access Log 부분만 검증한다.
# 이후에 추가된 필드는 raw_line에 원본 그대로 보존한다.
_NGINX_ACCESS_LOG_PREFIX_PATTERN = re.compile(
    r'^(?P<remote_addr>\S+) '
    r'(?P<remote_ident>\S+) '
    r'(?P<remote_user>\S+) '
    r'\[(?P<timestamp>[^\]]+)\] '
    r'"(?P<request>(?:\\.|[^"\\])*)" '
    r'(?P<status>\d{3}) '
    r'(?P<body_bytes_sent>\d+|-) '
    r'"(?P<http_referer>(?:\\.|[^"\\])*)" '
    r'"(?P<http_user_agent>(?:\\.|[^"\\])*)"'
)


_REQUEST_PATTERN = re.compile(
    r"^(?P<method>\S+)\s+"
    r"(?P<uri>\S+)\s+"
    r"(?P<protocol>HTTP/\d(?:\.\d)?)$"
)


def parse_nginx_line(line: str) -> dict[str, Any]:
    """
    Nginx Access Log 한 줄을 파싱한다.

    반환값은 Source별 추출 결과이며 Common Event가 아니다.
    timestamp는 원본 문자열로 유지하고, 전체 로그를 raw_line에 보존한다.
    """

    if not isinstance(line, str) or not line.strip():
        raise LogParseError("Nginx 로그가 비어 있습니다.")

    raw_line = line.rstrip("\r\n")

    match = _NGINX_ACCESS_LOG_PREFIX_PATTERN.match(raw_line)

    if match is None:
        raise LogParseError("지원하지 않는 Nginx Access Log 형식입니다.")

    fields = match.groupdict()

    request_match = _REQUEST_PATTERN.fullmatch(fields["request"])

    if request_match is None and fields["request"] != "-":
        raise LogParseError("HTTP Request 형식을 해석할 수 없습니다.")

    request_parts = (
        request_match.groupdict()
        if request_match is not None
        else {
            "method": None,
            "uri": None,
            "protocol": None,
        }
    )

    body_bytes = fields["body_bytes_sent"]

    return {
        "timestamp": fields["timestamp"],
        "remote_addr": fields["remote_addr"],
        "remote_ident": fields["remote_ident"],
        "remote_user": (
            None if fields["remote_user"] == "-"
            else fields["remote_user"]
        ),
        "request": fields["request"],
        "request_method": request_parts["method"],
        "request_uri": request_parts["uri"],
        "request_protocol": request_parts["protocol"],
        "status_code": int(fields["status"]),
        "body_bytes_sent": (
            None if body_bytes == "-" else int(body_bytes)
        ),
        "http_referer": (
            None if fields["http_referer"] == "-"
            else fields["http_referer"]
        ),
        "http_user_agent": (
            None if fields["http_user_agent"] == "-"
            else fields["http_user_agent"]
        ),
        "raw_line": raw_line,
    }
