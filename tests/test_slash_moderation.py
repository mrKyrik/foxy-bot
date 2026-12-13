"""Slash göçü regresyon testleri — moderasyon dilimi.

Kapsam: ``Commands/administration/moderation.py`` (22 komut).

Üç katman doğrulanır:

1. **Kayıt (runtime):** Cog gerçek bir ``commands.Bot`` üzerine yüklenir; her
   komut hem slash (``app_commands``) hem prefix olarak kayıtlı olmalı, Türkçe
   açıklama ve parametre açıklamaları boş olmamalı, alias'lar korunmalı.
2. **Defer sırası (AST):** Her etkileşim handler'ında ``ctx.defer(...)`` ilk
   yanıttan (``send``/``send_message``/``edit``) önce çağrılmalı ve
   ``ephemeral=True`` olmalı — 3 saniyelik ilk yanıt penceresi kuralı.
3. **Görsel standart (AST):** Handler'lar ``discord.Embed`` yerine
   ``core.embed`` yardımcılarını (standard/success/error/usage_embed)
   kullanmalı; docstring'ler slash kullanımını göstermeli.

Testler Discord'a bağlanmaz; ağ/DB çağrısı yapılmaz.
"""
import ast
import asyncio
import importlib
import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for path in (PROJECT_ROOT, os.path.dirname(__file__)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault(
    "JWT_SECRET", "kumiho-test-jwt-secret-not-for-production-0123456789abcdef"
)

import discord  # noqa: E402
from discord.ext import commands  # noqa: E402

MODULES = ["Commands.administration.moderation"]
FILES = {"moderation": "Commands/administration/moderation.py"}

# FINAL5-G1 sonrasi slash agaci: 9 kok (kick, ban, timeout, purge, kanal,
# warn, kayit, ses, modpanel). Grup degerleri yaprak -> parametre kumesi;
# duz yaprak degerleri parametre kumesi.
EXPECTED_SLASH = {
    "kick": {"user", "reason"},
    "ban": {
        "ban": {"user", "reason"},
        "unban": {"user_id", "reason"},
        "softban": {"user", "days", "reason"},
    },
    "timeout": {
        "timeout": {"user", "minutes", "reason"},
        "untimeout": {"user", "reason"},
    },
    "purge": {"amount"},
    "kanal": {
        "slowmode": {"seconds", "channel"},
        "olustur": {"channel_name"},
        "sil": {"channel"},
        "nuke": {"channel"},
    },
    "warn": {"user", "reason"},
    "kayit": {
        "uyarilar": {"user"},
        "uyari-sil": {"warn_id"},
        "liste": {"user", "limit", "donem"},
    },
    "ses": {
        "mute": {"user", "reason"},
        "unmute": {"user", "reason"},
        "deafen": {"user", "reason"},
        "undeafen": {"user", "reason"},
        "disconnect": {"user", "reason"},
        "move": {"user", "channel", "reason"},
    },
    "modpanel": set(),
}

# Prefix tarafinda korunan eski kok adlar (legacy shim'ler dahil).
EXPECTED_PREFIX = {
    "kick", "ban", "unban", "softban", "timeout", "untimeout", "purge",
    "slowmode", "warn", "warns", "clearwarn", "vmute", "vunmute",
    "vdeafen", "vundeafen", "vdisconnect", "vmove", "create_channel",
    "delete_channel", "nuke", "modlogs", "modpanel",
}

# Geriye dönük uyumluluk: prefix komut adları ve alias'ları korunmalı.
EXPECTED_PREFIX_ALIASES = {
    "slowmode": {"yavasmod", "slow"},
    "warns": {"warnlist"},
    "modlogs": {"history", "modlog"},
    "modpanel": {"mod_panel"},
}

# Defer kuralına tabi handler'lar: (sınıf, fonksiyon)
DEFER_TARGETS = [
    ("Moderation", "kick"),
    ("Moderation", "ban"),
    ("Moderation", "unban"),
    ("Moderation", "softban"),
    ("Moderation", "timeout"),
    ("Moderation", "untimeout"),
    ("Moderation", "purge"),
    ("Moderation", "slowmode"),
    ("Moderation", "warn"),
    ("Moderation", "warns"),
    ("Moderation", "clearwarn"),
    ("Moderation", "vmute"),
    ("Moderation", "vunmute"),
    ("Moderation", "vdeafen"),
    ("Moderation", "vundeafen"),
    ("Moderation", "vdisconnect"),
    ("Moderation", "vmove"),
    ("Moderation", "create_channel"),
    ("Moderation", "delete_channel"),
    ("Moderation", "nuke"),
    ("Moderation", "modlogs"),
    ("Moderation", "modpanel"),
]

EMBED_TARGETS = DEFER_TARGETS

RESPONSE_ATTRS = {"send", "send_message", "send_modal", "edit", "edit_original_response"}


# ---------------------------------------------------------------------------
# AST yardımcıları
# ---------------------------------------------------------------------------

def _parse(rel_path):
    with open(os.path.join(PROJECT_ROOT, rel_path), encoding="utf-8") as fh:
        return ast.parse(fh.read(), filename=rel_path)


def _find_func(tree, class_name, func_name):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == func_name:
                    return child
    return None


def _call_lines(func_node, attrs):
    """``.defer(...)`` / ``.send(...)`` gibi çağrıların satır numaraları."""
    lines = []
    for node in ast.walk(func_node):
        if not isinstance(node, ast.Call):
            continue
        target = node.func
        name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", None)
        if name in attrs:
            lines.append(node.lineno)
    return lines


def _defer_ephemeral_true(func_node):
    """``ctx.defer(ephemeral=True)`` çağrısı var mı?"""
    for node in ast.walk(func_node):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "defer"
        ):
            for kw in node.keywords:
                if kw.arg == "ephemeral" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    return True
    return False


