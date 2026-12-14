"""POST /api/upload-banner validation tests (t_9dd87fd1).

web/api/main.py upload_banner branches: invalid hex 422 (pre-DB),
unknown/expired token 401, atomic-delete rowcount 0 -> 401,
>5MB 413, bad magic bytes 400, >4000px 400, clamp bounds.
_FakeBannerDb pattern is taken from tests/test_webapi_error_leak.py:228-263;
here executes are recorded so token/clamp/MERGE parameters can be observed.
Product code is unchanged; the handler is called directly, with no DB/Discord network calls.
"""
import io
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from PIL import Image

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from web.api import main as api_main

USER_ID = "987654321"
TOKEN = "tek-kullanimlik-token"
LIMIT = 5 * 1024 * 1024


def _valid_row():
    return {"user_id": USER_ID, "expires_at": int(time.time()) + 600}


def _expired_row():
    return {"user_id": USER_ID, "expires_at": int(time.time()) - 600}


class _FakeBannerCursor:
    """Stateful fake cursor: SQL labels + parameters are logged to the DB.

    rowcount is an instance attribute (class-attribute sharing would leak state);
    it is read only in the atomic-delete branch (main.py:2212-2214).
    """

    def __init__(self, db, row, atomic_rowcount=1):
        self._db = db
        self._row = row
        self._atomic_rowcount = atomic_rowcount
        self.rowcount = -1

    async def execute(self, sql, params=None):
        norm = " ".join(str(sql).split()).upper()
        if norm.startswith("DELETE FROM UPLOAD_TOKENS") and "EXPIRES_AT <" in norm:
            label = "cleanup_delete"
            self.rowcount = 1
        elif norm.startswith("SELECT"):
            label = "select_token"
            self.rowcount = -1
        elif norm.startswith("DELETE FROM UPLOAD_TOKENS"):
            # main.py:2207 (expired) and :2212 (atomic) SQL are identical; in a single call
            # only one of them runs; the branches split on the fetchone result.
            label = "token_delete"
            self.rowcount = self._atomic_rowcount
        elif "MERGE INTO GLOBAL_PROFILES" in norm:
            label = "merge_profile"
            self.rowcount = 1
        else:
            label = "other"
            self.rowcount = 1
        self._db.log.append((label, sql, params))

    async def fetchone(self):
        return dict(self._row) if self._row else None

    @property
    def labels(self):
        return [label for label, _sql, _params in self._db.log]


class _FakeBannerDb:
    conn = object()

    def __init__(self, row=None, atomic_rowcount=1):
        self.log = []
        self.commit_snapshots = []
        self._cursor = _FakeBannerCursor(self, row, atomic_rowcount)

    def cursor(self):
        return self._cursor

    async def commit(self):
        self.commit_snapshots.append([label for label, _s, _p in self.log])

    def labels(self):
        return [label for label, _sql, _params in self.log]

    def params_for(self, label):
        return [params for lab, _sql, params in self.log if lab == label]


class _FakeBannerCtx:
    def __init__(self, db):
        self._db = db

    async def __aenter__(self):
        return self._db

    async def __aexit__(self, *a):
        return False


class _FakeUpload:
    def __init__(self, content=b""):
        self._content = content
        self.read_calls = 0

    async def read(self):
        self.read_calls += 1
        return self._content


def _png_bytes(size=(10, 10)):
    buf = io.BytesIO()
    Image.new("RGB", size, (16, 120, 80)).save(buf, "PNG")
    return buf.getvalue()


def _kwargs(**overrides):
    kw = dict(token=TOKEN, file=_FakeUpload(_png_bytes()),
              bar_color="#10B981", border_color="#00C8FF", border_width=6,
              overlay_opacity=60, name_color="#FFFFFF", blur_amount=0)
    kw.update(overrides)
    return kw


async def _call(db, **overrides):
    """Calls upload_banner with the db fake patched in."""
    async def fake_get_db_connection(*a, **kw):
        return _FakeBannerCtx(db)

    with patch.object(api_main, "get_db_connection", fake_get_db_connection):
        return await api_main.upload_banner(**_kwargs(**overrides))


