"""Private fixed Python child script for bpftrace's whitespace-split -c.

Internal callers supply only trusted fixed source and their validated local
arguments. No arbitrary caller command, shell, privilege escalation or
persistent file. Keep the context open until tracer supervision has ended.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import tempfile

from .process_observation_producer import ProducerError


@contextmanager
def _fixed_python_command(probe, source, *, arguments=()):
    # Do not pass inline Python or quoted arguments through bpftrace -c.
    # repr preserves internal argument values as Python literals, not shell
    # tokens. The only dynamic token in -c is our whitespace-free path.
    if (not isinstance(source, str) or not isinstance(arguments, tuple)
            or any(not isinstance(arg, str) for arg in arguments)):
        raise ProducerError("Invalid fixed child source or arguments")
    script = "import sys\nsys.argv[1:] = " + repr(list(arguments)) + "\n" + source
    compile(script, "fixed-child.py", "exec")
    with tempfile.TemporaryDirectory(prefix="capstone-child-", dir="/tmp") as directory:
        os.chmod(directory, 0o700)
        child = Path(directory) / "child.py"
        if not re.fullmatch(r"/tmp/capstone-child-[a-zA-Z0-9_]+/child\.py", str(child)):
            raise ProducerError("Unexpected fixed child path")
        fd = os.open(child, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            content = script.encode("utf-8")
            if stream.write(content) != len(content):
                raise ProducerError("Incomplete fixed child script")
        yield ("/usr/bin/bpftrace", "-q", "-k", "-B", "line", "-e", probe,
               "-c", "/usr/bin/python3 -I -B " + str(child))
