"""pytest configuration.

On a clone without ``.env``, test collection used to blow up over
``JWT_SECRET`` (web.api.main raises RuntimeError at import time). An explicit
fake default is injected here for the tests; real secrets are never used or
committed. The same default is also defined in ``tests/dbtools.py`` so the
tests also run without pytest (``python tests/test_x.py``).
"""

import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)
