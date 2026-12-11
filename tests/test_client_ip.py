import os
import sys
import unittest

# main.py refuses to import without a JWT secret; no real secret is needed
# (and no DB is touched) for direct helper tests.
os.environ.setdefault("JWT_SECRET", "client-ip-test-secret")

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from starlette.requests import Request

import web.api.main as api_main
from web.api.main import RATE_LIMIT_EXEMPT_PATHS

CLIENT_ADDR = ("192.0.2.1", 12345)
CLIENT_HOST = "192.0.2.1"


def make_request(method="GET", path="/api/guilds", headers=None, client=CLIENT_ADDR):
    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "headers": headers or [],
        "client": client,
    }
    return Request(scope)


def xff(value):
    return [(b"x-forwarded-for", value.encode())]


def x_real_ip(value):
    return [(b"x-real-ip", value.encode())]


class BaseClientIpTest(unittest.TestCase):
    def setUp(self):
        self._saved_proxy_env = os.environ.get("TRUST_PROXY_HEADERS")
        os.environ.pop("TRUST_PROXY_HEADERS", None)

    def tearDown(self):
        if self._saved_proxy_env is None:
            os.environ.pop("TRUST_PROXY_HEADERS", None)
        else:
            os.environ["TRUST_PROXY_HEADERS"] = self._saved_proxy_env


class TestClientIpTrusted(BaseClientIpTest):
    """_client_ip with TRUST_PROXY_HEADERS=1."""

    def setUp(self):
        super().setUp()
        os.environ["TRUST_PROXY_HEADERS"] = "1"

    def test_xff_single(self):
        req = make_request(headers=xff("203.0.113.9"))
        self.assertEqual(api_main._client_ip(req), "203.0.113.9")

    def test_xff_multiple_first_hop(self):
        req = make_request(headers=xff("203.0.113.9, 10.0.0.1"))
        self.assertEqual(api_main._client_ip(req), "203.0.113.9")

    def test_xff_first_hop_stripped(self):
        req = make_request(headers=xff(" 203.0.113.9 , 10.0.0.1"))
        self.assertEqual(api_main._client_ip(req), "203.0.113.9")

    def test_xff_empty_falls_back_to_x_real_ip(self):
        headers = xff("") + x_real_ip("198.51.100.7")
        req = make_request(headers=headers)
        self.assertEqual(api_main._client_ip(req), "198.51.100.7")

    def test_xff_first_hop_empty_falls_back_to_x_real_ip(self):
        headers = xff(", 10.0.0.1") + x_real_ip("198.51.100.7")
        req = make_request(headers=headers)
        self.assertEqual(api_main._client_ip(req), "198.51.100.7")

    def test_xff_first_hop_empty_without_x_real_ip_falls_back_to_client(self):
        req = make_request(headers=xff(", 10.0.0.1"))
        self.assertEqual(api_main._client_ip(req), CLIENT_HOST)

    def test_xff_missing_uses_x_real_ip_stripped(self):
        req = make_request(headers=x_real_ip(" 198.51.100.7 "))
        self.assertEqual(api_main._client_ip(req), "198.51.100.7")

    def test_both_headers_missing_uses_client_host(self):
        req = make_request()
        self.assertEqual(api_main._client_ip(req), CLIENT_HOST)

    def test_client_none_no_headers_unknown(self):
        req = make_request(client=None)
        self.assertEqual(api_main._client_ip(req), "unknown")


class TestClientIpUntrusted(BaseClientIpTest):
    """_client_ip with TRUST_PROXY_HEADERS unset (default off)."""

    def test_xff_ignored(self):
        req = make_request(headers=xff("203.0.113.9, 10.0.0.1"))
        self.assertEqual(api_main._client_ip(req), CLIENT_HOST)

    def test_x_real_ip_ignored(self):
        req = make_request(headers=x_real_ip("198.51.100.7"))
        self.assertEqual(api_main._client_ip(req), CLIENT_HOST)

    def test_client_none_with_xff_unknown(self):
        req = make_request(headers=xff("203.0.113.9"), client=None)
        self.assertEqual(api_main._client_ip(req), "unknown")


class TestIsRateLimitExempt(BaseClientIpTest):
    def test_options_any_path(self):
        for path in ("/api/guilds", "/health", "/anything/at/all"):
            with self.subTest(path=path):
                req = make_request(method="OPTIONS", path=path)
                self.assertTrue(api_main._is_rate_limit_exempt(req))

    def test_get_health_exempt(self):
        req = make_request(method="GET", path="/health")
        self.assertTrue(api_main._is_rate_limit_exempt(req))

    def test_get_root_exempt(self):
        req = make_request(method="GET", path="/")
        self.assertTrue(api_main._is_rate_limit_exempt(req))

    def test_get_global_stats_exempt(self):
        req = make_request(method="GET", path="/api/global_stats")
        self.assertTrue(api_main._is_rate_limit_exempt(req))

    def test_each_exempt_path_member(self):
        for path in sorted(RATE_LIMIT_EXEMPT_PATHS):
            with self.subTest(path=path):
                req = make_request(method="GET", path=path)
                self.assertTrue(api_main._is_rate_limit_exempt(req))

    def test_get_guilds_not_exempt(self):
        req = make_request(method="GET", path="/api/guilds")
        self.assertFalse(api_main._is_rate_limit_exempt(req))

    def test_health_trailing_slash_not_exempt(self):
        req = make_request(method="GET", path="/health/")
        self.assertFalse(api_main._is_rate_limit_exempt(req))

    def test_healthz_not_exempt(self):
        req = make_request(method="GET", path="/healthz")
        self.assertFalse(api_main._is_rate_limit_exempt(req))

    def test_global_stats_trailing_slash_not_exempt(self):
        req = make_request(method="GET", path="/api/global_stats/")
        self.assertFalse(api_main._is_rate_limit_exempt(req))

    def test_docs_exact_only(self):
        self.assertTrue(
            api_main._is_rate_limit_exempt(make_request(method="GET", path="/docs"))
        )
        self.assertFalse(
            api_main._is_rate_limit_exempt(make_request(method="GET", path="/docs/"))
        )

    def test_lowercase_options_not_exempt(self):
        # ASGI scope method passes through verbatim; 'options' != 'OPTIONS'.
        req = make_request(method="options", path="/api/guilds")
        self.assertFalse(api_main._is_rate_limit_exempt(req))

    def test_post_docs_exempt(self):
        req = make_request(method="POST", path="/docs")
        self.assertTrue(api_main._is_rate_limit_exempt(req))


if __name__ == "__main__":
    unittest.main()
