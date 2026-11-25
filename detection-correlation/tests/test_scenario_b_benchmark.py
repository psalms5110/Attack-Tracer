"""Small real-operation benchmark smoke and contract checks; no timing SLA."""
import contextlib
import io
import json
import unittest

from benchmark_scenario_b import benchmark, dataset, main


class ScenarioBBenchmarkTests(unittest.TestCase):
    def test_dataset_unique_and_deterministic(self):
        events, review = dataset(12)
        self.assertEqual((events, review), dataset(12))
        self.assertEqual(len({e["event_id"] for e in events}), 12)
        self.assertEqual(len({(e["raw_ref"]["source_id"], e["raw_ref"]["record_locator"])
                              for e in events}), 12)
        self.assertEqual(set(review["verified_run"]["event_ids"]), {e["event_id"] for e in events})

    def test_measured_operations_and_separate_memory_sample(self):
        result = benchmark([8], repeats=1, warmups=0, memory=True)
        self.assertEqual(result["dataset_kind"], "synthetic")
        self.assertFalse(result["database_written"])
        self.assertFalse(result["real_lab_measured"])
        row, = result["results"]
        self.assertEqual(row["incident_event_count"], 8)
        self.assertEqual(len(row["stages"]), 6)
        for stage in row["stages"].values():
            self.assertEqual(len(stage["samples_ns"]), 1)
            self.assertGreater(stage["median_ns"], 0)
            self.assertGreater(stage["input_events_per_second"], 0)
            self.assertGreater(stage["python_traced_peak_bytes"], 0)
        for private in ("PRIVATE-", "192.0.2.", "web_s", "sha256", "synthetic-private"):
            self.assertNotIn(private, json.dumps(result))

    def test_bounds_and_cli(self):
        for sizes in ([7], [10001], [8, 8], [], [True]):
            with self.assertRaises(ValueError):
                benchmark(sizes)
        with self.assertRaises(ValueError):
            benchmark([8], repeats=0)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(main(["--sizes", "12", "--repeats", "1", "--warmups", "0"]), 0)
            self.assertEqual(main(["--sizes", "10001"]), 2)
        result = json.loads(out.getvalue())
        self.assertEqual(result["results"][0]["noise_count"], 4)
        self.assertTrue(all(s["python_traced_peak_bytes"] is None
                            for s in result["results"][0]["stages"].values()))


if __name__ == "__main__":
    unittest.main()
