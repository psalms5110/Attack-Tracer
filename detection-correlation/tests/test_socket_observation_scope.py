"""Regression tests for the fixed IPv4 TCP S1 FD scope."""

import unittest

from detection_engine import socket_observation_producer as p
import test_socket_observation_producer as existing


class SocketScopeRegressionTests(unittest.TestCase):

    def mutate_first_socket(self, family, kind, protocol):
        rows = existing.output().split(b"\n")
        fields = rows[1].split(b"\t")

        self.assertEqual(fields[:2], [b"S1", b"SOCKET"])
        self.assertEqual(len(fields), 16)

        fields[13:16] = [
            str(family).encode("ascii"),
            str(kind).encode("ascii"),
            str(protocol).encode("ascii")
        ]

        rows[1] = b"\t".join(fields)
        return b"\n".join(rows)

    def test_exact_probe_scope(self):
        expected = """tracepoint:syscalls:sys_enter_socket
/pid == cpid &&
 args.family == 2 &&
 args.protocol == 6 &&
 (args.type == 1 || args.type == 524289)/"""

        self.assertEqual(p.PROBE.count(expected), 1)

        self.assertNotIn(
            "tracepoint:syscalls:sys_enter_socket /pid == cpid/",
            p.PROBE
        )

    def test_pointer_guard_preserved(self):
        self.assertIn("if (args.optval)", p.PROBE)
        self.assertIn("if (args.optlen)", p.PROBE)

    def test_unsupported_socket_rejected(self):
        cases = [
            ("AF_UNIX", 1, 526337, 0),
            ("IPv4 UDP", 2, 2, 17),
            ("TCP NONBLOCK", 2, 2049, 6),
            ("Unspecified protocol", 2, 1, 0),
            ("IPv6 TCP", 10, 1, 6)
        ]

        for name, family, kind, protocol in cases:
            with self.subTest(case=name):
                data = self.mutate_first_socket(
                    family, kind, protocol
                )

                with self.assertRaisesRegex(
                    p.ProducerError,
                    "Invalid P1/S1 replay"
                ):
                    existing.decode(data)

    def test_supported_ipv4_tcp(self):
        for kind in (1, 524289):
            with self.subTest(kind=kind):
                data = self.mutate_first_socket(
                    2, kind, 6
                )

                result = existing.decode(data)

                self.assertEqual(result.operation_count, 9)
                self.assertTrue(result.fd_reused)


if __name__ == "__main__":
    unittest.main()
