"""FLOW-P3 3C grant-management surface pins.

Scope: ``f.akıs invoke grant/list/revoke`` over the per-guild
``flow_command_allowlist`` — manager gate on every subcommand,
guild-owner-only granting, registry-closed keys, audit rows at the
L2 tier (invoke_command stays L2; this surface never enables a rule
and never touches the M-12 second-admin machinery), and localized
replies in all five locales. Pure unit tests with fakes only.
"""
import asyncio
import inspect
import json
import os
import sys
import unittest
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("TOKEN", "dummy-token-for-tests")

from Commands.flows import Flows  # noqa: E402
from core import flows as fc  # noqa: E402
from core.i18n import t  # noqa: E402

GUILD_ID = "900000000000000001"
OWNER_ID = "900000000000000002"      # guild owner
MANAGER_ID = "900000000000000003"    # manager, not guild owner
MEMBER_ID = "900000000000000004"     # neither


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


class FakeGrantDB:
    """FakeDB over an in-memory flow_command_allowlist + audit rows."""

    def __init__(self, granted=()):
        self.grants = {}
        for guild_id, key, by in granted:
            self.grants[(str(guild_id), str(key))] = {
                "flow_command_key": str(key),
                "flow_granted_by": str(by) if by else None,
                "flow_granted_at": "2026-01-01 09:30:00",
            }
        self.audit = []

    async def flow_command_granted(self, guild_id, flow_command_key):
        return (str(guild_id), str(flow_command_key)) in self.grants

    async def grant_flow_command(self, guild_id, flow_command_key, granted_by):
        key = (str(guild_id), str(flow_command_key))
        if key not in self.grants:
            self.grants[key] = {
                "flow_command_key": str(flow_command_key),
                "flow_granted_by": str(granted_by) if granted_by else None,
                "flow_granted_at": "2026-01-01 09:30:00",
            }
        return True

    async def revoke_flow_command(self, guild_id, flow_command_key):
        return self.grants.pop((str(guild_id), str(flow_command_key)), None) is not None

    async def list_flow_command_grants(self, guild_id):
        rows = [dict(r) for (g, _k), r in self.grants.items() if g == str(guild_id)]
        rows.sort(key=lambda r: (r["flow_granted_at"] or "", r["flow_command_key"]))
        return rows

    async def record_flow_execution(self, guild_id, row):
        self.audit.append(dict(row))


class LegacyGrantDB(FakeGrantDB):
    """Pre-list/revoke backend: only granted-check + grant exist."""

    list_flow_command_grants = None
    revoke_flow_command = None


class FakeCtx:
    def __init__(self, db, *, author_id=OWNER_ID, manager=True, in_guild=True):
        self.bot = SimpleNamespace(db=db)
        self.guild = (SimpleNamespace(id=int(GUILD_ID), owner_id=int(OWNER_ID),
                                       name="Server")
                      if in_guild else None)
        self.author = SimpleNamespace(
            id=int(author_id), display_name="Author", bot=False,
            guild_permissions=perms(manage_guild=manager))
        self.channel = SimpleNamespace(id=900000000000000020)
        self.sends = []

    async def send(self, content=None, embed=None, **kwargs):
        self.sends.append({"content": content, "embed": embed})

    def sent_text(self):
        parts = []
        for item in self.sends:
            if item["content"]:
                parts.append(str(item["content"]))
            if item["embed"] is not None:
                parts.append(str(getattr(item["embed"], "description", "") or ""))
                parts.append(str(getattr(item["embed"], "title", "") or ""))
        return "\n".join(parts)


def make_cog(db):
    return Flows(SimpleNamespace(db=db))


