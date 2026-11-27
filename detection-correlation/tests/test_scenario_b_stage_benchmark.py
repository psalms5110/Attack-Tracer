"""Stage workload regression, not latency assertions."""
import contextlib
import io
import json
import unittest

from benchmark_scenario_b_stages import benchmark, flow_workload, correlation_workload, main


class StageBenchmarkTests(unittest.TestCase):
    def test_workloads_deterministic_unique(self):
        for kind in ("dense_single_port","dense_four_ports","isolated_groups"):
            rows = flow_workload(9, kind)
            self.assertEqual(rows, flow_workload(9, kind))
            self.assertEqual(len({r["event_id"] for r in rows}), 9)
            self.assertEqual(len({(r["raw_ref"]["source_id"],r["raw_ref"]["record_locator"]) for r in rows}),9)
        self.assertEqual(correlation_workload(2), correlation_workload(2))

    def test_small_baseline_and_mapping(self):
        r = benchmark([8], [1,2], repeats=1, warmups=0, mapping=True)
        self.assertEqual([row["detection_count"] for row in r["recon"]], [0,2,0])
        self.assertEqual([row["emitted_count"] for row in r["recon_web"]], [1,0])
        self.assertEqual([row["eligible_pair_count"] for row in r["recon_web"]], [1,4])
        self.assertEqual([row["normalized_event_count"] for row in r["mapping"]], [8,9])
        self.assertEqual(len(r["complete_candidate"]["stages"]),6)
        self.assertFalse(r["database_written"])
        self.assertFalse(r["real_lab_measured"])
        for marker in ("192.0.2.", "PRIVATE-", "review_ref", "sha256", "socket_cookie"):
            self.assertNotIn(marker,json.dumps(r))

    def test_cli_and_bounds(self):
        for flow_sizes, pairs in (([3],[1]),([2049],[1]),([8,8],[1]),([8],[129]),([], [1])):
            with self.assertRaises(ValueError):
                benchmark(flow_sizes,pairs)
        with self.assertRaises(ValueError):
            benchmark([8],[1],repeats=6)
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(main(["--flow-sizes","8","--pair-sizes","1","--repeats","1","--warmups","0"]),0)
            self.assertEqual(main(["--flow-sizes","2049"]),2)
        self.assertTrue(out.getvalue().startswith("PERF_BASELINE="))


if __name__ == "__main__":
    unittest.main()
