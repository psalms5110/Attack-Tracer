import hashlib
import unittest
from dataclasses import replace
from unittest.mock import patch

from detection_engine import process_identity as pi
from detection_engine import conntrack_acquisition as acq
from test_conntrack_acquisition import SCOPE, OTHER

S = pi.ProcessScope(SCOPE, acq.NamespaceIdentity(4, 301),
                    acq.NamespaceIdentity(4, 401))
START, END = 1_000, 10_000
WALL = 1_000_000_000
A = acq.ClockSample(3000, WALL + 3005, 3010)
B = acq.ClockSample(4000, WALL + 4005, 4010)
VALUES = [2000, 42, 42, 7, 1000, 0, 0, 301, 401, 101, 102, 123_456_789]
STATE = pi.SelfState(S, pi.ProcessIdentity(42, 7, 1000, 12), 100)


def raw(values=VALUES):
    return ("\t".join(["P1", "EXEC"] + [str(x) for x in values]) + "\n").encode()


def capture(data=None, **kwargs):
    params = dict(expected_scope=S, window_start_ns=START, window_end_ns=END,
                  clk_tck=100, loss_state="none_reported")
    params.update(kwargs)
    return pi.decode_single_exec_capture(raw() if data is None else data, **params)


def stat_line(pid=42, ppid=7, ticks=12):
    return str(pid).encode() + b" (weird ) name\n)" + b" S " + str(ppid).encode() + (
        b" 0" * 17) + b" " + str(ticks).encode() + b" 0\n"


class ExecCaptureTests(unittest.TestCase):
    def test_exact_capture(self):
        c = capture()
        self.assertEqual(c.observation.identity, STATE.identity)
        self.assertEqual(c.observation.tid, 42)
        self.assertEqual(c.raw, raw())
        self.assertEqual(c.raw_sha256, hashlib.sha256(raw()).hexdigest())
        self.assertFalse(c.capture_completeness_verified)
        self.assertNotIn(SCOPE.boot_id, repr(c))
        self.assertNotIn("123456789", repr(c))

    def test_malformed_or_multiple_lines(self):
        for data in (b"", raw() * 2, raw()[:-1], raw().replace(b"\n", b"\r\n"),
                     raw().replace(b"P1", b"P2"), b"x" * 1025,
                     raw().replace(b"\t42\t", b"\t042\t", 1),
                     raw().replace(b"\t42\t", b"\t+42\t", 1)):
            with self.assertRaises(pi.ProcessIdentityError):
                capture(data)

    def test_scope_levels_and_identity_bounds(self):
        for idx, value in ((0, END+1), (1, 0), (2, 43), (3, 2**31),
                           (4, 2**32-1), (5, 1), (6, 1), (7, 302),
                           (8, 402), (9, 201), (10, 103), (11, 2**64)):
            values = VALUES.copy()
            values[idx] = value
            with self.subTest(idx=idx), self.assertRaises(pi.ProcessIdentityError):
                capture(raw(values))

    def test_capture_parameters(self):
        for params in (dict(loss_state="unknown"), dict(loss_state="reported"),
                       dict(clk_tck=True), dict(clk_tck=3),
                       dict(window_start_ns=END), dict(window_end_ns=START+pi.MAX_WINDOW_NS+1),
                       dict(expected_scope=None),
                       dict(expected_scope=replace(S, pid_namespace=acq.NamespaceIdentity(4, 0)))):
            with self.assertRaises(pi.ProcessIdentityError):
                capture(**params)

    def test_ticks_conversion(self):
        self.assertEqual(pi._start_ticks(9_999_999, 100), 0)
        self.assertEqual(pi._start_ticks(10_000_000, 100), 1)
        self.assertEqual(pi._start_ticks(123_456_789, 250), 30)

    def test_reference_comparison(self):
        c = capture()
        r = pi.SelfReference(STATE, A, B)
        match = pi.compare_exec_reference(c, r)
        self.assertTrue(match.identity_fields_match)
        self.assertFalse(match.external_witness_authenticated)
        self.assertFalse(match.operation_time_verified)
        self.assertFalse(match.audit_serial_bound)
        self.assertFalse(match.review_created)
        for state in (replace(STATE, identity=replace(STATE.identity, start_ticks=13)),
                      replace(STATE, identity=replace(STATE.identity, euid=0)),
                      replace(STATE, identity=replace(STATE.identity, ppid=8)),
                      replace(STATE, clk_tck=250),
                      replace(STATE, scope=replace(S, acquisition=OTHER))):
            self.assertFalse(pi.compare_exec_reference(c, replace(r, state=state)).identity_fields_match)

    def test_reference_sample_width_and_order(self):
        c = capture(window_end_ns=20_000_000)
        bad = acq.ClockSample(3000, WALL+3005, 15_000_000)
        with self.assertRaises(pi.ProcessIdentityError):
            pi.compare_exec_reference(c, pi.SelfReference(STATE, bad, B))
        reversed_sample = acq.ClockSample(3000, WALL+3005, 2999)
        with self.assertRaises(pi.ProcessIdentityError):
            pi.compare_exec_reference(c, pi.SelfReference(STATE, reversed_sample, B))

    def test_reference_order_and_capture_tampering(self):
        c = capture()
        r = pi.SelfReference(STATE, A, B)
        with self.assertRaises(pi.ProcessIdentityError):
            pi.compare_exec_reference(replace(c, raw_sha256="0"*64), r)
        with self.assertRaises(pi.ProcessIdentityError):
            pi.compare_exec_reference(c, replace(r, started=acq.ClockSample(1000, WALL+1005, 1010)))
        with self.assertRaises(pi.ProcessIdentityError):
            pi.compare_exec_reference(c, replace(r, finished=acq.ClockSample(END, WALL+END+5, END+10)))
        with self.assertRaises(pi.ProcessIdentityError):
            pi.compare_exec_reference(c, replace(r, finished=acq.ClockSample(4000, B.realtime_ns+200_000_000, 4010)))


