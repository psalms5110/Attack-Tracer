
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

def test_sanitize_text_redacts_generic_sensitive_key_value_pairs():
    raw = (
        "password=secret "
        "pwd=hidden "
        "pass: confidential "
        "session=abc123 "
        "api_key=key-value "
        "access_token: token-value"
    )

    result = sanitize_text(raw)

    assert "secret" not in result
    assert "hidden" not in result
    assert "confidential" not in result
    assert "abc123" not in result
    assert "key-value" not in result
    assert "token-value" not in result
    assert result.count(REDACTED) == 6


def test_sanitize_text_preserves_non_sensitive_key_value_pairs():
    raw = (
        "page=1 "
        "User-Agent: test-client "
        "compass=direction "
        "status: active"
    )

    result = sanitize_text(raw)

    assert result == raw


def test_sanitize_url_redacts_pwd_and_extended_sensitive_keys():
    url = (
        "https://example.com/login?"
        "pwd=secret&password_hash=hash-value&page=1"
    )

    result = sanitize_url(url)

    assert "secret" not in result
    assert "hash-value" not in result
    assert "page=1" in result


def test_sanitize_data_does_not_mutate_original_data():
    original = {
        "credentials": {
            "password": "secret",
        },
        "metadata": {
            "page": 1,
        },
    }

    result = sanitize_data(original)

    assert result["credentials"]["password"] == REDACTED
    assert original["credentials"]["password"] == "secret"
    assert result is not original

def test_sanitize_text_redacts_hyphenated_sensitive_key_value_pairs():
    raw = (
        "proxy-authorization=proxy-secret "
        "set-cookie=cookie-secret "
        "x-api-key=api-secret "
        "x-auth-token=auth-secret"
    )

    result = sanitize_text(raw)

    assert "proxy-secret" not in result
    assert "cookie-secret" not in result
    assert "api-secret" not in result
    assert "auth-secret" not in result
    assert result.count(REDACTED) == 4

def test_sanitize_text_redacts_compound_sensitive_key_value_pairs():
    raw = (
        "db_password=secret "
        "user_access_token=token-value "
        "password_hash=hash-value "
        "page=1 "
        "compass=direction"
    )

    result = sanitize_text(raw)

    assert "secret" not in result
    assert "token-value" not in result
    assert "hash-value" not in result
    assert "db_password=[REDACTED]" in result
    assert "user_access_token=[REDACTED]" in result
    assert "password_hash=[REDACTED]" in result
    assert "page=1" in result
    assert "compass=direction" in result