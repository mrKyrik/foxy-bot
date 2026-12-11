"""SLASH DÜZELTME-1 (K-01..K-04) statik regresyon testleri.

Kaynak: docs/slash-migration/test-raporu.md bulguları.
- K-01: main.py on_ready içinde, yapılandırma anahtarıyla kapatılabilen global tree sync.
- K-02: Commands/owner.py f.sync üzerinde explicit yetki kontrolü.
- K-03: app komutlarında commands.check tabanlı @kumiho_check kullanılmaz;
  onun yerine app_commands.check tabanlı @kumiho_app_check kullanılır.
- K-04: slash hata handler'ı @bot.event değil @bot.tree.error ile bağlıdır.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# --- K-03 --------------------------------------------------------------------

def test_permissions_app_commands_use_app_check_not_prefix_check():
    src = _read("Commands/administration/permissions.py")
    # Prefix check'i (commands.check) slash'ta no-op; hiçbir app komutunda olmamalı.
    assert not re.search(r"@kumiho_check\(", src), "permissions.py'de @kumiho_check hâlâ var (slash'ta no-op)"
    # 8 yetki komutunun tamamı @kumiho_app_check("owner") kullanmalı.
    count = len(re.findall(r'@kumiho_app_check\("owner"\)', src))
    assert count == 8, f"beklenen 8 @kumiho_app_check('owner'), bulunan: {count}"


def test_permissions_no_unused_prefix_check_import():
    src = _read("Commands/administration/permissions.py")
    import_lines = [line for line in src.splitlines() if "from core.checks import" in line]
    assert import_lines, "core.checks import satırı bulunamadı"
    for line in import_lines:
        # kumiho_app_check adının içindeki 'kumiho_check' alt dizgesi sayılmaz.
        names = re.sub(r"kumiho_app_check", "", line)
        assert "kumiho_check" not in names, f"kullanılmayan kumiho_check importu: {line}"


def test_permissions_app_commands_have_runtime_checks():
    """Runtime: her app komutunun Command.checks listesi dolu olmalı.

    discord.py 2.7.1'de Command.__init__ callback.__discord_app_commands_checks__
    listesini .checks'e kopyalar; @kumiho_check (commands.check) bunu hiç yazmadığı
    için eski hâliyle liste boş kalıyordu (K-03)."""
    from Commands.administration.permissions import Permissions
    from discord import app_commands

    cog = Permissions(bot=None)
    found = []

    def walk(cmds, prefix=""):
        for cmd in cmds:
            if isinstance(cmd, app_commands.Group):
                walk(cmd.commands, prefix + cmd.name + " ")
            else:
                found.append((prefix + cmd.name, cmd))

    walk(cog.get_app_commands())
    assert len(found) == 8, f"beklenen 8 app komutu, bulunan: {len(found)}"
    for name, cmd in found:
        assert len(cmd.checks) >= 1, f"{name} komutunda runtime app check yok (K-03)"


# --- K-04 --------------------------------------------------------------------

def test_tree_error_handler_bound_via_tree_error():
    src = _read("main.py")
    assert "@bot.tree.error" in src, "main.py'de @bot.tree.error handler'ı yok (K-04)"
    # Ölü kod: @bot.event ile tanımlı on_app_command_error olmamalı.
    assert not re.search(
        r"@bot\.event\s*\nasync def on_app_command_error", src
    ), "on_app_command_error hâlâ @bot.event ile tanımlı (discord.py'de böyle event yok)"
    handler = re.search(
        r"@bot\.tree\.error\s*\nasync def on_app_command_error\(.*?(?=\n@bot\.event|\Z)",
        src,
        re.DOTALL,
    )
    assert handler, "@bot.tree.error altındaki on_app_command_error bulunamadı"
    body = handler.group(0)
    # UX-B: dallar merkezî formatlayıcıya taşındı; handler build_error_message'a
    # delege eder, CommandDisabled/CommandNotAllowed/CheckFailure sınıflandırması
    # core/command_errors.classify_error içinde yaşar (davranış testleri:
    # tests/test_command_error_main.py + tests/test_command_errors.py).
    assert "build_error_message" in body, "tree error handler merkezî formatlayıcıya delege etmeli (UX-B)"
    helper_src = _read("core/command_errors.py")
    for exc_name in ("CommandDisabled", "CommandNotAllowed", "CheckFailure"):
        assert exc_name in helper_src, f"formatlayıcı {exc_name} dalını içermiyor"
    assert "interaction.response.is_done()" in body, "is_done() kontrolü korunmalı"
    assert "ephemeral=True" in body, "kullanıcı mesajları ephemeral olmalı"


# --- K-01 --------------------------------------------------------------------

def test_on_ready_has_configurable_global_sync():
    src = _read("main.py")
    assert "AUTO_SYNC_SLASH_COMMANDS" in src, "kapatılabilir sync anahtarı yok (K-01)"
    # UX-B (a0ab226) on_ready sonrasindaki `from core.checks import` satirini
    # kaldirdi; govde sonraki bolum basligina kadar alinir.
    on_ready = re.search(
        r"async def on_ready\(\):(.*?)(?=\n@bot\.event|\nasync def on_command_error|\Z)", src, re.DOTALL
    )
    assert on_ready, "on_ready gövdesi bulunamadı"
    body = on_ready.group(1)
    assert "await bot.tree.sync()" in body, "on_ready içinde global bot.tree.sync() yok (K-01)"
    assert "AUTO_SYNC_SLASH_COMMANDS" in body, "sync, yapılandırma anahtarına bağlı olmalı"
    assert "log.exception" in body, "sync hatası loglanmalı"


# --- K-02 --------------------------------------------------------------------

def test_owner_sync_command_requires_owner():
    src = _read("Commands/owner.py")
    m = re.search(
        r'@commands\.(?:command|hybrid_command)\(name="sync"[^)]*\)\s*\n\s*(@[^\n]*\n\s*)*\s*async def sync_tree',
        src,
    )
    assert m, "sync_tree komutu bulunamadı"
    decorator_block = m.group(0)
    assert re.search(r"@commands\.is_owner\(\)|@kumiho_check\(", decorator_block), (
        "f.sync üzerinde @commands.is_owner() / @kumiho_check('owner') yok (K-02)"
    )
