"""CI-only PostgreSQL + ASGI API benchmark using real mapping persistence.

Never run against team/Lab DB. A dedicated empty disposable service is required.
Synthetic fixtures only; aggregate output; no destructive cleanup or retries.
"""
from __future__ import annotations

import gc
import json
import math
import os
import platform
from statistics import median
from time import perf_counter_ns

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import URL

from app.api.dependencies import ApiRepositories
from app.main import create_app
from app.repositories.postgres import metadata, PostgresEventRepository
from app.repositories.result_repository import PostgresDetectionRepository, PostgresIncidentRepository
from app.repositories.attack_path_repository import PostgresAttackPathRepository
from app.repositories.event_repository import EventFilters
from detection_engine.mapping_persistence_workflow import insert_mapping_storage, verify_mapping_storage
from detection_engine.scenario_b_lab_intake import FILENAMES
from test_mapping_workflow_cli import MappingWorkflowCLITests
from seed_ci_raw_workflow import _counts
from seed_ci_mapping_workflow import _snapshot, require
from benchmark_ci_batch_pages import compare_pages
from benchmark_ci_detail_reads import compare_detail

SIZES = (1, 8, 32)
READ_REPEATS = 20
WARMUPS = 1
# Exact field names, not substrings of legitimate summary keys.
PRIVATE_KEYS = frozenset((
    "binding_sha256", "canonical_stage_records", "canonical_recon_provenance",
    "raw_event", "raw_ref", "redacted_raw_event", "record_locator",
    "mapping_preview_sha256", "approval_sha256", "process_evidence_sha256",
    "flow_evidence_sha256", "lineage_evidence_sha256", "socket_cookie",
    "witness_refs", "socket_ref", "nat_ref", "creation_ref", "boot_id",
    "monotonic_ns", "start_ticks", "network_namespace", "pid_namespace",
))
PRIVATE_MARKERS = (
    "PRIVATE-", "synthetic-independent-approval", "synthetic-ref-",
    "tuple-ref", "nat-ref", "synthetic-birth",
)
METADATA_KEYS = frozenset(("event_id", "source_type", "has_raw_reference",
                           "has_redacted_record", "redacted"))


def check_public_response(body, *, metadata=False):
    """Fixture regression guard, not a general-purpose redaction/security audit.

    Walk nested JSON by exact key; retain string-value substring checks for
    private field names and known synthetic witness markers. The evidence
    metadata booleans are permitted only by the explicit metadata contract.
    Never include response values in failure messages.
    """
    if metadata:
        require(isinstance(body, dict) and set(body) == METADATA_KEYS
                and all(type(body[key]) is bool for key in
                        ("has_raw_reference", "has_redacted_record", "redacted")),
                "Invalid Evidence metadata projection")
    pending = [body]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            require(not PRIVATE_KEYS.intersection(value), "Private benchmark field in API response")
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
        elif isinstance(value, str):
            require(not any(marker in value for marker in PRIVATE_KEYS)
                    and not any(marker in value for marker in PRIVATE_MARKERS),
                    "Private benchmark marker in API response")


def guarded_engine():
    required = {
        "GITHUB_ACTIONS": "true", "RUN_EPHEMERAL_PG_API_TESTS": "1",
        "RUN_CI_PERFORMANCE_BENCHMARK": "1", "DB_HOST": "127.0.0.1",
        "DB_PORT": "5432", "DB_NAME": "capstone_ci_ephemeral", "DB_USER": "capstone_ci",
    }
    require(all(os.getenv(k) == v for k,v in required.items()),
            "Refusing benchmark outside dedicated disposable CI")
    require(bool(os.getenv("GITHUB_RUN_ID")) and
            os.getenv("DB_PASSWORD") == os.getenv("GITHUB_RUN_ID"),
            "Unexpected disposable credential")
    url = URL.create("postgresql+psycopg",username="capstone_ci",
                     password=os.environ["DB_PASSWORD"],host="127.0.0.1",
                     port=5432,database="capstone_ci_ephemeral")
    return create_engine(url,pool_pre_ping=True,hide_parameters=True,
                         connect_args={"connect_timeout":5,"options":"-c statement_timeout=15000"})


