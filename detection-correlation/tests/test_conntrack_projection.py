import hashlib
import struct
import unittest
from unittest.mock import MagicMock, patch

from detection_engine import conntrack_acquisition as acq
from detection_engine import conntrack_projection as proj
from detection_engine.conntrack_transport import DumpError
from test_conntrack_decode import attr, payload, tcp_tuple, ORIG, REPLY, SNAT, IPS_SRC_NAT
from test_conntrack_acquisition import SCOPE, OTHER, START, END


def pair(protocol=17, sport=53000, dport=53):
    return (tcp_tuple("192.0.2.10", sport, "198.51.100.10", dport,
                      protocol=protocol),
            tcp_tuple("198.51.100.10", dport, "192.0.2.10", sport,
                      protocol=protocol))


UDP = payload(*pair())
GENERIC = payload(*pair(protocol=132))


def custom_tuple(protocol_attrs, extra=b""):
    ips = attr(1, b"\xc0\x00\x02\x01") + attr(2, b"\xc6\x33\x64\x01")
    return attr(0x8001, ips) + attr(0x8002, protocol_attrs) + extra


class ProjectionTests(unittest.TestCase):
    def test_mixed_order_and_duplicates(self):
        rows = (UDP, payload(), GENERIC, payload(reply=SNAT, status=IPS_SRC_NAT), UDP)
        result = proj.project_ipv4_tcp_payloads(rows)
        self.assertEqual(result.payload_count, 5)
        self.assertEqual(result.record_count, 2)
        self.assertEqual(result.excluded_count, 3)
        self.assertEqual(result.tcp_payload_indices, (1, 3))
        self.assertEqual([(e.payload_index, e.protocol, e.reason)
                          for e in result.exclusions],
                         [(0, 17, "unsupported_protocol"),
                          (2, 132, "unsupported_protocol"),
                          (4, 17, "unsupported_protocol")])
        self.assertEqual([r.mapping_type for r in result.records],
                         ["direct", "source_nat"])

    def test_empty_tcp_only_and_udp_only(self):
        for rows, expected in (((), (0, 0)), ((payload(), payload()), (2, 0)),
                               ((UDP, UDP), (0, 2))):
            result = proj.project_ipv4_tcp_payloads(rows)
            self.assertEqual((result.record_count, result.excluded_count), expected)
            self.assertEqual(result.payload_count, sum(expected))

    def test_icmp_and_opaque_generic_protocol(self):
        icmp = custom_tuple(attr(1, b"\x01") + attr(4, b"\x00\x01")
                            + attr(5, b"\x08") + attr(6, b"\x00"))
        reply = custom_tuple(attr(1, b"\x01") + attr(4, b"\x00\x01")
                             + attr(5, b"\x00") + attr(6, b"\x00"))
        other = custom_tuple(attr(1, b"\x32") + attr(100, b"opaque"))
        result = proj.project_ipv4_tcp_payloads((payload(icmp, reply), payload(other, other)))
        self.assertEqual([x.protocol for x in result.exclusions], [1, 50])
        self.assertEqual(result.record_count, 0)

    def test_bad_common_structure_rejects_whole_projection(self):
        uo, ur = pair()
        for bad in (
            b"bad", UDP[:-1], payload(uo, REPLY), payload(ORIG, ur),
            payload(uo + attr(3, b"\x00\x00"), ur),
            payload(uo, ur, extra=attr(18, b"x")),
            payload(uo, ur, extra=attr(1, uo)),
            payload(uo, ur, extra=attr(3, b"bad")),
            payload(uo, ur, extra=attr(18, b"\0\0") * 2),
            payload(custom_tuple(attr(1, b"\x11") + attr(1, b"\x11")), ur),
            payload(custom_tuple(attr(1, b"\x11") + attr(2, b"\x01")), ur),
            payload(custom_tuple(attr(1, b"\x11")), ur),
            payload(custom_tuple(attr(1, b"\x11") + attr(2, b"\0\1")
                                 + attr(3, b"\0\2") + attr(4, b"\0\1")), ur),
            payload(custom_tuple(attr(1, b"\x00")), custom_tuple(attr(1, b"\x00"))),
            payload(reply=SNAT),
        ):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                proj.project_ipv4_tcp_payloads((UDP, payload(), bad))

    def test_bounds(self):
        for invalid in ([UDP], (bytearray(UDP),), (UDP,) * (proj.MAX_RECORDS + 1)):
            with self.assertRaises(ValueError):
                proj.project_ipv4_tcp_payloads(invalid)
        with patch.object(proj, "MAX_BYTES", len(UDP)):
            with self.assertRaises(ValueError):
                proj.project_ipv4_tcp_payloads((UDP, UDP))


class MixedAcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.sock = MagicMock()
        self.sock.__enter__.return_value = self.sock
        self.rows = (UDP, payload(), UDP)
        for name, replacement in (
            ("scope", patch.object(acq, "read_scope", return_value=SCOPE)),
            ("sample", patch.object(acq, "_clock_sample", side_effect=[START, END])),
            ("factory", patch.object(acq.socket, "socket", return_value=self.sock)),
            ("reader", patch.object(acq, "read_ipv4_dump", return_value=self.rows)),
        ):
            setattr(self, name, replacement.start())
            self.addCleanup(replacement.stop)

    def acquire(self, scope=SCOPE):
        return acq.acquire_ipv4_mixed_snapshot(expected_scope=scope)

    def test_raw_digest_and_projection(self):
        result = self.acquire()
        self.assertEqual(result.raw_payloads, self.rows)
        self.assertEqual((result.payload_count, result.record_count, result.excluded_count),
                         (3, 1, 2))
        self.assertEqual(result.projection.tcp_payload_indices, (1,))
        self.assertEqual(result.scope, SCOPE)
        self.assertEqual((result.started, result.finished), (START, END))
        expected = hashlib.sha256(b"capstone:ctnew-payloads:v1\0" +
                                  b"".join(struct.pack("!I", len(x)) + x
                                           for x in self.rows)).hexdigest()
        self.assertEqual(result.payload_sha256, expected)
        self.assertNotEqual(result.payload_sha256, acq._payload_digest((payload(),)))
        self.assertNotIn("192.0.2.10", repr(result))
        self.assertNotIn(SCOPE.boot_id, repr(result))
        self.sock.bind.assert_called_once_with((0, 0))
        self.reader.assert_called_once_with(self.sock)
        self.sock.__exit__.assert_called_once()

    def test_strict_api_still_rejects_valid_udp(self):
        with self.assertRaisesRegex(acq.AcquisitionError, "Unsupported or invalid"):
            acq.acquire_ipv4_tcp_snapshot(expected_scope=SCOPE)
        self.sock.__exit__.assert_called_once()

    def test_malformed_no_partial_result(self):
        self.reader.return_value = (UDP, payload(), b"bad")
        with self.assertRaisesRegex(acq.AcquisitionError, "Invalid mixed"):
            self.acquire()
        self.sock.__exit__.assert_called_once()

    def test_scope_and_transport_failure(self):
        with self.assertRaises(acq.AcquisitionError):
            self.acquire(OTHER)
        self.factory.assert_not_called()
        self.reader.side_effect = DumpError("test failure")
        with self.assertRaises(acq.AcquisitionError):
            self.acquire()
        self.reader.assert_called_once()
        self.sock.__exit__.assert_called_once()

    def test_clock_and_final_scope_failure(self):
        self.sample.side_effect = [START, acq.ClockSample(2000, END.realtime_ns + 100_000_001, 2010)]
        with self.assertRaises(acq.AcquisitionError):
            self.acquire()
        self.sample.side_effect = [START, END]
        self.scope.side_effect = [SCOPE, SCOPE, OTHER]
        with self.assertRaises(acq.AcquisitionError):
            self.acquire()
        self.assertEqual(self.reader.call_count, 2)
        self.assertEqual(self.sock.__exit__.call_count, 2)


if __name__ == "__main__":
    unittest.main()
