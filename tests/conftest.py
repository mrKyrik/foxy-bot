"""pytest yapılandırması.

``.env`` bulunmayan bir klonda testlerin toplanması ``JWT_SECRET`` yüzünden
patlıyordu (web.api.main import anında RuntimeError fırlatıyor). Testler için
açıkça sahte bir varsayılan burada devreye giriyor; gerçek sırlar asla
kullanılmıyor/commitlenmiyor. Aynı varsayılan ``tests/dbtools.py`` içinde de
tanımlıdır, böylece testler pytest olmadan (``python tests/test_x.py``) da çalışır.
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
