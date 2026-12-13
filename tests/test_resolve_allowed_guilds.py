"""Tests for resolve_allowed_guilds (web/api/main.py:703-763).

Pinned behavior:
- eligible chain: bot guilds > DB ``kumiho_guilds`` > ``None`` (no filter)
- bot-owner injection: bot guilds the user is not a member of are also seen
  (``setdefault``; the user's record wins); a non-owner user does not see them
- permission decision: bot owner / guild owner / ``0x20`` (MANAGE_GUILD) / ``0x8``
  (ADMINISTRATOR) -> access; if none of these, the mod-role member-fetch path (``elif``)
- mod-role path: skipped if there is no ``bot_token``; member fetch errors/status != 200
  are swallowed; access is not granted if there is no role intersection
- error swallowing: a bot guild fetch error falls back to the DB;
  an error from ``fetch_kumiho_db_data``, however, propagates (outside the try, main.py:715)
- output branches: ``owned_guilds`` (guild owner OR bot owner),
  icon URL (``None`` if absent), ``formatted_guilds`` contains only allowed guilds

Call sites (impact analysis): main.py:833 (discord callback) and main.py:882
(refresh); both write the triple output to JWT claims (``allowed_guilds`` /
``owned_guilds`` / ``guilds_data``). No string dispatch/getattr usage
or other calls to this function were found.

Pattern: tests/test_panel_auth_api.py (``patch.object`` + ``AsyncMock``
``fetch_kumiho_db_data`` + fake aiohttp session + ``patch.dict``
for OWNER_ID/DISCORD_TOKEN). No live DB/network is touched.
"""

import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (sets the test JWT_SECRET default before importing web.api.main)
from web.api import main as api_main  # noqa: E402

USER_ID = "111222333444555666"
BOT_OWNER_ID = "999000111222333444"
BOT_TOKEN = "test-bot-token"

BOT_GUILDS_URL = "https://discord.com/api/v10/users/@me/guilds"


def _member_url(guild_id, user_id=USER_ID):
    return f"https://discord.com/api/v10/guilds/{guild_id}/members/{user_id}"


def _guild(gid, *, name="Sunucu", icon=None, owner=False, perms=0):
    return {"id": gid, "name": name, "icon": icon,
            "owner": owner, "permissions": perms}


class _FakeResp:
    """Fake aiohttp response: ``async with session.get(...) as res``."""

    def __init__(self, status=200, payload=None, exc=None):
        self.status = status
        self._payload = payload
        self._exc = exc

    async def __aenter__(self):
        if self._exc is not None:
            raise self._exc
        return self

    async def __aexit__(self, *a):
        return False

    async def json(self):
        return self._payload


class _FakeSession:
    """Fake aiohttp session routing URLs to _FakeResp; records calls."""

    def __init__(self, routes=None):
        self.routes = dict(routes or {})
        self.calls = []  # (url, headers, timeout)

    def get(self, url, headers=None, timeout=None):
        self.calls.append((url, headers, timeout))
        return self.routes.get(url, _FakeResp(status=404, payload={}))

    @property
    def urls(self):
        return [url for url, _h, _t in self.calls]