class TestInvalidHexColor(unittest.IsolatedAsyncioTestCase):
    BAD_VALUES = ["10B981", "FFF", "#10B9", "#10B98", "#10B9811",
                  "#GGGGGG", "#12G456", "", "#"]
    FIELDS = ["bar_color", "border_color", "name_color"]

    async def test_invalid_hex_422_pre_db(self):
        db_calls = []

        async def spy_db(*a, **kw):
            db_calls.append(1)
            raise AssertionError("DB must not be reached (pre-DB validation)")

        upload = _FakeUpload(_png_bytes())
        for field in self.FIELDS:
            for bad in self.BAD_VALUES:
                with self.subTest(field=field, bad=bad):
                    db_calls.clear()
                    upload.read_calls = 0
                    with patch.object(api_main, "get_db_connection", spy_db):
                        with self.assertRaises(HTTPException) as cm:
                            await api_main.upload_banner(
                                **_kwargs(**{field: bad, "file": upload}))
                    self.assertEqual(cm.exception.status_code, 422)
                    self.assertEqual(cm.exception.detail,
                                     f"Invalid color code: {bad}")
                    self.assertEqual(db_calls, [])
                    self.assertEqual(upload.read_calls, 0)

    async def test_first_invalid_field_wins(self):
        async def spy_db(*a, **kw):
            raise AssertionError("DB must not be reached")

        with patch.object(api_main, "get_db_connection", spy_db):
            with self.assertRaises(HTTPException) as cm:
                await api_main.upload_banner(**_kwargs(
                    bar_color="#ZZZ", border_color="#10B9",
                    name_color="red"))
        self.assertEqual(cm.exception.status_code, 422)
        self.assertEqual(cm.exception.detail, "Invalid color code: #ZZZ")

    async def test_valid_3_and_6_hex_passes_to_db(self):
        # Valid hex -> no 422; falling through to 401 with an unknown token proves the DB was reached
        # (after main.py:2180-2183, at :2197).
        for good in ["#FFF", "#fff", "#Ab3", "#123", "#aB12Cd", "#10B981"]:
            with self.subTest(good=good):
                with self.assertRaises(HTTPException) as cm:
                    await _call(_FakeBannerDb(row=None), bar_color=good)
                self.assertEqual(cm.exception.status_code, 401)
                self.assertEqual(cm.exception.detail,
                                 "Invalid or already-used token.")


class TestTokenBranches(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_token_401(self):
        db = _FakeBannerDb(row=None)
        upload = _FakeUpload(_png_bytes())
        with self.assertRaises(HTTPException) as cm:
            await _call(db, file=upload)
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail,
                         "Invalid or already-used token.")
        self.assertEqual(db.labels(), ["cleanup_delete", "select_token"])
        self.assertNotIn("token_delete", db.labels())
        self.assertEqual(db.params_for("select_token"), [(TOKEN,)])
        # Single commit: only the cleanup commit (main.py:2193).
        self.assertEqual(len(db.commit_snapshots), 1)
        self.assertEqual(upload.read_calls, 0)

    async def test_expired_token_401_and_deleted(self):
        db = _FakeBannerDb(row=_expired_row())
        with self.assertRaises(HTTPException) as cm:
            await _call(db)
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail, "Token has expired.")
        self.assertEqual(db.labels(),
                         ["cleanup_delete", "select_token", "token_delete"])
        self.assertEqual(db.params_for("token_delete"), [(TOKEN,)])
        # Cleanup commit + expired-delete commit (main.py:2208).
        self.assertEqual(len(db.commit_snapshots), 2)
        self.assertIn("token_delete", db.commit_snapshots[-1])

    async def test_atomic_delete_rowcount_zero_401(self):
        db = _FakeBannerDb(row=_valid_row(), atomic_rowcount=0)
        upload = _FakeUpload(_png_bytes())
        with self.assertRaises(HTTPException) as cm:
            await _call(db, file=upload)
        self.assertEqual(cm.exception.status_code, 401)
        self.assertEqual(cm.exception.detail,
                         "Invalid or already-used token.")
        self.assertIn("token_delete", db.labels())
        # The post-rowcount-0 commit (main.py:2215) is skipped: the cleanup commit is the only one.
        self.assertEqual(len(db.commit_snapshots), 1)
        self.assertEqual(upload.read_calls, 0)