# ---------------------------------------------------------------------------
# 1) Runtime kayıt testleri
# ---------------------------------------------------------------------------

class TestSlashRegistration(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bot = commands.Bot(command_prefix="f.", intents=discord.Intents.none())
        self.loaded = []
        for module in MODULES:
            await self.bot.load_extension(module)
            self.loaded.append(module)

    async def asyncTearDown(self):
        for module in reversed(self.loaded):
            try:
                await self.bot.unload_extension(module)
            except Exception:
                pass
        await self.bot.close()

    def test_01_expected_slash_commands_registered(self):
        def check(cmd, expected, path):
            self.assertIsNotNone(cmd, f"/{path} slash ağacında yok")
            if isinstance(expected, dict):
                children = {c.name: c for c in getattr(cmd, "commands", [])}
                for leaf, leaf_params in expected.items():
                    check(children.get(leaf), leaf_params, f"{path} {leaf}")
                return
            registered = {p.name for p in getattr(cmd, "parameters", [])}
            self.assertEqual(
                registered,
                expected,
                f"/{path} parametreleri beklenenden farklı: {sorted(registered)} != {sorted(expected)}",
            )

        for name, expected in EXPECTED_SLASH.items():
            check(self.bot.tree.get_command(name), expected, name)

    def test_02_every_slash_command_has_turkish_description(self):
        def walk(cmd, path):
            desc = (cmd.description or "").strip()
            self.assertTrue(desc, f"{path} için açıklama boş")
            self.assertGreaterEqual(len(desc), 10, f"{path} açıklaması çok kısa: {desc!r}")
            self.assertLessEqual(len(desc), 100, f"{path} açıklaması 100 karakterden uzun")
            for p in getattr(cmd, "parameters", []):
                self.assertTrue(
                    (p.description or "").strip(),
                    f"{path} parametresi '{p.name}' açıklamasız",
                )
            for sub in getattr(cmd, "commands", []):
                walk(sub, f"{path} {sub.name}")

        for cmd in self.bot.tree.get_commands():
            walk(cmd, f"/{cmd.name}")

    def test_03_slash_names_are_valid(self):
        valid = set("abcdefghijklmnopqrstuvwxyz-_0123456789")
        for cmd in self.bot.tree.get_commands():
            self.assertTrue(set(cmd.name) <= valid, f"geçersiz slash adı: {cmd.name}")
            self.assertLessEqual(len(cmd.name), 32, f"slash adı 32 karakterden uzun: {cmd.name}")

    def test_04_prefix_commands_preserved(self):
        for name in EXPECTED_PREFIX:
            self.assertIsNotNone(self.bot.get_command(name), f"prefix komutu kayboldu: {name}")

    def test_05_legacy_prefix_aliases_kept(self):
        for name, expected in EXPECTED_PREFIX_ALIASES.items():
            cmd = self.bot.get_command(name)
            self.assertIsNotNone(cmd, name)
            self.assertTrue(
                expected.issubset(set(cmd.aliases)),
                f"{name} alias'ları korunmadı: {cmd.aliases}",
            )

    def test_06_no_duplicate_slash_names(self):
        names = [c.name for c in self.bot.tree.get_commands()]
        self.assertEqual(len(names), len(set(names)), f"çift kayıtlı slash komut: {names}")

    def test_07_hybrid_commands_carry_permission_checks(self):
        """kumiho_check hibrit komutlarda hem prefix hem slash yolunda çalışmalı."""
        module = importlib.import_module("Commands.administration.moderation")
        cog_cls = getattr(module, "Moderation")
        for _, func_name in DEFER_TARGETS:
            with self.subTest(func=func_name):
                cmd = getattr(cog_cls, func_name)
                self.assertIsInstance(
                    cmd,
                    (commands.HybridCommand, commands.HybridGroup),
                    f"{func_name} hibrit komut değil",
                )
                self.assertTrue(
                    cmd.checks, f"{func_name} üzerinde yetki kontrolü (kumiho_check) yok"
                )
                self.assertIsNotNone(cmd.app_command, f"{func_name} slash varyantı üretmemiş")

    def test_08_slowmode_has_autocomplete(self):
        kanal = self.bot.tree.get_command("kanal")
        self.assertIsNotNone(kanal, "/kanal grubu slash ağacında yok")
        cmd = next(c for c in getattr(kanal, "commands", []) if c.name == "slowmode")
        param = {p.name: p for p in cmd.parameters}["seconds"]
        self.assertTrue(param.autocomplete, "kanal slowmode.seconds autocomplete taşımıyor")


# ---------------------------------------------------------------------------
# 2) Defer sırası
# ---------------------------------------------------------------------------

class TestDeferOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trees = {key: _parse(path) for key, path in FILES.items()}

    def test_01_defer_before_first_response(self):
        for class_name, func_name in DEFER_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.trees["moderation"], class_name, func_name)
                self.assertIsNotNone(func, f"{class_name}.{func_name} bulunamadı")

                defer_lines = _call_lines(func, {"defer"})
                response_lines = _call_lines(func, RESPONSE_ATTRS)

                self.assertTrue(defer_lines, f"{class_name}.{func_name} içinde ctx.defer yok")
                if response_lines:
                    self.assertLess(
                        min(defer_lines),
                        min(response_lines),
                        f"{class_name}.{func_name}: defer ilk yanıttan sonra "
                        f"(defer {min(defer_lines)}, yanıt {min(response_lines)})",
                    )

    def test_02_defer_uses_ephemeral(self):
        for class_name, func_name in DEFER_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.trees["moderation"], class_name, func_name)
                self.assertIsNotNone(func)
                self.assertTrue(
                    _defer_ephemeral_true(func),
                    f"{class_name}.{func_name}: defer(ephemeral=True) kullanılmamış",
                )

    def test_03_handlers_do_not_call_send_message_directly(self):
        offenders = []
        for class_name, func_name in DEFER_TARGETS:
            func = _find_func(self.trees["moderation"], class_name, func_name)
            self.assertIsNotNone(func)
            for node in ast.walk(func):
                if isinstance(node, ast.Attribute) and node.attr == "send_message":
                    offenders.append(f"{FILES['moderation']}:{node.lineno} ({func_name})")
        self.assertEqual(offenders, [], f"doğrudan send_message kullanımı: {offenders}")


