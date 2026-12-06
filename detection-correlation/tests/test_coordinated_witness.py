"""Synthetic coordinated contract tests; no real network or tracing."""
import os
from pathlib import Path
import struct
import tempfile
import threading
import unittest
from dataclasses import replace
from unittest.mock import MagicMock, patch

from detection_engine import coordinated_witness as c
from detection_engine import conntrack_acquisition as a
from detection_engine import conntrack_lifecycle as lc
from detection_engine import conntrack_listener as nl
from detection_engine import conntrack_decode as cd
from detection_engine import conntrack_projection as proj
from test_process_identity import S, STATE
from test_socket_connect_producer import LOCAL, PEER, output
from test_same_child_connect import user_frame
from test_witness_foundations import clock
from test_conntrack_decode import attr, payload, tcp_tuple
from test_conntrack_lifecycle import message

KEY = cd.TcpTuple(PEER[0], PEER[1], LOCAL[0], LOCAL[1])
OUTSIDE = replace(S.acquisition, network=a.NamespaceIdentity(4, 999))


def body():
    return payload(tcp_tuple(*PEER, *LOCAL), tcp_tuple(*LOCAL, *PEER),
                   extra=attr(12, struct.pack("!I", 11)))


def evidence():
    raw = (body(),)
    snapshot = a.MixedConntrackSnapshot(S.acquisition, clock(5330), clock(5350),
                                         raw, proj.project_ipv4_tcp_payloads(raw),
                                         a._payload_digest(raw))
    frames = tuple(lc.EventDatagram(S.acquisition, g, 0, 0, t, message(g, body=body()))
                   for g,t in ((lc.NEW, 5250), (lc.UPDATE, 5360), (lc.DESTROY, 7000)))
    replay = lc.replay_ipv4_notifications(frames, expected_scope=S.acquisition,
                                          capture_start_ns=1200, capture_end_ns=9000,
                                          loss_state="none_reported")
    notification = nl.NotificationCapture(clock(1190), clock(9000), 1300, 9000, 524288, replay)
    return snapshot, notification


def finish(**kw):
    snapshot, notification = evidence()
    args = dict(raw=output(), frame=user_frame(), expected_scope=S,
                start=clock(990), end=clock(10000), clk_tck=STATE.clk_tck,
                tracer_pid=7, euid=1000, local=LOCAL, peer=PEER, launch_ns=1400,
                tracer_finished_ns=6000, release_ns=5370, snapshot=snapshot,
                notifications=notification, delete_exit_code=0)
    args.update(kw)
    return c._finish(**args)


class CoordinatedTests(unittest.TestCase):
    def test_final_join(self):
        result = finish()
        self.assertTrue(result.connection_held_through_snapshot)
        self.assertTrue(result.diagnostic.notification_pair_match)
        self.assertTrue(result.diagnostic.snapshot_tuple_match)
        self.assertEqual(result.diagnostic.blockers, ())
        self.assertFalse(result.natural_expiry_verified)
        self.assertFalse(result.socket_ownership_verified)
        self.assertFalse(result.nat_validity_verified)
        self.assertFalse(result.database_written)

    def test_reject_bad_order_and_delete(self):
        for kw in (dict(launch_ns=1250), dict(release_ns=5340),
                   dict(release_ns=5410), dict(tracer_finished_ns=5400),
                   dict(delete_exit_code=1)):
            with self.subTest(kw=kw), self.assertRaises(c.ProducerError):
                finish(**kw)

    def test_reject_missing_pair_and_bad_snapshot(self):
        snapshot, notification = evidence()
        r = lc.replay_ipv4_notifications(notification.replay.datagrams[:-1],
                expected_scope=S.acquisition, capture_start_ns=1200,
                capture_end_ns=9000, loss_state="none_reported")
        with self.assertRaisesRegex(c.ProducerError, "diagnostic blocked"):
            finish(notifications=replace(notification, replay=r))
        with self.assertRaises(c.ProducerError):
            c._single_snapshot(replace(snapshot, projection=proj.project_ipv4_tcp_payloads(())), KEY)

    def test_isolation_and_explicit_approval(self):
        with (patch.object(c, "read_scope", return_value=S.acquisition),
              patch.object(c.socket, "if_nameindex", return_value=[(1, "lo")])):
            c._require_isolation(S.acquisition, OUTSIDE)
            with self.assertRaises(c.ProducerError):
                c._require_isolation(S.acquisition, S.acquisition)
            with self.assertRaises(c.ProducerError):
                c.capture_coordinated_connect(expected_scope=S, outside_scope=OUTSIDE)
        with (patch.object(c, "read_scope", return_value=S.acquisition),
              patch.object(c.socket, "if_nameindex", return_value=[(1, "lo"), (2, "eth0")])):
            with self.assertRaises(c.ProducerError):
                c._require_isolation(S.acquisition, OUTSIDE)

    def test_exact_tuple_delete_only(self):
        snapshot, _ = evidence()
        with (patch.object(c, "_require_isolation") as guard,
              patch.object(c, "_remaining", return_value=1),
              patch.object(c.subprocess, "run", return_value=MagicMock(returncode=0)) as run):
            self.assertEqual(c._delete_test_tuple(expected_scope=S.acquisition,
                outside_scope=OUTSIDE, snapshot=snapshot, key=KEY, deadline=100), 0)
        guard.assert_called_once_with(S.acquisition, OUTSIDE)
        self.assertEqual(run.call_args.args[0],
            ("/usr/sbin/conntrack", "-D", "-f", "ipv4", "-p", "tcp",
             "-s", PEER[0], "-d", LOCAL[0], "--sport", str(PEER[1]), "--dport", str(LOCAL[1])))
        self.assertFalse(run.call_args.kwargs["shell"])

    @unittest.skipUnless(os.name == "posix", "POSIX private marker")
    def test_private_markers_and_fixed_command(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            self.assertFalse(c._marker(path, c._READY, os.geteuid()))
            c._publish(path, c._READY)
            self.assertTrue(c._marker(path, c._READY, os.geteuid()))
            self.assertFalse((path/(c._READY+".tmp")).exists())
            with self.assertRaises(c.ProducerError):
                c._publish(path, c._READY)
            with c._command(LOCAL[1], path/c.same._FILENAME) as cmd:
                child = Path(cmd[-1].split()[3])
                source = child.read_text()
                self.assertIn("coordinated_witness import _child_main", source)
                self.assertIn(str(path/c.same._FILENAME), source)
                self.assertIn(str(LOCAL[1]), source)
            self.assertFalse(child.exists())

    def test_wait_event_and_early_failure(self):
        event = threading.Event()
        event.set()
        future = MagicMock()
        future.done.return_value = False
        with patch.object(c, "_remaining", return_value=1):
            c._wait_event(event, 100, future)
            future.done.return_value = True
            with self.assertRaises(c.ProducerError):
                c._wait_event(event, 100, future)


if __name__ == "__main__":
    unittest.main()
