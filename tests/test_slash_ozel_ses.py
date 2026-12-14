"""SLASH private-voice slice regression tests (t_61ea7a93).

Scope: Commands/private_voice.py, Commands/automod.py, Commands/owner.py.

1. Registration (runtime): three cogs load onto a real ``commands.Bot``; each
   node must appear in the slash tree with a Turkish description and parameter
   descriptions, prefix names/aliases preserved.
2. Static contract (AST): every handler's first executable line is
   ``ctx.defer(...)``; handler bodies contain no direct ``discord.Embed``;
   responses are produced by ``core.embed`` factories.
3. Behaviour: with a fake ctx/db, invalid input sends a usage embed and no
   DB write; valid input writes and sends a success embed.
4. PLAN.md checklist: this slice's 16 nodes must be marked ☑.

No connection to Discord; no network calls are made. The JSON settings file is
redirected to a temporary directory (the repo's Data/automod.json is untouched).
"""
import ast
import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

from core.embed import error_embed, standard_embed, success_embed, usage_embed  # noqa: E402
from Commands.automod import AutoMod  # noqa: E402
from Commands.owner import Owner  # noqa: E402
from Commands.private_voice import PrivateVoice  # noqa: E402

# FINAL5-G6: owner leaves live under /owner (eco-give|eco-take|ban, with
# choices); the flat givemoney/takemoney/ecoban/... slash nodes are gone
# (prefix shims remain). oda-kurulum keeps its slash name; room-setup is
# the prefix primary.
EXPECTED_DESCRIPTIONS = {
    "owner": "cmd.owner.help",
    "sync": "cmd.sync.help",
    "oda-kurulum": "cmd.oda-kurulum.help",
}

EXPECTED_OWNER_SUBS = {
    "eco-give": "cmd.eco-give.help",
    "eco-take": "cmd.eco-take.help",
    "ban": "cmd.owner-ban.help",
}

EXPECTED_AUTOMOD_SUBS = {
    "antilink": "cmd.antilink.help",
    "antispam": "cmd.antispam.help",
    "antiprofanity": "cmd.antiprofanity.help",
    "antizalgo": "cmd.antizalgo.help",
    "antimention": "cmd.antimention.help",
    "anticaps": "cmd.anticaps.help",
    "antiduplicate": "cmd.antiduplicate.help",
}

EXPECTED_WHITELIST_SUBS = {
    "add": "cmd.automod-whitelist-add.help",
    "remove": "cmd.automod-whitelist-remove.help",
}

EXPECTED_ALIASES = {
    "givemoney": {"ecogive", "mint"},
    "takemoney": {"ecotake"},
    "ecoban": {"economyban"},
    "ecounban": {"economyunban"},
    "botban": {"banbot"},
    "botunban": {"unbanbot"},
    "oda-kurulum": {"oda", "oda-kurulum"},
}

# AST scan: handler name -> (file, required parameter count)
HANDLERS = {
    "owner_group": ("Commands/owner.py", 0),
    "eco_give": ("Commands/owner.py", 2),
    "eco_take": ("Commands/owner.py", 2),
    "owner_ban": ("Commands/owner.py", 2),
    "sync_tree": ("Commands/owner.py", 0),
    "automod_group": ("Commands/automod.py", 0),
    "automod_antilink": ("Commands/automod.py", 1),
    "automod_antispam": ("Commands/automod.py", 1),
    "automod_antiprofanity": ("Commands/automod.py", 1),
    "automod_antizalgo": ("Commands/automod.py", 1),
    "automod_antimention": ("Commands/automod.py", 1),
    "automod_anticaps": ("Commands/automod.py", 1),
    "automod_antiduplicate": ("Commands/automod.py", 1),
    "whitelist_group": ("Commands/automod.py", 0),
    "whitelist_add": ("Commands/automod.py", 1),
    "whitelist_remove": ("Commands/automod.py", 1),
    "oda_kurulum": ("Commands/private_voice.py", 0),
}

PLAN_ROWS = (
    [str(n) for n in range(141, 149)]
    + [str(n) for n in range(232, 239)]
    + ["248"]
)


