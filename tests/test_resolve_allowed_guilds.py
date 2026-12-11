"""resolve_allowed_guilds testleri (web/api/main.py:703-763).

Pinlenen davranış:
- eligible zinciri: bot guild'leri > DB ``kumiho_guilds`` > ``None`` (filtre yok)
- bot sahibi enjeksiyonu: kullanıcının üyesi olmadığı bot guild'leri de görülür
  (``setdefault``; kullanıcı kaydı kazanır), sahibi olmayan kullanıcı görmez
- yetki kararı: bot sahibi / guild sahibi / ``0x20`` (MANAGE_GUILD) / ``0x8``
  (ADMINISTRATOR) -> erişim; hiçbiri yoksa mod-rolü üye-fetch yolu (``elif``)
- mod-rolü yolu: ``bot_token`` yoksa atlanır, üye fetch hatası/status!=200
  yutulur, rol kesişimi yoksa erişim verilmez
- hata yutma: bot guild fetch hatası DB fallback'ine düşürür;
  ``fetch_kumiho_db_data`` hatası ise yükselir (try dışında, main.py:715)
- çıktı dalları: ``owned_guilds`` (guild sahibi VEYA bot sahibi),
  icon URL'si (yoksa ``None``), ``formatted_guilds`` yalnız izinlileri içerir

Çağrı yerleri (etki analizi): main.py:833 (discord callback) ve main.py:882
(refresh); ikisi de üçlü çıktıyı JWT claim'lerine (``allowed_guilds`` /
``owned_guilds`` / ``guilds_data``) yazar. String dispatch/getattr kullanımı
ve bu fonksiyona başka çağrı bulunmamıştır.

Desen: tests/test_panel_auth_api.py (``patch.object`` + ``AsyncMock``
``fetch_kumiho_db_data`` + sahte aiohttp session + ``patch.dict`` ile
OWNER_ID/DISCORD_TOKEN). Canlı DB/ağa dokunulmaz.
"""

