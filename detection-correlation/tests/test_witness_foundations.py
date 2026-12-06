"""Synthetic contracts only: no kernel tracing, socket or /proc access."""
import unittest
from dataclasses import replace
from unittest.mock import patch

from detection_engine import child_reference as cr
from detection_engine import socket_identity_replay as sr
from detection_engine import witness_diagnostic as wd
from detection_engine import process_identity as pi
from detection_engine import conntrack_acquisition as acq
from detection_engine import conntrack_projection as projection
from detection_engine import conntrack_lifecycle as lc
from test_process_identity import S, STATE, A, B, raw as exec_raw, capture
from test_conntrack_decode import payload, SNAT, IPS_SRC_NAT
from test_conntrack_lifecycle import message
from test_conntrack_acquisition import SCOPE, OTHER

WALL = 1_000_000_000
BIRTH = 123_456_789
OP_ROWS = [
    (5000, "SOCKET", 3, 2, 1, 6),
    (5100, "COOKIE", 3, 81, 0),
    (5200, "DUP", 3, 4),
    (5300, "COOKIE", 4, 81, 0),
    (5400, "CLOSE", 3, 0),
    (5500, "CONNECT", 4, 81, 0, 0, 2, 6, "192.0.2.10", 45000,
     "198.51.100.10", 443),
    (6300, "CLOSE", 4, 0),
    (6400, "SOCKET", 3, 2, 1, 6),
    (6500, "COOKIE", 3, 82, 0),
    (6600, "CLOSE", 3, 0),
]


def clock(t):
    return acq.ClockSample(t, WALL+t+5, t+10)


def ref():
    return cr.decode_child_reference(
        cr.encode_self_reference(pi.SelfReference(STATE, A, B)), expected_scope=S)


def lines(rows=OP_ROWS, source="kernel", lag=0):
    out = []
    for mono, kind, *args in rows:
        prefix = ["S1" if source == "kernel" else "U1", kind, mono+lag,
                  42, 42, 7, 1000, 301, 401, 101, 102,
                  BIRTH if source == "kernel" else 12]
        if source == "user" and kind == "CONNECT":
            args = args[:3] + args[4:]  # U1 has no kernel return field.
        out.append("\t".join(str(x) for x in [*prefix, *args])+"\n")
    return "".join(out).encode("ascii")


def replay(rows=OP_ROWS, source="kernel", lag=0, **kw):
    params = dict(exec_capture=capture(), source=source,
                  loss_state="none_reported", initial_tracked_fds_empty=True)
    params.update(kw)
    return sr.replay_socket_operations(lines(rows, source, lag), **params)


def snap(rows=None, start=5600, end=5700):
    if rows is None:
        rows = (payload(reply=SNAT, status=IPS_SRC_NAT),)
    return acq.MixedConntrackSnapshot(
        SCOPE, clock(start), clock(end), rows,
        projection.project_ipv4_tcp_payloads(rows), acq._payload_digest(rows))


def event_stream(*, nat=True, extra=(), destroy_tick=7000):
    import struct
    from test_conntrack_decode import attr
    body = payload(reply=SNAT, status=IPS_SRC_NAT,
                   extra=attr(12, struct.pack("!I", 11))) if nat else payload(
                       extra=attr(12, struct.pack("!I", 11)))
    frames = tuple(lc.EventDatagram(SCOPE, g, 0, 0, t, message(g, body=body))
                   for g,t in ((lc.NEW, 5450), (lc.UPDATE, 5800),
                               (lc.DESTROY, destroy_tick)))
    return lc.replay_ipv4_notifications(
        frames+tuple(extra), expected_scope=SCOPE,
        capture_start_ns=4100, capture_end_ns=9000, loss_state="none_reported")


def compare(**kw):
    args = dict(child_reference=ref(), kernel_socket=replay(),
                user_socket=replay(source="user", lag=10),
                snapshot=snap(), notifications=event_stream())
    args.update(kw)
    return wd.compare_witness_diagnostics(**args)


