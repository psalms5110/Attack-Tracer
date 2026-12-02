import struct
import unittest
from dataclasses import replace
from unittest.mock import patch

from detection_engine import conntrack_lifecycle as lc
from test_conntrack_acquisition import SCOPE, OTHER
from test_conntrack_decode import attr, payload, SNAT, IPS_SRC_NAT, tcp_tuple

START, END = 1000, 10000


def message(group, ident=11, *, body=None, flags=None, seq=0, port=0, kind=None):
    if body is None:
        body = payload(extra=attr(12, struct.pack("!I", ident)))
    if kind is None:
        kind = lc.CT_DELETE if group == lc.DESTROY else lc.CT_NEW
    if flags is None:
        flags = 0x600 if group == lc.NEW else 0
    size = 16 + len(body)
    return struct.pack("=IHHII", size, kind, flags, seq, port) + body + b"\0" * ((-size) % 4)


def frame(group, ident=11, tick=2000, **kwargs):
    return lc.EventDatagram(SCOPE, group, 0, 0, tick, message(group, ident, **kwargs))


def replay(*rows, loss="none_reported"):
    return lc.replay_ipv4_notifications(rows, expected_scope=SCOPE,
                                        capture_start_ns=START, capture_end_ns=END,
                                        loss_state=loss)


