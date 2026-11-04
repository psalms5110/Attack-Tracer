
import json
from typing import Any


class SuricataParseError(ValueError):
    """Suricata EVE JSON 한 건을 파싱할 수 없을 때 발생하는 오류."""


def parse_suricata_line(line: str) -> dict[str, Any]:
    """
    Suricata EVE JSONL 한 줄을 파싱한다.

    반환값은 Source별 추출 결과이며 Common Event가 아니다.
    원본 필드명과 중첩 구조를 유지하고 보안 판단은 수행하지 않는다.
    """

    if not isinstance(line, str) or not line.strip():
        raise SuricataParseError("Suricata 로그가 비어 있습니다.")

    raw_line = line.rstrip("\r\n")

    try:
        record = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        raise SuricataParseError(
            f"Suricata JSON 형식이 잘못되었습니다: {exc.msg}"
        ) from exc

    if not isinstance(record, dict):
        raise SuricataParseError(
            "Suricata EVE 레코드는 JSON 객체여야 합니다."
        )

    # EVE 이벤트를 식별하고 시간순으로 처리하는 데 필요한 기본 필드
    if not isinstance(record.get("timestamp"), str):
        raise SuricataParseError(
            "timestamp가 없거나 문자열이 아닙니다."
        )

    if not isinstance(record.get("event_type"), str):
        raise SuricataParseError(
            "event_type이 없거나 문자열이 아닙니다."
        )

    # 원본 필드명을 유지한다.
    # dest_ip/dest_port는 Normalization 단계에서
    # Common Event의 dst_ip/dst_port로 매핑한다.
    return {
        "timestamp": record["timestamp"],
        "event_type": record["event_type"],
        "src_ip": record.get("src_ip"),
        "src_port": record.get("src_port"),
        "dest_ip": record.get("dest_ip"),
        "dest_port": record.get("dest_port"),
        "proto": record.get("proto"),
        "flow_id": record.get("flow_id"),
        "http": record.get("http"),
        "alert": record.get("alert"),
        "raw_event": record,
        "raw_line": raw_line,
    }
