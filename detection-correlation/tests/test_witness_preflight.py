"""Offline fixture checks for read-only, aggregate-only host inventory."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
import io

from detection_engine.witness_preflight import inspect_host, _start_ticks, _read, main, TRACEPOINTS


class WitnessPreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.proc = self.root / "proc"
        self.sys = self.root / "sys"

    def write(self, root, name, text):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def inspect(self):
        return inspect_host(proc=self.proc, sys_root=self.sys,
                            which=lambda n: "/private/tool/path" if n == "ss" else None,
                            euid=lambda: 1000, monotonic=iter((1, 2)).__next__)

    def test_inventory_not_readiness_or_private_values(self):
        boot = "00000000-0000-4000-8000-000000000001"
        self.write(self.proc, "sys/kernel/random/boot_id", boot+"\n")
        self.write(self.proc, "self/stat", "123 (private ) name) S "+"0 "*18+"777\n")
        self.write(self.proc, "self/ns/pid", "private namespace")
        self.write(self.proc, "self/ns/net", "private namespace")
        self.write(self.proc, "self/status", "Name:\tprivate\nCapEff:\t0000004000001000\n")
        self.write(self.sys, "kernel/btf/vmlinux", "private BTF")
        self.write(self.proc, "net/nf_conntrack", "private tuples")
        self.write(self.sys, "kernel/tracing/events/sched/sched_process_fork/format",
                   "name: sched_process_fork\nformat:\nprivate format")
        report = self.inspect()
        self.assertEqual(report["proc"]["boot_id_status"], "valid")
        self.assertEqual(report["proc"]["self_start_ticks_status"], "valid")
        self.assertEqual(report["proc"]["self_pid_namespace_status"], "available")
        self.assertTrue(report["proc"]["effective_capabilities"]["net_admin"])
        self.assertTrue(report["proc"]["effective_capabilities"]["perfmon"])
        self.assertTrue(report["tools_on_path"]["ss"])
        self.assertFalse(report["tools_on_path"]["conntrack"])
        self.assertEqual(report["tracepoint_format_access"]["tracefs"]["sched.sched_process_fork"], "readable")
        self.assertEqual(report["kernel_btf_status"], "present")
        self.assertFalse(report["collector_ready"])
        self.assertFalse(report["operation_time_capture_tested"])
        for secret in (boot, "private", "777", str(self.root)):
            self.assertNotIn(secret, json.dumps(report))

    def test_absence_is_not_kernel_support_verdict(self):
        report = self.inspect()
        self.assertEqual(report["proc"]["boot_id_status"], "not_found")
        self.assertIsNone(report["proc"]["effective_capabilities"])
        self.assertEqual(report["conntrack_proc_table_status"], "not_found")
        self.assertTrue(all(v == "not_found" for v in report["tracepoint_format_access"]["tracefs"].values()))
        self.assertEqual(len(report["tracepoint_format_access"]["tracefs"]), len(TRACEPOINTS))
        self.assertFalse(report["collector_ready"])

    def test_start_ticks_and_malformed_data(self):
        self.assertEqual(_start_ticks("12 (x y) z) S "+"0 "*18+"1234"), 1234)
        for value in ("12 x", "12 (x) S 0", "12 (x) S "+"0 "*18+"-1"):
            with self.assertRaises(ValueError):
                _start_ticks(value)
        self.write(self.proc, "sys/kernel/random/boot_id", "not-uuid")
        self.write(self.proc, "self/stat", "bad")
        self.write(self.proc, "self/status", "CapEff: nope")
        report = self.inspect()
        self.assertEqual(report["proc"]["boot_id_status"], "invalid")
        self.assertEqual(report["proc"]["self_start_ticks_status"], "invalid")
        self.assertEqual(report["proc"]["effective_capabilities_status"], "invalid")

    def test_permission_and_bounded_read(self):
        path = self.root / "data"
        path.write_text("long")
        self.assertEqual(_read(path, 2), ("oversized", None))
        with patch.object(Path, "open", side_effect=PermissionError):
            self.assertEqual(_read(path), ("permission_denied", None))

    def test_root_cli_refuses(self):
        with patch("sys.platform", "linux"), patch("os.geteuid", return_value=0):
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                self.assertEqual(main(), 2)
                self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
