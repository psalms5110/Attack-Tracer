import socket
import struct
import unittest

from detection_engine.conntrack_decode import (
    MAX_PAYLOAD, IPS_SRC_NAT, IPS_DST_NAT, TcpTuple,
    decode_ipv4_tcp_record,
)


def attr(kind, data):
    length = len(data) + 4
    return struct.pack("=HH", length, kind) + data + b"\0" * ((-length) % 4)


def tcp_tuple(src, sport, dst, dport, *, protocol=6, extra=b""):
    ip = attr(1, socket.inet_aton(src)) + attr(2, socket.inet_aton(dst))
    proto = attr(1, bytes([protocol])) + attr(2, struct.pack("!H", sport))
    proto += attr(3, struct.pack("!H", dport))
    return attr(0x8001, ip) + attr(0x8002, proto) + extra


ORIG = tcp_tuple("192.0.2.10", 45000, "198.51.100.10", 443)
REPLY = tcp_tuple("198.51.100.10", 443, "192.0.2.10", 45000)
SNAT = tcp_tuple("198.51.100.10", 443, "203.0.113.10", 52000)
DNAT = tcp_tuple("198.51.100.20", 8443, "192.0.2.10", 45000)
BOTH = tcp_tuple("198.51.100.20", 8443, "203.0.113.10", 52000)


def payload(original=ORIG, reply=REPLY, status=0, extra=b""):
    return (b"\x02\x00\x00\x00" + attr(0x8001, original)
            + attr(0x8002, reply) + attr(3, struct.pack("!I", status)) + extra)


class ConntrackDecodeTests(unittest.TestCase):
    def test_direct(self):
        record = decode_ipv4_tcp_record(payload())
        self.assertEqual(record.mapping_type, "direct")
        self.assertEqual(record.original, record.translated)
        self.assertIsNone(record.zone)

    def test_source_nat_with_zone_and_port(self):
        record = decode_ipv4_tcp_record(payload(
            reply=SNAT, status=IPS_SRC_NAT, extra=attr(18, b"\x00\x07")))
        self.assertEqual(record.mapping_type, "source_nat")
        self.assertEqual(record.zone, 7)
        self.assertEqual(record.translated,
                         TcpTuple("203.0.113.10", 52000, "198.51.100.10", 443))

    def test_destination_and_combined_nat(self):
        for reply, flags, kind in (
            (DNAT, IPS_DST_NAT, "destination_nat"),
            (BOTH, IPS_SRC_NAT | IPS_DST_NAT, "combined_nat"),
        ):
            with self.subTest(kind=kind):
                self.assertEqual(decode_ipv4_tcp_record(
                    payload(reply=reply, status=flags)).mapping_type, kind)

    def test_loopback_source_nat(self):
        original = tcp_tuple("127.0.0.1", 45000, "127.0.0.1", 18002)
        reply = tcp_tuple("127.0.0.1", 18002, "127.0.0.2", 45000)
        self.assertEqual(decode_ipv4_tcp_record(
            payload(original, reply, IPS_SRC_NAT)).mapping_type, "source_nat")

    def test_unknown_attrs_are_ignored(self):
        self.assertEqual(decode_ipv4_tcp_record(
            payload(extra=attr(100, b"x") + attr(100, b"y"))).mapping_type, "direct")

    def test_inconsistent_nat_flags_rejected(self):
        for reply, status in ((SNAT, 0), (REPLY, IPS_SRC_NAT),
                              (DNAT, IPS_SRC_NAT), (BOTH, IPS_DST_NAT)):
            with self.subTest(status=status), self.assertRaises(ValueError):
                decode_ipv4_tcp_record(payload(reply=reply, status=status))

    def test_duplicate_and_invalid_zone_rejected(self):
        for extra in (attr(1, ORIG), attr(3, b"\0" * 4),
                      attr(18, b"\0\0") * 2, attr(18, b"x")):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                decode_ipv4_tcp_record(payload(extra=extra))

    def test_directional_zone_and_non_tcp_rejected(self):
        for original in (
            ORIG + attr(3, b"\0\1"),
            tcp_tuple("192.0.2.10", 45000, "198.51.100.10", 443, protocol=17),
            tcp_tuple("192.0.2.10", 0, "198.51.100.10", 443),
        ):
            with self.subTest(original=original), self.assertRaises(ValueError):
                decode_ipv4_tcp_record(payload(original=original))

    def test_bad_framing_and_size_rejected(self):
        for data in (b"", bytearray(payload()), b"\0" * (MAX_PAYLOAD + 1),
                     b"\x0a" + payload()[1:], b"\x02\x01" + payload()[2:],
                     payload()[:-1], payload() + b"\x01",
                     payload() + b"\x02\x00\x01\x00",
                     b"\x02\x00\x00\x00" + attr(1, ORIG)):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                decode_ipv4_tcp_record(data)


if __name__ == "__main__":
    unittest.main()