class SelfReferenceTests(unittest.TestCase):
    def test_stat_parser(self):
        self.assertEqual(pi._parse_stat(stat_line()), (42, 7, 12))
        for data in (b"bad", b"42 (foo) S 1", stat_line(pid=0), stat_line(ticks=-1)):
            with self.assertRaises(pi.ProcessIdentityError):
                pi._parse_stat(data)

    def test_offsets(self):
        pi._require_zero_offsets(b"monotonic 0 0\nboottime 0 0\n")
        for data in (b"monotonic 0 0", b"monotonic 0 0\nboottime 1 0",
                     b"monotonic 0 0\nmonotonic 0 0\nboottime 0 0",
                     b"monotonic 0 0\nboottime 0 1"):
            with self.assertRaises(pi.ProcessIdentityError):
                pi._require_zero_offsets(data)

    def test_self_state(self):
        def read(path):
            return (stat_line() if path == "/proc/self/stat"
                    else b"monotonic 0 0\nboottime 0 0\n")
        with patch.object(pi, "read_process_scope", return_value=S), \
                patch.object(pi, "_read_bounded", side_effect=read) as reader, \
                patch.object(pi, "_namespace", return_value=SCOPE.clock) as ns, \
                patch.object(pi.os, "getpid", return_value=42), \
                patch.object(pi.os, "getppid", return_value=7), \
                patch.object(pi.os, "geteuid", return_value=1000), \
                patch.object(pi.os, "sysconf", return_value=100), \
                patch.object(pi.threading, "get_native_id", return_value=42) as tid:
            self.assertEqual(pi._self_state(S), STATE)
            self.assertEqual([c.args[0] for c in reader.call_args_list],
                             ["/proc/self/timens_offsets", "/proc/self/stat"])
            ns.return_value = acq.NamespaceIdentity(4, 999)
            with self.assertRaises(pi.ProcessIdentityError):
                pi._self_state(S)
            ns.return_value = SCOPE.clock
            tid.return_value = 43
            with self.assertRaises(pi.ProcessIdentityError):
                pi._self_state(S)

    def test_reference_reads_twice_and_clock(self):
        with patch.object(pi, "_clock_sample", side_effect=[A, B]), \
                patch.object(pi, "_self_state", return_value=STATE) as states, \
                patch.object(pi, "read_process_scope", return_value=S):
            r = pi.read_self_reference(expected_scope=S)
            self.assertEqual(states.call_count, 2)
            self.assertEqual(r.state, STATE)
            self.assertFalse(r.operation_time_witness)

    def test_changed_state_or_scope(self):
        for states, final_scope in (([STATE, replace(STATE, identity=replace(STATE.identity, ppid=8))], S),
                                    ([STATE, STATE], replace(S, acquisition=OTHER))):
            with patch.object(pi, "_clock_sample", side_effect=[A, B]), \
                    patch.object(pi, "_self_state", side_effect=states), \
                    patch.object(pi, "read_process_scope", return_value=final_scope):
                with self.assertRaises(pi.ProcessIdentityError):
                    pi.read_self_reference(expected_scope=S)

    def test_reference_io_failure(self):
        with patch.object(pi, "_clock_sample", return_value=A), \
                patch.object(pi, "_self_state", side_effect=PermissionError("private")):
            with self.assertRaisesRegex(pi.ProcessIdentityError, "Reference read or clock failed"):
                pi.read_self_reference(expected_scope=S)


if __name__ == "__main__":
    unittest.main()