class ChildReferenceTests(unittest.TestCase):
    def test_roundtrip_and_match(self):
        c = ref()
        self.assertEqual(len(c.raw), cr.SIZE)
        self.assertEqual(c.reference, pi.SelfReference(STATE, A, B))
        self.assertTrue(cr.compare_child_capture(capture(), c).identity_fields_match)
        self.assertFalse(cr.compare_child_capture(capture(), c).operation_time_verified)
        self.assertNotIn(SCOPE.boot_id, repr(c))

    def test_self_read_not_trace_synthesis(self):
        with patch.object(cr, "read_self_reference", return_value=ref().reference) as read:
            raw = cr.capture_self_reference_bytes(expected_scope=S)
        read.assert_called_once_with(expected_scope=S)
        self.assertEqual(raw, ref().raw)

    def test_malformed_scope_and_hash(self):
        c = ref()
        for raw in (c.raw[:-1], c.raw+b"x", b"x"+c.raw[1:]):
            with self.assertRaises(pi.ProcessIdentityError):
                cr.decode_child_reference(raw, expected_scope=S)
        with self.assertRaises(pi.ProcessIdentityError):
            cr.decode_child_reference(c.raw, expected_scope=replace(S, acquisition=OTHER))
        with self.assertRaises(pi.ProcessIdentityError):
            cr.compare_child_capture(capture(), replace(c, sha256="0"*64))

    def test_invalid_reference_fields(self):
        for state in (replace(STATE, clk_tck=3),
                      replace(STATE, identity=replace(STATE.identity, pid=0))):
            with self.assertRaises(pi.ProcessIdentityError):
                cr.encode_self_reference(pi.SelfReference(state, A, B))
        with self.assertRaises(pi.ProcessIdentityError):
            cr.encode_self_reference(pi.SelfReference(STATE, B, A))


class SocketReplayTests(unittest.TestCase):
    def test_full_lifecycle(self):
        r = replay()
        self.assertEqual(r.created_count, 2)
        self.assertEqual(r.reused_fd_count, 1)
        self.assertEqual(r.open_fd_count, 0)
        self.assertEqual(r.connect_indices, (5,))
        self.assertEqual(r.operations[5].fd, 4)
        self.assertFalse(r.socket_ownership_verified)
        self.assertEqual(sr.verify_socket_replay(r), r)

    def test_independent_user_ticks_and_source(self):
        u = replay(source="user", lag=10)
        self.assertEqual(u.source, "user")
        self.assertEqual(u.operations[5].socket_tuple, replay().operations[5].socket_tuple)
        with self.assertRaises(sr.SocketReplayError):
            sr.replay_socket_operations(lines(source="user"), exec_capture=capture(),
                                        source="kernel", loss_state="none_reported",
                                        initial_tracked_fds_empty=True)
        rows = lines().replace(b"\t123456789\t", b"\t12\t", 1)
        with self.assertRaises(sr.SocketReplayError):
            sr.replay_socket_operations(rows, exec_capture=capture(), source="kernel",
                                        loss_state="none_reported", initial_tracked_fds_empty=True)

    def test_cloexec_allowed_but_nonblock_not(self):
        first = (5000, "SOCKET", 3, 2, 1|0x80000, 6)
        self.assertEqual(replay([first, *OP_ROWS[1:]]).open_fd_count, 0)
        with self.assertRaises(sr.SocketReplayError):
            replay([(5000, "SOCKET", 3, 2, 1|0x800, 6), *OP_ROWS[1:]])

    def test_duplicate_overwrite_and_unknown_fd(self):
        for rows in ([OP_ROWS[0], (5100, "SOCKET", 3, 2, 1, 6)],
                     [OP_ROWS[1]], [*OP_ROWS[:2], (5200, "DUP", 3, 3)],
                     [OP_ROWS[0], (5100, "DUP", 3, 4)],
                     [OP_ROWS[0], (5100, "CLOSE", 3, 0)]):
            with self.assertRaises(sr.SocketReplayError):
                replay(rows)

    def test_cookie_collision_and_reuse(self):
        for rows in ([*OP_ROWS[:2], (5200, "COOKIE", 3, 99, 0)],
                     [*OP_ROWS[:2], (5200, "SOCKET", 4, 2, 1, 6),
                      (5300, "COOKIE", 4, 81, 0)],
                     [*OP_ROWS[:8], (6500, "COOKIE", 3, 81, 0)]):
            with self.assertRaises(sr.SocketReplayError):
                replay(rows)

    def test_connect_outcome_cookie_and_tuple(self):
        row = list(OP_ROWS[5])
        for index, value in ((3, 0), (3, 99), (4, -115), (5, -1),
                             (6, 10), (7, 17), (8, "0.0.0.0"), (9, 0),
                             (10, "224.0.0.1"), (11, 65536)):
            bad = row.copy()
            bad[index] = value
            with self.assertRaises(sr.SocketReplayError):
                replay([*OP_ROWS[:5], tuple(bad)])

    def test_loss_scope_timing_and_tamper(self):
        for kw in (dict(loss_state="unknown"), dict(initial_tracked_fds_empty=False),
                   dict(initial_tracked_fds_empty=1)):
            with self.assertRaises(sr.SocketReplayError):
                replay(**kw)
        with self.assertRaises(sr.SocketReplayError):
            replay(lag=10000)
        with self.assertRaises(sr.SocketReplayError):
            replay([OP_ROWS[0], (5000, "COOKIE", 3, 81, 0)])
        with self.assertRaises(sr.SocketReplayError):
            sr.verify_socket_replay(replace(replay(), raw_sha256="f"*64))
        for raw in (b"", lines()[:-1], lines()+b"\n",
                    lines().replace(b"\t101\t", b"\t999\t", 1)):
            with self.assertRaises(sr.SocketReplayError):
                sr.replay_socket_operations(raw, exec_capture=capture(), source="kernel",
                    loss_state="none_reported", initial_tracked_fds_empty=True)