class TestResolveAllowedGuilds(unittest.IsolatedAsyncioTestCase):
    async def _resolve(self, *, user_guilds, db_guilds=(), mod_roles=None,
                       bot_resp=None, member_resps=None, session=None,
                       user_id=USER_ID, owner_id=BOT_OWNER_ID,
                       token=BOT_TOKEN, db_exc=None):
        """Calls the function with a fake session/DB/env.

        Returns: ((allowed, owned, formatted), session, fetch_mock)
        ``token=None`` -> DISCORD_TOKEN is removed from the env;
        ``owner_id=None`` -> OWNER_ID is removed from the env.
        """
        if session is None:
            routes = {}
            if bot_resp is not None:
                routes[BOT_GUILDS_URL] = bot_resp
            for gid, resp in (member_resps or {}).items():
                routes[_member_url(gid, user_id)] = resp
            session = _FakeSession(routes)
        fetch = AsyncMock(
            side_effect=db_exc,
            return_value=(set(db_guilds), dict(mod_roles or {})),
        )
        env = {}
        if owner_id is not None:
            env["OWNER_ID"] = owner_id
        if token is not None:
            env["DISCORD_TOKEN"] = token
        with patch.object(api_main, "fetch_kumiho_db_data", fetch), \
                patch.dict(os.environ, env, clear=True):
            result = await api_main.resolve_allowed_guilds(
                session, {"id": user_id}, user_guilds)
        return result, session, fetch

    # ------------------------------------------------- eligible chain

    async def test_bot_guilds_win_over_db_guilds(self):
        """If bot_guilds is non-empty, the DB list is ignored (main.py:727)."""
        bot = [_guild("1", owner=True), _guild("2", perms=0x20)]
        user = [_guild("1", owner=True), _guild("2", perms=0x20),
                _guild("3", owner=True)]  # 3: in DB, not in bot -> filtered out
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"3"},
            bot_resp=_FakeResp(200, bot))
        self.assertEqual(allowed, ["1", "2"])
        self.assertEqual(owned, ["1"])
        self.assertEqual([g["id"] for g in formatted], ["1", "2"])

    async def test_bot_fetch_non200_falls_back_to_db_guilds(self):
        user = [_guild("1", owner=True), _guild("2", owner=True)]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"2"},
            bot_resp=_FakeResp(403, {}))
        self.assertEqual(allowed, ["2"])

    async def test_bot_fetch_error_falls_back_to_db_guilds(self):
        """Bot guild fetch error is swallowed and the DB fallback is used (724-725)."""
        user = [_guild("1", owner=True), _guild("2", owner=True)]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"1", "2"},
            bot_resp=_FakeResp(exc=RuntimeError("SECRET_NET_DOWN")))
        self.assertEqual(allowed, ["1", "2"])

    async def test_empty_bot_guilds_falls_back_to_db_guilds(self):
        """Bot returns 200 but an empty list -> falsy, the DB chain kicks in (727)."""
        user = [_guild("1", owner=True), _guild("2", owner=True)]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"2"},
            bot_resp=_FakeResp(200, []))
        self.assertEqual(allowed, ["2"])

    async def test_no_bot_no_db_means_no_filter(self):
        """If both are empty, eligible is None -> no filter is applied (727, 738).

        The permission decision still applies: unauthorized members are
        filtered out, owners remain.
        """
        user = [_guild("1", owner=True), _guild("2", perms=0)]
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=user, db_guilds=set(),
            bot_resp=_FakeResp(200, []))
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, ["1"])
        self.assertEqual([g["id"] for g in formatted], ["1"])

    async def test_without_bot_token_db_guilds_filter_without_any_fetch(self):
        """If there is no DISCORD_TOKEN, no bot fetch is made at all; the DB filter suffices."""
        user = [_guild("1", owner=True), _guild("2", owner=True)]
        (allowed, _o, _fmt), session, _f = await self._resolve(
            user_guilds=user, db_guilds={"1"}, token=None,
            bot_resp=_FakeResp(200, [_guild("2", owner=True)]))
        self.assertEqual(allowed, ["1"])
        self.assertEqual(session.calls, [])

    async def test_fetch_kumiho_db_data_awaited_once(self):
        _r, _s, fetch = await self._resolve(
            user_guilds=[_guild("1", owner=True)], db_guilds={"1"},
            bot_resp=_FakeResp(200, [_guild("1", owner=True)]))
        fetch.assert_awaited_once_with()

    async def test_db_fetch_error_propagates(self):
        """fetch_kumiho_db_data is called outside the try (715): errors propagate."""
        with self.assertRaises(RuntimeError):
            await self._resolve(
                user_guilds=[_guild("1", owner=True)],
                db_exc=RuntimeError("SECRET_DB_DOWN"))

    # ------------------------------------------------- bot-owner injection

    async def test_bot_owner_sees_bot_guild_he_is_not_member_of(self):
        """The bot owner sees a bot guild they are not a member of (730-732)."""
        bot = [_guild("9", name="BotSunucusu", icon="abc123",
                      owner=False, perms=0)]
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=[], bot_resp=_FakeResp(200, bot),
            user_id=BOT_OWNER_ID)
        self.assertEqual(allowed, ["9"])
        # The bot owner also enters owned_guilds (759: is_owner or is_bot_owner).
        self.assertEqual(owned, ["9"])
        self.assertEqual(formatted, [{
            "id": "9", "name": "BotSunucusu",
            "icon": "https://cdn.discordapp.com/icons/9/abc123.png",
        }])

    async def test_non_owner_does_not_get_bot_guild_injection(self):
        bot = [_guild("9", owner=True)]
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=[], bot_resp=_FakeResp(200, bot))
        self.assertEqual((allowed, owned, formatted), ([], [], []))

    async def test_bot_owner_injection_keeps_user_guild_record(self):
        """setdefault (732): if the same id is in both the user and bot lists,
        the user's record (name/icon) wins."""
        bot = [_guild("9", name="BotAdi", icon="boticon")]
        user = [_guild("9", name="KullaniciAdi", icon=None, perms=0)]
        (allowed, _o, formatted), _s, _f = await self._resolve(
            user_guilds=user, bot_resp=_FakeResp(200, bot),
            user_id=BOT_OWNER_ID)
        self.assertEqual(allowed, ["9"])
        self.assertEqual(formatted, [
            {"id": "9", "name": "KullaniciAdi", "icon": None}])

    async def test_bot_owner_still_filtered_by_eligible(self):
        """If the bot fetch fails, there is no injection either; the DB filter
        binds the bot owner too, but the permission decision grants the
        bot owner access everywhere."""
        user = [_guild("1", perms=0), _guild("2", perms=0x20)]
        (allowed, owned, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"1"},
            bot_resp=_FakeResp(exc=RuntimeError("down")),
            user_id=BOT_OWNER_ID)
        # "2" is outside eligible (filtered out even for the bot owner, 738);
        # "1" is allowed despite perms=0 because they are the bot owner (743).
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, ["1"])

    async def test_bot_owner_id_compared_as_string(self):
        """Even if the user id arrives as an int, it matches the env string via str() (712)."""
        (allowed, owned, _fmt), _s, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)],
            bot_resp=_FakeResp(200, [_guild("1")]),
            user_id=12345, owner_id="12345")
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, ["1"])

    async def test_owner_env_unset_means_no_bot_owner(self):
        user = [_guild("1", perms=0)]
        (allowed, owned, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"1"}, owner_id=None,
            token=None)
        self.assertEqual((allowed, owned), ([], []))

    # ------------------------------------------------- permission-decision branches

    async def test_permission_bits_grant_access(self):
        """0x20 (MANAGE_GUILD) and 0x8 (ADMINISTRATOR) each suffice on their own (743)."""
        for perms in (0x20, 0x8, 0x20 | 0x8, 0x20 | 0x10):
            with self.subTest(perms=hex(perms)):
                (allowed, owned, _fmt), _s, _f = await self._resolve(
                    user_guilds=[_guild("1", perms=perms)],
                    bot_resp=_FakeResp(200, [_guild("1")]))
                self.assertEqual(allowed, ["1"])
                self.assertEqual(owned, [])  # granted via a permission does not count as owned

    async def test_unrelated_permission_bits_do_not_grant(self):
        for perms in (0, 0x10, 0x4, 0x2):
            with self.subTest(perms=hex(perms)):
                (allowed, owned, formatted), _s, _f = await self._resolve(
                    user_guilds=[_guild("1", perms=perms)],
                    bot_resp=_FakeResp(200, [_guild("1")]))
                self.assertEqual((allowed, owned, formatted), ([], [], []))

    async def test_guild_owner_grants_and_marks_owned(self):
        (allowed, owned, _fmt), _s, _f = await self._resolve(
            user_guilds=[_guild("1", owner=True, perms=0)],
            bot_resp=_FakeResp(200, [_guild("1")]))
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, ["1"])

    async def test_permissions_string_is_coerced_and_missing_defaults_zero(self):
        """int(g.get('permissions', 0)) (740): '32' works, a missing key defaults to 0."""
        as_str = _guild("1")
        as_str["permissions"] = "32"
        missing = _guild("2")
        del missing["permissions"]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=[as_str, missing],
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2")]))
        self.assertEqual(allowed, ["1"])

    async def test_int_guild_ids_are_normalized_to_str(self):
        """candidates str(g['id']) (729): int ids become strings in the output."""
        (allowed, _o, formatted), _s, _f = await self._resolve(
            user_guilds=[_guild(42, owner=True)],
            bot_resp=_FakeResp(200, [_guild(42)]))
        self.assertEqual(allowed, ["42"])
        self.assertEqual(formatted[0]["id"], "42")

    # ------------------------------------------------- mod-role path

    async def test_mod_role_intersection_grants_access(self):
        """If perms are insufficient, a member fetch is made and a role intersection grants access (745-754)."""
        member = _FakeResp(200, {"roles": ["555", "777"]})
        (allowed, owned, _fmt), session, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)],
            bot_resp=_FakeResp(200, [_guild("1")]),
            mod_roles={"1": {"555"}},
            member_resps={"1": member})
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, [])  # access via a mod role does not count as owned (759)
        self.assertIn(_member_url("1"), session.urls)
        url, headers, timeout = session.calls[-1]
        self.assertEqual(url, _member_url("1"))
        self.assertEqual(headers, {"Authorization": f"Bot {BOT_TOKEN}"})
        self.assertEqual(timeout, 5)

    async def test_mod_role_without_intersection_denies(self):
        member = _FakeResp(200, {"roles": ["999"]})
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)],
            bot_resp=_FakeResp(200, [_guild("1")]),
            mod_roles={"1": {"555"}},
            member_resps={"1": member})
        self.assertEqual(allowed, [])

    async def test_mod_role_path_skipped_without_bot_token(self):
        """Without a bot_token the mod path is skipped (745) and no fetch is made."""
        member = _FakeResp(200, {"roles": ["555"]})
        (allowed, _o, _fmt), session, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)], db_guilds={"1"},
            mod_roles={"1": {"555"}}, token=None,
            member_resps={"1": member})
        self.assertEqual(allowed, [])
        self.assertEqual(session.calls, [])

    async def test_mod_role_path_not_tried_when_perm_already_grants(self):
        """elif chain (743-745): if 0x20 is present, no member fetch is made."""
        (allowed, _o, _fmt), session, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0x20)],
            bot_resp=_FakeResp(200, [_guild("1")]),
            mod_roles={"1": {"555"}},
            member_resps={"1": _FakeResp(200, {"roles": ["555"]})})
        self.assertEqual(allowed, ["1"])
        self.assertEqual(session.urls, [BOT_GUILDS_URL])

    async def test_mod_role_for_other_guild_triggers_no_fetch(self):
        user = [_guild("1", perms=0), _guild("2", perms=0)]
        (allowed, _o, _fmt), session, _f = await self._resolve(
            user_guilds=user,
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2")]),
            mod_roles={"2": {"555"}},
            member_resps={"2": _FakeResp(200, {"roles": ["555"]})})
        self.assertEqual(allowed, ["2"])
        self.assertNotIn(_member_url("1"), session.urls)

    async def test_mod_role_member_non200_denies(self):
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)],
            bot_resp=_FakeResp(200, [_guild("1")]),
            mod_roles={"1": {"555"}},
            member_resps={"1": _FakeResp(404, {})})
        self.assertEqual(allowed, [])

    async def test_mod_role_member_error_swallowed_and_loop_continues(self):
        """Member fetch errors are swallowed (755-756); processing continues with the next guild."""
        user = [_guild("1", perms=0), _guild("2", owner=True)]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=user,
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2")]),
            mod_roles={"1": {"555"}},
            member_resps={"1": _FakeResp(exc=RuntimeError("SECRET_MEMBER_DOWN"))})
        self.assertEqual(allowed, ["2"])

    async def test_mod_role_works_even_when_bot_guild_fetch_failed(self):
        """Even if the bot guild fetch fails, the token is still used for the member fetch;
        in this case eligible comes from the DB list."""
        (allowed, _o, _fmt), session, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)], db_guilds={"1"},
            bot_resp=_FakeResp(exc=RuntimeError("down")),
            mod_roles={"1": {"555"}},
            member_resps={"1": _FakeResp(200, {"roles": ["555"]})})
        self.assertEqual(allowed, ["1"])
        self.assertIn(_member_url("1"), session.urls)

    # ------------------------------------------------- icon / formatted output

    async def test_icon_url_built_when_icon_present(self):
        (allowed, _o, formatted), _s, _f = await self._resolve(
            user_guilds=[_guild("1", name="A", icon="0099aa", owner=True)],
            bot_resp=_FakeResp(200, [_guild("1")]))
        self.assertEqual(allowed, ["1"])
        self.assertEqual(formatted, [{
            "id": "1", "name": "A",
            "icon": "https://cdn.discordapp.com/icons/1/0099aa.png",
        }])

    async def test_icon_none_when_missing_or_falsy(self):
        missing = _guild("2", owner=True)
        del missing["icon"]
        user = [_guild("1", icon=None, owner=True), missing,
                _guild("3", icon="", owner=True)]
        (allowed, _o, formatted), _s, _f = await self._resolve(
            user_guilds=user,
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2"), _guild("3")]))
        self.assertEqual(allowed, ["1", "2", "3"])
        self.assertEqual([g["icon"] for g in formatted], [None, None, None])

    async def test_formatted_only_allowed_and_preserves_candidate_order(self):
        user = [_guild("1", name="Bir", owner=True),
                _guild("2", name="Iki", perms=0),       # unauthorized -> excluded
                _guild("3", name="Uc", perms=0x8)]
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=user,
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2"), _guild("3")]))
        self.assertEqual(allowed, ["1", "3"])
        self.assertEqual(owned, ["1"])
        self.assertEqual([g["name"] for g in formatted], ["Bir", "Uc"])


if __name__ == "__main__":
    unittest.main()
