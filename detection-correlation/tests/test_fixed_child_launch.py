"""Offline fixed-child launch contract; no kernel tracing or network."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import unittest

from detection_engine.fixed_child_launch import _fixed_python_command


@unittest.skipUnless(sys.platform == "linux", "Linux bpftrace launch contract")
class FixedChildLaunchTests(unittest.TestCase):
    def test_whitespace_split_and_literal_arguments(self):
        arguments = ("45001", "/tmp/private path/child.u1", "quote'\";\nvalue")
        source = "import json,sys\nprint(json.dumps(sys.argv[1:]))\n"
        with _fixed_python_command("fixed-probe", source, arguments=arguments) as command:
            self.assertEqual(command[:-1], ("/usr/bin/bpftrace", "-q", "-k", "-B",
                                             "line", "-e", "fixed-probe", "-c"))
            tokens = command[-1].split()
            self.assertEqual(tokens[:3], ["/usr/bin/python3", "-I", "-B"])
            self.assertEqual(len(tokens), 4)
            child = Path(tokens[3])
            self.assertEqual(stat.S_IMODE(child.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(child.parent.stat().st_mode), 0o700)
            self.assertEqual(child.stat().st_uid, os.geteuid())
            run = subprocess.run([sys.executable, *tokens[1:]], check=True,
                                 capture_output=True, timeout=5)
            self.assertEqual(json.loads(run.stdout), list(arguments))
            self.assertEqual(run.stderr, b"")
        self.assertFalse(child.parent.exists())

    def test_cleanup_on_error(self):
        with self.assertRaisesRegex(RuntimeError, "test failure"):
            with _fixed_python_command("fixed-probe", "pass\n") as command:
                child = Path(command[-1].split()[3])
                self.assertTrue(child.is_file())
                raise RuntimeError("test failure")
        self.assertFalse(child.parent.exists())
