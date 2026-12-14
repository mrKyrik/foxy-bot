"""FLOW-NIGHT-1 blind-UX-audit pin tests.

Each test pins one measured friction from
``docs/night-shift/ux-sim/emu-runs/persona-flow-ux-report.md``:

- F1: a DB whose ``count_flow_rules`` returns ``None`` (emulator FakeDB)
  must not crash rule creation with a generic error.
- F2: validation failures must render the shipped ``flows.<reason>``
  locale sentences in all 5 locales, never the raw key.
- F3: ``action=timeout_member`` (the documented token) parses like the
  usage-advertised ``timeout``.
- F4: role/channel targets resolve by exact guild name (``role=Üye``,
  ``channel=duyurular``), ``@name``, and guild-resolving bare ids, in
  addition to mentions/snowflakes.
- F5: ``test``/``enable``/``sil``/``disable`` with no name say the name
  is missing (not "named ****"), and an unknown group subcommand is
  named back to the admin.
"""
import asyncio
import json
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows, parse_add_rest, _synthetic_event  # noqa: E402

GUILD_ID = "3001"
ROLE_ID = "4003"
CHANNEL_ID = "2002"


def run(coro):
    return asyncio.run(coro)


def perms(**overrides):
    flags = {
        "administrator": False, "manage_guild": False, "manage_roles": False,
        "kick_members": False, "ban_members": False, "mention_everyone": False,
        "moderate_members": False, "send_messages": False, "view_channel": False,
    }
    flags.update(overrides)
    return SimpleNamespace(**flags)


def make_guild():
    role = SimpleNamespace(id=int(ROLE_ID), name="Üye", position=1, permissions=perms())
    channel = SimpleNamespace(id=int(CHANNEL_ID), name="duyurular")
    guild = SimpleNamespace(
        id=int(GUILD_ID), name="Server", owner_id=9999,
        roles=[role], channels=[channel],
        me=SimpleNamespace(
            top_role=SimpleNamespace(position=20),
            guild_permissions=perms(manage_roles=True, send_messages=True, view_channel=True)),
    )
    guild.get_role = lambda rid: role if str(rid) == ROLE_ID else None
    guild.get_channel = lambda cid: channel if str(cid) == CHANNEL_ID else None
    guild.get_member = lambda mid: None
    return guild


def load_locale(lang):
    with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"), encoding="utf-8") as fh:
        return json.load(fh)["flows"]


class StubDB:
    """Minimal DB whose count returns None, like the emulator FakeDB."""

    def __init__(self):
        self.created = []

    async def count_flow_rules(self, guild_id, states=None):
        return None

    async def get_flow_rules(self, guild_id, states=None):
        return []

    async def create_flow_rule(self, guild_id, record):
        self.created.append(dict(record))

    async def get_flow_rule_by_name(self, guild_id, name):
        for row in self.created:
            if row.get("name") == name:
                return dict(row)
        return None

    async def count_flow_dry_runs(self, guild_id, rule_id, version):
        return 0


def make_ctx(db, guild, sent):
    author = SimpleNamespace(
        id=1002, bot=False, display_name="Admin", roles=[],
        guild_permissions=perms(manage_guild=True),
    )
    ctx = SimpleNamespace(guild=guild, author=author, bot=SimpleNamespace(db=db))

    async def _send(content=None, **kwargs):
        sent.append(content)

    ctx.send = _send
    ctx.channel = guild.channels[0]
    return ctx