# ---------------------------------------------------------------------------
# 3) Görsel standart + dokümantasyon
# ---------------------------------------------------------------------------

class TestEmbedStandard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = _parse(FILES["moderation"])

    def test_01_module_imports_core_embed_helpers(self):
        allowed = {"standard_embed", "success_embed", "error_embed", "usage_embed"}
        imported = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom) and node.module == "core.embed":
                imported.update(alias.name for alias in node.names)
        self.assertTrue(allowed & imported, f"core.embed yardımcıları import edilmiyor: {imported}")

    def test_02_target_handlers_use_standard_embeds(self):
        # NEXT-B: `modlogs` govdesi `_modlogs_embed` yardimcisina tasindi
        # (panel + komut paylasimi); delegasyon da gecerli sayilir.
        allowed = {"standard_embed", "success_embed", "error_embed", "usage_embed",
                   "_modlogs_embed", "_warns_embed"}
        for class_name, func_name in EMBED_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.tree, class_name, func_name)
                self.assertIsNotNone(func)
                used = {
                    node.func.id
                    for node in ast.walk(func)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                } | {
                    node.func.attr
                    for node in ast.walk(func)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                }
                self.assertTrue(
                    allowed & used,
                    f"{class_name}.{func_name} standart embed kullanmıyor: {sorted(used)}",
                )

    def test_03_docstrings_show_slash_usage(self):
        for class_name, func_name in EMBED_TARGETS:
            with self.subTest(func=f"{class_name}.{func_name}"):
                func = _find_func(self.tree, class_name, func_name)
                self.assertIsNotNone(func)
                doc = ast.get_docstring(func) or ""
                self.assertIn("/", doc, f"{class_name}.{func_name} docstring'inde slash kullanımı yok")
                self.assertIn("{prefix}", doc, f"{class_name}.{func_name} docstring'inde prefix kullanımı yok")

    def test_04_no_bare_discord_embed_in_handlers(self):
        """Handler'lar discord.Embed(...) çağırmamalı; tek giriş noktası core.embed."""
        offenders = []
        for class_name, func_name in EMBED_TARGETS:
            func = _find_func(self.tree, class_name, func_name)
            for node in ast.walk(func):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "Embed"
                ):
                    offenders.append(f"{class_name}.{func_name}:{node.lineno}")
        self.assertEqual(offenders, [], f"doğrudan discord.Embed kullanımı: {offenders}")

    def test_05_colors_come_from_palette(self):
        """Palet sabitleri PLAN §3.3 hex değerleriyle tanımlı olmalı."""
        consts = {}
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                call = node.value
                if (
                    isinstance(call.func, ast.Attribute)
                    and call.func.attr == "from_str"
                    and call.args
                    and isinstance(call.args[0], ast.Constant)
                ):
                    for t in node.targets:
                        if isinstance(t, ast.Name):
                            consts[t.id] = call.args[0].value
        self.assertEqual(consts.get("COLOR_SUCCESS"), "#2ECC71")
        self.assertEqual(consts.get("COLOR_ERROR"), "#E74C3C")
        self.assertEqual(consts.get("COLOR_WARNING"), "#E67E22")
        self.assertEqual(consts.get("COLOR_INFO"), "#5865F2")
        self.assertEqual(consts.get("COLOR_NEUTRAL"), "#95A5A6")


