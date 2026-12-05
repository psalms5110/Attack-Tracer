"""Paired detail/Timeline/Path checks on the existing disposable CI DB.

Legacy detail is frozen #157; Timeline legacy adapter uses per-ID full Event
lookup. Both paths share the current response model and route sorting.
"""
from fastapi.testclient import TestClient
from app.api.dependencies import ApiRepositories
from app.main import create_app
from reference_ci_incident_detail import LegacyIncidentDetail


class LegacyTimelineEvents:
    def __init__(self, repo):
        self.repo = repo

    def get_timeline_events(self, ids):
        return {eid: row for eid in ids if (row := self.repo.get_by_id(eid)) is not None}


def compare_detail(engine, meter, client, repos, incident, summarize, check_public_response, require):
    old = LegacyIncidentDetail(engine)
    iid = incident["incident_id"]
    require(old.get_by_id(iid) == repos.incidents.get_by_id(iid),
            "Incident detail differs from frozen reference")
    events = incident["event_ids"]
    expected_events = {}
    for eid in events:
        row = repos.events.get_by_id(eid)
        require(row is not None, "Fixture Event missing")
        expected_events[eid] = {key: row[key] for key in
                                ("event_id","timestamp","event_action","event_category")}
    require(repos.events.get_timeline_events(events) == expected_events,
            "Timeline projection differs from old full Event lookup")

    # Exercise actual chunk boundary without inserting extra rows or
    # weakening referential integrity. Missing IDs remain absent.
    probe = events[:1] + [f"ci-perf-missing-{i:04d}" for i in range(1000)]
    actual, sample = meter.once(lambda: repos.events.get_timeline_events(probe))
    require(actual == {events[0]: expected_events[events[0]]}
            and sample["sql_cursor_executions"] == 2, "Timeline chunk boundary failed")
    actual, sample = meter.once(lambda: repos.events.get_timeline_events([]))
    require(actual == {} and sample["sql_cursor_executions"] == 0, "Empty Timeline read failed")

    legacy = ApiRepositories(LegacyTimelineEvents(repos.events),repos.detections,
                             old,repos.attack_paths,engine)
    r = len(incident["correlation_reasons"])
    e = len(events)
    q_old = 4 + r
    q_new = 4 + (r + 999)//1000
    results = {}
    with TestClient(create_app(repositories=legacy)) as reference:
        for name,suffix,before_q,after_q in (
                ("incident_detail","",q_old,q_new),
                ("timeline","/timeline",q_old+e,q_new+(e+999)//1000),
                ("attack_path","/attack-path",q_old+1,q_new+1)):
            path = "/api/v1/incidents/" + iid + suffix
            expected = reference.get(path)
            require(expected.status_code==200 and expected.headers.get("cache-control")=="no-store",
                    "Reference detail failed")
            check_public_response(expected.json())
            def check(response):
                require(response.status_code==200 and response.content==expected.content
                        and response.headers.get("cache-control")=="no-store",
                        "Optimized detail HTTP response differs")
            check(client.get(path))
            calls = {"reference":lambda:reference.get(path),"batch":lambda:client.get(path)}
            samples = {name:[] for name in calls}
            for i in range(20):
                for method in (("reference","batch") if i%2==0 else ("batch","reference")):
                    actual,sample = meter.once(calls[method])
                    check(actual)
                    samples[method].append(sample)
            require(all(s["sql_cursor_executions"]==before_q for s in samples["reference"])
                    and all(s["sql_cursor_executions"]==after_q for s in samples["batch"]),
                    "Unexpected detail SQL cursor count")
            results[name] = dict(response_bytes=len(expected.content),
                                 reference=summarize(samples["reference"],read=True),
                                 batch=summarize(samples["batch"],read=True))
        # Missing Incident has the same handled error, not an empty success.
        for suffix in ("","/timeline","/attack-path"):
            path="/api/v1/incidents/ci-perf-missing-incident"+suffix
            a,b=reference.get(path),client.get(path)
            require(a.status_code==b.status_code==404 and a.content==b.content
                    and b.headers.get("cache-control")=="no-store","Missing Incident contract changed")
    return results
