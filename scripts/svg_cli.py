"""Process settings shared by the command-line tools."""

import os
import sys


def configure_output():
    """Respect the terminal codec and escape characters it cannot represent."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")


def generator_env(scripts_dir):
    """Expose the kit only to the generator, preserving existing search paths."""
    env = os.environ.copy()
    previous = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(scripts_dir) + (os.pathsep + previous if previous else "")
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    env["PYTHONIOENCODING"] = f"{encoding}:backslashreplace"
    return env
