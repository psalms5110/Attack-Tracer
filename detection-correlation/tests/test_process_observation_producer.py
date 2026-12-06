import hashlib
import os
import subprocess
import unittest
from dataclasses import replace
from unittest.mock import MagicMock, patch

from detection_engine import process_observation_producer as p
from detection_engine import process_identity as pi
from detection_engine import conntrack_acquisition as acq
from test_process_identity import S, STATE, raw

WALL = 1_000_000_000
def sample(t):
    return acq.ClockSample(t, WALL+t+5, t+10)

START, END = sample(1000), sample(3000)
BEFORE = pi.SelfReference(STATE, sample(100), sample(200))
AFTER = pi.SelfReference(STATE, sample(4000), sample(5000))


class ProducerTests(unittest.TestCase):
    def test_fixed_probe_contract(self):
        self.assertEqual(p.COMMAND[0], "/usr/bin/bpftrace")
        self.assertEqual(p.COMMAND[-2:], ("-c", "/usr/bin/sleep 1"))
        self.assertIn("/pid == cpid/", p.PROBE)
        self.assertIn("nsecs(monotonic)", p.PROBE)
        self.assertIn("$t = curtask;", p.PROBE)
        self.assertNotIn("(struct task_struct *)curtask", p.PROBE)
        self.assertNotIn("(uint64)nsecs(monotonic)", p.PROBE)
        self.assertNotIn("(uint64)$t->start_boottime", p.PROBE)
        self.assertIn("thread_pid", p.PROBE)
        self.assertIn("euid.val", p.PROBE)
        self.assertNotIn("pid_ns_for_children", p.PROBE)
        self.assertEqual(p.PROBE.count("%llu"), 12)
        self.assertNotIn("--unsafe", p.COMMAND)
        self.assertIn("-k", p.COMMAND)

    def test_capture_validates_original(self):
        with patch.object(p, "read_self_reference", side_effect=[BEFORE, AFTER]), \
                patch.object(p, "_clock_sample", side_effect=[START, END]), \
                patch.object(p, "_run_fixed", return_value=raw()) as run:
            result = p.capture_benign_exec(expected_scope=S)
        run.assert_called_once_with(START.monotonic_after_ns+p.MAX_RUN_NS)
        self.assertEqual(result.capture.raw, raw())
        self.assertEqual(result.transport_stdout, raw())
        self.assertEqual(result.transport_stdout_sha256, hashlib.sha256(raw()).hexdigest())
        self.assertEqual(result.capture.observation.identity, STATE.identity)
        self.assertEqual(result.probe_sha256, hashlib.sha256(p.PROBE.encode("ascii")).hexdigest())
        self.assertFalse(result.capture_completeness_verified)
        self.assertFalse(result.child_identity_verified)
        self.assertFalse(result.operation_time_verified)
        self.assertFalse(result.audit_serial_bound)

    def test_observed_two_empty_trailer_lines_preserve_transport(self):
        transport = raw() + b"\n\n"
        with patch.object(p, "read_self_reference", side_effect=[BEFORE, AFTER]), \
                patch.object(p, "_clock_sample", side_effect=[START, END]), \
                patch.object(p, "_run_fixed", return_value=transport):
            result = p.capture_benign_exec(expected_scope=S)
        self.assertEqual(result.capture.raw, raw())
        self.assertEqual(result.transport_stdout, transport)
        self.assertEqual(result.transport_stdout_sha256,
                         hashlib.sha256(transport).hexdigest())
        self.assertFalse(result.capture_completeness_verified)

    def test_transport_rejects_other_framing(self):
        for data in (b"", raw()[:-1], raw() + b"\n", raw() + b"\n\n\n",
                     b"\n" + raw(), raw() * 2, raw() + raw() + b"\n\n",
                     raw() + b"warning\n", raw() + b" \n\n",
                     raw().replace(b"\n", b"\r\n") + b"\n\n",
                     b"x" * (p.MAX_TRACE_BYTES+1)):
            with self.subTest(data=data), self.assertRaises(ValueError):
                # The CRLF case must also fail in the unchanged P1 decoder.
                pi.decode_single_exec_capture(p._extract_exec_record(data),
                    expected_scope=S, window_start_ns=START.monotonic_after_ns,
                    window_end_ns=END.monotonic_before_ns,
                    clk_tck=STATE.clk_tck, loss_state="none_reported")

    def test_invalid_output_and_operator_change(self):
        for data, after in ((raw()*2, AFTER), (b"", AFTER),
                            (raw(), replace(AFTER, state=replace(STATE, clk_tck=250)))):
            with patch.object(p, "read_self_reference", side_effect=[BEFORE, after]), \
                    patch.object(p, "_clock_sample", side_effect=[START, END]), \
                    patch.object(p, "_run_fixed", return_value=data), \
                    self.assertRaises(p.ProducerError):
                p.capture_benign_exec(expected_scope=S)

    def test_preflight_and_clock_boundary(self):
        with patch.object(p, "read_self_reference", side_effect=pi.ProcessIdentityError("test")), \
                patch.object(p, "_run_fixed") as run:
            with self.assertRaises(p.ProducerError):
                p.capture_benign_exec(expected_scope=S)
            run.assert_not_called()
        with patch.object(p, "read_self_reference", return_value=BEFORE), \
                patch.object(p, "_clock_sample", side_effect=[START, sample(p.MAX_RUN_NS+10000)]), \
                patch.object(p, "_run_fixed", return_value=raw()), \
                self.assertRaises(p.ProducerError):
            p.capture_benign_exec(expected_scope=S)

    def test_run_fixed_uses_no_shell_and_closes(self):
        proc = MagicMock()
        proc.wait.return_value = 0
        with patch.object(p.subprocess, "Popen", return_value=proc) as popen, \
                patch.object(p, "_read_output", return_value=raw()), \
                patch.object(p, "_remaining", return_value=1), \
                patch.object(p, "_abort") as abort:
            self.assertEqual(p._run_fixed(100), raw())
        args, kwargs = popen.call_args
        self.assertEqual(args, (p.COMMAND,))
        self.assertFalse(kwargs["shell"])
        self.assertTrue(kwargs["start_new_session"])
        self.assertTrue(kwargs["close_fds"])
        self.assertEqual(kwargs["cwd"], "/")
        self.assertEqual(kwargs["env"], {"PATH":"/usr/bin:/bin", "LANG":"C", "LC_ALL":"C"})
        abort.assert_not_called()
        proc.stdout.close.assert_called_once()
        proc.stderr.close.assert_called_once()

    def test_run_failure_cleanup(self):
        proc = MagicMock()
        with patch.object(p.subprocess, "Popen", return_value=proc), \
                patch.object(p, "_read_output", side_effect=p.ProducerError("bad")), \
                patch.object(p, "_abort") as abort:
            with self.assertRaises(p.ProducerError):
                p._run_fixed(100)
        abort.assert_called_once_with(proc)
        proc.stdout.close.assert_called_once()
        proc.stderr.close.assert_called_once()

    def test_nonzero_exit_rejected_without_reaped_pid_kill(self):
        proc = MagicMock()
        proc.wait.return_value = 1
        with patch.object(p.subprocess, "Popen", return_value=proc), \
                patch.object(p, "_read_output", return_value=raw()), \
                patch.object(p, "_remaining", return_value=1), \
                patch.object(p, "_abort") as abort:
            with self.assertRaises(p.ProducerError):
                p._run_fixed(100)
        abort.assert_not_called()
        proc.stdout.close.assert_called_once()
        proc.stderr.close.assert_called_once()

    def test_abort_bounded(self):
        proc = MagicMock(pid=123)
        with patch.object(p.os, "killpg") as kill:
            p._abort(proc)
            kill.assert_called_once_with(123, p.signal.SIGKILL)
        proc.wait.assert_called_once_with(timeout=p.CLEANUP_SECONDS)
        proc.wait.side_effect = subprocess.TimeoutExpired("fixed", 3)
        with patch.object(p.os, "killpg"), self.assertRaisesRegex(p.ProducerError, "cleanup not confirmed"):
            p._abort(proc)

    def test_bounded_pipe_read(self):
        proc = MagicMock()
        selector = MagicMock()
        selector.__enter__.return_value = selector
        key = MagicMock(fileobj=proc.stdout, data="stdout")
        selector.get_map.side_effect = [{1:1}, {1:1}, {}]
        selector.select.return_value = [(key, 1)]
        with patch.object(p.selectors, "DefaultSelector", return_value=selector), \
                patch.object(p.os, "read", side_effect=[raw(), b""]) as read, \
                patch.object(p, "_remaining", return_value=1):
            self.assertEqual(p._read_output(proc, 100), raw())
        self.assertEqual(read.call_args_list[0].args[1], p.MAX_TRACE_BYTES+1)
        selector.unregister.assert_called_once_with(proc.stdout)

    def test_diagnostics_overflow_and_deadline(self):
        proc = MagicMock()
        for kind, data in (("stderr", b"warning"), ("stdout", b"x"*(p.MAX_TRACE_BYTES+1))):
            sel = MagicMock()
            sel.__enter__.return_value = sel
            sel.get_map.return_value = {1:1}
            sel.select.return_value = [(MagicMock(data=kind), 1)]
            with patch.object(p.selectors, "DefaultSelector", return_value=sel), \
                    patch.object(p.os, "read", return_value=data), \
                    patch.object(p, "_remaining", return_value=1), \
                    self.assertRaises(p.ProducerError):
                p._read_output(proc, 100)
        with patch.object(p.time, "monotonic_ns", return_value=100), self.assertRaises(p.ProducerError):
            p._remaining(100)


if __name__ == "__main__":
    unittest.main()
