"""Exact differential check of indexed Recon-Web eligibility and ambiguity."""
from copy import deepcopy
import random
import unittest

from detection_engine.recon import detect_det001
from detection_engine.rules import detect_det002
from detection_engine.recon_web import correlate_recon_web
from reference_recon_web import reference_correlate_recon_web
from test_incident_integration import BASE, flow, stamp, web


def fixture(recon, requests):
    """Each recon: (end seconds, endpoint group); each web: (seconds, group, source)."""
    events = []
    for g, (t, endpoint) in enumerate(recon):
        for j in range(4):
            i = g*4+j+1
            e = flow(i, 8000+j, src=f"192.0.2.{endpoint}")
            eid = f"corr_flow_{i:06d}"
            e.update(event_id=eid, timestamp=stamp(t),
                     raw_ref={"source_id":f"synthetic-recon-{g}", "record_locator":eid})
            events.append(e)
    webs = [web(f"corr_web_{i:06d}", source, t, src=f"192.0.2.{endpoint}")
            for i,(t,endpoint,source) in enumerate(requests)]
    events += webs
    detections = detect_det001(events, detected_at=BASE)
    detections.extend(detect_det002(e, detected_at=BASE) for e in webs)
    manifest = dict(schema_version="0.1.0",run_id="corr-diff",verification_ref="synthetic-only",
                    event_ids=[e["event_id"] for e in events],
                    identity_mapping_checked=True,clock_alignment_checked=True)
    return events,detections,manifest


def partitioned_fixture(size):
    """128 distinct source endpoints, none equal to the fixed destination .20."""
    if type(size) is not int or not 1 <= size <= 128:
        raise ValueError("invalid partitioned fixture size")
    return fixture([(0, i+100) for i in range(size)],
                   [(1, i+100, "suricata") for i in range(size)])


class ReconWebIndexTests(unittest.TestCase):
    def compare(self, data, window=1800):
        events, detections, manifest = data
        before = deepcopy(data)
        expected = reference_correlate_recon_web(events,detections,verified_run=manifest,window_seconds=window)
        actual = correlate_recon_web(events,detections,verified_run=manifest,window_seconds=window)
        self.assertEqual(expected,actual)
        self.assertEqual(before,data)
        self.assertEqual(actual,correlate_recon_web(list(reversed(events)),list(reversed(detections)),
                                                  verified_run=manifest,window_seconds=window))
        return actual

    def test_unique_ties_and_both_sides_compete(self):
        self.assertEqual(len(self.compare(fixture([(0,10)],[(0,10,"suricata")]))),1)
        self.assertEqual(self.compare(fixture([(0,10)],[(1,10,"suricata"),(1,10,"suricata")])),[])
        self.assertEqual(self.compare(fixture([(0,10),(1,10)],[(2,10,"suricata")])),[])
        self.assertEqual(len(self.compare(fixture([(0,10),(0,11)],
                                                  [(1,10,"suricata"),(1,11,"suricata")]))),2)

    def test_ambiguous_recon_contributes_to_web_degree(self):
        # R0 can match W0 and W1; R1 only W1. W1 remains ambiguous even
        # though R0 itself cannot be emitted. Do not count singletons only.
        data = fixture([(0,10),(5,10)],[(1,10,"suricata"),(6,10,"suricata")])
        self.assertEqual(self.compare(data,window=10),[])

    def test_fractional_boundary_and_nginx(self):
        for t,window,expected in ((1,1,1),(1.000001,1,0),(0.000001,0.0000009,0),
                                   (0.000001,0.000001,1),(-0.000001,1,0)):
            self.assertEqual(len(self.compare(fixture([(0,10)],[(t,10,"suricata")]),window)),expected)
        self.assertEqual(len(self.compare(fixture([(0,10)],[(1,10,"suricata"),(1,10,"nginx")]))),1)

    def test_randomized_differential(self):
        rng=random.Random(152153)
        for trial in range(300):
            times=[0,1,1.000001,5,60,60.000001,1800,1801]
            r=[(rng.choice(times),rng.randrange(10,14)) for _ in range(rng.randint(1,9))]
            w=[(rng.choice(times),rng.randrange(10,14),rng.choice(["suricata","suricata","nginx"]))
               for _ in range(rng.randint(0,12))]
            events,dets,manifest=fixture(r,w)
            rng.shuffle(events)
            rng.shuffle(dets)
            if rng.randrange(3)==0:
                # Unapproved detections are skipped as in the reference.
                manifest["event_ids"] = manifest["event_ids"][:-1]
            with self.subTest(trial=trial):
                self.compare((events,dets,manifest),rng.choice([0.0000009,1,5,60,1800,3600]))

    def test_partitioned_benchmark_sizes(self):
        # Includes the old failing size 16 and the actual benchmark maximum.
        for size in (1, 16, 64, 128):
            with self.subTest(size=size):
                events, dets, manifest = partitioned_fixture(size)
                self.assertTrue(all(e["src_ip"] != e["dst_ip"] for e in events))
                self.assertEqual(sum(d["rule_id"] == "DET-001" for d in dets), size)
                self.assertEqual(sum(d["rule_id"] == "DET-002" for d in dets), size)
                self.assertEqual(len(self.compare((events, dets, manifest))), size)

    def test_invalid_input_before_indexing(self):
        events,dets,manifest=fixture([(0,10)],[(1,11,"suricata")])
        dets[-1]["severity"]="critical"
        for fn in (reference_correlate_recon_web,correlate_recon_web):
            with self.assertRaises(ValueError):
                fn(events,dets,verified_run=manifest)


if __name__=="__main__":
    unittest.main()
