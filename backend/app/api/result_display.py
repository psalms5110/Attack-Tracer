"""Closed display vocabulary for stored analysis records.

Classification of stored fields is not detector re-execution, provenance
verification, or authorization. Never copy arbitrary descriptions or values.
"""
import math

_RULES = {
    "DET-001": ("network_recon", "distinct_tcp_destination_port_fanout", "recon"),
    "DET-002": ("web_attack_attempt", "single_quote", "web"),
    "DET-003": ("suspicious_host_activity", "reviewed_service_shell_execution", "host"),
    "DET-004": ("suspicious_outbound_activity", "reviewed_outbound_endpoint_observed", "outbound"),
}
_TITLES = {
    "Review candidate: cross-source HTTP observation": "http_pair",
    "Review candidate: observed Recon and Web indicators": "recon_web",
    "Review candidate: Recon, Web, Host and Outbound observations": "full_scenario",
}
_REASONS = {
    "[inferred] Nginx 및 Suricata에서 관측한 DET-002 이벤트의 시각, "
    "HTTP 메서드, 요청 경로, 응답 상태 및 출발지 IP가 일치함. "
    "동일 요청의 복수 관측으로 추정되며 공격 성공이나 Incident 확정은 아님.": "http_pair",
    "[inferred] 검증된 단일 실행 범위에서 동일 출발지/목적지의 TCP 포트 다중 관측 후 Web 의심 요청이 관측됨. "
    "연관 후보일 뿐 인과관계나 공격 성공은 미확정.": "recon_web",
    "[inferred] 검토된 단일 Run의 요청-프로세스 연결 근거와 탐지 결과를 "
    "재검사하여 Web 이후 Host 관측 연관 후보를 구성함. "
    "공격 인과관계와 침해 성공은 확정하지 않음.": "web_host",
    "[inferred] 검토된 단일 Run의 프로세스-소켓-Flow 연결 근거와 탐지 결과를 "
    "재검사하여 Host 이후 Outbound 관측 연관 후보를 구성함. "
    "통신 성공, 인과관계 및 정보 유출은 확정하지 않음.": "host_outbound",
}
_OUTBOUND = next(key for key, value in _REASONS.items() if value == "host_outbound")
_REASONS[_OUTBOUND + " 시간 조건에는 검토된 Flow 시작 시각을 사용함."] = "host_outbound_flow_start"


def _known(mapping, value):
    return mapping.get(value) if isinstance(value, str) else None


def detection_display(record):
    code = None
    port_count = None
    span = None
    window = None
    spec = _known(_RULES, record.get("rule_id"))
    fields = record.get("matched_fields")
    events = record.get("event_ids")
    if (spec and record.get("schema_version") == "0.1.0"
            and record.get("rule_version") == "0.1.0"
            and record.get("detection_type") == spec[0]
            and record.get("assessment") == "suspicious_activity"
            and isinstance(fields, dict) and fields.get("indicator") == spec[1]
            and isinstance(events, list) and events):
        if spec[2] == "recon":
            n = fields.get("unique_dst_port_count")
            t = fields.get("observed_span_seconds")
            w = fields.get("time_window_seconds")
            if (type(n) is int and 2 <= n <= 65536 and n <= len(events)
                    and type(t) in (int, float) and 0 <= t <= 600
                    and type(w) in (int, float) and 0 < w <= 600
                    and t <= w and math.isfinite(t) and math.isfinite(w)):
                code, port_count, span, window = spec[2], n, t, w
        elif len(events) == 1:
            if spec[2] == "web" and fields.get("http.query_parameter") == "id":
                code = spec[2]
            elif spec[2] == "host" and fields.get("successful_exec") is True and fields.get("service_identity_matched") is True:
                code = spec[2]
            elif spec[2] == "outbound" and fields.get("reviewed_endpoint_matched") is True:
                code = spec[2]
    return {"detection_id": record["detection_id"], "basis_code": code,
            "unique_dst_port_count": port_count, "observed_span_seconds": span,
            "time_window_seconds": window}


def incident_display(record):
    return {
        "incident_id": record["incident_id"],
        "title_code": _known(_TITLES, record.get("title")),
        "reasons": [
            {"reason_id": reason["reason_id"],
             "reason_code": _known(_REASONS, reason.get("description"))}
            for reason in record["correlation_reasons"]
        ],
    }


_EVENT_ACTIONS = {
    ("nginx", "web", "http_request"): "http_request",
    ("nginx", "web", "access_log"): "access_log",
    ("suricata", "web", "http_request"): "http_request",
    ("suricata", "network", "flow"): "flow",
    ("suricata", "network", "dns"): "dns",
    ("suricata", "network", "suricata_alert"): "suricata_alert",
    ("auditd", "host", "process_exec"): "process_exec",
    ("auditd", "host", "process_execution"): "process_exec",
}
_HTTP_METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE",
                 "OPTIONS", "CONNECT", "TRACE")


def event_display(record):
    """Return a narrow detail view, not the full EventView."""
    values = (record.get("source_type"), record.get("event_category"), record.get("event_action"))
    action = _EVENT_ACTIONS.get(values) if all(isinstance(v, str) for v in values) else None
    http = record.get("http")
    method = status = None
    if action == "http_request" and isinstance(http, dict):
        candidate = http.get("method")
        if isinstance(candidate, str) and candidate in _HTTP_METHODS:
            method = candidate
        candidate = http.get("status_code")
        if type(candidate) is int and 100 <= candidate <= 599:
            status = candidate
    return {
        "event_id": record["event_id"],
        "timestamp": record["timestamp"],
        "source_type": record["source_type"],
        "event_category": record["event_category"],
        "action_code": action,
        "http_method": method,
        "http_status": status,
    }
