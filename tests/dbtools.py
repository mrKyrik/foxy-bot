"""Testler için ortak Oracle bağlantı yardımcıları.

Neden var:
    * Testler canlı Oracle Autonomous DB'ye karşı çalışır; ancak testlerin şemayı
      değiştirmemesi gerekir, bu yüzden havuz ``ensure_schema=False`` ile açılır
      (DDL / ALTER TABLE çalışmaz, testler salt-okunur kalır).
    * Aynı ``shared_db`` havuzu birden fazla test sınıfı tarafından kullanılıyor.
      Havuz her sınıfın tearDownClass'ında kapatılır; ``Database.close()`` havuzu
      None'a çektiği için bir sonraki sınıf temiz bir şekilde yeniden açabilir.
"""

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# .env olmayan makinelerde (CI / yeni klon) testler yine de toplanabilsin diye
# yalnızca testler için geçerli, açıkça sahte bir JWT_SECRET varsayılanı.
TEST_JWT_SECRET = "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
os.environ.setdefault("JWT_SECRET", TEST_JWT_SECRET)

from web.api.main import shared_db  # noqa: E402  (env varsayılanından sonra import edilmeli)


async def ensure_pool(require: bool = True) -> bool:
    """Bağlantı havuzunu hazırla ve gerçekten çalıştığını doğrula.

    ``require=True`` ise veritabanına ulaşılamadığında ``unittest.SkipTest``
    yükseltir (canlı DB entegrasyon testleri sessizce yanlış sonuç vermesin).
    ``require=False`` ise yalnızca ``False`` döner; API testleri Oracle
    bağlantısı yokken de (endpoint'ler boş/0 döner) çalışmaya devam eder.
    """
    try:
        await shared_db.init(ensure_schema=False)
        conn = await shared_db.pool.acquire()
        try:
            cursor = conn.cursor()
            await cursor.execute("SELECT 1 AS num FROM DUAL")
            await cursor.fetchone()
        finally:
            await conn.close()
    except Exception as exc:  # noqa: BLE001 - sebep ne olursa olsun testi atla
        await close_pool()
        if require:
            raise unittest.SkipTest(
                f"Oracle DB erişilemez, canlı veritabanı testi atlandı: {exc}"
            ) from exc
        return False
    return True


async def close_pool() -> None:
    """Paylaşılan havuzu güvenle kapat (hata testleri kirletmesin)."""
    try:
        await shared_db.close()
    except Exception:  # noqa: BLE001
        shared_db.pool = None
