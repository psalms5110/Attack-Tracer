import hashlib
import struct
import unittest
from unittest.mock import MagicMock, patch

from detection_engine import conntrack_acquisition as acq
from detection_engine.conntrack_transport import DumpError
from test_conntrack_decode import payload, SNAT, IPS_SRC_NAT, tcp_tuple


SCOPE = acq.AcquisitionScope(
    "12345678-1234-1234-1234-123456789abc",
    acq.NamespaceIdentity(4, 101), acq.NamespaceIdentity(4, 102))
OTHER = acq.AcquisitionScope(
    SCOPE.boot_id, acq.NamespaceIdentity(4, 201), SCOPE.clock)
START = acq.ClockSample(1000, 1_000_001_005, 1010)
END = acq.ClockSample(2000, 1_000_002_005, 2010)


class ConntrackAcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.socket = MagicMock()
        self.socket.__enter__.return_value = self.socket
        for name, replacement in (
            ("read_scope", patch.object(acq, "read_scope", return_value=SCOPE)),
            ("sample", patch.object(acq, "_clock_sample", side_effect=[START, END])),
            ("factory", patch.object(acq.socket, "socket", return_value=self.socket)),
            ("reader", patch.object(acq, "read_ipv4_dump", return_value=(payload(),))),
        ):
            setattr(self, name, replacement.start())
            self.addCleanup(replacement.stop)

    def acquire(self, scope=SCOPE):
        return acq.acquire_ipv4_tcp_snapshot(expected_scope=scope)

    def test_success_and_payload_digest(self):
        rows = (payload(), payload(reply=SNAT, status=IPS_SRC_NAT))
        self.reader.return_value = rows
        result = self.acquire()
        self.assertEqual(result.scope, SCOPE)
        self.assertEqual((result.started, result.finished), (START, END))
        self.assertEqual(result.record_count, 2)
        self.assertEqual(result.raw_payloads, rows)
        self.assertEqual([r.mapping_type for r in result.records],
                         ["direct", "source_nat"])
        self.assertTrue(all(r.zone is None for r in result.records))
        digest = hashlib.sha256(b"capstone:ctnew-payloads:v1\0" +
                                b"".join(struct.pack("!I", len(r)) + r for r in rows))
        self.assertEqual(result.payload_sha256, digest.hexdigest())
        self.assertNotEqual(acq._payload_digest(rows), acq._payload_digest(rows[::-1]))
        self.socket.bind.assert_called_once_with((0, 0))
        self.reader.assert_called_once_with(self.socket)
        self.socket.__exit__.assert_called_once()
        self.assertNotIn("192.0.2.10", repr(result))
        self.assertNotIn(SCOPE.boot_id, repr(result))

    def test_empty_and_no_deduplication(self):
        self.reader.return_value = ()
        self.assertEqual(self.acquire().record_count, 0)
        self.sample.side_effect = [START, END]
        self.reader.return_value = (payload(), payload())
        self.assertEqual(self.acquire().record_count, 2)

    def test_scope_mismatch_before_socket(self):
        with self.assertRaises(acq.AcquisitionError):
            self.acquire(OTHER)
        self.factory.assert_not_called()

    def test_scope_mismatch_at_creation(self):
        self.read_scope.side_effect = [SCOPE, OTHER]
        with self.assertRaises(acq.AcquisitionError):
            self.acquire()
        self.reader.assert_not_called()
        self.socket.__exit__.assert_called_once()

    def test_scope_mismatch_after_dump(self):
        self.read_scope.side_effect = [SCOPE, SCOPE, OTHER]
        with self.assertRaises(acq.AcquisitionError):
            self.acquire()
        self.socket.__exit__.assert_called_once()

    def test_transport_failure_no_retry(self):
        self.reader.side_effect = DumpError("test failure")
        with self.assertRaises(acq.AcquisitionError):
            self.acquire()
        self.reader.assert_called_once()
        self.socket.__exit__.assert_called_once()

    def test_invalid_or_non_tcp_rejects_whole_snapshot(self):
        udp = tcp_tuple("192.0.2.10", 45000, "198.51.100.10", 443, protocol=17)
        for bad in (b"bad", payload(original=udp)):
            with self.subTest(bad=bad), self.assertRaises(acq.AcquisitionError):
                self.sample.side_effect = [START, END]
                self.reader.return_value = (payload(), bad)
                self.acquire()

    def test_clock_discontinuity_rejected(self):
        for finish in (
            acq.ClockSample(999, END.realtime_ns, 1000),
            acq.ClockSample(2000, START.realtime_ns - 1, 2010),
            acq.ClockSample(2000, END.realtime_ns + 100_000_001, 2010),
        ):
            with self.subTest(finish=finish), self.assertRaises(acq.AcquisitionError):
                self.sample.side_effect = [START, finish]
                self.acquire()


class ClockSampleTests(unittest.TestCase):
    def test_bracket_and_offset(self):
        with patch.object(acq.time, "monotonic_ns", side_effect=[10, 20]), \
                patch.object(acq.time, "time_ns", return_value=100):
            sample = acq._clock_sample()
        self.assertEqual(sample.offset_bounds, (80, 90))

    def test_wide_and_reversed_brackets(self):
        for ticks in ([10, 9], [10, 10 + acq.MAX_CLOCK_SAMPLE_NS + 1]):
            with self.subTest(ticks=ticks), \
                    patch.object(acq.time, "monotonic_ns", side_effect=ticks), \
                    patch.object(acq.time, "time_ns", return_value=100), \
                    self.assertRaises(acq.AcquisitionError):
                acq._clock_sample()


if __name__ == "__main__":
    unittest.main()
