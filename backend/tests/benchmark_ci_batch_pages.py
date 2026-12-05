"""Same-DB reference vs batch list measurement, using exact old page lookup.

Only called from the guarded disposable benchmark. No separate engine or writes.
Incident detail is frozen at #157; Detection detail remains unchanged.
"""
from sqlalchemy import asc, desc, func, select
from fastapi.testclient import TestClient
from app.api.dependencies import ApiRepositories
from app.main import create_app
from app.repositories.postgres import detections_table, incidents_table
from reference_ci_incident_detail import LegacyIncidentDetail


class LegacyPage:
    def __init__(self, engine, repo, table, timestamp, identity):
        self.engine, self.repo = engine, repo
        self.table, self.timestamp, self.identity = table, timestamp, identity

    def list_page(self, *, limit, offset):
        # Frozen #156 list SQL and per-ID detail lookup. The current route
        # applies the same sanitizer/response model to both implementations.
        with self.engine.connect() as connection:
            total = connection.execute(select(func.count()).select_from(self.table)).scalar_one()
            ids = connection.execute(
                select(self.identity).order_by(desc(self.timestamp), asc(self.identity))
                .limit(limit).offset(offset)
            ).scalars().all()
        return [self.repo.get_by_id(identity) for identity in ids], total


def compare_pages(engine, meter, client, repos, totals, summarize, check_public_response, require):
    legacy = ApiRepositories(repos.events,
        LegacyPage(engine,repos.detections,detections_table,
                   detections_table.c.detected_at,detections_table.c.detection_id),
        LegacyPage(engine,LegacyIncidentDetail(engine),incidents_table,
                   incidents_table.c.start_time,incidents_table.c.incident_id),
        repos.attack_paths,engine)
    results = {}
    with TestClient(create_app(repositories=legacy)) as reference:
        for resource,repo,old,id_field in (
            ("detections",repos.detections,legacy.detections,"detection_id"),
            ("incidents",repos.incidents,legacy.incidents,"incident_id"),
        ):
            total=totals[resource]
            for limit,offset in ((1,0),(20,0),(100,0),(7,3),(20,total)):
                key=f"{resource}_limit{limit}_offset{offset}"
                original=old.list_page(limit=limit,offset=offset)
                actual=repo.list_page(limit=limit,offset=offset)
                require(actual==original,"Batch repository page differs from reference")
                p=min(limit,max(0,total-offset))
                require(actual[1]==total and len(actual[0])==p
                        and len({row[id_field] for row in actual[0]})==p,
                        "Unexpected batch page")
                path=f"/api/v1/{resource}?limit={limit}&offset={offset}"
                expected=reference.get(path)
                require(expected.status_code==200 and expected.headers.get("cache-control")=="no-store",
                        "Reference page failed")
                check_public_response(expected.json())
                def check(response):
                    require(response.status_code==200 and response.content==expected.content
                            and response.headers.get("cache-control")=="no-store",
                            "Batch HTTP response differs from reference")
                check(client.get(path))
                samples={"reference":[],"batch":[]}
                calls={"reference":lambda:reference.get(path),"batch":lambda:client.get(path)}
                # 20 samples for main page sizes; one explicit measured
                # regression for boundary/offset/empty cases.
                repeats=20 if limit in (20,100) and offset==0 else 1
                for i in range(repeats):
                    for name in (("reference","batch") if i%2==0 else ("batch","reference")):
                        response,sample=meter.once(calls[name])
                        check(response)
                        samples[name].append(sample)
                old_count=2+2*p if resource=="detections" else 2+sum(
                    4+len(row["correlation_reasons"]) for row in original[0])
                reason_count=sum(len(row.get("correlation_reasons",[])) for row in actual[0])
                new_count=2 if not p else (3 if resource=="detections" else 5+(reason_count+999)//1000)
                require(all(s["sql_cursor_executions"]==old_count for s in samples["reference"])
                        and all(s["sql_cursor_executions"]==new_count for s in samples["batch"]),
                        "Unexpected SQL cursor execution count")
                results[key]=dict(returned=p,response_bytes=len(expected.content),
                    reference=summarize(samples["reference"],read=repeats==20),
                    batch=summarize(samples["batch"],read=repeats==20))
    return results
