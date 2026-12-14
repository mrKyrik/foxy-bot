"""Forms API tests: GET/POST/PUT/DELETE/summon ``/api/forms/{guild_id}``.

Scope (web/api/main.py:1844-1955):
- request without a token -> 401 (five endpoints)
- token without guild permission -> 403; ``read`` is valid on member GET, 403 on writes
  (``verify_write_access``, main.py:353-356)
- GET on a disconnected DB returns 200 ``[]`` (main.py:1863-1864); a type1 form never gets a ``roles``
  key, in type2 it is filled from ``form_roles`` (main.py:1873-1875)
- POST success (roles ignored in type1, written in type2) + duplicate -> 400
- PUT on a missing form -> 404; on success UPDATE + delete-and-rewrite of question/role children
  (the path ``form_id`` wins, the ``form_id`` in the body is ignored)
- DELETE deletes only ``custom_forms``, there is no existence check
- summon writes ``summon_form`` + JSON payload to ``web_actions``
- write endpoints on a disconnected DB return 500 with the owner (a member gets auth-first 403)

Pattern: tests/test_panel_auth_api.py (ASGI + real JWT, fake DB via ``patch.object``).
The live DB is not touched; production code is unchanged.
"""

import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import httpx
import jwt

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (sets up test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402
from web.api.main import JWT_SECRET, app  # noqa: E402

GUILD_ID = "999888777666555444"
USER_ID = "111222333444555666"
CHANNEL_ID = "333444555666777888"
TARGET_CHANNEL_ID = "444555666777888999"
ROLE_A = "555666777888999000"
ROLE_B = "666777888999000111"

WRITE_FORBIDDEN_DETAIL = "You do not have write permission to perform this action."
GUILD_FORBIDDEN_DETAIL = "You do not have permission to manage this server."
DB_FAILED_DETAIL = "Database connection failed"


def _make_token(*, allowed_guilds=(), owned_guilds=()) -> str:
    payload = {
        "type": "access",
        "user_id": USER_ID,
        "allowed_guilds": list(allowed_guilds),
        "owned_guilds": list(owned_guilds),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _owner_headers() -> dict:
    return {"Authorization": f"Bearer {_make_token(allowed_guilds=[GUILD_ID], owned_guilds=[GUILD_ID])}"}


def _member_headers() -> dict:
    """Member with guild access who is not the owner. Level is resolved from the fake DB."""
    return {"Authorization": f"Bearer {_make_token(allowed_guilds=[GUILD_ID])}"}


def _other_guild_headers() -> dict:
    return {"Authorization": f"Bearer {_make_token(allowed_guilds=['000111222333444555'])}"}


class _FakeCursor:
    """Responds to verify_guild_access + Forms handler queries based on the SQL."""

    def __init__(self, db):
        self._db = db
        self._kind = None
        self._params: list = []
        self.rowcount = 1

    async def execute(self, sql, params=None):
        self._db.executed.append((sql, params))
        self._params = list(params) if params is not None else []
        lowered = " ".join(str(sql).lower().split())
        if "from panel_access_controls" in lowered and "target_type = 'user'" in lowered:
            self._kind = "user_perm"       # 1st query of verify_guild_access
        elif "from user_current_roles" in lowered:
            self._kind = "roles"           # 2nd query of verify_guild_access
        elif "from panel_access_controls" in lowered and "target_type = 'role'" in lowered:
            self._kind = "role_perms"
        elif "select * from custom_forms" in lowered:
            self._kind = "forms_list"      # GET handler
        elif "select form_id from custom_forms" in lowered:
            self._kind = "form_exists"     # POST duplicate / PUT 404 check
        elif "select question_text from form_questions" in lowered:
            self._kind = "questions"       # GET handler child query
        elif "select role_id from form_roles" in lowered:
            self._kind = "form_roles_list"  # GET handler, only type2
        else:
            self._kind = "write"

    async def fetchone(self):
        if self._kind == "user_perm" and self._db.user_permission is not None:
            return {"permission_level": self._db.user_permission}
        if self._kind == "form_exists" and self._db.form_exists:
            # params: (guild_id, form_id)
            return {"form_id": self._params[1]}
        return None

    async def fetchall(self):
        if self._kind == "roles":
            return [{"role_id": role_id} for role_id in self._db.user_roles]
        if self._kind == "role_perms":
            return [{"permission_level": p} for p in self._db.role_permissions]
        if self._kind == "forms_list":
            # Return a copy: the handler mutates the row with questions/roles.
            return [dict(row) for row in self._db.forms_rows]
        if self._kind == "questions":
            form_id = self._params[1]
            return [{"question_text": q} for q in self._db.questions_by_form.get(form_id, ())]
        if self._kind == "form_roles_list":
            form_id = self._params[1]
            return [{"role_id": r} for r in self._db.roles_by_form.get(form_id, ())]
        return []


class _FakeDb:
    """test_panel_auth_api._FakeDb pattern + Forms fixtures and query recording.

    If ``conn`` is None, a disconnected-DB fake is simulated.
    """

    def __init__(self, *, conn=True, user_permission=None, user_roles=(),
                 role_permissions=(), forms_rows=(), questions_by_form=None,
                 roles_by_form=None, form_exists=False):
        self.conn = object() if conn else None
        self.user_permission = user_permission
        self.user_roles = tuple(user_roles)
        self.role_permissions = tuple(role_permissions)
        self.forms_rows = tuple(forms_rows)
        self.questions_by_form = dict(questions_by_form or {})
        self.roles_by_form = dict(roles_by_form or {})
        self.form_exists = form_exists
        self.executed = []
        self.committed = False

    def cursor(self):
        return _FakeCursor(self)

    async def commit(self):
        self.committed = True

    async def close(self):
        pass


class _FakeDbCtx:
    def __init__(self, db):
        self._db = db

    async def __aenter__(self):
        return self._db

    async def __aexit__(self, *a):
        return False


def _fake_connection_factory(db, calls):
    async def _get_db_connection(*a, **kw):
        calls.append(1)
        return _FakeDbCtx(db)

    return _get_db_connection


def _form_row(form_id, form_type):
    return {
        "form_id": form_id,
        "guild_id": GUILD_ID,
        "title": f"Form {form_id}",
        "channel_id": CHANNEL_ID,
        "form_type": form_type,
        "action_target": None,
        "auto_approve": 1,
    }


TYPE1_BODY = {
    "form_id": "basvuru",
    "title": "Başvuru Formu",
    "channel_id": CHANNEL_ID,
    "form_type": 1,
    "questions": ["Adınız?", "Yaşınız?"],
    # In type1, roles must not be written to form_roles even if present in the body (main.py:1897).
    "roles": [ROLE_A],
}

TYPE2_BODY = {
    "form_id": "rolform",
    "title": "Rol Formu",
    "channel_id": CHANNEL_ID,
    "form_type": 2,
    "questions": ["Rol tercihiniz?"],
    "roles": [ROLE_A, ROLE_B],
}


def _writes(db, *markers):
    return [(sql, params) for sql, params in db.executed
            if any(m in " ".join(str(sql).lower().split()) for m in markers)]


class TestFormsAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api_main.ip_request_counts.clear()
        self.transport = httpx.ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def _call_all_endpoints(self, headers):
        return {
            "GET": await self.client.get(f"/api/forms/{GUILD_ID}", headers=headers),
            "POST": await self.client.post(
                f"/api/forms/{GUILD_ID}", json=TYPE1_BODY, headers=headers),
            "PUT": await self.client.put(
                f"/api/forms/{GUILD_ID}/basvuru", json=TYPE1_BODY, headers=headers),
            "DELETE": await self.client.delete(
                f"/api/forms/{GUILD_ID}/basvuru", headers=headers),
            "SUMMON": await self.client.post(
                f"/api/forms/{GUILD_ID}/basvuru/summon",
                json={"target_channel_id": TARGET_CHANNEL_ID}, headers=headers),
        }

    def _patch_db(self, db):
        calls = []
        return patch.object(api_main, "get_db_connection",
                            _fake_connection_factory(db, calls)), calls

    # --------------------------------------------------------------- 401 / 403

    async def test_missing_token_returns_401_on_all_endpoints(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            responses = await self._call_all_endpoints(headers={})
        for method, res in responses.items():
            with self.subTest(method=method):
                self.assertEqual(res.status_code, 401)
        self.assertEqual(calls, [])  # auth rejects before the handler body and the DB

    async def test_guild_not_allowed_returns_403(self):
        db = _FakeDb()
        ctx, calls = self._patch_db(db)
        with ctx:
            get_res = await self.client.get(
                f"/api/forms/{GUILD_ID}", headers=_other_guild_headers())
            post_res = await self.client.post(
                f"/api/forms/{GUILD_ID}", json=TYPE1_BODY, headers=_other_guild_headers())
        for res in (get_res, post_res):
            self.assertEqual(res.status_code, 403)
            self.assertEqual(res.json().get("detail"), GUILD_FORBIDDEN_DETAIL)
        self.assertEqual(calls, [])

    async def test_read_member_can_get_but_writes_are_forbidden(self):
        db = _FakeDb(user_permission="read")
        ctx, _ = self._patch_db(db)
        with ctx:
            responses = await self._call_all_endpoints(headers=_member_headers())
        self.assertEqual(responses["GET"].status_code, 200)
        self.assertEqual(responses["GET"].json(), [])
        for method in ("POST", "PUT", "DELETE", "SUMMON"):
            with self.subTest(method=method):
                self.assertEqual(responses[method].status_code, 403)
                self.assertEqual(responses[method].json().get("detail"),
                                 WRITE_FORBIDDEN_DETAIL)
        self.assertFalse(_writes(db, "insert", "update", "delete"))
        self.assertFalse(db.committed)

    async def test_write_member_via_role_permission_can_post(self):
        """A member with write via a role can write (verify_guild_access:323-342)."""
        db = _FakeDb(user_roles=(ROLE_A,), role_permissions=("write",))
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/forms/{GUILD_ID}", json=TYPE2_BODY, headers=_member_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success", "form_id": "rolform"})

    # -------------------------------------------------------------------- GET

    async def test_get_without_db_connection_returns_empty_list(self):
        db = _FakeDb(conn=False)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.get(f"/api/forms/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), [])
        self.assertEqual(db.executed, [])

    async def test_get_enriches_questions_and_type2_roles_only(self):
        rows = (_form_row("basvuru", 1), _form_row("rolform", 2))
        db = _FakeDb(
            forms_rows=rows,
            questions_by_form={
                "basvuru": ("Adınız?", "Yaşınız?"),
                "rolform": ("Rol tercihiniz?",),
            },
            roles_by_form={"rolform": (ROLE_A, ROLE_B)},
        )
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.get(f"/api/forms/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        forms = res.json()
        self.assertEqual([f["form_id"] for f in forms], ["basvuru", "rolform"])
        self.assertEqual(forms[0]["questions"], ["Adınız?", "Yaşınız?"])
        self.assertNotIn("roles", forms[0])  # the key is never added in type1
        self.assertEqual(forms[1]["questions"], ["Rol tercihiniz?"])
        self.assertEqual(forms[1]["roles"], [ROLE_A, ROLE_B])
        # Fixture not polluted: the handler mutates copies.
        self.assertNotIn("questions", db.forms_rows[0])

    async def test_get_empty_db_with_connection_returns_empty_list(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.get(f"/api/forms/{GUILD_ID}", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), [])

    # ------------------------------------------------------------------- POST

    async def test_post_type1_success_ignores_roles(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/forms/{GUILD_ID}", json=TYPE1_BODY, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success", "form_id": "basvuru"})
        self.assertTrue(db.committed)
        form_inserts = _writes(db, "insert into custom_forms")
        self.assertEqual(len(form_inserts), 1)
        self.assertEqual(form_inserts[0][1],
                         ("basvuru", GUILD_ID, "Başvuru Formu", CHANNEL_ID, 1, None, 1))
        question_inserts = _writes(db, "insert into form_questions")
        self.assertEqual([p for _, p in question_inserts],
                         [("basvuru", GUILD_ID, "Adınız?"),
                          ("basvuru", GUILD_ID, "Yaşınız?")])
        self.assertEqual(_writes(db, "insert into form_roles"), [])

    async def test_post_type2_success_inserts_roles(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/forms/{GUILD_ID}", json=TYPE2_BODY, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success", "form_id": "rolform"})
        self.assertTrue(db.committed)
        role_inserts = _writes(db, "insert into form_roles")
        self.assertEqual([p for _, p in role_inserts],
                         [("rolform", GUILD_ID, ROLE_A),
                          ("rolform", GUILD_ID, ROLE_B)])

    async def test_post_duplicate_form_id_returns_400(self):
        db = _FakeDb(form_exists=True)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/forms/{GUILD_ID}", json=TYPE1_BODY, headers=_owner_headers())
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json().get("detail"), "This Form ID is already in use.")
        self.assertEqual(_writes(db, "insert"), [])
        self.assertFalse(db.committed)

    # -------------------------------------------------------------------- PUT

    async def test_put_missing_form_returns_404(self):
        db = _FakeDb(form_exists=False)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.put(
                f"/api/forms/{GUILD_ID}/yok", json=TYPE1_BODY, headers=_owner_headers())
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json().get("detail"), "Form not found.")
        self.assertEqual(_writes(db, "insert", "update", "delete"), [])
        self.assertFalse(db.committed)

    async def test_put_success_replaces_children_using_path_form_id(self):
        # The form_id in the body ("rolform") is ignored; the path id ("basvuru") wins.
        body = {**TYPE2_BODY, "title": "Yeni Başlık"}
        db = _FakeDb(form_exists=True)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.put(
                f"/api/forms/{GUILD_ID}/basvuru", json=body, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success", "form_id": "basvuru"})
        self.assertTrue(db.committed)

        updates = _writes(db, "update custom_forms")
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0][1],
                         ("Yeni Başlık", CHANNEL_ID, 2, None, 1, GUILD_ID, "basvuru"))
        child_deletes = _writes(db, "delete from form_questions", "delete from form_roles")
        self.assertEqual([p for _, p in child_deletes],
                         [(GUILD_ID, "basvuru"), (GUILD_ID, "basvuru")])
        question_inserts = _writes(db, "insert into form_questions")
        self.assertEqual([p for _, p in question_inserts],
                         [("basvuru", GUILD_ID, "Rol tercihiniz?")])
        role_inserts = _writes(db, "insert into form_roles")
        self.assertEqual([p for _, p in role_inserts],
                         [("basvuru", GUILD_ID, ROLE_A), ("basvuru", GUILD_ID, ROLE_B)])

    async def test_put_type1_success_does_not_insert_roles(self):
        db = _FakeDb(form_exists=True)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.put(
                f"/api/forms/{GUILD_ID}/basvuru", json=TYPE1_BODY, headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(_writes(db, "insert into form_roles"), [])
        self.assertEqual(len(_writes(db, "insert into form_questions")), 2)

    # ----------------------------------------------------------------- DELETE

    async def test_delete_success_deletes_only_custom_form(self):
        db = _FakeDb(form_exists=True)  # no existence check; same result anyway
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/forms/{GUILD_ID}/basvuru", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)
        self.assertEqual(len(db.executed), 1)
        sql, params = db.executed[0]
        self.assertIn("DELETE FROM custom_forms", sql)
        self.assertEqual(params, (GUILD_ID, "basvuru"))

    async def test_delete_missing_form_still_returns_success(self):
        db = _FakeDb(form_exists=False)
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.delete(
                f"/api/forms/{GUILD_ID}/yok", headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success"})
        self.assertTrue(db.committed)

    # ----------------------------------------------------------------- summon

    async def test_summon_success_writes_web_actions_payload(self):
        db = _FakeDb()
        ctx, _ = self._patch_db(db)
        with ctx:
            res = await self.client.post(
                f"/api/forms/{GUILD_ID}/rolform/summon",
                json={"target_channel_id": TARGET_CHANNEL_ID},
                headers=_owner_headers())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "success", "message": "Form triggered."})
        self.assertTrue(db.committed)
        inserts = _writes(db, "insert into web_actions")
        self.assertEqual(len(inserts), 1)
        sql, params = inserts[0]
        self.assertIn("INSERT INTO web_actions (guild_id, action_type, payload)", sql)
        self.assertEqual(params[0], GUILD_ID)
        self.assertEqual(params[1], "summon_form")
        self.assertEqual(json.loads(params[2]),
                         {"form_id": "rolform", "target_channel_id": TARGET_CHANNEL_ID})

    # ------------------------------------------------------- disconnected DB 500

    async def test_write_endpoints_without_db_connection_return_500(self):
        """The owner token skips the auth DB; the handler falls to 500 (main.py:1883 et seq.)."""
        db = _FakeDb(conn=False)
        ctx, _ = self._patch_db(db)
        with ctx:
            responses = {
                "POST": await self.client.post(
                    f"/api/forms/{GUILD_ID}", json=TYPE1_BODY, headers=_owner_headers()),
                "PUT": await self.client.put(
                    f"/api/forms/{GUILD_ID}/basvuru", json=TYPE1_BODY,
                    headers=_owner_headers()),
                "DELETE": await self.client.delete(
                    f"/api/forms/{GUILD_ID}/basvuru", headers=_owner_headers()),
                "SUMMON": await self.client.post(
                    f"/api/forms/{GUILD_ID}/basvuru/summon",
                    json={"target_channel_id": TARGET_CHANNEL_ID},
                    headers=_owner_headers()),
            }
        for method, res in responses.items():
            with self.subTest(method=method):
                self.assertEqual(res.status_code, 500)
                self.assertEqual(res.json().get("detail"), DB_FAILED_DETAIL)
        self.assertEqual(db.executed, [])
        self.assertFalse(db.committed)


if __name__ == "__main__":
    unittest.main()