class Meter:
    """Count SQLAlchemy cursor executions only, not driver ping/commit/fetch."""
    def __init__(self, engine):
        self.engine=engine
        self.active=False
        self.count=0
        event.listen(engine,"before_cursor_execute",self.before)

    def before(self, conn, cursor, statement, parameters, context, executemany):
        if self.active:
            self.count += 1

    def once(self, fn):
        gc.collect()
        self.count=0
        self.active=True
        start=perf_counter_ns()
        try:
            result=fn()
            duration=perf_counter_ns()-start
        finally:
            self.active=False
        require(duration>0,"Invalid elapsed time")
        return result,dict(elapsed_ns=duration,sql_cursor_executions=self.count)

    def close(self):
        event.remove(self.engine,"before_cursor_execute",self.before)


def summarize(samples, *, read=False):
    times=sorted(row["elapsed_ns"] for row in samples)
    counts=[row["sql_cursor_executions"] for row in samples]
    return dict(samples=samples,sample_count=len(samples),min_ns=times[0],
                median_ns=median(times),max_ns=times[-1],
                p95_nearest_rank_ns=times[math.ceil(.95*len(times))-1] if read else None,
                sql_cursor_min=min(counts),sql_cursor_max=max(counts))


def fixture_inputs(number):
    case=MappingWorkflowCLITests()
    try:
        case.setup_workspace(source_prefix=f"ci-perf-{number:03d}")
        require(case.analyze()[0]==0,"Synthetic fixture analysis failed")
        config=case.read("reviewed/mapping-config.json")
        wrapper=case.read("reports/mapping-result.json")
        inputs=dict(paths={s:case.root/"raw"/FILENAMES[s] for s in config["source_ids"]},
                    source_ids=config["source_ids"],auditd_host=config["auditd_host"],
                    prepared=case.prepared,process_evidence=case.read("reviewed/process-evidence.json"),
                    flow_evidence=case.read("reviewed/flow-evidence.json"),preview=case.preview,
                    review=case.read("reviewed/review.json"),approval=case.read("reviewed/approval.json"),
                    mapping_result=wrapper)
        result=wrapper["workflow"]["report"]
        bundle=result["unpersisted_storage_handoff"]
        require(result["status"]=="candidate_preview" and not case.preview["blockers"]
                and len(case.prepared["events"])==8 and len(result["detections"])==4
                and len(bundle["incident"]["event_ids"])==7
                and len(bundle["incident"]["correlation_reasons"])==3,
                "Unexpected benchmark fixture")
        return case,inputs,result
    except BaseException:
        case.doCleanups()
        raise


def measure_reads(meter, fn, check, *, http=False):
    expected=None
    for _ in range(WARMUPS):
        expected=fn()
        check(expected)
    samples=[]
    for _ in range(READ_REPEATS):
        actual,sample=meter.once(fn)
        # Decode and compare after timing; HTTP response body has been received.
        check(actual)
        if http:
            require(actual.content==expected.content,"HTTP response changed")
            sample["response_bytes"]=len(actual.content)
        else:
            require(actual==expected,"Repository result changed")
        samples.append(sample)
    return summarize(samples,read=True)


