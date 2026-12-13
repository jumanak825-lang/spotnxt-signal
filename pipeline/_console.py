"""Make stdout UTF-8 safe.

Ad copy in this project is partly Arabic. A Windows console defaults to a
code page that cannot encode it, so printing a tag report would raise
UnicodeEncodeError. Call setup() before printing anything non-ASCII.
"""

from __future__ import annotations

import sys


def setup() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
