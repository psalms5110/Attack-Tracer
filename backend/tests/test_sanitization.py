
import json

from app.normalizers.sanitization import (
    REDACTED,
    sanitize_data,
    sanitize_raw_event,
    sanitize_text,
    sanitize_url,
)


def test_sanitize_url_redacts_sensitive_query_parameters():
    url = "https://example.com/login?token=abc123&page=1&password=secret"

    result = sanitize_url(url)

    assert "abc123" not in result
    assert "secret" not in result
    assert "page=1" in result
    assert result.count("%5BREDACTED%5D") == 2


def test_sanitize_url_handles_encoded_sensitive_keys():
    url = "https://example.com/?api%2Dkey=secret&session_id=abc"

    result = sanitize_url(url)

    assert "secret" not in result
    assert "abc" not in result
    assert result.count("%5BREDACTED%5D") == 2


def test_sanitize_url_handles_repeated_query_parameters():
    url = "https://example.com/?token=first&token=second&page=1"

    result = sanitize_url(url)

    assert "first" not in result
    assert "second" not in result
    assert "page=1" in result
    assert result.count("%5BREDACTED%5D") == 2


def test_sanitize_data_redacts_nested_sensitive_fields():
    data = {
        "user": {
            "name": "tester",
            "password": "secret",
        },
        "headers": {
            "Authorization": "Bearer abc123",
        },
        "items": [
            {"access_token": "token-value"},
        ],
    }

    result = sanitize_data(data)

    assert result["user"]["password"] == REDACTED
    assert result["headers"]["Authorization"] == REDACTED
    assert result["items"][0]["access_token"] == REDACTED
    assert result["user"]["name"] == "tester"


def test_sanitize_text_redacts_authentication_headers():
    raw = (
        "Authorization: Bearer abc123\n"
        "Cookie: session=secret\n"
        "Set-Cookie: id=secret\n"
        "User-Agent: test-client"
    )

    result = sanitize_text(raw)

    assert "abc123" not in result
    assert "session=secret" not in result
    assert "id=secret" not in result
    assert "User-Agent: test-client" in result


def test_sanitize_raw_event_redacts_json_string():
    raw = json.dumps({
        "event": "login",
        "password": "secret",
        "url": "/login?token=abc123",
    })

    result = sanitize_raw_event(raw)

    assert "secret" not in result
    assert "abc123" not in result
    assert '"event": "login"' in result


def test_sanitize_raw_event_preserves_plain_text():
    raw = "Normal log message without sensitive information"

    result = sanitize_raw_event(raw)

    assert result == raw


def test_sanitize_data_redacts_api_key_aliases():
    data = {
        "X-API-Key": "api-secret",
        "X-Auth-Token": "auth-secret",
        "Proxy-Authorization": "proxy-secret",
        "client_secret": "client-secret",
    }

    result = sanitize_data(data)

    assert result["X-API-Key"] == REDACTED
    assert result["X-Auth-Token"] == REDACTED
    assert result["Proxy-Authorization"] == REDACTED
    assert result["client_secret"] == REDACTED


def test_sanitize_text_redacts_additional_auth_headers():
    raw = (
        "X-API-Key: api-secret\n"
        "Proxy-Authorization: Basic proxy-secret\n"
        "X-Auth-Token: auth-secret\n"
        "User-Agent: test-client"
    )

    result = sanitize_text(raw)

    assert "api-secret" not in result
    assert "proxy-secret" not in result
    assert "auth-secret" not in result
    assert "User-Agent: test-client" in result


def test_sanitize_text_redacts_bearer_token_in_plain_text():
    raw = "Request failed with credential Bearer abc.def.ghi"

    result = sanitize_text(raw)

    assert "abc.def.ghi" not in result
    assert "Bearer [REDACTED]" in result


def test_sanitize_raw_event_redacts_bearer_token_in_json_value():
    raw = json.dumps({
        "message": "Authentication failed: Bearer abc123.xyz",
        "headers": {
            "X-API-Key": "secret-key",
        },
    })

    result = sanitize_raw_event(raw)

    assert "abc123.xyz" not in result
    assert "secret-key" not in result
    assert REDACTED in result


def test_sanitize_text_preserves_non_sensitive_values():
    raw = (
        "User-Agent: test-client\n"
        "GET /index.html?page=1 HTTP/1.1"
    )

    result = sanitize_text(raw)

    assert "test-client" in result
    assert "page=1" in result