def read_stage(engine,meter,client,repos,last,totals):
    report=last
    bundle=report["unpersisted_storage_handoff"]
    incident=bundle["incident"]
    iid=incident["incident_id"]
    graph=bundle["attack_path"]
    eid=incident["event_ids"][0]
    did=incident["detection_ids"][0]
    def identity(field,value):
        def check(body):
            require(body is not None and body[field]==value,"Wrong stored identity")
        return check
    def graph_check(body):
        require(body==graph,"Wrong stored graph")
    def incident_check(body):
        identity("incident_id",iid)(body)
        require(set(body["event_ids"])==set(incident["event_ids"])
                and set(body["detection_ids"])==set(incident["detection_ids"])
                and {r["reason_id"]:set(r["event_ids"]) for r in body["correlation_reasons"]}
                =={r["reason_id"]:set(r["event_ids"]) for r in incident["correlation_reasons"]},
                "Wrong Incident membership")
    def timeline_check(body):
        identity("incident_id",iid)(body)
        require(len(body["items"])==7 and
                {x["event_id"] for x in body["items"]}==set(incident["event_ids"]),
                "Wrong timeline membership")
    def page_check(total,limit,offset=0):
        def check(body):
            require(body["total"]==total and body["limit"]==limit and body["offset"]==offset
                    and len(body["items"])==min(limit,max(0,total-offset)),
                    "Wrong page cardinality")
        return check
    def repo_page_check(body):
        require(body[1]==totals["events"] and len(body[0])==min(20,totals["events"]),
                "Wrong Event repository page")
    def http_check(check, *, metadata=False):
        def validate(response):
            require(response.status_code==200 and response.headers.get("cache-control")=="no-store",
                    "Unexpected API status/cache policy")
            body=response.json()
            check_public_response(body, metadata=metadata)
            check(body)
        return validate
    # Freeze all rows outside timed region; reads must not write anything.
    before=_snapshot(engine)
    rows={}
    repo_ops={
        "repo_event_page20":(lambda:repos.events.list_events(filters=EventFilters(),limit=20,offset=0),repo_page_check),
        "repo_event_detail":(lambda:repos.events.get_by_id(eid),identity("event_id",eid)),
        "repo_detection_detail":(lambda:repos.detections.get_by_id(did),identity("detection_id",did)),
        "repo_incident_detail":(lambda:repos.incidents.get_by_id(iid),incident_check),
        "repo_attack_path":(lambda:repos.attack_paths.get_by_incident_id(iid),graph_check),
    }
    for name,(fn,check) in repo_ops.items():
        try:
            rows[name]=measure_reads(meter,fn,check)
        except RuntimeError as exc:
            raise RuntimeError(f"Repository benchmark failed: {name}, population={totals['incidents']}") from exc
    api_ops={
        "api_events_page20":("/events?limit=20&offset=0",page_check(totals["events"],20)),
        "api_events_page100":("/events?limit=100&offset=0",page_check(totals["events"],100)),
        "api_events_offset100":("/events?limit=20&offset=100",page_check(totals["events"],20,100)),
        "api_detections_page20":("/detections?limit=20&offset=0",page_check(totals["detections"],20)),
        "api_detections_page100":("/detections?limit=100&offset=0",page_check(totals["detections"],100)),
        "api_incidents_page20":("/incidents?limit=20&offset=0",page_check(totals["incidents"],20)),
        "api_incidents_page100":("/incidents?limit=100&offset=0",page_check(totals["incidents"],100)),
        "api_event_detail":("/events/"+eid,identity("event_id",eid)),
        "api_detection_detail":("/detections/"+did,identity("detection_id",did)),
        "api_incident_detail":("/incidents/"+iid,incident_check),
        "api_timeline":("/incidents/"+iid+"/timeline",timeline_check),
        "api_attack_path":("/incidents/"+iid+"/attack-path",graph_check),
        "api_evidence_metadata":("/events/"+eid+"/evidence/metadata",identity("event_id",eid)),
    }
    for name,(path,check) in api_ops.items():
        try:
            rows[name]=measure_reads(
                meter,lambda:client.get("/api/v1"+path),
                http_check(check, metadata=name=="api_evidence_metadata"),http=True)
        except RuntimeError as exc:
            raise RuntimeError(f"API benchmark failed: {name}, population={totals['incidents']}") from exc
    paired=compare_pages(engine,meter,client,repos,totals,summarize,check_public_response,require)
    details=compare_detail(engine,meter,client,repos,incident,summarize,check_public_response,require)
    require(_snapshot(engine)==before,"Read benchmark modified database rows")
    return rows,paired,details