class TestTreeSync(unittest.TestCase):
    def test_main_calls_tree_sync_in_setup_hook(self):
        tree = _parse("main.py")
        setup_hook = None
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == "KumihoBot":
                for child in node.body:
                    if isinstance(child, ast.AsyncFunctionDef) and child.name == "setup_hook":
                        setup_hook = child
        self.assertIsNotNone(setup_hook, "KumihoBot.setup_hook bulunamadı")
        self.assertTrue(_call_lines(setup_hook, {"sync"}), "setup_hook içinde tree.sync çağrısı yok")


class TestEmbedBuilderHelpers(unittest.TestCase):
    def test_standard_embed_shape(self):
        from core.embed import error_embed, standard_embed, success_embed, usage_embed

        embed = standard_embed("Başlık", "Açıklama", thumbnail_url="https://x/y.png")
        self.assertEqual(embed.title, "Başlık")
        self.assertEqual(embed.description, "Açıklama")
        self.assertIsNotNone(embed.footer.text)
        self.assertIsNotNone(embed.timestamp)
        self.assertEqual(embed.thumbnail.url, "https://x/y.png")

        for helper in (success_embed, error_embed):
            built = helper("T", "D")
            self.assertIsNotNone(built.colour)
            self.assertIsNotNone(built.footer.text)

        usage = usage_embed("/kick user:@uye")
        self.assertTrue(usage.fields)
        self.assertIn("/kick", usage.fields[0].value)


# ---------------------------------------------------------------------------
# 4) Handler çalıştırma (sahte ctx/db) — embed gerçekten üretiliyor mu?
# ---------------------------------------------------------------------------

class _FakeAvatar:
    url = "https://cdn.example/avatar.png"


class _FakeUser:
    id = 1
    name = "test"
    display_name = "test"
    mention = "<@1>"
    display_avatar = _FakeAvatar()

    def __eq__(self, other):
        return id(self) == id(other)