import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for _p in (PROJECT_ROOT, os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dbtools  # noqa: E402  (test JWT_SECRET varsayılanını web.api.main import'undan önce kurar)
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
    """aiohttp response taklidi: ``async with session.get(...) as res``."""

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
    """URL -> _FakeResp yönlendiren sahte aiohttp session; çağrıları kaydeder."""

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
        """Fonksiyonu sahte session/DB/env ile çağırır.

        Döndürür: ((allowed, owned, formatted), session, fetch_mock)
        ``token=None`` -> DISCORD_TOKEN env'den kaldırılır;
        ``owner_id=None`` -> OWNER_ID env'den kaldırılır.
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

    # ------------------------------------------------- eligible zinciri

    async def test_bot_guilds_win_over_db_guilds(self):
        """bot_guilds doluysa DB listesi yok sayılır (main.py:727)."""
        bot = [_guild("1", owner=True), _guild("2", perms=0x20)]
        user = [_guild("1", owner=True), _guild("2", perms=0x20),
                _guild("3", owner=True)]  # 3: DB'de var, bot'ta yok -> elenir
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
        """Bot guild fetch hatası yutulur, DB fallback'i kullanılır (724-725)."""
        user = [_guild("1", owner=True), _guild("2", owner=True)]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"1", "2"},
            bot_resp=_FakeResp(exc=RuntimeError("SECRET_NET_DOWN")))
        self.assertEqual(allowed, ["1", "2"])

    async def test_empty_bot_guilds_falls_back_to_db_guilds(self):
        """Bot 200 ama boş liste -> falsy, DB zinciri devreye girer (727)."""
        user = [_guild("1", owner=True), _guild("2", owner=True)]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"2"},
            bot_resp=_FakeResp(200, []))
        self.assertEqual(allowed, ["2"])

    async def test_no_bot_no_db_means_no_filter(self):
        """İkisi de boşsa eligible None -> filtre uygulanmaz (727, 738).

        Yetki kararı yine geçerlidir: yetkisiz üye elenir, sahip kalır.
        """
        user = [_guild("1", owner=True), _guild("2", perms=0)]
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=user, db_guilds=set(),
            bot_resp=_FakeResp(200, []))
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, ["1"])
        self.assertEqual([g["id"] for g in formatted], ["1"])

    async def test_without_bot_token_db_guilds_filter_without_any_fetch(self):
        """DISCORD_TOKEN yoksa bot fetch hiç yapılmaz, DB filtresi yeter."""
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
        """fetch_kumiho_db_data try dışında çağrılır (715): hata yükselir."""
        with self.assertRaises(RuntimeError):
            await self._resolve(
                user_guilds=[_guild("1", owner=True)],
                db_exc=RuntimeError("SECRET_DB_DOWN"))

    # ------------------------------------------------- bot sahibi enjeksiyonu

    async def test_bot_owner_sees_bot_guild_he_is_not_member_of(self):
        """Bot sahibi, üyesi olmadığı bot guild'ini görür (730-732)."""
        bot = [_guild("9", name="BotSunucusu", icon="abc123",
                      owner=False, perms=0)]
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=[], bot_resp=_FakeResp(200, bot),
            user_id=BOT_OWNER_ID)
        self.assertEqual(allowed, ["9"])
        # Bot sahibi owned_guilds'e de girer (759: is_owner or is_bot_owner).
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
        """setdefault (732): aynı id hem user hem bot listesindeyse
        kullanıcının kaydı (ad/icon) kazanır."""
        bot = [_guild("9", name="BotAdi", icon="boticon")]
        user = [_guild("9", name="KullaniciAdi", icon=None, perms=0)]
        (allowed, _o, formatted), _s, _f = await self._resolve(
            user_guilds=user, bot_resp=_FakeResp(200, bot),
            user_id=BOT_OWNER_ID)
        self.assertEqual(allowed, ["9"])
        self.assertEqual(formatted, [
            {"id": "9", "name": "KullaniciAdi", "icon": None}])

    async def test_bot_owner_still_filtered_by_eligible(self):
        """Bot fetch başarısızsa enjeksiyon da olmaz; DB filtresi bot
        sahibini de bağlar, ama yetki kararı bot sahibine her yerde geçer."""
        user = [_guild("1", perms=0), _guild("2", perms=0x20)]
        (allowed, owned, _fmt), _s, _f = await self._resolve(
            user_guilds=user, db_guilds={"1"},
            bot_resp=_FakeResp(exc=RuntimeError("down")),
            user_id=BOT_OWNER_ID)
        # "2" eligible dışında (bot sahibi olsa da elenir, 738);
        # "1" perms=0 olmasına rağmen bot sahibi olduğu için izinli (743).
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, ["1"])

    async def test_bot_owner_id_compared_as_string(self):
        """user id int gelse de env string'iyle str() üzerinden eşleşir (712)."""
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

    # ------------------------------------------------- yetki kararı dalları

    async def test_permission_bits_grant_access(self):
        """0x20 (MANAGE_GUILD) ve 0x8 (ADMINISTRATOR) tek başına yeter (743)."""
        for perms in (0x20, 0x8, 0x20 | 0x8, 0x20 | 0x10):
            with self.subTest(perms=hex(perms)):
                (allowed, owned, _fmt), _s, _f = await self._resolve(
                    user_guilds=[_guild("1", perms=perms)],
                    bot_resp=_FakeResp(200, [_guild("1")]))
                self.assertEqual(allowed, ["1"])
                self.assertEqual(owned, [])  # perm ile gelen sahip değildir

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
        """int(g.get('permissions', 0)) (740): '32' çalışır, eksik anahtar 0."""
        as_str = _guild("1")
        as_str["permissions"] = "32"
        missing = _guild("2")
        del missing["permissions"]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=[as_str, missing],
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2")]))
        self.assertEqual(allowed, ["1"])

    async def test_int_guild_ids_are_normalized_to_str(self):
        """candidates str(g['id']) (729): int id'ler çıktıda string olur."""
        (allowed, _o, formatted), _s, _f = await self._resolve(
            user_guilds=[_guild(42, owner=True)],
            bot_resp=_FakeResp(200, [_guild(42)]))
        self.assertEqual(allowed, ["42"])
        self.assertEqual(formatted[0]["id"], "42")

    # ------------------------------------------------- mod rolü yolu

    async def test_mod_role_intersection_grants_access(self):
        """perms yetersizse üye fetch'i yapılır, rol kesişimi erişim verir (745-754)."""
        member = _FakeResp(200, {"roles": ["555", "777"]})
        (allowed, owned, _fmt), session, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)],
            bot_resp=_FakeResp(200, [_guild("1")]),
            mod_roles={"1": {"555"}},
            member_resps={"1": member})
        self.assertEqual(allowed, ["1"])
        self.assertEqual(owned, [])  # mod rolüyle gelen owned sayılmaz (759)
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
        """bot_token yoksa mod yolu atlanır (745), fetch hiç yapılmaz."""
        member = _FakeResp(200, {"roles": ["555"]})
        (allowed, _o, _fmt), session, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)], db_guilds={"1"},
            mod_roles={"1": {"555"}}, token=None,
            member_resps={"1": member})
        self.assertEqual(allowed, [])
        self.assertEqual(session.calls, [])

    async def test_mod_role_path_not_tried_when_perm_already_grants(self):
        """elif zinciri (743-745): 0x20 varsa üye fetch'i yapılmaz."""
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
        """Üye fetch hatası yutulur (755-756); sonraki guild işlenmeye devam eder."""
        user = [_guild("1", perms=0), _guild("2", owner=True)]
        (allowed, _o, _fmt), _s, _f = await self._resolve(
            user_guilds=user,
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2")]),
            mod_roles={"1": {"555"}},
            member_resps={"1": _FakeResp(exc=RuntimeError("SECRET_MEMBER_DOWN"))})
        self.assertEqual(allowed, ["2"])

    async def test_mod_role_works_even_when_bot_guild_fetch_failed(self):
        """Bot guild fetch'i patlasa da token üye fetch'inde hâlâ kullanılır;
        eligible bu durumda DB listesinden gelir."""
        (allowed, _o, _fmt), session, _f = await self._resolve(
            user_guilds=[_guild("1", perms=0)], db_guilds={"1"},
            bot_resp=_FakeResp(exc=RuntimeError("down")),
            mod_roles={"1": {"555"}},
            member_resps={"1": _FakeResp(200, {"roles": ["555"]})})
        self.assertEqual(allowed, ["1"])
        self.assertIn(_member_url("1"), session.urls)

    # ------------------------------------------------- icon / formatted çıktı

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
                _guild("2", name="Iki", perms=0),       # yetkisiz -> yok
                _guild("3", name="Uc", perms=0x8)]
        (allowed, owned, formatted), _s, _f = await self._resolve(
            user_guilds=user,
            bot_resp=_FakeResp(200, [_guild("1"), _guild("2"), _guild("3")]))
        self.assertEqual(allowed, ["1", "3"])
        self.assertEqual(owned, ["1"])
        self.assertEqual([g["name"] for g in formatted], ["Bir", "Uc"])


if __name__ == "__main__":
    unittest.main()
