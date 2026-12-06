"""Offline smoke CLI dispatch and disclosure boundary tests."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from detection_engine import witness_smoke_cli as cli
from test_process_identity import S


class SmokeCliTests(unittest.TestCase):
    def test_all_modes_dispatch_and_aggregate_only(self):
        cases = (
            ("user-fd", cli.fd, "run_local_fd_smoke",
             SimpleNamespace(operation_count=9, fd_reused=True)),
            ("user-connect", cli.connect, "run_local_connect_smoke",
             SimpleNamespace(operation_count=4, peer_tuple_matched=True)),
            ("p1", cli.p1, "capture_benign_exec",
             SimpleNamespace(tracer_exit_code=0, transport_stdout=b"private",
                             capture=SimpleNamespace(raw=b"secret"))),
            ("s1-fd", cli.s1fd, "capture_benign_fd_lifecycle",
             SimpleNamespace(operation_count=9, fd_reused=True)),
            ("s1-connect", cli.s1connect, "capture_benign_connect",
             SimpleNamespace(replay=SimpleNamespace(operations=(1,2,3,4)),
                             peer_tuple_matched=True)),
            ("same-child", cli.same, "capture_same_child_connect",
             SimpleNamespace(operation_count=4, process_reference_match=True,
                             socket_operations_match=True, peer_tuple_match=True)),
        )
        for mode, module, fn, value in cases:
            value.raw_operations = b"PRIVATE_VALUE"
            with (self.subTest(mode=mode),
                  patch.object(cli, "read_process_scope", return_value=S),
                  patch.object(module, fn, return_value=value) as run):
                result = cli.run_stage(mode)
            run.assert_called_once_with(expected_scope=S)
            self.assertEqual(result["stage"], mode)
            self.assertEqual(result["status"], "local_diagnostic_smoke_passed")
            for key in ("capture_completeness_verified", "socket_ownership_verified",
                        "nat_validity_verified", "audit_serial_bound",
                        "external_review_authenticated", "scenario_b_verified", "database_written"):
                self.assertIs(result[key], False)
            self.assertNotIn("PRIVATE_VALUE", json.dumps(result))
            self.assertNotIn("secret", json.dumps(result))
            self.assertNotIn("transport_stdout", result)

    def test_approval_required_before_any_execution(self):
        for args in (["user-fd"], ["p1", "--approve-local-smoke"],
                     ["user-connect", "--approve-local-smoke", "--approve-kernel-trace"],
                     ["all", "--approve-local-smoke"]):
            with (self.subTest(args=args), patch.object(cli, "run_stage") as run,
                  redirect_stderr(io.StringIO()), self.assertRaises(SystemExit)):
                cli.main(args)
            run.assert_not_called()

    def test_valid_trace_dispatch(self):
        with (patch.object(cli.sys, "platform", "linux"),
              patch.object(cli, "run_stage", return_value={"status": "test"}) as run,
              redirect_stdout(io.StringIO()) as out):
            code = cli.main(["s1-connect", "--approve-local-smoke", "--approve-kernel-trace"])
        self.assertEqual(code, 0)
        run.assert_called_once_with("s1-connect")
        self.assertEqual(json.loads(out.getvalue()), {"status": "test"})

    def test_blocked_output_redacts_exception(self):
        with (patch.object(cli.sys, "platform", "linux"),
              patch.object(cli, "run_stage", side_effect=ValueError("PRIVATE_RAW_IDENTIFIER")),
              redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err):
            code = cli.main(["user-fd", "--approve-local-smoke"])
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(out.getvalue())["status"], "blocked")
        self.assertNotIn("PRIVATE_RAW_IDENTIFIER", out.getvalue()+err.getvalue())

    def test_nonlinux_and_unknown_stage_fail_closed(self):
        with (patch.object(cli.sys, "platform", "win32"),
              patch.object(cli, "run_stage") as run, redirect_stderr(io.StringIO())):
            self.assertEqual(cli.main(["user-fd", "--approve-local-smoke"]), 2)
        run.assert_not_called()
        with patch.object(cli, "read_process_scope") as read:
            with self.assertRaises(ValueError):
                cli.run_stage("coordinated")
        read.assert_not_called()


if __name__ == "__main__":
    unittest.main()