class _FakeRole:
    def __init__(self, position=1):
        self.position = position


class _FakeMember:
    def __init__(self, member_id=222, position=1, voice=None):
        self.id = member_id
        self.name = "hedef"
        self.display_name = "Hedef"
        self.mention = f"<@{member_id}>"
        self.top_role = _FakeRole(position)
        self.voice = voice
        self.roles = []

    def is_timed_out(self):
        return False


class _FakePerms:
    administrator = True
    manage_channels = True
    manage_messages = True
    kick_members = True
    ban_members = True
    move_members = True
    connect = True


class _FakeChannel:
    id = 100
    name = "genel"
    mention = "<#100>"
    topic = None
    position = 0
    slowmode_delay = 0

    def permissions_for(self, _member):
        return _FakePerms()

    async def purge(self, limit=100):
        return list(range(limit))

    async def edit(self, **kwargs):
        return None

    async def send(self, *args, **kwargs):
        return _FakeMessage()

    async def delete(self, *args, **kwargs):
        return None


class _FakeMessage:
    async def delete(self, *args, **kwargs):
        return None


class _FakeGuild:
    id = 42
    name = "Test Sunucu"
    icon = None
    owner_id = 1

    def __init__(self):
        self.me = _FakeMember(member_id=999, position=100)

    def get_member(self, _id):
        return None

    def get_channel(self, _id):
        return None

    def get_role(self, _id):
        return None

    async def create_text_channel(self, name=None, **kwargs):
        channel = _FakeChannel()
        channel.name = name or "yeni-kanal"
        return channel

    async def unban(self, *args, **kwargs):
        return None

    async def ban(self, *args, **kwargs):
        return None


class _FakeDB:
    def __init__(self, row=None, rows=None, admin_events=None):
        self.row = row
        self.rows = rows if rows is not None else []
        self.admin_events = admin_events if admin_events is not None else []
        self.executed = []
        self.logged = []

    async def fetchone(self, *args, **kwargs):
        return self.row

    async def fetchall(self, *args, **kwargs):
        return self.rows

    async def fetch_admin_events(self, **kwargs):
        return self.admin_events

    async def execute(self, *args, **kwargs):
        self.executed.append(args)

    async def log_admin_event(self, **kwargs):
        self.logged.append(kwargs)

    async def log_db_event(self, *args, **kwargs):
        return None


class _FakeBot:
    def __init__(self, db=None):
        self.user = _FakeUser()
        self.db = db or _FakeDB()
        self.dispatched = []

    def dispatch(self, event, *args, **kwargs):
        self.dispatched.append((event, args))


class _FakeCtx:
    """Prefix yolunu taklit eden minimal Context (interaction=None)."""

    interaction = None

    def __init__(self, bot, guild=None, author=None, channel=None):
        self.bot = bot
        self.guild = guild or _FakeGuild()
        self.author = author or _FakeUser()
        self.prefix = "f."
        self.channel = channel or _FakeChannel()
        self.message = None
        self.deferred = []
        self.sent = []

    async def defer(self, *, ephemeral: bool = False):
        self.deferred.append(ephemeral)

    async def send(self, content=None, *, embed=None, view=None, ephemeral=False, **kwargs):
        self.sent.append({"content": content, "embed": embed, "view": view, "ephemeral": ephemeral})
        return _FakeMessage()


