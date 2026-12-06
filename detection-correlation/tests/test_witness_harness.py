"""Synthetic frame/contract and pipe supervision tests; no live network."""
import sys
import subprocess
import time
import unittest
from unittest.mock import patch

from detection_engine import witness_harness as h
from test_witness_foundations import ref, lines, OP_ROWS
from test_process_identity import S


def smoke_rows():
    return [*OP_ROWS[:5], *OP_ROWS[7:], (6700, "CLOSE", 4, 0)]


def frame():
    # The established synthetic workload, without its CONNECT row.
    return h._frame(ref().raw, lines(smoke_rows(), source="user"))


def decode(data=None, **kw):
    args = dict(expected_scope=S, pid=42, parent_pid=7, euid=1000,
                start_ns=1000, end_ns=10000)
    args.update(kw)
    return h._decode(frame() if data is None else data, **args)


class HarnessTests(unittest.TestCase):
    def test_roundtrip(self):
        result = decode()
        self.assertEqual(result.operation_count, 9)
        self.assertTrue(result.fd_reused)
        self.assertEqual(result.child, ref())
        self.assertFalse(result.kernel_witness_verified)
        self.assertFalse(result.capture_completeness_verified)
        self.assertFalse(result.database_written)
        self.assertNotIn("U1", repr(result))

    def test_framing(self):
        for data in (b"", frame()[:-1], frame()+b"x", b"x"+frame()[1:]):
            with self.subTest(data_length=len(data)), self.assertRaises(h.HarnessError):
                decode(data)

    def test_identity_and_time(self):
        for kwargs in (dict(pid=43), dict(parent_pid=8), dict(euid=0),
                       dict(start_ns=3500), dict(end_ns=6500)):
            with self.subTest(kwargs=kwargs), self.assertRaises(h.HarnessError):
                decode(**kwargs)

    def test_operation_contract(self):
        rows = smoke_rows()
        for changed in (
            lines(rows, source="kernel"),
            lines(OP_ROWS, source="user"),
            lines(rows, source="user").replace(b"\t82\t0\n", b"\t81\t0\n"),
            lines(rows, source="user").replace(b"\t42\t42\t", b"\t43\t42\t", 1),
            lines(rows, source="user").replace(b"\t5100\t", b"\t5000\t"),
            lines(rows, source="user").replace(b"\t3\t4\n", b"\t3\t3\n"),
        ):
            with self.assertRaises(h.HarnessError):
                decode(h._frame(ref().raw, changed))

    @unittest.skipUnless(sys.platform == "linux", "Linux pipe selector")
    def test_pipe_bounds_and_child_exit(self):
        for script, ok in (("import sys;sys.stdout.buffer.write(b'ok')", True),
                           ("raise SystemExit(2)", False),
                           ("import sys;sys.stdout.buffer.write(b'x'*70000)", False),
                           ("import time;time.sleep(5)", False)):
            with subprocess.Popen([sys.executable, "-I", "-c", script],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
                try:
                    if ok:
                        self.assertEqual(h._read_child(proc, time.monotonic()+3), b"ok")
                    else:
                        with self.assertRaises(h.HarnessError):
                            h._read_child(proc, time.monotonic()+0.5)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    proc.wait()

    def test_no_implicit_cli_approval(self):
        with patch.object(sys, "argv", ["witness_harness"]), \
                patch.object(h, "run_local_fd_smoke") as run, \
                patch.object(h.sys, "stderr"):
            with self.assertRaises(SystemExit):
                h.main()
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