def run():
    engine=guarded_engine()
    meter=None
    try:
        with engine.connect() as conn:
            require(conn.execute(text("SELECT current_database(), current_user")).one()
                    ==("capstone_ci_ephemeral","capstone_ci"),"Wrong server database identity")
            pg_version=conn.execute(text("SHOW server_version")).scalar_one()
        require(not inspect(engine).get_table_names(schema="public"),
                "Benchmark requires empty dedicated schema")
        metadata.create_all(engine)
        repos=ApiRepositories(PostgresEventRepository(engine),PostgresDetectionRepository(engine),
                               PostgresIncidentRepository(engine),PostgresAttackPathRepository(engine),engine)
        meter=Meter(engine)
        tiers=[]
        previous=0
        with TestClient(create_app(repositories=repos)) as client:
            for target in SIZES:
                writes,verifies=[],[]
                before=_snapshot(engine)
                expected={t.name:0 for t in metadata.sorted_tables}
                for n in range(previous+1,target+1):
                    case,inputs,last=fixture_inputs(n)
                    try:
                        result,sample=meter.once(lambda:insert_mapping_storage(engine,**inputs))
                        require(result["status"]=="committed" and result["database_written"]
                                and result["mapping_evidence_replayed"],"Insert failed")
                        writes.append(sample)
                        result,sample=meter.once(lambda:verify_mapping_storage(engine,**inputs))
                        require(result["status"]=="readback_verified" and not result["database_written"]
                                and result["incident_path_binding_verified"],"Readback failed")
                        verifies.append(sample)
                        inc=last["unpersisted_storage_handoff"]["incident"]
                        delta=dict(events=8,detections=4,incidents=1,
                                   detection_events=sum(len(d["event_ids"]) for d in last["detections"]),
                                   incident_events=7,incident_detections=4,correlation_reasons=3,
                                   correlation_reason_events=sum(len(r["event_ids"]) for r in inc["correlation_reasons"]),
                                   incident_attack_paths=1,scenario_b_reason_bindings=1)
                        for k,v in delta.items():
                            expected[k]+=v
                    finally:
                        case.doCleanups()
                after=_snapshot(engine)
                require(all(not (rows-after[k]) for k,rows in before.items()),
                        "Existing rows changed")
                require({k:sum(after[k].values())-sum(before[k].values()) for k in after}==expected,
                        "Unexpected ten-table insert delta")
                totals=_counts(engine)
                require((totals["events"],totals["detections"],totals["incidents"])==
                        (8*target,4*target,target),"Unexpected benchmark population")
                reads,paired,details=read_stage(engine,meter,client,repos,last,totals)
                tiers.append(dict(incident_count=target,table_counts=totals,
                                  write_population_from=previous,write_population_to=target,
                                  mapping_insert=summarize(writes),mapping_readback=summarize(verifies),
                                  read_operations=reads,paired_pages=paired,paired_details=details))
                previous=target
        return dict(schema_version="1.0",dataset_kind="synthetic",database_written=True,
                    disposable_ci_only=True,real_lab_measured=False,api_transport="in_process_ASGI_TestClient",
                    sql_count_scope="SQLAlchemy_before_cursor_execute",
                    read_repeats=READ_REPEATS,warmups_per_read=WARMUPS,
                    environment=dict(python=platform.python_version(),os=platform.system(),
                                     machine=platform.machine(),logical_cpu_count=os.cpu_count(),
                                     postgres=pg_version),tiers=tiers)
    finally:
        if meter is not None:
            meter.close()
        engine.dispose()


if __name__=="__main__":
    print("PERF_DB_API="+json.dumps(run(),sort_keys=True,allow_nan=False))
