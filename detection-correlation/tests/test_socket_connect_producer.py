"""Synthetic kernel connect transport and fixed probe contracts."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from detection_engine import socket_connect_producer as p
from test_process_identity import S, STATE, raw
from test_witness_foundations import lines

ROWS = [(5000, "SOCKET", 3, 2, 1, 6), (5100, "COOKIE", 3, 81, 0),
        (5300, "CONNECT", 3, 81, 0, 0, 2, 6, "127.0.0.1", 45000, "127.0.0.1", 45001),
        (5400, "CLOSE", 3, 0)]
LOCAL = ("127.0.0.1", 45001)
PEER = ("127.0.0.1", 45000)


def output():
    a, b, c, d = lines(ROWS, "kernel").splitlines()
    fields = c.split(b"\t")
    k = b"K1\tTCP4\t5200\t42\t42\t3\t0\t81\t2\t6\t127.0.0.1\t45000\t127.0.0.1\t45001"
    x = b"\t".join([b"X1", b"CONNECT", *fields[2:12], b"3", b"0"])
    return raw() + b"\n".join((a, b, k, x, d)) + b"\n"


def decode(data, **kw):
    args = dict(expected_scope=S, start_ns=1000, end_ns=10000,
                clk_tck=STATE.clk_tck, server_endpoint=LOCAL, peer_endpoint=PEER)
    args.update(kw)
    return p._decode(data, **args)


class KernelConnectTests(unittest.TestCase):
    def test_fixed_probe_contract(self):
        for term in ("fexit:tcp_v4_connect", "sys_enter_connect", "sys_exit_connect",
                     "skc_cookie.counter", "skc_rcv_saddr", "skc_dport", "pid == cpid"):
            self.assertIn(term, p.PROBE)
        self.assertIn("127.0.0.1", p._CHILD)
        self.assertNotIn("send", p._CHILD)
        with p._command(45001) as cmd:
            self.assertEqual(cmd[0], "/usr/bin/bpftrace")
            self.assertIn("-k", cmd)
            self.assertNotIn("--unsafe", cmd)
            child = Path(cmd[-1].split()[3])
            self.assertIn("sys.argv[1:] = ['45001']", child.read_text())
            self.assertTrue(child.read_text().endswith(p._CHILD))
        self.assertFalse(child.exists())
        self.assertEqual(p.PROBE.count("@fd = (int64)args.fd;"), 3)
        self.assertEqual(p.PROBE.count("(int64)args.fd == @socketfd"), 2)
        self.assertNotIn("@fd = args.fd;", p.PROBE)

    def test_fixed_socket_and_connect_scope(self):
        self.assertIn(
            "args.family == 2 &&\n"
            " args.protocol == 6 &&\n"
            " (args.type == 1 || args.type == 524289)/",
            p.PROBE,
        )
        self.assertIn(
            "@socketfd >= 0 &&\n"
            " (int64)args.fd == @socketfd/",
            p.PROBE,
        )
        self.assertNotIn(
            "sys_enter_connect /pid == cpid/",
            p.PROBE,
        )

    def test_cookie_pointer_guards(self):
        self.assertIn(
            "if (args.optval) {\n"
            "        if (args.optlen) {\n"
            "            @pending = 2;",
            p.PROBE,
        )

    def test_join_and_transport(self):
        for trailer in (b"", b"\n\n"):
            data = output()+trailer
            result = decode(data)
            self.assertEqual(result.transport_stdout, data)
            self.assertEqual(result.transport_sha256, hashlib.sha256(data).hexdigest())
            self.assertEqual(result.kernel_return_observation_ns, 5200)
            self.assertEqual(result.replay.operations[2].monotonic_ns, 5300)
            self.assertEqual(result.replay.operations[2].cookie, 81)
            self.assertTrue(result.peer_tuple_matched)
            self.assertFalse(result.independent_child_match_verified)
            self.assertFalse(result.socket_ownership_verified)
            self.assertFalse(result.capture_completeness_verified)

    def test_invalid_framing_and_kernel_evidence(self):
        data = output()
        for bad in (b"", data[:-1], data+b"\n", data+b"REJECT\n", data+data,
                    data.replace(b"K1\tTCP4\t5200", b"K1\tTCP4\t5300"),
                    data.replace(b"5200\t42\t42\t3", b"5200\t43\t42\t3"),
                    data.replace(b"5200\t42\t42\t3", b"5200\t42\t42\t4"),
                    data.replace(b"\t3\t0\t81\t2\t6\t", b"\t3\t1\t81\t2\t6\t"),
                    data.replace(b"\t3\t0\t81\t2\t6\t", b"\t3\t0\t82\t2\t6\t"),
                    data.replace(b"\t3\t0\t81\t2\t6\t", b"\t3\t0\t81\t2\t17\t"),
                    data.replace(b"127.0.0.1\t45000", b"127.0.0.1\t45002")):
            with self.subTest(size=len(bad)), self.assertRaises(p.ProducerError):
                decode(bad)

    def test_independent_tuple_mismatch(self):
        with self.assertRaises(p.ProducerError):
            decode(output(), peer_endpoint=("127.0.0.1", 45002))

    def test_fixed_run_and_cleanup(self):
        proc = MagicMock()
        proc.wait.return_value = 0
        with (patch.object(p.subprocess, "Popen", return_value=proc) as launch,
              patch.object(p, "_read_output", return_value=output()),
              patch.object(p, "_remaining", return_value=1),
              patch.object(p, "_abort") as abort):
            self.assertEqual(p._run_fixed(100, 45001), output())
        cmd, = launch.call_args.args
        self.assertEqual(cmd[:-1], ("/usr/bin/bpftrace", "-q", "-k", "-B", "line",
                                    "-e", p.PROBE, "-c"))
        self.assertFalse(Path(cmd[-1].split()[3]).exists())
        self.assertFalse(launch.call_args.kwargs["shell"])
        self.assertTrue(launch.call_args.kwargs["start_new_session"])
        abort.assert_not_called()
        proc.stdout.close.assert_called_once()
        proc.stderr.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
