
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit

from app.normalizers.sanitization import (
    sanitize_data,
    sanitize_raw_event,
    sanitize_url,
)


SCHEMA_VERSION = "0.1.0"


class NormalizationError(ValueError):
    """Common Event로 변환할 수 없을 때 발생하는 오류."""


def _required_identifier(value: str, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise NormalizationError(
            f"{field_name}은(는) 비어 있지 않은 문자열이어야 합니다."
        )
    return value


def _normalize_timestamp(value: str, source_type: str) -> str:
    if not isinstance(value, str):
        raise NormalizationError(
            f"Invalid timestamp for {source_type}: {value!r}"
        )

    try:
        if source_type == "nginx":
            parsed = datetime.strptime(value, "%d/%b/%Y:%H:%M:%S %z")
        else:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
    except (TypeError, ValueError) as exc:
        raise NormalizationError(
            f"Invalid timestamp for {source_type}: {value!r}"
        ) from exc

    if parsed.tzinfo is None:
        raise NormalizationError(
            f"Timestamp must include timezone information: {value!r}"
        )

    utc = parsed.astimezone(timezone.utc)
    timestamp = utc.strftime("%Y-%m-%dT%H:%M:%S")

    if utc.microsecond:
        fraction = f"{utc.microsecond:06d}".rstrip("0")
        timestamp += f".{fraction}"

    return timestamp + "Z"


def _optional_string(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str) and value:
        return value
    return None


def _optional_integer(
    value: Any,
    field_name: str,
) -> int | None:
    if value is None:
        return None

    if isinstance(value, bool):
        raise NormalizationError(
            f"{field_name}은(는) 정수여야 합니다."
        )

    if isinstance(value, int):
        return value

    # 로그에서 숫자가 문자열로 들어오는 경우만 허용한다.
    if isinstance(value, str) and value.isdigit():
        return int(value)

    raise NormalizationError(
        f"{field_name}은(는) 정수여야 합니다: {value!r}"
    )


def _optional_port(value: Any) -> int | None:
    port = _optional_integer(value, "Port")

    if port is None:
        return None

    if not 0 <= port <= 65535:
        raise NormalizationError(
            f"Port 범위를 벗어났습니다: {port}"
        )

    return port


def _optional_http_status(value: Any) -> int | None:
    status = _optional_integer(value, "HTTP 상태 코드")

    if status is None:
        return None

    if not 100 <= status <= 599:
        raise NormalizationError(
            f"HTTP 상태 코드 범위를 벗어났습니다: {status}"
        )

    return status


def _http_url_path(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None

    # 민감한 Query Parameter 값만 정제한다.
    sanitized = sanitize_url(value)
    parts = urlsplit(sanitized)

    # 경로와 관측된 Query String을 보존한다.
    # Fragment는 Common Event URL 경로에 포함하지 않는다.
    path = parts.path or "/"

    if parts.query:
        path += "?" + parts.query

    return path


def _base_event(
    *,
    event_id: str,
    timestamp: str,
    source_type: str,
    event_category: str,
    event_action: str,
    source_id: str,
    record_locator: str,
    host: str | None,
    user: str | None,
    process: str | None,
    src_ip: str | None,
    src_port: int | None,
    dst_ip: str | None,
    dst_port: int | None,
    http: dict[str, Any] | None,
    source_fields: dict[str, Any],
    raw_event: dict[str, Any] | str | None,
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "event_id": _required_identifier(event_id, "event_id"),
        "timestamp": timestamp,
        "source_type": source_type,
        "event_category": event_category,
        "event_action": _required_identifier(
            event_action, "event_action"
        ),
        "host": host,
        "user": user,
        "process": process,
        "src_ip": src_ip,
        "src_port": src_port,
        "dst_ip": dst_ip,
        "dst_port": dst_port,
        "http": http,
        "source_fields": source_fields,
        "raw_ref": {
            "source_id": _required_identifier(
                source_id, "source_id"
            ),
            "record_locator": _required_identifier(
                record_locator, "record_locator"
            ),
        },
        "raw_event": raw_event,
    }


def normalize_nginx(
    parsed: dict[str, Any],
    *,
    event_id: str,
    source_id: str,
    record_locator: str,
    host: str | None = None,
) -> dict[str, Any]:
    """Nginx Parser 결과를 Common Event v0.1.0으로 변환한다."""

    if not isinstance(parsed, dict):
        raise NormalizationError("Nginx 파싱 결과는 객체여야 합니다.")

    try:
        timestamp = _normalize_timestamp(
            parsed["timestamp"], "nginx"
        )
    except KeyError as exc:
        raise NormalizationError(
            "Nginx 파싱 결과에 timestamp가 없습니다."
        ) from exc

    method = _optional_string(parsed.get("request_method"))
    uri = _optional_string(parsed.get("request_uri"))
    status = _optional_http_status(parsed.get("status_code"))

    is_http_request = method is not None or uri is not None
    event_action = "http_request" if is_http_request else "access_log"

    http = None
    if is_http_request:
        http = {
            "method": method,
            "url_path": _http_url_path(uri),
            "status_code": status,
        }

    source_fields = sanitize_data({
        key: value
        for key, value in parsed.items()
        if key != "raw_line"
    })

    return _base_event(
        event_id=event_id,
        timestamp=timestamp,
        source_type="nginx",
        event_category="web",
        event_action=event_action,
        source_id=source_id,
        record_locator=record_locator,
        host=host,
        user=_optional_string(parsed.get("remote_user")),
        process=None,
        src_ip=_optional_string(parsed.get("remote_addr")),
        src_port=None,
        dst_ip=None,
        dst_port=None,
        http=http,
        source_fields=source_fields,
        raw_event=sanitize_raw_event(parsed.get("raw_line")),
    )


def normalize_suricata(
    parsed: dict[str, Any],
    *,
    event_id: str,
    source_id: str,
    record_locator: str,
    host: str | None = None,
) -> dict[str, Any]:
    """Suricata Parser 결과를 Common Event v0.1.0으로 변환한다."""

    if not isinstance(parsed, dict):
        raise NormalizationError(
            "Suricata 파싱 결과는 객체여야 합니다."
        )

    try:
        timestamp = _normalize_timestamp(
            parsed["timestamp"], "suricata"
        )
        event_type = parsed["event_type"]
    except KeyError as exc:
        raise NormalizationError(
            f"Suricata 파싱 결과에 필수 필드가 없습니다: {exc.args[0]}"
        ) from exc

    if not isinstance(event_type, str) or not event_type:
        raise NormalizationError(
            "Suricata event_type은 비어 있지 않은 문자열이어야 합니다."
        )

    http_source = parsed.get("http")
    http_source = (
        http_source if isinstance(http_source, dict) else {}
    )

    if event_type == "http":
        category = "web"
        action = "http_request"
        http = {
            "method": _optional_string(
                http_source.get("http_method")
            ),
            "url_path": _http_url_path(
                http_source.get("url")
            ),
            "status_code": _optional_http_status(
                http_source.get("status")
            ),
        }
    elif event_type == "dns":
        category = "network"
        action = "dns"
        http = None
    elif event_type == "alert":
        category = "network"
        action = "suricata_alert"
        http = None
    elif event_type == "flow":
        category = "network"
        action = "flow"
        http = None
    else:
        category = "network"
        action = event_type
        http = None

    source_fields = sanitize_data({
        key: value
        for key, value in parsed.items()
        if key not in {"raw_event", "raw_line"}
    })

    raw_event = parsed.get("raw_event")

    if raw_event is not None and not isinstance(raw_event, dict):
        raise NormalizationError(
            "Suricata raw_event는 JSON 객체여야 합니다."
        )

    return _base_event(
        event_id=event_id,
        timestamp=timestamp,
        source_type="suricata",
        event_category=category,
        event_action=action,
        source_id=source_id,
        record_locator=record_locator,
        host=host,
        user=None,
        process=None,
        src_ip=_optional_string(parsed.get("src_ip")),
        src_port=_optional_port(parsed.get("src_port")),
        dst_ip=_optional_string(parsed.get("dest_ip")),
        dst_port=_optional_port(parsed.get("dest_port")),
        http=http,
        source_fields=source_fields,
        raw_event=sanitize_raw_event(raw_event),
    )
