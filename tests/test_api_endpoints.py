import os
import sys
import unittest
import asyncio
import jwt
from datetime import datetime, timezone, timedelta
import httpx

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (test JWT_SECRET varsayılanını import'tan önce kurar)
from web.api.main import app, JWT_SECRET, shared_db  # noqa: E402

class TestAPIEndpoints(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(cls.loop)
        cls.loop.run_until_complete(cls._init_app())

    @classmethod
    async def _init_app(cls):
        # DB yoksa endpoint'ler 0/boş döner; bu testler şekil ve yetki kontrol eder,
        # bu yüzden burada DB zorunlu değil (require=False).
        cls.db_available = await dbtools.ensure_pool(require=False)
        cls.transport = httpx.ASGITransport(app=app)
        cls.client = httpx.AsyncClient(transport=cls.transport, base_url="http://test")

    @classmethod
    def tearDownClass(cls):
        try:
            cls.loop.run_until_complete(cls.client.aclose())
            cls.loop.run_until_complete(dbtools.close_pool())
        finally:
            cls.loop.close()

    def test_01_global_stats(self):
        """GET /api/global_stats should return 200 with total_guilds and total_users."""
        async def _run():
            res = await self.client.get("/api/global_stats")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertIn("total_guilds", data)
            self.assertIn("total_users", data)
            self.assertIsInstance(data["total_guilds"], int)
            self.assertIsInstance(data["total_users"], int)

        self.loop.run_until_complete(_run())

    def test_02_auth_protection(self):
        """Protected routes must return 401/403 when no auth or invalid token is provided."""
        async def _run():
            res = await self.client.get("/api/guilds")
            self.assertEqual(res.status_code, 401)

            res = await self.client.get("/api/logs/123456789")
            self.assertEqual(res.status_code, 401)

        self.loop.run_until_complete(_run())

    def test_03_authorized_guild_access(self):
        """Valid JWT token should allow accessing guilds and authorized endpoints."""
        async def _run():
            token_payload = {
                "type": "access",
                "user_id": "111222333444555666",
                "username": "TestArchitect",
                "allowed_guilds": ["999888777666555444"],
                "owned_guilds": ["999888777666555444"],
                "guilds_data": [{"id": "999888777666555444", "name": "Kumiho Test Guild"}],
                "exp": datetime.now(timezone.utc) + timedelta(hours=1)
            }
            test_token = jwt.encode(token_payload, JWT_SECRET, algorithm="HS256")
            headers = {"Authorization": f"Bearer {test_token}"}

            # 1. /api/guilds
            res = await self.client.get("/api/guilds", headers=headers)
            self.assertEqual(res.status_code, 200)
            guilds = res.json().get("guilds", [])
            self.assertEqual(len(guilds), 1)
            self.assertEqual(guilds[0]["name"], "Kumiho Test Guild")

            # 2. /api/logs/999888777666555444
            res_logs = await self.client.get("/api/logs/999888777666555444", headers=headers)
            self.assertEqual(res_logs.status_code, 200)
            logs_data = res_logs.json()
            self.assertEqual(logs_data["guild_id"], "999888777666555444")
            self.assertIsInstance(logs_data["logs"], list)

        self.loop.run_until_complete(_run())

    def test_04_forbidden_guild_access(self):
        """User cannot access a guild that is not in their allowed_guilds."""
        async def _run():
            token_payload = {
                "type": "access",
                "user_id": "111222333444555666",
                "username": "TestUser",
                "allowed_guilds": ["111111111111111111"],
                "owned_guilds": [],
                "exp": datetime.now(timezone.utc) + timedelta(hours=1)
            }
            test_token = jwt.encode(token_payload, JWT_SECRET, algorithm="HS256")
            headers = {"Authorization": f"Bearer {test_token}"}

            res = await self.client.get("/api/logs/999999999999999999", headers=headers)
            self.assertEqual(res.status_code, 403)

        self.loop.run_until_complete(_run())

if __name__ == "__main__":
    unittest.main()