class TestHandlerRuntime(unittest.TestCase):
    def _cog(self, db=None):
        from Commands.administration.moderation import Moderation

        cog = Moderation.__new__(Moderation)
        cog.bot = _FakeBot(db)
        return cog

    def test_01_kick_without_member_returns_usage_embed(self):
        cog = self._cog()
        ctx = _FakeCtx(cog.bot)
        asyncio.run(cog.kick.callback(cog, ctx, None))

        self.assertEqual(ctx.deferred, [True])
        self.assertEqual(len(ctx.sent), 1)
        embed = ctx.sent[0]["embed"]
        self.assertIsNotNone(embed)
        self.assertIn("Kullanım", embed.title)
        self.assertIn("/kick", embed.fields[0].value)
        self.assertTrue(ctx.sent[0]["ephemeral"])
        self.assertIsNotNone(ctx.sent[0]["view"])

    def test_02_purge_rejects_out_of_range_amount(self):
        cog = self._cog()
        ctx = _FakeCtx(cog.bot)
        asyncio.run(cog.purge.callback(cog, ctx, 0))

        self.assertEqual(ctx.deferred, [True])
        embed = ctx.sent[-1]["embed"]
        self.assertIn("Geçersiz Miktar", embed.title)
        self.assertIn("1-500", embed.description)

    def test_03_purge_success_uses_success_embed_and_logs(self):
        db = _FakeDB()
        cog = self._cog(db)
        ctx = _FakeCtx(cog.bot)
        ctx._kumiho_confirmed = True  # UX-E: dogrudan komut onay kapisi atlandi (yurutme testi)
        asyncio.run(cog.purge.callback(cog, ctx, 5))

        embed = ctx.sent[-1]["embed"]
        self.assertIn("Mesajlar Silindi", embed.title)
        self.assertIn("`5`", embed.description)
        self.assertEqual(len(db.logged), 1)
        self.assertEqual(db.logged[0]["action_type"], "PURGE")

    def test_04_slowmode_rejects_invalid_seconds(self):
        cog = self._cog()
        ctx = _FakeCtx(cog.bot)
        asyncio.run(cog.slowmode.callback(cog, ctx, "abc", None))

        embed = ctx.sent[-1]["embed"]
        self.assertIn("Kullanım", embed.title)
        self.assertIn("/kanal slowmode", embed.fields[0].value)

    def test_05_clearwarn_unknown_id_returns_error(self):
        cog = self._cog(_FakeDB(row=None))
        ctx = _FakeCtx(cog.bot)
        asyncio.run(cog.clearwarn.callback(cog, ctx, 7))

        embed = ctx.sent[-1]["embed"]
        self.assertIn("Bulunamadı", embed.title)
        self.assertIn("#7", embed.description)

    def test_06_vmute_member_not_in_voice_returns_error(self):
        cog = self._cog()
        ctx = _FakeCtx(cog.bot)
        member = _FakeMember(position=1, voice=None)
        asyncio.run(cog.vmute.callback(cog, ctx, member))

        embed = ctx.sent[-1]["embed"]
        self.assertIn("Ses Kanalında Değil", embed.title)

    def test_07_modpanel_sends_view_ephemeral(self):
        cog = self._cog()
        ctx = _FakeCtx(cog.bot)
        asyncio.run(cog.modpanel.callback(cog, ctx))

        self.assertEqual(ctx.deferred, [True])
        sent = ctx.sent[-1]
        self.assertIsNotNone(sent["embed"])
        self.assertIn("Moderatör Kontrol Paneli", sent["embed"].title)
        self.assertIsNotNone(sent["view"])
        self.assertTrue(sent["ephemeral"])

    def test_08_modlogs_empty_returns_neutral_embed(self):
        cog = self._cog(_FakeDB(admin_events=[]))
        ctx = _FakeCtx(cog.bot)
        asyncio.run(cog.modlogs.callback(cog, ctx, None, 10))

        embed = ctx.sent[-1]["embed"]
        self.assertIn("Mod Log", embed.title)
        self.assertIn("Hiçbir kayıt", embed.description)

    def test_09_warns_empty_list_is_neutral(self):
        cog = self._cog(_FakeDB(rows=[]))
        ctx = _FakeCtx(cog.bot)
        member = _FakeMember()
        asyncio.run(cog.warns.callback(cog, ctx, member))

        embed = ctx.sent[-1]["embed"]
        self.assertIn("Uyarılar", embed.title)
        self.assertIn("uyarısı yok", embed.description)

    def test_10_kick_success_logs_and_uses_success_embed(self):
        db = _FakeDB()
        cog = self._cog(db)
        ctx = _FakeCtx(cog.bot)
        member = _FakeMember(position=1)

        async def _kick(reason=None):
            return None

        member.kick = _kick
        ctx._kumiho_confirmed = True  # UX-E: dogrudan komut onay kapisi atlandi (yurutme testi)
        asyncio.run(cog.kick.callback(cog, ctx, member, reason="spam"))

        embed = ctx.sent[-1]["embed"]
        self.assertIn("Kullanıcı Atıldı", embed.title)
        self.assertIn("spam", embed.description)
        self.assertEqual(db.logged[-1]["action_type"], "KICK")
        self.assertEqual(db.logged[-1]["target_id"], member.id)


if __name__ == "__main__":
    unittest.main()
