"""Synthetic mapping CLI -> disposable PostgreSQL -> same browser candidate.

Only CI guard-approved fixture database. No actual witness or Lab data.
Append after prior browser cases; never reset or reuse prior candidate IDs.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.engine import URL

from app.database import create_database_engine
from app.repositories.postgres import metadata, events_table, detections_table, incidents_table
from app.repositories.scenario_b_provenance_repository import PostgresScenarioBProvenanceRepository
from detection_engine.scenario_b_runner import _publish
from test_mapping_workflow_cli import MappingWorkflowCLITests
from seed_ci_raw_workflow import _counts

OUTPUT = "capstone-ci-mapping-workflow-expectation.json"
URL_ENV = "CAPSTONE_CI_MAPPING_WORKFLOW_URL"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _guard(output=OUTPUT):
    required = {
        "GITHUB_ACTIONS": "true", "RUN_EPHEMERAL_PG_API_TESTS": "1",
        "DB_HOST": "127.0.0.1", "DB_PORT": "5432",
        "DB_NAME": "capstone_ci_ephemeral", "DB_USER": "capstone_ci",
    }
    require(all(os.getenv(k) == v for k, v in required.items()),
            "Refusing mapping integration outside disposable CI")
    destination = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) / output
    require(not destination.exists() and not destination.is_symlink()
            and URL_ENV not in os.environ, "Unexpected existing CI state")
    return destination


def _snapshot(engine):
    """Compare every row/column (including private binding), not just counts."""
    with engine.connect() as conn:
        return {t.name: Counter(json.dumps(dict(row), sort_keys=True, default=str)
                               for row in conn.execute(select(t)).mappings())
                for t in metadata.sorted_tables}


def _call(fixture, mode, *args, code=0, status=None):
    rc, result, _ = fixture.invoke(mode, *args)
    require(rc == code, "Unexpected mapping CLI exit for " + mode + ": " + str(rc))
    if status is not None:
        require(result is not None and result["status"] == status,
                "Unexpected mapping CLI status for " + mode)
    return result


def seed(*, child=False):
    output = "capstone-ci-child-mapping-expectation.json" if child else OUTPUT
    destination = _guard(output)
    prefix = "ci-child-mapping" if child else "ci-mapping"
    engine = create_database_engine()
    full, partial = MappingWorkflowCLITests(), MappingWorkflowCLITests()
    try:
        baseline = _counts(engine)
        expected_baseline = (49, 16, 5) if child else (41, 12, 4)
        require(tuple(baseline[k] for k in ("events", "detections", "incidents")) == expected_baseline,
                "Previous browser fixtures missing")
        before = _snapshot(engine)
        full.setup_workspace(child=child, source_prefix=prefix+"-full")
        partial.setup_workspace(child=child, source_prefix=prefix+"-partial")
        stamp = ["--detected-at", "2026-11-26T00:00:00Z"]
        _call(full, "analyze", *stamp, status="candidate_preview")
        _call(full, "replay", status="candidate_preview")
        _call(full, "plan", status="ready_for_explicit_insert")
        wrapper = full.read("reports/mapping-result.json")
        report = wrapper["workflow"]["report"]
        bundle = report["unpersisted_storage_handoff"]
        incident, graph = bundle["incident"], bundle["attack_path"]
        events = full.prepared["events"]
        eids = [e["event_id"] for e in events]
        dids = [d["detection_id"] for d in report["detections"]]
        require((len(events), len(dids), len(incident["event_ids"]),
                 len(incident["detection_ids"]), len(incident["correlation_reasons"])) == (9 if child else 8, 4, 7, 4, 3),
                "Unexpected complete mapping candidate shape")
        require(not full.preview["blockers"] and len(full.preview["pairs"]) == 1,
                "Expected single unblocked mapping pair")
        if child:
            pair, = full.preview["pairs"]
            audit = {e["source_fields"]["audit_serial"]: e["event_id"]
                     for e in events if e["source_type"] == "auditd"}
            require(set(audit) == {8, 9}, "Unexpected parent/child normalized membership")
            mapping = pair["mapping"]
            require(full.preview["mapping_mode"] == "direct_child"
                    and mapping["lineage_type"] == "direct_child"
                    and (mapping["exec_serial"], mapping["connector_exec_serial"],
                         mapping["connect_serial"]) == (8, 9, 11)
                    and pair["host_event_id"] == audit[8]
                    and audit[8] in incident["event_ids"]
                    and audit[9] not in incident["event_ids"],
                    "Child mapping must anchor the parent, not the connector exec")
            reason, = wrapper["host_outbound_reasons"]
            require(reason["event_ids"] == [audit[8], pair["outbound_event_id"]],
                    "Host outbound reason does not bind parent and flow")
            host_detection, = [d for d in report["detections"] if d["rule_id"] == "DET-003"]
            require(host_detection["event_ids"] == [audit[8]],
                    "Unexpected host detection anchor")
        with engine.connect() as conn:
            for col, ids in ((events_table.c.event_id, eids), (detections_table.c.detection_id, dids),
                             (incidents_table.c.incident_id, [incident["incident_id"]])):
                require(conn.execute(select(col).where(col.in_(ids))).first() is None,
                        "Synthetic mapping ID collision")

        # Guarded local URL; never print or publish it.
        os.environ[URL_ENV] = URL.create(
            "postgresql+psycopg", username=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"], host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]), database=os.environ["DB_NAME"],
        ).render_as_string(hide_password=False)
        target = ["--database-url-env", URL_ENV, "--expected-database", "capstone_ci_ephemeral"]
        insert = [*target, "--confirm-insert"]

        # Actual independently replayable incomplete candidate is not storable.
        review = partial.read("reviewed/review.json")
        review["web_host_links"] = []
        partial.write("reviewed/review.json", review)
        partial.write("reviewed/approval.json", partial.make_approval(partial.preview, review))
        _call(partial, "analyze", *stamp, code=5, status="needs_attention")
        _call(partial, "replay", code=5, status="needs_attention")
        _call(partial, "plan", code=2)
        _call(partial, "insert", *insert, code=2)

        # Tamper independently preserved artifacts one at a time; restore exact bytes.
        for name, key, value in (
            ("reviewed/approval.json", "review_ref", "changed-approval"),
            ("reviewed/process-evidence.json", "audit_sha256", "0"*64),
            ("reviewed/flow-evidence.json", "flow_sha256", "0"*64),
            ("reports/mapping-result.json", "approval_sha256", "0"*64),
        ):
            file = full.root / name
            original = file.read_bytes()
            changed = full.read(name)
            changed[key] = value
            full.write(name, changed)
            try:
                _call(full, "insert", *insert, code=2)
            finally:
                file.write_bytes(original)
        if child:
            lineage = full.root / "reviewed/lineage-evidence.json"
            original_lineage = lineage.read_bytes()
            changed = full.read("reviewed/lineage-evidence.json")
            changed["births"][0]["evidence_ref"] = "changed-birth"
            full.write("reviewed/lineage-evidence.json", changed)
            try:
                _call(full, "insert", *insert, code=2)
            finally:
                lineage.write_bytes(original_lineage)
            config_path = full.root / "reviewed/mapping-config.json"
            original_config = config_path.read_bytes()
            lineage.unlink()
            try:
                _call(full, "insert", *insert, code=2)
                config = full.read("reviewed/mapping-config.json")
                config["mapping_mode"] = "same_process"
                full.write("reviewed/mapping-config.json", config)
                # Even removing lineage AND changing mode cannot reuse the
                # already approved child preview/wrapper as a legacy result.
                _call(full, "replay", code=2)
                _call(full, "insert", *insert, code=2)
            finally:
                full.write("reviewed/lineage-evidence.json", json.loads(original_lineage))
                lineage.write_bytes(original_lineage)
                config_path.write_bytes(original_config)
        raw = full.root / "raw/nginx.log"
        original = raw.read_bytes()
        try:
            raw.write_bytes(original+b"\n")
            _call(full, "insert", *insert, code=2)
        finally:
            raw.write_bytes(original)
        _call(full, "insert", *target, code=2)
        _call(full, "insert", "--database-url-env", URL_ENV, "--expected-database",
              "wrong_database", "--confirm-insert", code=2)
        require(_snapshot(engine) == before, "Rejected operations changed database rows")

        # Real SQL constraint violation AFTER insertion of private binding:
        # call actual repository twice inside the existing atomic transaction.
        original_binding = PostgresScenarioBProvenanceRepository._insert_on_connection
        injected = []
        def fail_after_binding(connection, binding):
            original_binding(connection, binding)
            injected.append(True)
            original_binding(connection, binding)
        with patch.object(PostgresScenarioBProvenanceRepository, "_insert_on_connection",
                          staticmethod(fail_after_binding)):
            _call(full, "insert", *insert, code=4)
        require(len(injected) == 1 and _snapshot(engine) == before,
                "Late constraint failure did not roll back all rows")
        # Test-only controlled retry after exact rollback verification.
        _call(full, "insert", *insert, status="committed_and_readback_verified")
        after = _counts(engine)
        expected = {
            "events": len(events), "detections": len(dids),
            "detection_events": sum(len(d["event_ids"]) for d in report["detections"]),
            "incidents": 1, "incident_events": len(incident["event_ids"]),
            "incident_detections": len(incident["detection_ids"]),
            "correlation_reasons": len(incident["correlation_reasons"]),
            "correlation_reason_events": sum(len(r["event_ids"]) for r in incident["correlation_reasons"]),
            "incident_attack_paths": 1, "scenario_b_reason_bindings": 1,
        }
        require({k: after[k]-baseline[k] for k in after} == expected, "Unexpected table deltas")
        committed = _snapshot(engine)
        require(all(not (rows - committed[k]) for k, rows in before.items()),
                "Prior database rows changed")
        _call(full, "verify", *target, status="readback_verified")
        _call(full, "insert", *insert, code=4)
        require(_snapshot(engine) == committed, "Readback or duplicate insert changed rows")
        chronological = sorted((e for e in events if e["event_id"] in incident["event_ids"]),
                               key=lambda e: (datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")),
                                              e["event_id"]))
        timeline = [{"event_id": e["event_id"], "event_category": e["event_category"],
                     "observed_at": datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))
                     .isoformat().replace("+00:00", "Z")} for e in chronological]
        _publish({"incident": incident, "graph": graph, "timeline": timeline,
                  "detection_ids": dids, "total_detections": after["detections"],
                  "total_incidents": after["incidents"]}, destination)
        print("PASS: " + ("direct-child" if child else "same-process") +
              " mapping CLI, evidence tamper, partial rejection, real late SQL rollback, commit and readback")
    finally:
        os.environ.pop(URL_ENV, None)
        full.doCleanups()
        partial.doCleanups()
        engine.dispose()


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["direct-child"]):
        raise SystemExit("Unexpected synthetic mapping mode")
    seed(child=sys.argv[1:] == ["direct-child"])