class TestParserNameResolution(unittest.TestCase):
    def test_timeout_member_alias_parses(self):
        data, reason = parse_add_rest(
            "VL | on=voice_leave | action=timeout_member minutes=10")
        self.assertEqual(reason, "")
        self.assertEqual(data["actions"][0]["kind"], "timeout_member")
        self.assertEqual(data["actions"][0]["minutes"], 10)

    def test_role_by_name_at_name_and_bare_guild_id(self):
        guild = make_guild()
        for token in ("Üye", "@Üye", "4003", "<@&4003>"):
            data, reason = parse_add_rest(
                f"LV | on=level_up | min_level=15 | action=grant_role role={token}",
                guild_id=GUILD_ID, guild=guild)
            self.assertEqual(reason, "", token)
            self.assertEqual(data["actions"][0]["role_id"], ROLE_ID, token)

    def test_has_role_and_channel_by_name(self):
        guild = make_guild()
        data, reason = parse_add_rest(
            "G | on=voice_join | has_role=Üye | channel_is=duyurular | "
            "action=send_message channel=duyurular text=selam",
            guild_id=GUILD_ID, guild=guild)
        self.assertEqual(reason, "")
        kinds = {c["kind"]: c for c in data["conditions"]}
        self.assertEqual(kinds["actor_has_role"]["role_id"], ROLE_ID)
        self.assertEqual(kinds["channel_is"]["channel_id"], CHANNEL_ID)
        self.assertEqual(data["actions"][0]["channel_id"], CHANNEL_ID)

    def test_unknown_role_name_still_bad_role(self):
        guild = make_guild()
        data, reason = parse_add_rest(
            "LV | on=level_up | action=grant_role role=BöyleRolYok",
            guild_id=GUILD_ID, guild=guild)
        self.assertIsNone(data)
        self.assertEqual(reason, "bad_role")


class TestLocaleKeys(unittest.TestCase):
    REASONS = [
        "missing_name", "bad_name", "bad_level", "bad_role", "bad_channel",
        "bad_cooldown", "unknown_option", "missing_event", "missing_action",
        "bad_template", "bad_minutes", "action_not_allowlisted",
        "missing_rule_name", "unknown_subcommand", "duplicate_name",
    ]

    def test_every_reason_key_ships_in_all_locales(self):
        for lang in ("tr", "en", "de", "fr", "es"):
            flows = load_locale(lang)
            for key in self.REASONS:
                self.assertIn(key, flows, f"{lang}:{key}")
                self.assertTrue(flows[key].strip(), f"{lang}:{key}")
            self.assertIn("{name}", flows["unknown_subcommand"], lang)


class TestCogTextsAndGuards(unittest.TestCase):
    def _cog_and_ctx(self):
        db = StubDB()
        guild = make_guild()
        sent = []
        cog = Flows(SimpleNamespace(db=db))
        ctx = make_ctx(db, guild, sent)
        return cog, ctx, db, sent

    def test_create_with_none_count_does_not_crash(self):
        cog, ctx, db, sent = self._cog_and_ctx()

        async def _go():
            await cog.akis_ekle.callback(
                cog, ctx, rest="VJ | on=voice_join | action=send_message text=hos geldin {user}")

        run(_go())
        self.assertEqual(len(db.created), 1)
        self.assertTrue(sent and "VJ" in sent[-1])
        self.assertNotIn("flows.invalid", sent[-1])

    def test_create_with_none_siblings_does_not_crash(self):
        # F1 family: a backend returning None (not raising) for the rule
        # list must not crash the cycle check's `siblings + [record]`.
        class NoneListDB(StubDB):
            async def get_flow_rules(self, guild_id, states=None):
                return None

        db = NoneListDB()
        guild = make_guild()
        sent = []
        cog = Flows(SimpleNamespace(db=db))
        ctx = make_ctx(db, guild, sent)

        async def _go():
            await cog.akis_ekle.callback(
                cog, ctx, rest="VJ | on=voice_join | action=send_message text=selam")

        run(_go())
        self.assertEqual(len(db.created), 1)

    def test_bad_role_sends_sentence_not_raw_key(self):
        cog, ctx, db, sent = self._cog_and_ctx()

        async def _go():
            await cog.akis_ekle.callback(
                cog, ctx, rest="LV | on=level_up | action=grant_role role=BöyleRolYok")

        run(_go())
        self.assertEqual(db.created, [])
        # Locale resolution falls back to tr without a locale getter.
        self.assertEqual(sent[-1], load_locale("tr")["bad_role"])

    def test_missing_name_guards(self):
        cog, ctx, db, sent = self._cog_and_ctx()
        expected = load_locale("tr")["missing_rule_name"]

        async def _go():
            await cog.akis_test.callback(cog, ctx, name="")
            await cog.akis_sil.callback(cog, ctx, name="")
            await cog.akis_disable.callback(cog, ctx, name="")
            await cog.akis_enable.callback(cog, ctx, rest="")

        run(_go())
        self.assertEqual(sent, [expected] * 4)
        self.assertNotIn("****", " ".join(s for s in sent if s))

    def test_duplicate_name_rejected_with_guidance(self):
        cog, ctx, db, sent = self._cog_and_ctx()

        async def _go():
            await cog.akis_ekle.callback(
                cog, ctx, rest="DUP | on=voice_join | action=send_message text=bir")
            await cog.akis_ekle.callback(
                cog, ctx, rest="DUP | on=voice_join | action=send_message text=iki")

        run(_go())
        self.assertEqual(len(db.created), 1)
        self.assertEqual(sent[-1], load_locale("tr")["duplicate_name"].format(name="DUP"))

    def test_ceiling_ctx_tolerates_role_without_permissions_attr(self):
        # Emu FakeRole has no .permissions; the ceiling context must not
        # crash the dry-run (blind audit L4).
        cog, ctx, db, sent = self._cog_and_ctx()
        bare_role = SimpleNamespace(id=int(ROLE_ID))  # no permissions/position
        guild = make_guild()
        guild.get_role = lambda rid: bare_role
        rule = {"created_by": "9999", "owner_role_ids_snapshot": []}
        built = cog._ceiling_ctx(guild, rule, {"kind": "grant_role", "role_id": ROLE_ID}, None)
        self.assertIsNone(built["target_role_position"])
        self.assertEqual(built["target_role_permissions"], set())

    def test_unknown_subcommand_is_named(self):
        cog, ctx, db, sent = self._cog_and_ctx()

        async def _go():
            await cog.akis.callback(cog, ctx, rest="bilmedigim sey")

        run(_go())
        self.assertEqual(len(sent), 1)
        self.assertIn("bilmedigim", sent[-1])
        self.assertIn(load_locale("tr")["help"].split("`")[0].strip()[:20], sent[-1])


