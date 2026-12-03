import struct
import sys
import unittest
from unittest.mock import MagicMock, patch

from detection_engine import self_socket_reference as usr
from detection_engine import process_identity as pi
from detection_engine import socket_identity_replay as sr
from detection_engine import child_reference as cr
from test_witness_foundations import ref, clock
from test_process_identity import S, STATE, capture


@unittest.skipUnless(sys.platform == "linux", "Linux fcntl contract")
class UserFdReferenceTests(unittest.TestCase):
    def test_fixed_user_sequence_no_connect(self):
        def fake(fd, cookie):
            s = MagicMock()
            s.__enter__.return_value = s
            s.fileno.return_value = fd
            s.getsockopt.return_value = struct.pack("=Q", cookie)
            return s
        first, duplicate, second = fake(3, 81), fake(4, 81), fake(3, 82)
        after = pi.SelfReference(STATE, clock(8000), clock(8100))
        with patch.object(usr, "read_self_reference", side_effect=[ref().reference, after]), \
                patch.object(usr.socket, "getdefaulttimeout", return_value=None), \
                patch.object(usr.socket, "socket", side_effect=[first, duplicate, second]) as factory, \
                patch("fcntl.fcntl", return_value=4) as dup, \
                patch.object(usr.time, "monotonic_ns", side_effect=range(5000, 5009)):
            result = usr.capture_self_fd_reference(expected_scope=S)
        self.assertEqual(result.operation_count, 9)
        self.assertTrue(result.fd_reused)
        self.assertFalse(result.operation_time_verified)
        self.assertEqual(factory.call_count, 3)
        dup.assert_called_once()
        for s in (first, duplicate, second):
            s.connect.assert_not_called()
            s.close.assert_called_once()
        checked = sr.replay_socket_operations(result.raw_operations,
                    exec_capture=capture(), source="user", loss_state="none_reported",
                    initial_tracked_fds_empty=True)
        self.assertEqual(checked.open_fd_count, 0)
        self.assertEqual(checked.created_count, 2)
        self.assertEqual(checked.connect_indices, ())
        self.assertEqual(cr.decode_child_reference(result.child_reference_bytes,
                         expected_scope=S), ref())

    def test_default_timeout_rejected_before_open(self):
        with patch.object(usr.socket, "getdefaulttimeout", return_value=1), \
                patch.object(usr.socket, "socket") as factory:
            with self.assertRaises(pi.ProcessIdentityError):
                usr.capture_self_fd_reference(expected_scope=S)
            factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
