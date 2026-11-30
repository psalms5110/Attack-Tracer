import errno
import socket
import struct
import unittest

from detection_engine.conntrack_decode import decode_ipv4_tcp_record
from detection_engine.conntrack_transport import (
    CT_GET, CT_NEW, NLMSG_DONE, NLMSG_ERROR, NLMSG_OVERRUN, NLM_F_MULTI,
    NLM_F_DUMP_INTR, REQUEST_DUMP, DumpError, read_ipv4_dump,
)
from test_conntrack_decode import payload


PORT = 12345
SEQ = 37


def message(kind, data, *, flags=NLM_F_MULTI, seq=SEQ, port=PORT):
    size = 16 + len(data)
    return (struct.pack("=IHHII", size, kind, flags, seq, port)
            + data + b"\0" * ((-size) % 4))


def row(data=None, **kwargs):
    return message(CT_NEW, payload() if data is None else data, **kwargs)


def done(code=0, **kwargs):
    return message(NLMSG_DONE, struct.pack("=i", code), **kwargs)


class FakeSocket:
    family = socket.AF_NETLINK
    type = socket.SOCK_RAW
    proto = 12

    def __init__(self, *responses):
        self.responses = list(responses)
        self.sent = []
        self.timeouts = []

    def getsockname(self):
        return (PORT, 0)

    def settimeout(self, value):
        self.timeouts.append(value)

    def sendto(self, data, address):
        self.sent.append((data, address))
        return len(data)

    def recvmsg(self, size):
        if not self.responses:
            raise TimeoutError("fixture exhausted")
        value = self.responses.pop(0)
        if isinstance(value, Exception):
            raise value
        if isinstance(value, bytes):
            return value, [], 0, (0, 0)
        return value


class ConntrackTransportTests(unittest.TestCase):
    def read(self, sock, **kwargs):
        return read_ipv4_dump(sock, sequence=SEQ, **kwargs)

    def test_request_and_multipart_decoder_integration(self):
        sock = FakeSocket(row(), row() + done())
        records = self.read(sock)
        self.assertEqual(records, (payload(), payload()))
        self.assertEqual(decode_ipv4_tcp_record(records[0]).mapping_type, "direct")
        self.assertEqual(len(sock.sent), 1)
        request, address = sock.sent[0]
        self.assertEqual(address, (0, 0))
        self.assertEqual(struct.unpack("=IHHII", request[:16]),
                         (20, CT_GET, REQUEST_DUMP, SEQ, PORT))
        self.assertEqual(request[16:], b"\x02\x00\x00\x00")

    def test_empty_completed_dump(self):
        self.assertEqual(self.read(FakeSocket(done())), ())

    def test_transport_does_not_drop_non_tcp_payload(self):
        opaque = b"\x02\x00\x00\x00opaque"
        self.assertEqual(self.read(FakeSocket(row(opaque) + done())), (opaque,))

    def test_wrong_identity_or_sender(self):
        for response in (row(seq=SEQ + 1), row(port=0),
                         (row(), [], 0, (17, 0)), (row(), [], 0, (0, 1))):
            with self.subTest(response=response), self.assertRaises(DumpError):
                self.read(FakeSocket(response, done()))

    def test_interruption_and_overrun(self):
        for response in (row(flags=NLM_F_MULTI | NLM_F_DUMP_INTR),
                         done(flags=NLM_F_MULTI | NLM_F_DUMP_INTR),
                         message(NLMSG_OVERRUN, b"")):
            with self.subTest(response=response), self.assertRaises(DumpError):
                self.read(FakeSocket(row(), response))

    def test_error_and_bad_completion(self):
        for response in (message(NLMSG_ERROR, struct.pack("=i", -errno.EPERM)),
                         message(NLMSG_ERROR, b"\0" * 4), done(-errno.EINTR),
                         message(NLMSG_DONE, b""), done(flags=0), done() + row(),
                         done() + b"x"):
            with self.subTest(response=response), self.assertRaises(DumpError):
                self.read(FakeSocket(row(), response))

    def test_truncated_and_malformed(self):
        for response in (b"", row()[:-1], row() + b"x", b"\0" * 16,
                         (row(), [], socket.MSG_TRUNC, (0, 0)),
                         (row(), [], socket.MSG_CTRUNC, (0, 0)),
                         row(b"\x0a\0\0\0x"), row(flags=0)):
            with self.subTest(response=response), self.assertRaises(DumpError):
                self.read(FakeSocket(response, done()))

    def test_no_partial_output_on_missing_done_or_io_error(self):
        for exc in (TimeoutError(), OSError(errno.ENOBUFS, "loss")):
            with self.subTest(exc=exc), self.assertRaises(DumpError):
                self.read(FakeSocket(row(), exc))

    def test_bounds(self):
        for kwargs, responses in (
            ({"max_records": 1}, (row() + row() + done(),)),
            ({"max_bytes": 16}, (row(), done())),
            ({"max_datagrams": 1}, (row(), done())),
            ({"timeout": float("nan")}, (done(),)),
            ({"max_records": True}, (done(),)),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(DumpError):
                self.read(FakeSocket(*responses), **kwargs)

    def test_absolute_deadline_even_if_response_arrives(self):
        ticks = iter((0.0, 0.1, 5.1))
        with self.assertRaises(DumpError):
            self.read(FakeSocket(done()), clock=lambda: next(ticks))


if __name__ == "__main__":
    unittest.main()
