"""Offline fixed S1 source and replay tests; no actual bpftrace or network."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from detection_engine import socket_observation_producer as p
from test_process_identity import S, raw, STATE
from test_witness_foundations import lines, OP_ROWS, clock, ref


def output():
    rows = [*OP_ROWS[:5], *OP_ROWS[7:], (6700, "CLOSE", 4, 0)]
    return raw() + lines(rows, "kernel")


def decode(data):
    return p._decode(data, expected_scope=S, start_ns=1000, end_ns=10000,
                     clk_tck=STATE.clk_tck)


class KernelFdProducerTests(unittest.TestCase):
    def test_fixed_source(self):
        with p._command() as cmd:
            self.assertEqual(cmd[0], "/usr/bin/bpftrace")
            self.assertIn("-k", cmd)
            self.assertNotIn("--unsafe", cmd)
            self.assertEqual(cmd[-1].split()[:3], ["/usr/bin/python3", "-I", "-B"])
            child = Path(cmd[-1].split()[3])
            self.assertTrue(child.read_text().endswith(p._CHILD))
        self.assertFalse(child.exists())
        for op in ("socket", "getsockopt", "fcntl", "close"):
            self.assertIn("sys_enter_" + op, p.PROBE)
            self.assertIn("sys_exit_" + op, p.PROBE)
        self.assertIn("pid == cpid", p.PROBE)
        self.assertIn("uptr((uint64 *)@optval)", p.PROBE)
        self.assertNotIn("sys_enter_connect", p.PROBE)
        self.assertNotIn(".connect(", p._CHILD)
        self.assertIn("clear(@phase)", p.PROBE)
        self.assertEqual(p.PROBE.count("@fd = (int64)args.fd;"), 3)
        self.assertNotIn("@fd = args.fd;", p.PROBE)
        for name in ("first", "duplicate", "second"):
            self.assertIn("(int64)args.fd == @" + name, p.PROBE)

    def test_replay_and_trailer(self):
        for trailer in (b"", b"\n\n"):
            data = output()+trailer
            result = decode(data)
            self.assertEqual(result.operation_count, 9)
            self.assertTrue(result.fd_reused)
            self.assertEqual(result.transport_stdout, data)
            self.assertEqual(result.transport_sha256, hashlib.sha256(data).hexdigest())
            self.assertFalse(result.independent_child_match_verified)
            self.assertFalse(result.socket_ownership_verified)
            self.assertFalse(result.capture_completeness_verified)

    def test_reject_bad_transport_identity_and_ops(self):
        data = output()
        for bad in (b"", data[:-1], data+b"\n", data+b"REJECT\n",
                    data+b"\n\n\n", data.replace(b"S1\t", b"U1\t", 1),
                    data.replace(b"\t42\t42\t", b"\t43\t42\t", 1),
                    data.replace(b"\t82\t0\n", b"\t81\t0\n"),
                    data.replace(b"\t6700\t", b"\t6500\t"),
                    data+data, b"x"*8193):
            with self.subTest(size=len(bad)), self.assertRaises(p.ProducerError):
                decode(bad)

    def test_fixed_run_and_cleanup(self):
        proc = MagicMock()
        proc.wait.return_value = 0
        with (patch.object(p.subprocess, "Popen", return_value=proc) as launch,
              patch.object(p, "_read_output", return_value=output()),
              patch.object(p, "_remaining", return_value=1),
              patch.object(p, "_abort") as abort):
            self.assertEqual(p._run_fixed(100), output())
        cmd, = launch.call_args.args
        self.assertEqual(cmd[:-1], ("/usr/bin/bpftrace", "-q", "-k", "-B", "line",
                                    "-e", p.PROBE, "-c"))
        self.assertFalse(Path(cmd[-1].split()[3]).exists())
        self.assertFalse(launch.call_args.kwargs["shell"])
        self.assertTrue(launch.call_args.kwargs["start_new_session"])
        abort.assert_not_called()
        proc.stdout.close.assert_called_once()
        proc.stderr.close.assert_called_once()

    def test_diagnostics_and_bound_rejected(self):
        for stream, data in (("stderr", b"warning"), ("stdout", b"x"*8193)):
            proc = MagicMock()
            sel = MagicMock()
            sel.__enter__.return_value = sel
            sel.get_map.return_value = {1:1}
            sel.select.return_value = [(MagicMock(data=stream), 1)]
            with (patch.object(p.selectors, "DefaultSelector", return_value=sel),
                  patch.object(p.os, "read", return_value=data),
                  patch.object(p, "_remaining", return_value=1),
                  self.assertRaises(p.ProducerError)):
                p._read_output(proc, 100)


if __name__ == "__main__":
    unittest.main()
