import os
import sys
import time
import unittest

# main.py refuses to import without a JWT secret; no real secret is needed
# (and no DB is touched) for rate-limit middleware tests.
os.environ.setdefault("JWT_SECRET", "rate-limit-test-secret")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import httpx

import web.api.main as api_main
from web.api.main import app, ip_request_counts, RATE_LIMIT, RATE_LIMIT_PERIOD


class TestRateLimitMiddleware(unittest.TestCase):
    """Middleware tests via ASGITransport; no shared_db initialised.

    Counted requests go to /api/guilds without auth (401 from verify_token,
    before any DB access), so the 429 behaviour can be observed DB-free.
    """

    def setUp(self):
        self._saved_proxy_env = os.environ.get("TRUST_PROXY_HEADERS")
        os.environ.pop("TRUST_PROXY_HEADERS", None)
        ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)

    def tearDown(self):
        ip_request_counts.clear()
        if self._saved_proxy_env is None:
            os.environ.pop("TRUST_PROXY_HEADERS", None)
        else:
            os.environ["TRUST_PROXY_HEADERS"] = self._saved_proxy_env

    async def _client(self):
        return httpx.AsyncClient(
            transport=self.transport, base_url="http://test"
        )

    def test_429_after_limit(self):
        """Regression: RATE_LIMIT counted requests pass, next one is 429."""
        import asyncio

        async def _run():
            async with await self._client() as client:
                for _ in range(RATE_LIMIT):
                    res = await client.get("/api/guilds")
                    self.assertEqual(res.status_code, 401)
                res = await client.get("/api/guilds")
                self.assertEqual(res.status_code, 429)
                self.assertIn("Rate Limit", res.json()["detail"])

        asyncio.run(_run())

    def test_options_preflight_exempt(self):
        """OPTIONS never hits 429 and does not consume budget."""
        import asyncio

        async def _run():
            async with await self._client() as client:
                # Fill the counted bucket to the limit first.
                for _ in range(RATE_LIMIT):
                    await client.get("/api/guilds")
                res = await client.get("/api/guilds")
                self.assertEqual(res.status_code, 429)

                preflight_headers = {
                    "Origin": "http://localhost:5173",
                    "Access-Control-Request-Method": "GET",
                }
                for _ in range(3):
                    res = await client.options(
                        "/api/guilds", headers=preflight_headers
                    )
                    self.assertEqual(res.status_code, 200)
                # Still no extra counted timestamps were recorded.
                total = sum(len(v) for v in ip_request_counts.values())
                self.assertEqual(total, RATE_LIMIT)

        asyncio.run(_run())

    def test_public_paths_exempt_when_bucket_full(self):
        """Public/health/docs paths bypass the limiter even when full."""
        import asyncio

        async def _run():
            async with await self._client() as client:
                for _ in range(RATE_LIMIT):
                    await client.get("/api/guilds")
                res = await client.get("/api/guilds")
                self.assertEqual(res.status_code, 429)

                res = await client.get("/docs")
                self.assertEqual(res.status_code, 200)

                # /api/global_stats may fail downstream without a DB, but
                # it must never be the rate limiter answering 429.
                res = await client.get("/api/global_stats")
                self.assertNotEqual(res.status_code, 429)

                total = sum(len(v) for v in ip_request_counts.values())
                self.assertEqual(total, RATE_LIMIT)

        asyncio.run(_run())

    def test_ttl_eviction_drops_expired_ip_keys(self):
        """A request sweeps other IPs: expired keys are deleted, not kept."""
        import asyncio

        now = time.time()
        ip_request_counts["203.0.113.1"] = [now - RATE_LIMIT_PERIOD - 1]
        ip_request_counts["203.0.113.2"] = [now - 0.1]

        async def _run():
            async with await self._client() as client:
                res = await client.get("/api/guilds")
                self.assertEqual(res.status_code, 401)

        asyncio.run(_run())

        self.assertNotIn("203.0.113.1", ip_request_counts)
        self.assertIn("203.0.113.2", ip_request_counts)
        self.assertEqual(len(ip_request_counts["203.0.113.2"]), 1)

    def test_evict_expired_helper_directly(self):
        now = time.time()
        ip_request_counts["198.51.100.7"] = [now - RATE_LIMIT_PERIOD, now - 5]
        api_main._evict_expired(now)
        self.assertNotIn("198.51.100.7", ip_request_counts)

    def test_forwarded_for_ignored_by_default(self):
        """TRUST_PROXY_HEADERS off (default): spoofed XFF shares one bucket."""
        import asyncio
        self.assertFalse(api_main._trust_proxy_headers())

        async def _run():
            async with await self._client() as client:
                for i in range(RATE_LIMIT + 1):
                    res = await client.get(
                        "/api/guilds",
                        headers={"X-Forwarded-For": f"203.0.113.{i}"},
                    )
                self.assertEqual(res.status_code, 429)
                # All spoofed IPs collapsed onto the real client bucket.
                self.assertNotIn("203.0.113.0", ip_request_counts)

        asyncio.run(_run())

    def test_forwarded_for_used_when_trusted(self):
        """TRUST_PROXY_HEADERS=1: distinct XFF values get separate buckets."""
        import asyncio
        os.environ["TRUST_PROXY_HEADERS"] = "1"
        self.assertTrue(api_main._trust_proxy_headers())

        async def _run():
            async with await self._client() as client:
                for i in range(RATE_LIMIT + 1):
                    res = await client.get(
                        "/api/guilds",
                        headers={"X-Forwarded-For": f"203.0.113.{i}, 10.0.0.1"},
                    )
                    self.assertNotEqual(res.status_code, 429)
                self.assertIn("203.0.113.0", ip_request_counts)
                self.assertIn(f"203.0.113.{RATE_LIMIT}", ip_request_counts)

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