class LifecycleTests(unittest.TestCase):
    def test_matched_new_update_destroy(self):
        rows = (frame(lc.NEW), frame(lc.UPDATE, tick=3000), frame(lc.DESTROY, tick=4000))
        result = replay(*rows)
        self.assertEqual(result.paired, (lc.ObservedPair(0, 2, (1,)),))
        self.assertEqual(result.datagrams, rows)
        self.assertEqual(result.open_new_indices, ())
        self.assertEqual(result.left_censored_indices, ())
        self.assertFalse(result.capture_completeness_verified)
        self.assertFalse(result.nat_validity_verified)
        self.assertNotIn(SCOPE.boot_id, repr(result))
        self.assertNotIn("192.0.2.10", repr(result))

    def test_kernel_destroy_with_request_port(self):
        rows = (frame(lc.NEW), *(frame(lc.UPDATE, tick=3000+i)
                                 for i in range(5)),
                frame(lc.DESTROY, tick=4000, port=12345))
        result = replay(*rows)
        self.assertEqual(result.paired, (lc.ObservedPair(0, 6, (1, 2, 3, 4, 5)),))
        self.assertEqual(result.datagrams, rows)
        self.assertFalse(result.capture_completeness_verified)
        self.assertFalse(result.nat_validity_verified)
        self.assertNotEqual(result.capture_sha256,
                            replay(*rows[:-1], frame(lc.DESTROY, tick=4000)).capture_sha256)
        for bad in (replace(rows[-1], sender_port=12345),
                    frame(lc.DESTROY, tick=4000, port=12345, seq=1),
                    frame(lc.DESTROY, tick=4000, port=12345, flags=0x600),
                    frame(lc.DESTROY, tick=4000, port=12345, kind=lc.CT_NEW),
                    frame(lc.DESTROY, ident=99, tick=4000, port=12345)):
            with self.subTest(bad=bad), self.assertRaises(lc.LifecycleError):
                replay(*rows[:-1], bad)

    def test_empty_and_left_censored(self):
        self.assertEqual(replay().observations, ())
        result = replay(frame(lc.UPDATE), frame(lc.DESTROY, tick=3000),
                        frame(lc.DESTROY, 99, tick=4000))
        self.assertEqual(result.left_censored_indices, (0, 1, 2))
        self.assertEqual(result.paired, ())
        self.assertEqual(result.open_new_indices, ())

    def test_open_start_and_reuse_with_different_id(self):
        result = replay(frame(lc.NEW), frame(lc.DESTROY, tick=3000),
                        frame(lc.NEW, 12, tick=4000))
        self.assertEqual(result.paired, (lc.ObservedPair(0, 1, ()),))
        self.assertEqual(result.open_new_indices, (2,))

    def test_competing_duplicate_late_events(self):
        for rows in (
            (frame(lc.NEW), frame(lc.NEW, tick=3000)),
            (frame(lc.NEW), frame(lc.NEW, 12, tick=3000)),
            (frame(lc.NEW), frame(lc.DESTROY, 12, tick=3000)),
            (frame(lc.NEW), frame(lc.DESTROY, tick=3000), frame(lc.NEW, tick=4000)),
            (frame(lc.DESTROY), frame(lc.UPDATE, tick=3000)),
        ):
            with self.subTest(rows=len(rows)), self.assertRaises(lc.LifecycleError):
                replay(*rows)

    def test_identity_change_and_zone_change_rejected(self):
        for body in (
            payload(reply=SNAT, status=IPS_SRC_NAT, extra=attr(12, struct.pack("!I", 11))),
            payload(extra=attr(12, struct.pack("!I", 11)) + attr(18, b"\0\0")),
        ):
            with self.assertRaises(lc.LifecycleError):
                replay(frame(lc.NEW), frame(lc.UPDATE, tick=3000, body=body))

    def test_non_tcp_and_multimessage_indices(self):
        a = tcp_tuple("192.0.2.1", 1234, "198.51.100.1", 53, protocol=17)
        b = tcp_tuple("198.51.100.1", 53, "192.0.2.1", 1234, protocol=17)
        udp = payload(a, b, extra=attr(12, struct.pack("!I", 99)))
        first = frame(lc.NEW, body=udp)
        first = replace(first, data=first.data + message(lc.NEW))
        result = replay(first, frame(lc.DESTROY, tick=3000))
        self.assertEqual(result.excluded_indices, (0,))
        self.assertEqual(result.paired, (lc.ObservedPair(1, 2, ()),))
        self.assertEqual([(r.datagram_index, r.message_index) for r in result.observations],
                         [(0, 0), (0, 1), (1, 0)])

    def test_wrong_header_or_id_rejected(self):
        for bad in (
            frame(lc.NEW, flags=0), frame(lc.UPDATE, flags=0x600),
            frame(lc.NEW, seq=1), frame(lc.NEW, port=123),
            frame(lc.UPDATE, port=123),
            frame(lc.DESTROY, kind=lc.CT_NEW), frame(lc.UPDATE, kind=4),
            frame(lc.NEW, body=payload()), frame(lc.NEW, body=payload(extra=attr(12, b"x"))),
            frame(lc.NEW, body=payload(extra=attr(12, b"\0"*4)*2)),
            replace(frame(lc.NEW), data=b"bad"),
        ):
            with self.assertRaises(lc.LifecycleError):
                replay(bad)

    def test_loss_scope_order_and_truncation(self):
        for loss in ("unknown", "reported", None):
            with self.assertRaises(lc.LifecycleError):
                replay(frame(lc.NEW), loss=loss)
        for bad in (replace(frame(lc.NEW), scope=OTHER),
                    replace(frame(lc.NEW), sender_port=1),
                    replace(frame(lc.NEW), receive_flags=32),
                    replace(frame(lc.NEW), group=4),
                    frame(lc.NEW, tick=END+1)):
            with self.assertRaises(lc.LifecycleError):
                replay(bad)
        with self.assertRaises(lc.LifecycleError):
            replay(frame(lc.NEW, tick=3000), frame(lc.DESTROY, tick=2000))

    def test_bounds(self):
        row = frame(lc.NEW)
        for field, limit in (("MAX_BYTES", len(row.data)-1), ("MAX_DATAGRAMS", 0),
                             ("MAX_RECORDS", 0), ("MAX_DATAGRAM", len(row.data)-1)):
            with patch.object(lc, field, limit), self.assertRaises(lc.LifecycleError):
                replay(row)

    def test_digest_includes_metadata(self):
        row = frame(lc.NEW)
        self.assertNotEqual(replay(row).capture_sha256,
                            replay(replace(row, received_ns=2001)).capture_sha256)
        self.assertNotEqual(replay(row).capture_sha256, replay().capture_sha256)
        self.assertEqual(replay(row).capture_sha256, replay(row).capture_sha256)


if __name__ == "__main__":
    unittest.main()
