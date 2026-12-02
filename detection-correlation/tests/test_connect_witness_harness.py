"""Synthetic user connect frame, workload and supervision contracts."""
import struct
import sys
import unittest
from dataclasses import replace
from unittest.mock import MagicMock, patch

from detection_engine import connect_witness_harness as h
from detection_engine import process_identity as pi
from detection_engine import socket_identity_replay as sr
from test_process_identity import S, STATE, capture
from test_witness_foundations import ref, clock, lines

ROWS = [(5000, "SOCKET", 3, 2, 1, 6),
        (5100, "COOKIE", 3, 81, 0),
        (5200, "CONNECT", 3, 81, 0, 0, 2, 6, "127.0.0.1", 45000,
         "127.0.0.1", 45001),
        (5300, "CLOSE", 3, 0)]
LOCAL = ("127.0.0.1", 45001)
PEER = ("127.0.0.1", 45000)


def frame(rows=ROWS, source="user"):
    return h._frame(ref().raw, lines(rows, source))


def decode(data=None, **kw):
    args = dict(expected_scope=S, pid=42, parent_pid=7, euid=1000,
                start_ns=1000, end_ns=10000, server_endpoint=LOCAL, peer_endpoint=PEER)
    args.update(kw)
    return h._decode(frame() if data is None else data, **args)


class ConnectHarnessTests(unittest.TestCase):
    def test_roundtrip_and_existing_user_replay(self):
        r = decode()
        self.assertEqual(r.child, ref())
        self.assertTrue(r.peer_tuple_matched)
        self.assertEqual(r.operation_count, 4)
        self.assertFalse(r.kernel_witness_verified)
        self.assertFalse(r.capture_completeness_verified)
        self.assertFalse(r.database_written)
        self.assertNotIn("127.0.0.1", repr(r))
        replay = sr.replay_socket_operations(
            r.raw_operations, exec_capture=capture(), source="user",
            loss_state="none_reported", initial_tracked_fds_empty=True)
        self.assertEqual(replay.connect_indices, (2,))
        self.assertEqual(replay.open_fd_count, 0)
        self.assertEqual(replay.operations[2].socket_tuple, r.socket_tuple)

    def test_frame_and_identity_bounds(self):
        for raw in (b"", frame()[:-1], frame()+b"x", frame(source="kernel"),
                    frame(ROWS[:-1])):
            with self.subTest(size=len(raw)), self.assertRaises(h.HarnessError):
                decode(raw)
        for kwargs in (dict(pid=43), dict(parent_pid=8), dict(euid=0),
                       dict(start_ns=3500), dict(end_ns=5200)):
            with self.subTest(kwargs=kwargs), self.assertRaises(h.HarnessError):
                decode(**kwargs)

    def test_fd_cookie_endpoint_and_order_rejection(self):
        raw = lines(ROWS, "user")
        for changed in (raw.replace(b"\t81\t0\t2\t6\t", b"\t82\t0\t2\t6\t"),
                        raw.replace(b"\t3\t0\n", b"\t4\t0\n"),
                        raw.replace(b"\t5200\t", b"\t5100\t"),
                        raw.replace(b"127.0.0.1", b"192.0.2.1"),
                        raw.replace(b"\t81\t0\t2\t6\t", b"\t81\t1\t2\t6\t")):
            with self.assertRaises(h.HarnessError):
                decode(h._frame(ref().raw, changed))
        for kwargs in (dict(peer_endpoint=LOCAL), dict(server_endpoint=PEER),
                       dict(peer_endpoint=("0.0.0.0", 45000))):
            with self.assertRaises(h.HarnessError):
                decode(**kwargs)

    @unittest.skipUnless(sys.platform == "linux", "Linux blocking socket contract")
    def test_fixed_user_workload(self):
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.fileno.return_value = 3
        sock.getsockopt.return_value = struct.pack("=Q", 81)
        sock.getsockname.return_value = PEER
        sock.getpeername.return_value = LOCAL
        after = pi.SelfReference(STATE, clock(8000), clock(8100))
        with (patch.object(h, "read_self_reference", side_effect=[ref().reference, after]),
              patch.object(h.socket, "getdefaulttimeout", return_value=None),
              patch.object(h.socket, "socket", return_value=sock) as factory,
              patch.object(h.time, "monotonic_ns", side_effect=[5000, 5100, 5200, 5300])):
            result = h._capture_self_connect(expected_scope=S, port=LOCAL[1])
        self.assertEqual(result, frame())
        self.assertTrue(decode(result).peer_tuple_matched)
        factory.assert_called_once_with(h.socket.AF_INET, h.socket.SOCK_STREAM, h.socket.IPPROTO_TCP)
        sock.connect.assert_called_once_with(LOCAL)
        sock.close.assert_called_once()
        sock.send.assert_not_called()
        sock.sendall.assert_not_called()
        sock.recv.assert_not_called()

    def test_invalid_port_and_default_timeout(self):
        with patch.object(h.socket, "socket") as factory:
            for port in (0, 65536, True, "80"):
                with self.assertRaises(h.HarnessError):
                    h._capture_self_connect(expected_scope=S, port=port)
            with patch.object(h.socket, "getdefaulttimeout", return_value=1):
                with self.assertRaises(h.HarnessError):
                    h._capture_self_connect(expected_scope=S, port=45001)
            factory.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux supervisor contract")
    def test_supervisor_uses_own_listener_and_accept(self):
        parent_state = replace(STATE, identity=replace(STATE.identity, pid=7))
        parent = pi.SelfReference(parent_state, clock(100), clock(200))
        server, accepted, proc = MagicMock(), MagicMock(), MagicMock()
        server.__enter__.return_value = server
        accepted.__enter__.return_value = accepted
        server.getsockname.return_value = LOCAL
        server.accept.return_value = (accepted, PEER)
        accepted.getsockname.return_value = LOCAL
        accepted.getpeername.return_value = PEER
        proc.pid = 42
        proc.poll.return_value = 0
        with (patch.object(h, "read_self_reference", return_value=parent),
              patch.object(h.socket, "getdefaulttimeout", return_value=None),
              patch.object(h.socket, "socket", return_value=server),
              patch.object(h.subprocess, "Popen", return_value=proc) as launch,
              patch.object(h, "_read_child", return_value=frame()),
              patch.object(h.time, "monotonic", return_value=1),
              patch.object(h.time, "monotonic_ns", side_effect=[1000, 10000])):
            result = h.run_local_connect_smoke(expected_scope=S)
        self.assertTrue(result.peer_tuple_matched)
        server.bind.assert_called_once_with(("127.0.0.1", 0))
        server.listen.assert_called_once_with(1)
        server.accept.assert_called_once()
        self.assertFalse(launch.call_args.kwargs["shell"])
        self.assertTrue(launch.call_args.kwargs["close_fds"])
        self.assertEqual(launch.call_args.args[0][-1], str(LOCAL[1]))
        proc.stdout.close.assert_called_once()
        proc.kill.assert_not_called()

    def test_cli_approval_required(self):
        with (patch.object(sys, "argv", ["connect_witness_harness"]),
              patch.object(h, "run_local_connect_smoke") as run,
              patch.object(sys, "stderr")):
            with self.assertRaises(SystemExit):
                h.main()
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