class TestImageValidation(unittest.IsolatedAsyncioTestCase):
    async def test_over_5mb_413(self):
        content = b"\x89PNG\r\n\x1a\n" + b"\0" * (LIMIT + 1 - 8)
        self.assertEqual(len(content), LIMIT + 1)
        db = _FakeBannerDb(row=_valid_row())
        with self.assertRaises(HTTPException) as cm:
            await _call(db, file=_FakeUpload(content))
        self.assertEqual(cm.exception.status_code, 413)
        self.assertEqual(cm.exception.detail, "File is too large (max 5MB).")
        # The token is consumed before the image checks (main.py:2212-2215).
        self.assertIn("token_delete", db.labels())
        self.assertNotIn("merge_profile", db.labels())

    async def test_exactly_5mb_not_413(self):
        # Boundary is `>`: exactly 5MB does not 413; PNG-magic garbage content becomes a 400 in PIL.
        content = b"\x89PNG\r\n\x1a\n" + b"\0" * (LIMIT - 8)
        self.assertEqual(len(content), LIMIT)
        with self.assertRaises(HTTPException) as cm:
            await _call(_FakeBannerDb(row=_valid_row()),
                        file=_FakeUpload(content))
        self.assertEqual(cm.exception.status_code, 400)
        self.assertTrue(cm.exception.detail.startswith("The image could not be processed."))

    async def test_bad_magic_bytes_400(self):
        for content in [b"NOT_AN_IMAGE" + b"x" * 64, b"", b"\x89PN",
                        b"RIFF\x00\x00\x00\x00AVI " + b"x" * 32]:
            with self.subTest(content=content[:12]):
                db = _FakeBannerDb(row=_valid_row())
                with self.assertRaises(HTTPException) as cm:
                    await _call(db, file=_FakeUpload(content))
                self.assertEqual(cm.exception.status_code, 400)
                self.assertEqual(
                    cm.exception.detail,
                    "Invalid file format. Only PNG, JPG, WEBP and GIF are accepted.")
                self.assertNotIn("merge_profile", db.labels())

    async def test_valid_magic_headers_reach_pil(self):
        # Magic is accepted; a garbage body falls to a generic 400 in PIL
        # (not a format 400) -- main.py:2224-2231 branches.
        headers = [b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a",
                   b"RIFF\x24\x00\x00\x00WEBP"]
        for header in headers:
            with self.subTest(header=header):
                content = header + b"cop-icerik" * 16
                with self.assertRaises(HTTPException) as cm:
                    await _call(_FakeBannerDb(row=_valid_row()),
                                file=_FakeUpload(content))
                self.assertEqual(cm.exception.status_code, 400)
                self.assertTrue(
                    cm.exception.detail.startswith("The image could not be processed."))

    async def test_over_4000px_400(self):
        for size in [(4001, 1), (1, 4001)]:
            with self.subTest(size=size):
                db = _FakeBannerDb(row=_valid_row())
                with self.assertRaises(HTTPException) as cm:
                    await _call(db, file=_FakeUpload(_png_bytes(size)))
                self.assertEqual(cm.exception.status_code, 400)
                self.assertEqual(
                    cm.exception.detail,
                    "Image resolution is too high. You can upload at most 4000x4000 pixels.")
                self.assertNotIn("merge_profile", db.labels())


class TestClampAndHappyPath(unittest.IsolatedAsyncioTestCase):
    async def _run_happy(self, tmp, **overrides):
        db = _FakeBannerDb(row=_valid_row())
        # banner_dir = dirname(BASE_DIR)/foxy-bg (main.py:2252); point BASE_DIR
        # at tmp/repo so writes land under tmp/foxy-bg.
        repo_dir = os.path.join(tmp, "repo")
        with patch.object(api_main, "BASE_DIR", repo_dir):
            result = await _call(db, **overrides)
        return result, db, os.path.join(tmp, "foxy-bg", f"{USER_ID}.png")

    def _merge_params(self, db):
        merges = db.params_for("merge_profile")
        self.assertEqual(len(merges), 1)
        return merges[0]

    async def test_clamp_low_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, db, bg_path = await self._run_happy(
                tmp, border_width=0, overlay_opacity=-10, blur_amount=-3)
            self.assertEqual(result["status"], "success")
            params = self._merge_params(db)
            self.assertEqual(params[0], USER_ID)
            self.assertEqual(params[3], 2)    # border_width lower bound
            self.assertEqual(params[4], 0)    # overlay_opacity lower bound
            self.assertEqual(params[6], 0)    # blur_amount lower bound
            self.assertTrue(os.path.exists(bg_path))

    async def test_clamp_high_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, db, bg_path = await self._run_happy(
                tmp, border_width=100, overlay_opacity=200, blur_amount=100)
            self.assertEqual(result["status"], "success")
            params = self._merge_params(db)
            self.assertEqual(params[3], 16)   # border_width upper bound
            self.assertEqual(params[4], 85)   # overlay_opacity upper bound
            self.assertEqual(params[6], 20)   # blur_amount upper bound
            self.assertTrue(os.path.exists(bg_path))

    async def test_clamp_inside_values_pass_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, db, bg_path = await self._run_happy(
                tmp, border_width=2, overlay_opacity=85, blur_amount=20)
            self.assertEqual(result["status"], "success")
            params = self._merge_params(db)
            self.assertEqual((params[3], params[4], params[6]), (2, 85, 20))
            with Image.open(bg_path) as saved:
                self.assertEqual(saved.size, (900, 250))


if __name__ == "__main__":
    unittest.main()
