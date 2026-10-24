#!/usr/bin/env python3
"""Validate P1 contract examples only (not backend, network, or detection correctness)."""
from pathlib import Path
import json
from datetime import datetime
from jsonschema import Draft202012Validator

root = Path(__file__).resolve().parents[1]
def load(relative):
    return json.loads((root / relative).read_text(encoding="utf-8"))

pairs = [
    ("schemas/common-event.schema.json", "examples/base001-nginx-event.json"),
    ("schemas/common-event.schema.json", "examples/base001-suricata-event.json"),
    ("schemas/common-event.schema.json", "examples/synthetic-web-event.json"),
    ("schemas/detection-result.schema.json", "examples/synthetic-detection.json"),
    ("schemas/incident.schema.json", "examples/synthetic-incident.json"),
]
for schema_path, example_path in pairs:
    schema, example = load(schema_path), load(example_path)
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(example)
    print("PASS", example_path)

real = [load("examples/base001-nginx-event.json"), load("examples/base001-suricata-event.json")]
assert real[0]["source_type"] == "nginx" and real[0]["src_port"] is None
assert real[1]["source_type"] == "suricata" and "flow_id" in real[1]["source_fields"]
assert real[0]["http"] == real[1]["http"]

synthetic = load("examples/synthetic-web-event.json")
detection = load("examples/synthetic-detection.json")
incident = load("examples/synthetic-incident.json")
timeline = load("examples/synthetic-timeline.json")
graph = load("examples/synthetic-attack-path.json")
assert detection["event_ids"] == [synthetic["event_id"]]
assert incident["event_ids"] == [synthetic["event_id"]]
assert incident["detection_ids"] == [detection["detection_id"]]
assert timeline["incident_id"] == graph["incident_id"] == incident["incident_id"]
assert {i["event_id"] for i in timeline["items"]} <= set(incident["event_ids"])
assert all(set(e["event_ids"]) <= set(incident["event_ids"]) for e in graph["edges"])
assert all(e["evidence_kind"] != "inferred" or e["reason_id"] for e in graph["edges"])
assert datetime.fromisoformat(incident["start_time"].replace("Z", "+00:00")) <= datetime.fromisoformat(incident["end_time"].replace("Z", "+00:00"))
assert not(set(detection["event_ids"]) & {e["event_id"] for e in real})
assert load("examples/events-list-response.json")["items"][0]["event_id"] == real[0]["event_id"]
Draft202012Validator(load("schemas/event-view.schema.json")).validate(load("examples/events-list-response.json")["items"][0])
assert "raw_ref" not in load("examples/events-list-response.json")["items"][0]
print("PASS static cross-reference consistency")
print("NOTE: no parser/detection/DB/API behavior has been executed.")