class TestSyntheticActor(unittest.TestCase):
    def _ctx(self, author_id, members):
        author = SimpleNamespace(id=author_id, bot=False, display_name="A", roles=[], voice=None)
        guild = SimpleNamespace(
            id=int(GUILD_ID), name="S", owner_id=9999, members=members)
        channel = SimpleNamespace(id=int(CHANNEL_ID), name="genel")
        return SimpleNamespace(guild=guild, author=author, channel=channel)

    def test_owner_author_uses_non_owner_synthetic_actor(self):
        owner = SimpleNamespace(id=9999, bot=False, display_name="Owner", roles=[])
        botmember = SimpleNamespace(id=1009, bot=True, display_name="Bot", roles=[])
        ordinary = SimpleNamespace(id=1005, bot=False, display_name="ÜyeUser", roles=[])
        ctx = self._ctx(9999, [owner, botmember, ordinary])
        event = _synthetic_event({"event_type": "level_up", "conditions": []}, ctx)
        self.assertEqual(event["actor_id"], "1005")

    def test_non_owner_author_unchanged(self):
        author = SimpleNamespace(id=1005, bot=False, display_name="Mod", roles=[])
        ctx = self._ctx(1005, [author])
        ctx.author = author
        event = _synthetic_event({"event_type": "level_up", "conditions": []}, ctx)
        self.assertEqual(event["actor_id"], "1005")


class TestEmuFakeDBFlowStore(unittest.TestCase):
    def test_fakedb_flow_roundtrip(self):
        # The emulator FakeDB mirrors the Database flow surface so the
        # create -> dry-run -> enable lifecycle is auditable in emu.
        import importlib.util

        path = os.path.join(PROJECT_ROOT, "docs", "night-shift", "ux-sim", "fixtures.py")
        spec = importlib.util.spec_from_file_location("emu_fixtures", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        db = module.FakeDB()

        async def _go():
            await db.create_flow_rule("3001", {"id": "r1", "name": "LV", "state": "draft"})
            self.assertEqual(await db.count_flow_rules("3001"), 1)
            rows = await db.get_flow_rules("3001", states=("draft",))
            self.assertEqual([r["name"] for r in rows], ["LV"])
            self.assertIsNotNone(await db.get_flow_rule_by_name("3001", "LV"))
            await db.record_flow_execution("3001", {
                "rule_id": "r1", "rule_version": "v1", "outcome": "dry_run"})
            self.assertEqual(await db.count_flow_dry_runs("3001", "r1", "v1"), 1)
            self.assertEqual(await db.count_flow_executions_today("3001"), 1)
            self.assertTrue(await db.delete_flow_rule("3001", "r1"))
            self.assertEqual(await db.count_flow_rules("3001"), 0)

        run(_go())

if __name__ == "__main__":
    unittest.main()
