"""SLASH FIX-1 (K-01..K-04) static regression tests.

Source: findings in docs/slash-migration/test-raporu.md.
- K-01: in main.py on_ready, global tree sync that can be disabled with a config key.
- K-02: explicit permission check on Commands/owner.py f.sync.
- K-03: @kumiho_check based on commands.check is not used in app commands;
  instead @kumiho_app_check based on app_commands.check is used.
  INT-2 update: FINAL5-G1 changed permissions from slash-only to a hybrid
  `/yetki` group. In hybrid leaves @kumiho_check works on both the prefix
  path and the slash path (discord.py HybridCommand._check_can_run
  also runs wrapped commands-checks); therefore K-03's "pure
  app_commands prefix-check no-op" premise is invalid for hybrid leaves.
  Tests were pulled to the hybrid reality: 8 permission leaves must carry
  @kumiho_check("owner") and the runtime checks list must be non-empty.
- K-04: the slash error handler is bound with @bot.tree.error, not @bot.event.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# --- K-03 --------------------------------------------------------------------

def test_permissions_app_commands_use_app_check_not_prefix_check():
    # FINAL5-G1 hybrid conversion: hybrid /yetki group instead of pure app_commands.
    # In hybrid leaves @kumiho_check("owner") also works on the slash path
    # (HybridCommand._check_can_run runs wrapped checks) — K-03's
    # no-op premise is invalid here. All 8 permission leaves must carry
    # @kumiho_check("owner") (via AST, independent of decorator order).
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
        f"missing @kumiho_check('owner') in permission leaves: {sorted(leaf_funcs - set(found))}"
    )


def test_permissions_no_unused_prefix_check_import():
    # After the hybrid conversion the kumiho_check import is used live
    # (hybrid leaves + prefix-only commands); there must be no unused import.
    src = _read("Commands/administration/permissions.py")
    import_lines = [line for line in src.splitlines() if "from core.checks import" in line]
    assert import_lines, "core.checks import line not found"
    assert any("kumiho_check" in line for line in import_lines), (
        "kumiho_check import disappeared (used by hybrid/prefix leaves)"
    )
    uses = len(re.findall(r"@kumiho_check\(", src))
    assert uses >= 8, f"kumiho_check usage should exceed the import, found: {uses}"


def test_permissions_app_commands_have_runtime_checks():
    """Runtime: each of the 8 leaves of the /yetki hybrid group must have a check.

    In hybrid commands the commands-check list (.checks) also runs on the slash path
    (HybridCommand._check_can_run wrapped.checks). The old test walked the pure
    app_commands tree (get_app_commands); in a hybrid group
    get_app_commands returns empty, so the permission group leaves are verified
    via __cog_commands__."""
    from Commands.administration.permissions import Permissions
    from discord.ext import commands as ext_commands

    cog = Permissions(bot=None)
    groups = {
        c.name: c
        for c in cog.__cog_commands__
        if isinstance(c, ext_commands.HybridGroup)
    }
    assert "yetki" in groups, "hybrid /yetki group not found"
    leaves = list(groups["yetki"].commands)
    assert len(leaves) == 8, f"expected 8 permission leaves, found: {len(leaves)}"
    for leaf in leaves:
        assert len(leaf.checks) >= 1, f"no runtime check on permission {leaf.name} command (K-03 hybrid)"
    # CATPERM: /category-permissions leaves must also have an owner-check.
    assert "category-permissions" in groups, "hybrid /category-permissions group not found"
    for leaf in groups["category-permissions"].commands:
        assert len(leaf.checks) >= 1, f"no runtime check on category-permissions {leaf.name} command"


# --- K-04 --------------------------------------------------------------------

def test_tree_error_handler_bound_via_tree_error():
    src = _read("main.py")
    assert "@bot.tree.error" in src, "no @bot.tree.error handler in main.py (K-04)"
    # Dead code: there must be no on_app_command_error defined with @bot.event.
    assert not re.search(
        r"@bot\.event\s*\nasync def on_app_command_error", src
    ), "on_app_command_error is still defined with @bot.event (no such event in discord.py)"
    handler = re.search(
        r"@bot\.tree\.error\s*\nasync def on_app_command_error\(.*?(?=\n@bot\.event|\Z)",
        src,
        re.DOTALL,
    )
    assert handler, "on_app_command_error under @bot.tree.error not found"
    body = handler.group(0)
    # UX-B: branches moved to the central formatter; the handler delegates to build_error_message,
    # CommandDisabled/CommandNotAllowed/CheckFailure classification
    # lives in core/command_errors.classify_error (behaviour tests:
    # tests/test_command_error_main.py + tests/test_command_errors.py).
    assert "build_error_message" in body, "tree error handler must delegate to the central formatter (UX-B)"
    helper_src = _read("core/command_errors.py")
    for exc_name in ("CommandDisabled", "CommandNotAllowed", "CheckFailure"):
        assert exc_name in helper_src, f"formatter does not contain the {exc_name} branch"
    assert "interaction.response.is_done()" in body, "the is_done() check must be preserved"
    assert "ephemeral=True" in body, "user messages must be ephemeral"


# --- K-01 --------------------------------------------------------------------

def test_on_ready_has_configurable_global_sync():
    src = _read("main.py")
    assert "AUTO_SYNC_SLASH_COMMANDS" in src, "no disableable sync key (K-01)"
    # UX-B (a0ab226) removed the `from core.checks import` line after on_ready;
    # the body is taken up to the next section heading.
    on_ready = re.search(
        r"async def on_ready\(\):(.*?)(?=\n@bot\.event|\nasync def on_command_error|\Z)", src, re.DOTALL
    )
    assert on_ready, "on_ready body not found"
    body = on_ready.group(1)
    assert "await bot.tree.sync()" in body, "no global bot.tree.sync() in on_ready (K-01)"
    assert "AUTO_SYNC_SLASH_COMMANDS" in body, "sync must be tied to the config key"
    assert "log.exception" in body, "sync error must be logged"


# --- K-02 --------------------------------------------------------------------

def test_owner_sync_command_requires_owner():
    src = _read("Commands/owner.py")
    m = re.search(
        r'@commands\.(?:command|hybrid_command)\(name="sync"(?:[^()]|\([^()]*\))*\)\s*\n\s*(@[^\n]*\n\s*)*\s*async def sync_tree',
        src,
    )
    assert m, "sync_tree command not found"
    decorator_block = m.group(0)
    assert re.search(r"@commands\.is_owner\(\)|@kumiho_check\(", decorator_block), (
        "no @commands.is_owner() / @kumiho_check('owner') on f.sync (K-02)"
    )