def _ast_module(rel):
    with open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8") as fh:
        return ast.parse(fh.read(), rel)


def _decorator_names(node):
    names = []
    for dec in node.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        parts = []
        while isinstance(target, ast.Attribute):
            parts.append(target.attr)
            target = target.value
        if isinstance(target, ast.Name):
            parts.append(target.id)
        names.append(".".join(reversed(parts)))
    return names


def _first_exec_stmt(func):
    body = [s for s in func.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    return body[0] if body else None


class _StubUserDB:
    def __init__(self):
        self.scripts = []
        self.commits = 0

    async def executescript(self, script):
        self.scripts.append(script)

    async def commit(self):
        self.commits += 1


class _StubDB:
    def __init__(self):
        self.executed = []
        self.user_db = _StubUserDB()

    async def execute(self, *args, **kwargs):
        self.executed.append(args)

    async def fetchone(self, *args, **kwargs):
        return None

    async def fetchall(self, *args, **kwargs):
        return []


class _StubChannel:
    def __init__(self):
        self.sent = []

    async def send(self, *args, **kwargs):
        self.sent.append(kwargs)
        return SimpleNamespace(id=1)


def _ctx(bot, sent, guild=None):
    guild = guild or SimpleNamespace(id=42, name="Test Sunucusu")

    async def send(*args, **kwargs):
        sent.append(kwargs)

    async def defer(*args, **kwargs):
        return None

    return SimpleNamespace(
        bot=bot,
        guild=guild,
        author=SimpleNamespace(id=7, mention="<@7>", name="yetkili"),
        interaction=None,
        command=None,
        prefix="f.",
        send=send,
        defer=defer,
    )


def _build_bot():
    async def _inner():
        bot = commands.Bot(command_prefix="f.", intents=discord.Intents.all())
        bot.db = _StubDB()

        async def _fetch_user(user_id):
            return SimpleNamespace(id=user_id, mention=f"<@{user_id}>")

        bot.fetch_user = _fetch_user
        await bot.add_cog(Owner(bot))
        automod = AutoMod(bot)
        await bot.add_cog(automod)
        voice = PrivateVoice(bot)
        await bot.add_cog(voice)
        return bot, automod, voice

    return asyncio.run(_inner())


class TestSlashRegistration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.bot, cls.automod, cls.voice = _build_bot()

    @classmethod
    def tearDownClass(cls):
        cls.automod.cleanup_spam_history.cancel()
        cls.voice.cleanup_empty_rooms.cancel()
        cls.tempdir.cleanup()

    def test_expected_slash_nodes_and_descriptions(self):
        tree = {c.name: c for c in self.bot.tree.get_commands()}
        for name, desc in EXPECTED_DESCRIPTIONS.items():
            self.assertIn(name, tree, f"/{name} missing from slash tree")
            self.assertEqual(tree[name].description, desc, name)

        owner_subs = {c.name: c for c in tree["owner"].commands}
        for name, desc in EXPECTED_OWNER_SUBS.items():
            self.assertIn(name, owner_subs, f"/owner {name} missing")
            self.assertEqual(owner_subs[name].description, desc, name)

        automod = tree["automod"]
        subs = {c.name: c for c in automod.commands}
        for name, desc in EXPECTED_AUTOMOD_SUBS.items():
            self.assertIn(name, subs, f"/automod {name} missing")
            self.assertEqual(subs[name].description, desc, name)
        self.assertIn("whitelist", subs)

        wl = {c.name: c for c in subs["whitelist"].commands}
        for name, desc in EXPECTED_WHITELIST_SUBS.items():
            self.assertIn(name, wl, f"/automod whitelist {name} missing")
            self.assertEqual(wl[name].description, desc, name)

    def test_parameter_descriptions_are_filled(self):
        for cmd in self.bot.tree.walk_commands():
            for param in getattr(cmd, "parameters", []):
                self.assertTrue(
                    (param.description or "").strip(),
                    f"/{cmd.qualified_name} parameter '{param.name}' has no description",
                )

    def test_hybrid_registration_and_prefix_aliases(self):
        # FINAL5-G6: hybrid nodes are the /owner leaves + /sync; the flat
        # owner names are prefix-only shims now, and oda-kurulum's prefix
        # primary (room-setup) is a plain Command.
        for name in ("owner eco-give", "owner eco-take", "owner ban", "sync"):
            node = self.bot.get_command(name)
            self.assertIsInstance(node, commands.HybridCommand, f"{name} is not a hybrid command")

        for name, aliases in EXPECTED_ALIASES.items():
            cmd = self.bot.get_command(name)
            self.assertIsNotNone(cmd, name)
            self.assertEqual(set(cmd.aliases), aliases, name)

        for path in ("automod antilink", "automod whitelist add", "oda-kurulum"):
            self.assertIsNotNone(self.bot.get_command(path), path)


class TestDeferAndEmbedContract(unittest.TestCase):
    def test_handlers_defer_first_without_direct_embeds(self):
        cache = {}
        for handler, (rel, _) in HANDLERS.items():
            if rel not in cache:
                cache[rel] = _ast_module(rel)
            tree = cache[rel]
            func = next(
                (n for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == handler),
                None,
            )
            self.assertIsNotNone(func, f"{rel}:{handler} not found")
            first = _first_exec_stmt(func)
            self.assertIsInstance(first, ast.Expr, f"{handler}: first line is not defer")
            self.assertIn("defer", ast.dump(first), f"{handler}: first line is not defer")

            source = ast.get_source_segment(open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8").read(), func) or ""
            self.assertNotIn("discord.Embed(", source, f"{handler}: uses discord.Embed directly")
            self.assertTrue(
                "_send(" in source or "_toggle(" in source or "_toggle_threshold(" in source,
                f"{handler}: response is not sent via _send/_toggle",
            )

    def test_hybrid_decorators_on_every_node(self):
        expected = {
            "Commands/owner.py": {"owner_group", "eco_give", "eco_take", "owner_ban", "sync_tree"},
            "Commands/automod.py": {"automod_group", "automod_antilink", "automod_antispam",
                                    "automod_antiprofanity", "automod_antizalgo",
                                    "automod_antimention", "automod_anticaps", "automod_antiduplicate",
                                    "whitelist_group", "whitelist_add", "whitelist_remove"},
            "Commands/private_voice.py": {"oda_kurulum"},
        }
        for rel, names in expected.items():
            src = open(os.path.join(PROJECT_ROOT, rel), encoding="utf-8").read()
            tree = ast.parse(src, rel)
            seen = {}
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names:
                    seen[node.name] = " ".join(
                        ast.get_source_segment(src, dec) or "" for dec in node.decorator_list
                    )
            for name in names:
                self.assertIn(name, seen, f"{rel}:{name}")
                decorators = seen[name]
                self.assertTrue(
                    "hybrid_" in decorators or ".group(" in decorators or ".command(" in decorators,
                    f"{name}: missing hybrid/nested decorator",
                )
                self.assertIn("description=", decorators, f"{name}: missing description")


class TestEmbedFactories(unittest.TestCase):
    def test_status_factories_add_footer_and_timestamp(self):
        embed = standard_embed("✅ Başlık", "Açıklama", discord.Color.green(),
                               footer="Kumiho • /test", fields=[("Alan", "Değer", True)])
        self.assertEqual(str(embed.colour), "#2ecc71")
        self.assertEqual(embed.footer.text, "Kumiho • /test")
        self.assertIsNotNone(embed.timestamp)
        self.assertEqual(embed.fields[0].name, "Alan")

        self.assertEqual(str(error_embed("❌ Hata", "Neden").colour), "#e74c3c")
        self.assertEqual(str(success_embed("✅ Tamam", "Oldu").colour), "#2ecc71")
        usage = usage_embed("/test param:<x>")
        self.assertIn("Kullanım", usage.title)
        self.assertIn("/test", usage.fields[0].value)


class TestCommandBehaviour(unittest.TestCase):
    def setUp(self):
        self.bot, self.automod, self.voice = _build_bot()
        self.tempdir = tempfile.TemporaryDirectory()
        import Commands.automod as automod_module
        self._old_db_file = automod_module.DB_FILE
        automod_module.DB_FILE = Path(self.tempdir.name) / "automod.json"
        self._automod_module = automod_module

    def tearDown(self):
        self._automod_module.DB_FILE = self._old_db_file
        self.automod.cleanup_spam_history.cancel()
        self.voice.cleanup_empty_rooms.cancel()
        self.tempdir.cleanup()

    def test_givemoney_invalid_amount_sends_usage_without_db_write(self):
        sent = []
        ctx = _ctx(self.bot, sent)
        asyncio.run(Owner.givemoney.callback(self.bot.get_cog("Owner"), ctx, target="123", amount=-5))
        self.assertEqual(len(sent), 1)
        embed = sent[0]["embed"]
        self.assertIn("Kullanım", embed.title)
        self.assertEqual(self.bot.db.executed, [])

    def test_givemoney_valid_writes_and_reports(self):
        sent = []
        ctx = _ctx(self.bot, sent)
        asyncio.run(Owner.givemoney.callback(self.bot.get_cog("Owner"), ctx, target="123456789012345678", amount=500))
        self.assertEqual(len(sent), 1)
        embed = sent[0]["embed"]
        self.assertIn("Bakiye Eklendi", embed.title)
        self.assertEqual(embed.footer.text, "Kumiho • /owner eco-give")
        writes = [call for call in self.bot.db.executed if "UPDATE economy" in call[0]]
        self.assertEqual(len(writes), 1)
        self.assertEqual(writes[0][1], 500)

    def test_automod_toggle_invalid_action_writes_nothing(self):
        sent = []
        ctx = _ctx(self.bot, sent)
        asyncio.run(AutoMod.automod_antilink.callback(self.automod, ctx, action="yanlis"))
        self.assertEqual(len(sent), 1)
        self.assertIn("Kullanım", sent[0]["embed"].title)
        self.assertFalse(self._automod_module.DB_FILE.exists())

    def test_automod_toggle_valid_action_persists(self):
        sent = []
        ctx = _ctx(self.bot, sent)
        asyncio.run(AutoMod.automod_antilink.callback(self.automod, ctx, action="enable"))
        self.assertEqual(len(sent), 1)
        embed = sent[0]["embed"]
        self.assertIn("AutoMod Güncellendi", embed.title)
        self.assertTrue(self._automod_module.DB_FILE.exists())
        import json
        data = json.loads(self._automod_module.DB_FILE.read_text(encoding="utf-8"))
        self.assertTrue(data["antilink"]["42"])

    def test_ecoban_writes_ban_and_creates_tables(self):
        sent = []
        ctx = _ctx(self.bot, sent)
        asyncio.run(Owner.ecoban.callback(self.bot.get_cog("Owner"), ctx, target="123456789012345678"))
        self.assertEqual(len(sent), 1)
        self.assertIn("Ekonomi Yasağı", sent[0]["embed"].title)
        self.assertTrue(any("eco_bans" in call[0] for call in self.bot.db.executed))
        self.assertTrue(self.bot.db.user_db.scripts, "ban tables were not created")


class TestPlanChecklist(unittest.TestCase):
    def test_slice_rows_are_marked_done(self):
        plan_path = os.path.join(PROJECT_ROOT, "docs/slash-migration/PLAN.md")
        if not os.path.exists(plan_path):
            self.skipTest("PLAN.md is not in this branch")
        lines = open(plan_path, encoding="utf-8").read().splitlines()
        rows = {}
        for line in lines:
            if line.startswith("|"):
                cells = [c.strip() for c in line.strip("|").split("|")]
                if cells and cells[0].isdigit():
                    rows[cells[0]] = cells
        for number in PLAN_ROWS:
            self.assertIn(number, rows, f"PLAN.md row {number} missing")
            marks = rows[number][2:12]
            self.assertTrue(all(m == "☑" for m in marks), f"PLAN.md row {number} is not marked: {marks}")


if __name__ == "__main__":
    unittest.main()
