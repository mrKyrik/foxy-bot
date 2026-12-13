"""SLASH DÜZELTME-1 (K-01..K-04) statik regresyon testleri.

Kaynak: docs/slash-migration/test-raporu.md bulguları.
- K-01: main.py on_ready içinde, yapılandırma anahtarıyla kapatılabilen global tree sync.
- K-02: Commands/owner.py f.sync üzerinde explicit yetki kontrolü.
- K-03: app komutlarında commands.check tabanlı @kumiho_check kullanılmaz;
  onun yerine app_commands.check tabanlı @kumiho_app_check kullanılır.
  INT-2 güncellemesi: FINAL5-G1 permissions'i slash-only'den hibrit
  `/yetki` grubuna çevirdi. Hibrit yapraklarda @kumiho_check hem prefix
  yolunda hem slash yolunda çalışır (discord.py HybridCommand._check_can_run
  wrapped commands-check'lerini de koşar); bu yüzden K-03'ün "saf
  app_commands'da prefix-check no-op" öncülü hibrit yapraklar için geçersiz.
  Testler hibrit gerçeğine çekildi: 8 yetki yaprağı @kumiho_check("owner")
  taşımalı ve runtime checks listesi dolu olmalı.
- K-04: slash hata handler'ı @bot.event değil @bot.tree.error ile bağlıdır.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# --- K-03 --------------------------------------------------------------------

def test_permissions_app_commands_use_app_check_not_prefix_check():
    # FINAL5-G1 hibrit dönüşümü: saf app_commands yerine hibrit /yetki grubu.
    # Hibrit yapraklarda @kumiho_check("owner") slash yolunda da çalışır
    # (HybridCommand._check_can_run wrapped checks'i koşar) — K-03'ün
    # no-op öncülü burada geçersiz. 8 yetki yaprağının tamamı
    # @kumiho_check("owner") taşımalı (AST ile, dekoratör sırasından bağımsız).
    import ast

    src = _read("Commands/administration/permissions.py")
    tree = ast.parse(src)
    leaf_funcs = {
        "yetki_ekle", "yetki_kaldir", "yetki_listele", "komut_kapat",
        "komut_ac", "panel_yetki_ekle", "panel_yetki_sil", "panel_yetki_listele",
    }
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in leaf_funcs:
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Name)
                    and dec.func.id == "kumiho_check"
                    and dec.args
                    and isinstance(dec.args[0], ast.Constant)
                    and dec.args[0].value == "owner"
                ):
                    found[node.name] = True
    assert found == {name: True for name in leaf_funcs}, (
        f"yetki yapraklarında @kumiho_check('owner') eksik: {sorted(leaf_funcs - set(found))}"
    )


def test_permissions_no_unused_prefix_check_import():
    # Hibrit dönüşüm sonrası kumiho_check importu canlı kullanılıyor
    # (hibrit yapraklar + prefix-only komutlar); kullanılmayan import olmamalı.
    src = _read("Commands/administration/permissions.py")
    import_lines = [line for line in src.splitlines() if "from core.checks import" in line]
    assert import_lines, "core.checks import satırı bulunamadı"
    assert any("kumiho_check" in line for line in import_lines), (
        "kumiho_check importu kayboldu (hibrit/prefix yapraklar kullanıyor)"
    )
    uses = len(re.findall(r"@kumiho_check\(", src))
    assert uses >= 8, f"kumiho_check kullanımı importtan fazla olmalı, bulunan: {uses}"


def test_permissions_app_commands_have_runtime_checks():
    """Runtime: /yetki hibrit grubunun 8 yaprağının her birinde check olmalı.

    Hibrit komutlarda commands-check listesi (.checks) slash yolunda da
    koşar (HybridCommand._check_can_run wrapped.checks). Eski test saf
    app_commands ağacını (get_app_commands) yürüyordu; hibrit grupta
    get_app_commands boş döner, bu yüzden __cog_commands__ üzerinden
    yetki grubu yaprakları doğrulanır."""
    from Commands.administration.permissions import Permissions
    from discord.ext import commands as ext_commands

    cog = Permissions(bot=None)
    groups = {
        c.name: c
        for c in cog.__cog_commands__
        if isinstance(c, ext_commands.HybridGroup)
    }
    assert "yetki" in groups, "hibrit /yetki grubu bulunamadı"
    leaves = list(groups["yetki"].commands)
    assert len(leaves) == 8, f"beklenen 8 yetki yaprağı, bulunan: {len(leaves)}"
    for leaf in leaves:
        assert len(leaf.checks) >= 1, f"yetki {leaf.name} komutunda runtime check yok (K-03 hibrit)"
    # CATPERM: /category-permissions yaprakları da owner-check'li olmalı.
    assert "category-permissions" in groups, "hibrit /category-permissions grubu bulunamadı"
    for leaf in groups["category-permissions"].commands:
        assert len(leaf.checks) >= 1, f"category-permissions {leaf.name} komutunda runtime check yok"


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
        r'@commands\.(?:command|hybrid_command)\(name="sync"(?:[^()]|\([^()]*\))*\)\s*\n\s*(@[^\n]*\n\s*)*\s*async def sync_tree',
        src,
    )
    assert m, "sync_tree komutu bulunamadı"
    decorator_block = m.group(0)
    assert re.search(r"@commands\.is_owner\(\)|@kumiho_check\(", decorator_block), (
        "f.sync üzerinde @commands.is_owner() / @kumiho_check('owner') yok (K-02)"
    )