class WitnessDiagnosticTests(unittest.TestCase):
    def test_join_source_nat_and_no_authority(self):
        result = compare()
        self.assertTrue(result.process_reference_match)
        self.assertTrue(result.socket_operations_match)
        self.assertTrue(result.single_connect_match)
        self.assertTrue(result.snapshot_tuple_match)
        self.assertTrue(result.notification_pair_match)
        self.assertEqual(result.mapping_type, "source_nat")
        self.assertEqual(result.blockers, ())
        for name in ("capture_completeness_verified", "socket_ownership_verified",
                     "nat_validity_verified", "audit_serial_bound", "flow_mapping_verified",
                     "review_created", "database_written"):
            self.assertFalse(getattr(result, name))

    def test_direct_join(self):
        result = compare(snapshot=snap((payload(),)), notifications=event_stream(nat=False))
        self.assertEqual(result.mapping_type, "direct")
        self.assertEqual(result.blockers, ())

    def test_snapshot_competition_and_missing(self):
        for rows in ((), (payload(), payload())):
            result = compare(snapshot=snap(rows))
            self.assertFalse(result.snapshot_tuple_match)
            self.assertIn("snapshot_tuple_missing_or_competing", result.blockers)

    def test_pair_mismatch(self):
        result = compare(notifications=event_stream(nat=False))
        self.assertFalse(result.notification_pair_match)
        self.assertIn("notification_pair_missing_or_competing", result.blockers)

    def test_operation_mismatch_and_open_fd(self):
        user = replay(OP_ROWS[:-1], source="user", lag=10)
        result = compare(user_socket=user)
        self.assertIn("socket_operation_mismatch", result.blockers)
        self.assertIn("open_tracked_descriptors", result.blockers)
        self.assertFalse(result.single_connect_match)

    def test_reference_order_and_snapshot_before_connect(self):
        result = compare(user_socket=replay(source="user", lag=-10),
                         snapshot=snap(start=5300,end=5350))
        self.assertIn("socket_reference_order_or_lag", result.blockers)
        self.assertIn("snapshot_precedes_connect", result.blockers)

    def test_raw_tamper_and_scope(self):
        for kwargs in (
            dict(snapshot=replace(snap(), payload_sha256="0"*64)),
            dict(snapshot=replace(snap(), scope=OTHER)),
            dict(notifications=replace(event_stream(), capture_sha256="0"*64)),
            dict(user_socket=replay()),
        ):
            with self.assertRaises(wd.DiagnosticError):
                compare(**kwargs)


if __name__ == "__main__":
    unittest.main()