class TestInvokeGrantSurface(unittest.TestCase):
    def _ctx(self, db, **kw):
        return FakeCtx(db, **kw)

    def test_group_registers_grant_list_revoke(self):
        cog = make_cog(FakeGrantDB())
        group = cog.akis_invoke
        names = {cmd.name for cmd in group.commands}
        self.assertEqual(names, {"grant", "list", "revoke"})

    def test_owner_grant_succeeds_and_audits_l2(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=OWNER_ID)
        run(cog.akis_invoke_grant.callback(cog, ctx, rest="rep_count"))
        self.assertIn((GUILD_ID, "rep_count"), db.grants)
        self.assertEqual(db.grants[(GUILD_ID, "rep_count")]["flow_granted_by"], OWNER_ID)
        text = ctx.sent_text()
        self.assertIn("rep_count", text)
        self.assertNotIn("{cmd}", text)
        self.assertNotIn("flows.", text)
        self.assertEqual(len(db.audit), 1)
        row = db.audit[-1]
        self.assertEqual(row["action_kind"], "invoke_grant")
        self.assertEqual(row["flow_command_key"], "rep_count")
        self.assertEqual(row["outcome"], "executed")
        self.assertEqual(row["reason_code"], "invoke_grant_granted")
        self.assertEqual(row["action_tier"], "L2")
        self.assertEqual(row["trigger_actor_id"], OWNER_ID)

    def test_grant_key_normalized_case_and_extra_tokens(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=OWNER_ID)
        run(cog.akis_invoke_grant.callback(cog, ctx, rest="REP_COUNT please"))
        self.assertIn((GUILD_ID, "rep_count"), db.grants)

    def test_non_owner_manager_cannot_grant(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=MANAGER_ID)
        run(cog.akis_invoke_grant.callback(cog, ctx, rest="rep_count"))
        self.assertEqual(db.grants, {})
        self.assertIn("rep_count", ctx.sent_text())
        self.assertEqual(len(db.audit), 1)
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")
        self.assertEqual(db.audit[-1]["reason_code"], "invoke_grant_owner_only")

    def test_non_manager_cannot_grant_or_revoke_or_list(self):
        db = FakeGrantDB(granted=[(GUILD_ID, "rep_count", OWNER_ID)])
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=MEMBER_ID, manager=False)
        run(cog.akis_invoke_grant.callback(cog, ctx, rest="rep_count"))
        run(cog.akis_invoke_revoke.callback(cog, ctx, rest="rep_count"))
        run(cog.akis_invoke_list.callback(cog, ctx))
        self.assertIn((GUILD_ID, "rep_count"), db.grants)
        self.assertEqual(db.audit, [])

    def test_dm_is_guild_only(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=OWNER_ID, in_guild=False)
        run(cog.akis_invoke_list.callback(cog, ctx))
        self.assertEqual(db.grants, {})
        self.assertEqual(db.audit, [])

    def test_owner_grant_unknown_key_refused(self):
        # Stale pin updated in FLOW11: slowmode is now a registered
        # (grantable) key, so an unregistered key takes this path.
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=OWNER_ID)
        run(cog.akis_invoke_grant.callback(cog, ctx, rest="say"))
        self.assertEqual(db.grants, {})
        self.assertIn("rep_count", ctx.sent_text())  # registered keys listed
        self.assertIn("slowmode", ctx.sent_text())
        self.assertEqual(db.audit[-1]["reason_code"], "invoke_unknown_key")
        self.assertEqual(db.audit[-1]["outcome"], "denied_ceiling")

    def test_owner_grant_missing_key(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=OWNER_ID)
        run(cog.akis_invoke_grant.callback(cog, ctx, rest=""))
        self.assertEqual(db.grants, {})
        self.assertEqual(db.audit, [])

    def test_second_grant_is_already_granted_not_duplicate(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=OWNER_ID)
        run(cog.akis_invoke_grant.callback(cog, ctx, rest="rep_count"))
        run(cog.akis_invoke_grant.callback(cog, ctx, rest="rep_count"))
        self.assertEqual(len(db.grants), 1)
        self.assertEqual(db.audit[-1]["reason_code"], "invoke_grant_already")

    def test_manager_revoke_succeeds_and_audits(self):
        db = FakeGrantDB(granted=[(GUILD_ID, "rep_count", OWNER_ID)])
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=MANAGER_ID)
        run(cog.akis_invoke_revoke.callback(cog, ctx, rest="rep_count"))
        self.assertEqual(db.grants, {})
        self.assertIn("rep_count", ctx.sent_text())
        self.assertEqual(len(db.audit), 1)
        self.assertEqual(db.audit[-1]["action_kind"], "invoke_revoke")
        self.assertEqual(db.audit[-1]["outcome"], "executed")
        self.assertEqual(db.audit[-1]["reason_code"], "invoke_grant_revoked")
        self.assertEqual(db.audit[-1]["action_tier"], "L2")

    def test_revoke_not_granted_audits_denial(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=MANAGER_ID)
        run(cog.akis_invoke_revoke.callback(cog, ctx, rest="rep_count"))
        self.assertEqual(db.audit[-1]["outcome"], "denied_target")
        self.assertEqual(db.audit[-1]["reason_code"], "invoke_grant_not_found")

    def test_revoke_stale_unregistered_grant_still_works(self):
        # A grant left behind by a dropped registry key stays removable
        # (revoking only narrows access).
        db = FakeGrantDB(granted=[(GUILD_ID, "dropped_key", OWNER_ID)])
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=MANAGER_ID)
        run(cog.akis_invoke_revoke.callback(cog, ctx, rest="dropped_key"))
        self.assertEqual(db.grants, {})
        self.assertEqual(db.audit[-1]["reason_code"], "invoke_grant_revoked")

    def test_list_empty_then_shows_grant(self):
        db = FakeGrantDB()
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=MANAGER_ID)
        run(cog.akis_invoke_list.callback(cog, ctx))
        self.assertNotIn("rep_count", ctx.sent_text())
        db.grants[(GUILD_ID, "rep_count")] = {
            "flow_command_key": "rep_count", "flow_granted_by": OWNER_ID,
            "flow_granted_at": "2026-01-01 09:30:00"}
        run(cog.akis_invoke_list.callback(cog, ctx))
        text = ctx.sends[-1]["embed"].description
        self.assertIn("rep_count", text)
        self.assertIn(OWNER_ID, text)
        self.assertIn("2026-01-01 09:30:00", text)

    def test_list_falls_back_to_registry_probe_on_legacy_db(self):
        db = LegacyGrantDB(granted=[(GUILD_ID, "rep_count", OWNER_ID)])
        cog = make_cog(db)
        ctx = self._ctx(db, author_id=MANAGER_ID)
        run(cog.akis_invoke_list.callback(cog, ctx))
        self.assertIn("rep_count", ctx.sends[-1]["embed"].description)

    def test_invoke_stays_l2_and_grant_surface_never_enables(self):
        self.assertEqual(fc.ACTION_TIERS["invoke_command"], "L2")
        src = inspect.getsource(Flows.akis_invoke_grant.callback)
        self.assertNotIn("_l0_bypass", src)
        self.assertNotIn("update_flow_rule", src)
        self.assertNotIn("can_enable", src)

    def test_locales_parity_and_rendering(self):
        loaded = {}
        for lang in ("tr", "en", "de", "es", "fr"):
            with open(os.path.join(PROJECT_ROOT, "locales", f"{lang}.json"),
                      encoding="utf-8") as fh:
                loaded[lang] = json.load(fh)["flows"]
        base = set(loaded["tr"])
        for lang, flows in loaded.items():
            self.assertEqual(set(flows), base, lang)
        for lang in loaded:
            for key in (
                "invoke_already_granted", "invoke_granted_ok", "invoke_help",
                "invoke_list_empty", "invoke_list_line", "invoke_list_title",
                "invoke_missing_key", "invoke_not_granted", "invoke_owner_only",
                "invoke_revoked_ok", "invoke_unknown_key",
            ):
                self.assertIn(key, loaded[lang], f"{lang}:{key}")
            rendered = t("flows.invoke_list_line", lang, cmd="rep_count",
                         by="42", at="2026-01-01 09:30:00")
            self.assertIn("rep_count", rendered, lang)
            self.assertNotIn("{cmd}", rendered, lang)
            self.assertFalse(rendered.startswith("flows."), lang)
            rendered_help = t("flows.invoke_help", lang, keys="rep_count")
            self.assertIn("rep_count", rendered_help, lang)
            self.assertNotIn("{keys}", rendered_help, lang)


if __name__ == "__main__":
    unittest.main()
