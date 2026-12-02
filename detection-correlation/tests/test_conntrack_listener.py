import errno
import socket
import struct
import unittest
from unittest.mock import MagicMock, patch

from detection_engine import conntrack_listener as listener
from detection_engine import conntrack_lifecycle as lc
from detection_engine import conntrack_acquisition as acq
from test_conntrack_acquisition import SCOPE, OTHER
from test_conntrack_lifecycle import message

BEGIN = 1_000_000
DURATION = 10_000_000
DEADLINE = BEGIN + DURATION
READY = BEGIN + 100
WALL = 1_000_000_000
START = acq.ClockSample(BEGIN - 10, WALL + BEGIN - 5, BEGIN)
FINISH = acq.ClockSample(DEADLINE + 10, WALL + DEADLINE + 15, DEADLINE + 20)


def received(group=lc.NEW, **kwargs):
    return (message(group, **kwargs),
            [(listener.SOL_NETLINK, listener.NETLINK_PKTINFO,
              struct.pack("=I", group))], 0, (0, 1 << (group - 1)))


class NotificationListenerTests(unittest.TestCase):
    def setUp(self):
        self.sock = MagicMock()
        self.sock.__enter__.return_value = self.sock
        self.sock.getsockname.return_value = (123, 7)
        self.options = {
            (listener.SOL_NETLINK, listener.NETLINK_PKTINFO): 1,
            (listener.SOL_NETLINK, listener.NETLINK_NO_ENOBUFS): 0,
            (socket.SOL_SOCKET, socket.SO_RCVBUF): 524288,
            (socket.SOL_SOCKET, socket.SO_ERROR): 0,
        }
        self.sock.getsockopt.side_effect = lambda *args: self.options[args]
        for name, replacement in (
            ("factory", patch.object(listener.socket, "socket", return_value=self.sock)),
            ("scope", patch.object(listener, "read_scope", return_value=SCOPE)),
            ("sample", patch.object(listener, "_clock_sample", side_effect=[START, FINISH])),
            ("now", patch.object(listener, "_now")),
        ):
            setattr(self, name, replacement.start())
            self.addCleanup(replacement.stop)
        self.empty()

    def empty(self):
        self.now.side_effect = [READY, READY + 10, DEADLINE]
        self.sock.recvmsg.side_effect = [socket.timeout()]

    def capture(self, scope=SCOPE, duration=DURATION):
        return listener.capture_ipv4_notifications(
            expected_scope=scope, duration_ns=duration)

    def test_empty_and_socket_setup(self):
        result = self.capture()
        self.assertEqual(result.datagram_count, 0)
        self.assertEqual(result.observation_count, 0)
        self.assertEqual(result.subscription_ready_ns, READY)
        self.assertEqual(result.timeout_observed_ns, DEADLINE)
        self.assertEqual(result.receive_buffer_bytes, 524288)
        self.assertEqual(result.replay.capture_start_ns, BEGIN)
        self.assertEqual(result.replay.capture_end_ns, DEADLINE)
        self.assertFalse(result.capture_completeness_verified)
        self.assertFalse(result.nat_validity_verified)
        self.factory.assert_called_once_with(socket.AF_NETLINK, socket.SOCK_RAW, 12)
        self.sock.bind.assert_called_once_with((0, 7))
        self.sock.setsockopt.assert_any_call(listener.SOL_NETLINK, listener.NETLINK_PKTINFO, 1)
        self.sock.setsockopt.assert_any_call(listener.SOL_NETLINK, listener.NETLINK_NO_ENOBUFS, 0)
        self.sock.recvmsg.assert_called_once_with(listener.MAX_DATAGRAM, socket.CMSG_SPACE(4))
        self.sock.sendto.assert_not_called()
        self.sock.__exit__.assert_called_once()

    def test_new_update_destroy_replayed(self):
        self.sock.recvmsg.side_effect = [
            received(lc.NEW), received(lc.UPDATE), received(lc.DESTROY), socket.timeout()]
        self.now.side_effect = [READY, READY+1, READY+2, READY+3, READY+4,
                                READY+5, READY+6, READY+7, DEADLINE]
        result = self.capture()
        self.assertEqual(result.datagram_count, 3)
        self.assertEqual(result.replay.paired, (lc.ObservedPair(0, 2, (1,)),))
        self.assertEqual([d.group for d in result.replay.datagrams], [1, 2, 3])
        self.assertEqual([d.received_ns for d in result.replay.datagrams],
                         [READY+2, READY+4, READY+6])
        self.assertNotIn(SCOPE.boot_id, repr(result))
        self.assertNotIn("192.0.2.10", repr(result))
        self.sock.__exit__.assert_called_once()

    def test_internal_ready_and_new_signals(self):
        import threading
        ready, new = threading.Event(), threading.Event()
        self.sock.recvmsg.side_effect = [received(lc.NEW), socket.timeout()]
        self.now.side_effect = [READY, READY+1, READY+2, READY+3, DEADLINE]
        result = listener._capture_ipv4_notifications(
            expected_scope=SCOPE, duration_ns=DURATION,
            ready_event=ready, new_event=new)
        self.assertTrue(ready.is_set())
        self.assertTrue(new.is_set())
        self.assertEqual(result.observation_count, 1)
        self.assertFalse(result.capture_completeness_verified)

    def test_invalid_request_and_initial_scope(self):
        for duration in (0, -1, True, 1.5, listener.MAX_DURATION_NS+1):
            with self.assertRaises(listener.ListenerError):
                self.capture(duration=duration)
        with self.assertRaises(listener.ListenerError):
            self.capture(scope=OTHER)
        self.factory.assert_not_called()

    def test_scope_at_socket_and_after_bind(self):
        for scopes in ([SCOPE, OTHER], [SCOPE, SCOPE, OTHER]):
            with self.subTest(scopes=len(scopes)), self.assertRaises(listener.ListenerError):
                self.scope.side_effect = scopes
                self.capture()
            self.sock.recvmsg.assert_not_called()
        self.assertEqual(self.sock.__exit__.call_count, 2)

    def test_scope_at_shutdown_and_after_close(self):
        for scopes in ([SCOPE, SCOPE, SCOPE, OTHER], [SCOPE, SCOPE, SCOPE, SCOPE, OTHER]):
            self.sample.side_effect = [START, FINISH]
            self.empty()
            self.scope.side_effect = scopes
            with self.assertRaises(listener.ListenerError):
                self.capture()
        self.assertEqual(self.sock.__exit__.call_count, 2)

    def test_socket_options_and_bind_guard(self):
        self.options[(listener.SOL_NETLINK, listener.NETLINK_NO_ENOBUFS)] = 1
        with self.assertRaises(listener.ListenerError):
            self.capture()
        self.sock.bind.assert_not_called()
        self.options[(listener.SOL_NETLINK, listener.NETLINK_NO_ENOBUFS)] = 0
        self.sock.getsockname.return_value = (123, 0)
        with self.assertRaises(listener.ListenerError):
            self.capture()
        self.sock.recvmsg.assert_not_called()

    def test_enobufs_and_io_failure(self):
        for code in (errno.ENOBUFS, errno.EIO):
            self.sample.side_effect = [START, FINISH]
            self.now.side_effect = [READY, READY+1]
            self.sock.recvmsg.side_effect = OSError(code, "test")
            with self.assertRaisesRegex(listener.ListenerError,
                                        "loss reported" if code == errno.ENOBUFS else "I/O failed"):
                self.capture()
        self.assertEqual(self.sock.recvmsg.call_count, 2)
        self.assertEqual(self.sock.__exit__.call_count, 2)

    def test_pending_socket_loss(self):
        self.options[(socket.SOL_SOCKET, socket.SO_ERROR)] = errno.ENOBUFS
        with self.assertRaisesRegex(listener.ListenerError, "loss reported"):
            self.capture()
        self.sock.__exit__.assert_called_once()

    def test_ancillary_sender_and_flags(self):
        data, ancillary, _, sender = received()
        for bad in ((data, [], 0, sender),
                    (data, ancillary * 2, 0, sender),
                    (data, [(listener.SOL_NETLINK, listener.NETLINK_PKTINFO, b"x")], 0, sender),
                    (data, [(0, listener.NETLINK_PKTINFO, struct.pack("=I", 1))], 0, sender),
                    (data, [(listener.SOL_NETLINK, listener.NETLINK_PKTINFO, struct.pack("=I", 4))], 0, sender),
                    (data, ancillary, socket.MSG_TRUNC, sender),
                    (data, ancillary, socket.MSG_CTRUNC, sender),
                    (data, ancillary, 0, (1, 1)),
                    (data, ancillary, 0, (0, 2)),
                    (b"", ancillary, 0, sender)):
            self.sample.side_effect = [START, FINISH]
            self.now.side_effect = [READY, READY+1, READY+2]
            self.sock.recvmsg.side_effect = [bad]
            with self.assertRaises(listener.ListenerError):
                self.capture()

    def test_deadline_failures(self):
        for ticks, events in (
            ([DEADLINE], []),
            ([READY, DEADLINE], []),
            ([READY, READY+1, DEADLINE-1], [socket.timeout()]),
            ([READY, READY+1, DEADLINE+listener.MAX_TIMEOUT_OVERSHOOT_NS+1], [socket.timeout()]),
            ([READY, READY+1, DEADLINE], [received()]),
            ([READY, READY-1], []),
        ):
            self.sample.side_effect = [START, FINISH]
            self.now.side_effect = ticks
            self.sock.recvmsg.side_effect = events
            with self.assertRaises(listener.ListenerError):
                self.capture()

    def test_capture_limits(self):
        for name, limit in (("MAX_BYTES", 1), ("MAX_DATAGRAMS", 0)):
            self.sample.side_effect = [START, FINISH]
            self.now.side_effect = [READY, READY+1, READY+2]
            self.sock.recvmsg.side_effect = [received()]
            with patch.object(listener, name, limit), self.assertRaises(listener.ListenerError):
                self.capture()

    def test_replay_rejects_bad_header_and_competition_after_close(self):
        for events in ([received(seq=1)], [received(), received(ident=12)]):
            self.sample.side_effect = [START, FINISH]
            ticks = [READY] + [READY+i for i in range(1, 2*len(events)+2)] + [DEADLINE]
            self.now.side_effect = ticks
            self.sock.recvmsg.side_effect = events + [socket.timeout()]
            with self.assertRaisesRegex(listener.ListenerError, "replay failed"):
                self.capture()
        self.assertEqual(self.sock.__exit__.call_count, 2)

    def test_final_clock_checks(self):
        for finished in (
            acq.ClockSample(BEGIN, WALL+BEGIN+5, BEGIN+10),
            acq.ClockSample(DEADLINE+10, FINISH.realtime_ns+200_000_000, DEADLINE+20),
        ):
            self.sample.side_effect = [START, finished]
            self.empty()
            with self.assertRaises(listener.ListenerError):
                self.capture()


if __name__ == "__main__":
    unittest.main()
