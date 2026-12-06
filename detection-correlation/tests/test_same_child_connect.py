"""Synthetic join and private local transport tests; no bpftrace/network."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from detection_engine import same_child_connect as s
from detection_engine import connect_witness_harness as u
from test_socket_connect_producer import output, ROWS, LOCAL, PEER
from test_process_identity import S, STATE
from test_witness_foundations import ref, lines


def user_frame(rows=ROWS, lag=10):
    return u._frame(ref().raw, lines(rows, source="user", lag=lag))


def compare(raw=None, frame=None, **kw):
    args = dict(expected_scope=S, start_ns=1000, end_ns=10_000,
                clk_tck=STATE.clk_tck, tracer_pid=7, euid=1000,
                server_endpoint=LOCAL, peer_endpoint=PEER)
    args.update(kw)
    return s._compare(output() if raw is None else raw,
                      user_frame() if frame is None else frame, **args)


class SameChildTests(unittest.TestCase):
    def test_independent_join(self):
        result = compare()
        self.assertEqual(result.operation_count, 4)
        self.assertTrue(result.process_reference_match)
        self.assertTrue(result.socket_operations_match)
        self.assertTrue(result.peer_tuple_match)
        self.assertEqual(result.max_reference_lag_ns, 10)
        self.assertEqual(result.user_frame, user_frame())
        self.assertEqual(result.user_frame_sha256, hashlib.sha256(user_frame()).hexdigest())
        self.assertFalse(result.capture_completeness_verified)
        self.assertFalse(result.socket_ownership_verified)
        self.assertFalse(result.operation_time_verified)
        self.assertFalse(result.audit_serial_bound)
        self.assertFalse(result.database_written)
        self.assertNotIn("127.0.0.1", repr(result))

    def test_different_parent_uid_or_scope(self):
        for kw in (dict(tracer_pid=8), dict(euid=0),
                   dict(peer_endpoint=("127.0.0.1", 45003))):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                compare(**kw)

    def test_reject_different_user_stream(self):
        changed = [(r[0], r[1], 4, *r[3:]) for r in ROWS]
        cookie = [(r[0], r[1], r[2], 82, *r[4:])
                  if r[1] in ("COOKIE", "CONNECT") else r for r in ROWS]
        for data in (b"", user_frame(changed), user_frame(cookie),
                     user_frame(lag=-1), user_frame()+b"x",
                     user_frame().replace(b"\t42\t42\t", b"\t43\t42\t", 1)):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                compare(frame=data)

    def test_excessive_lag(self):
        # Widen the synthetic capture window so lag, not the window, fails.
        with self.assertRaisesRegex(s.ProducerError, "order or lag"):
            compare(frame=user_frame(lag=100_000_001), end_ns=200_000_000)

    @unittest.skipUnless(os.name == "posix", "POSIX file semantics")
    def test_private_file_roundtrip_and_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/s._FILENAME
            s._write_frame(path, user_frame())
            self.assertEqual(s._read_frame(path, euid=os.geteuid()), user_frame())
            with self.assertRaises(FileExistsError):
                s._write_frame(path, user_frame())
            os.chmod(path, 0o644)
            with self.assertRaises(s.ProducerError):
                s._read_frame(path, euid=os.geteuid())
            os.chmod(path, 0o600)
            alias = Path(directory)/"link"
            alias.symlink_to(path)
            with self.assertRaises(OSError):
                s._read_frame(alias, euid=os.geteuid())
            with self.assertRaises(s.ProducerError):
                s._write_frame(Path(directory)/"oversize", b"x"*(s._MAX_FRAME+1))
            path.write_bytes(b"x"*(s._MAX_FRAME+1))
            with self.assertRaises(s.ProducerError):
                s._read_frame(path, euid=os.geteuid())

    def test_fixed_command_and_child_source(self):
        path = Path("/tmp/private test/child.u1")
        with s._command(45001, path) as cmd:
            self.assertEqual(cmd[0], "/usr/bin/bpftrace")
            self.assertIn("-k", cmd)
            self.assertNotIn("--unsafe", cmd)
            child = Path(cmd[-1].split()[3])
            source = child.read_text()
            self.assertIn("same_child_connect import _child_main", source)
            self.assertIn(str(path), source)
            self.assertIn("45001", source)
        self.assertFalse(child.exists())
        with self.assertRaises(ValueError):
            s._command(0, path)

    def test_fixed_tracer_supervision(self):
        proc = MagicMock()
        proc.wait.return_value = 0
        proc.pid = 7
        path = Path("/tmp/private/child.u1")
        with (patch.object(s.subprocess, "Popen", return_value=proc) as launch,
              patch.object(s.kernel, "_read_output", return_value=output()),
              patch.object(s, "_remaining", return_value=1),
              patch.object(s, "_abort") as abort):
            self.assertEqual(s._run_fixed(100, 45001, path), (output(), 7))
        self.assertFalse(launch.call_args.kwargs["shell"])
        self.assertTrue(launch.call_args.kwargs["start_new_session"])
        abort.assert_not_called()
        proc.stdout.close.assert_called_once()
        proc.stderr.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
