"""GAP-1 role menus + join auto-role pin tests.

Covers: the pure toggle/eligibility helpers, the persistent select and
button interactions (add + remove, ineligible roles refused, log rows
written), publishing from the setup panel (validation refusals), the
join auto-role listener, the DB accessors, and the guarded setup panel
(unauthorized setup interaction denied, dropdown gained the roles entry).
"""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.role_menus as rm  # noqa: E402
from core.role_menus import (  # noqa: E402
    compute_toggle,
    partition_menu_roles,
    role_ineligible_reason,
)


def fake_role(rid, name="Rol", position=1, managed=False, admin=False, default=False):
    role = SimpleNamespace(
        id=rid, name=name, position=position, managed=managed,
        permissions=SimpleNamespace(administrator=admin),
        mention=f"<@&{rid}>",
    )
    role.is_default = lambda: default
    return role


def fake_guild(roles=(), top_position=10):
    guild = SimpleNamespace(id=999, name="Test")
    guild.me = SimpleNamespace(top_role=SimpleNamespace(position=top_position))
    by_id = {r.id: r for r in roles}
    guild.get_role = lambda rid: by_id.get(rid)
    return guild


def fake_member(guild, roles=(), bot=False, uid=4242):
    member = SimpleNamespace(
        id=uid, name="uyelik", bot=bot, guild=guild, roles=list(roles),
        mention=f"<@{uid}>",
    )
    member.add_roles = AsyncMock()
    member.remove_roles = AsyncMock()
    return member


def fake_db(**overrides):
    db = SimpleNamespace(
        add_user_role=AsyncMock(),
        remove_user_role=AsyncMock(),
        log_db_event=AsyncMock(),
        create_role_menu=AsyncMock(),
        get_role_menu=AsyncMock(return_value=None),
        set_guild_auto_role=AsyncMock(),
        get_guild_auto_role=AsyncMock(return_value=None),
    )
    for key, value in overrides.items():
        setattr(db, key, value)
    return db


def fake_interaction(bot, guild, user, channel=None):
    return SimpleNamespace(
        client=bot, guild=guild, user=user, locale="en",
        channel=channel or SimpleNamespace(id=555, mention="<#555>"),
        response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
        edit_original_response=AsyncMock(),
    )


class TestPureHelpers(unittest.TestCase):
    def test_toggle_adds_selected_and_removes_unselected(self):
        self.assertEqual(compute_toggle([1, 2], [1, 2, 3], [2, 3]), ([3], [1]))

    def test_toggle_ignores_ids_outside_the_menu(self):
        self.assertEqual(compute_toggle([1, 9], [1, 2], [9]), ([], [1]))

    def test_toggle_empty_selection_removes_all_menu_roles(self):
        self.assertEqual(compute_toggle([1, 2], [1, 2], []), ([], [1, 2]))

    def test_ineligible_reasons(self):
        self.assertEqual(role_ineligible_reason(None), "missing")
        self.assertEqual(role_ineligible_reason(fake_role(1, default=True)), "default")
        self.assertEqual(role_ineligible_reason(fake_role(1, managed=True)), "managed")
        self.assertEqual(role_ineligible_reason(fake_role(1, admin=True)), "administrator")
        self.assertEqual(role_ineligible_reason(fake_role(1, position=10), 10), "hierarchy")
        self.assertIsNone(role_ineligible_reason(fake_role(1, position=9), 10))

    def test_partition(self):
        ok, bad = partition_menu_roles(
            [fake_role(1), fake_role(2, managed=True), fake_role(3, admin=True)], 10
        )
        self.assertEqual([r.id for r in ok], [1])
        self.assertEqual([(r.id, why) for r, why in bad], [(2, "managed"), (3, "administrator")])


class TestApplySelection(unittest.IsolatedAsyncioTestCase):
    async def test_select_adds_and_removes_with_log_rows(self):
        r1 = fake_role(11, "Mavi")
        r2 = fake_role(12, "Kirmizi")
        guild = fake_guild([r1, r2])
        member = fake_member(guild, roles=[r1])
        db = fake_db()
        bot = SimpleNamespace(db=db)
        ix = fake_interaction(bot, guild, member)
        summary = await rm.apply_selection(
            bot, ix, {"menu_id": "abc"}, [r1, r2], ["12"], "en"
        )
        self.assertEqual([r.id for r in summary["added"]], [12])
        self.assertEqual([r.id for r in summary["removed"]], [11])
        member.add_roles.assert_awaited_once()
        member.remove_roles.assert_awaited_once()
        event_types = [c.kwargs["event_type"] for c in db.log_db_event.await_args_list]
        self.assertEqual(event_types, ["role_menu_add", "role_menu_remove"])
        # Role-name snapshot survives in the log details.
        added_details = db.log_db_event.await_args_list[0].kwargs["details"]
        self.assertEqual(added_details["role_name"], "Kirmizi")
        ix.response.send_message.assert_awaited_once()
        self.assertTrue(ix.response.send_message.call_args.kwargs["ephemeral"])

    async def test_ineligible_role_is_never_granted(self):
        admin_role = fake_role(13, "Yonetici", admin=True)
        guild = fake_guild([admin_role])
        member = fake_member(guild)
        bot = SimpleNamespace(db=fake_db())
        ix = fake_interaction(bot, guild, member)
        summary = await rm.apply_selection(bot, ix, {"menu_id": "x"}, [admin_role], ["13"], "en")
        self.assertEqual(summary["added"], [])
        member.add_roles.assert_not_called()

    async def test_dm_interaction_is_refused(self):
        bot = SimpleNamespace(db=fake_db())
        ix = fake_interaction(bot, None, SimpleNamespace(id=1, roles=None))
        ix.guild = None
        await rm.apply_selection(bot, ix, {"menu_id": "x"}, [], [], "en")
        ix.response.send_message.assert_awaited_once()


class TestPersistentItems(unittest.IsolatedAsyncioTestCase):
    async def test_button_toggles_single_role_on_and_off(self):
        role = fake_role(21, "Spor")
        guild = fake_guild([role])
        db = fake_db()
        bot = SimpleNamespace(db=db)
        member = fake_member(guild)
        item = rm.RoleMenuButtonItem("menu1", role, has_role=False, loc="en")
        await item.callback(fake_interaction(bot, guild, member))
        member.add_roles.assert_awaited_once()
        # Now holding it: the next click removes it.
        member2 = fake_member(guild, roles=[role])
        item2 = rm.RoleMenuButtonItem("menu1", role, has_role=True, loc="en")
        await item2.callback(fake_interaction(bot, guild, member2))
        member2.remove_roles.assert_awaited_once()

    async def test_select_from_custom_id_rebuilds_with_defaults(self):
        r1 = fake_role(31, "A")
        r2 = fake_role(32, "B")
        guild = fake_guild([r1, r2])
        menu = {"menu_id": "m9", "guild_id": "999", "mode": "select", "role_ids": ["31", "32"]}
        db = fake_db(get_role_menu=AsyncMock(return_value=menu))
        bot = SimpleNamespace(db=db)
        member = fake_member(guild, roles=[r2])
        ix = fake_interaction(bot, guild, member)

        class _Match(dict):
            pass

        item = await rm.RoleMenuSelectItem.from_custom_id(ix, object(), _Match(id="m9"))
        self.assertIsNotNone(item)
        defaults = {o.value: o.default for o in item.item.options}
        self.assertEqual(defaults, {"31": False, "32": True})
        self.assertEqual(item.item.min_values, 0)


class TestPublish(unittest.IsolatedAsyncioTestCase):
    def fake_channel(self):
        channel = SimpleNamespace(id=555, mention="<#555>")
        channel.send = AsyncMock(return_value=SimpleNamespace(id=777))
        return channel

    async def test_publish_sends_panel_and_stores_row(self):
        roles = [fake_role(41, "A"), fake_role(42, "B")]
        guild = fake_guild(roles)
        bot = SimpleNamespace(db=fake_db())
        channel = self.fake_channel()
        menu_id, message = await rm.publish_role_menu(bot, guild, channel, roles, loc="en")
        self.assertEqual(message.id, 777)
        channel.send.assert_awaited_once()
        kwargs = channel.send.call_args.kwargs
        select = kwargs["view"].children[0]
        self.assertEqual(select.custom_id, f"role_menu_{menu_id}")
        bot.db.create_role_menu.assert_awaited_once()
        args = bot.db.create_role_menu.call_args.args
        self.assertEqual(args[6], [41, 42])

    async def test_publish_refuses_ineligible_and_button_overload(self):
        guild = fake_guild()
        bot = SimpleNamespace(db=fake_db())
        channel = self.fake_channel()
        with self.assertRaises(ValueError):
            await rm.publish_role_menu(bot, guild, channel, [fake_role(43, managed=True)])
        many = [fake_role(50 + i) for i in range(6)]
        with self.assertRaises(ValueError):
            await rm.publish_role_menu(bot, guild, channel, many, mode="buttons")
        channel.send.assert_not_called()


class TestAutoRole(unittest.IsolatedAsyncioTestCase):
    async def test_join_grants_configured_role_and_logs(self):
        role = fake_role(61, "Uyeler")
        guild = fake_guild([role])
        db = fake_db(get_guild_auto_role=AsyncMock(return_value="61"))
        cog = rm.RoleMenus(SimpleNamespace(db=db))
        member = fake_member(guild)
        self.assertTrue(await cog.apply_auto_role(member))
        member.add_roles.assert_awaited_once()
        db.add_user_role.assert_awaited_once()
        self.assertEqual(db.log_db_event.await_args.kwargs["event_type"], "auto_role_grant")
        self.assertEqual(
            db.log_db_event.await_args.kwargs["details"]["role_name"], "Uyeler"
        )

    async def test_no_setting_no_grant(self):
        guild = fake_guild()
        cog = rm.RoleMenus(SimpleNamespace(db=fake_db()))
        member = fake_member(guild)
        self.assertFalse(await cog.apply_auto_role(member))
        member.add_roles.assert_not_called()

    async def test_bot_and_ineligible_role_are_skipped(self):
        role = fake_role(62, "Yonetilen", managed=True)
        guild = fake_guild([role])
        db = fake_db(get_guild_auto_role=AsyncMock(return_value="62"))
        cog = rm.RoleMenus(SimpleNamespace(db=db))
        self.assertFalse(await cog.apply_auto_role(fake_member(guild, bot=True)))
        member = fake_member(guild)
        self.assertFalse(await cog.apply_auto_role(member))
        member.add_roles.assert_not_called()


class TestDatabaseAccessors(unittest.IsolatedAsyncioTestCase):
    def make_db(self):
        from core.database import Database

        db = Database.__new__(Database)
        db.execute = AsyncMock()
        db.executemany = AsyncMock()
        db.fetchone = AsyncMock(return_value={"role_id": "61"})
        db.fetchall = AsyncMock(return_value=[{"role_id": "41"}, {"role_id": "42"}])
        return db

    async def test_create_and_get_menu(self):
        db = self.make_db()
        await db.create_role_menu("m1", 999, 555, 777, "select", 111, [41, 42])
        self.assertIn("INSERT INTO role_menus", db.execute.call_args.args[0])
        self.assertEqual(db.executemany.await_args.args[1], [("m1", "999", "41"), ("m1", "999", "42")])
        db.fetchone = AsyncMock(return_value={
            "menu_id": "m1", "guild_id": "999", "channel_id": "555",
            "message_id": "777", "menu_mode": "select",
        })
        menu = await db.get_role_menu("m1", 999)
        self.assertEqual(menu["role_ids"], ["41", "42"])
        self.assertEqual(menu["mode"], "select")
        self.assertEqual(menu["menu_mode"], "select")

    async def test_get_menu_selects_canonical_menu_mode_column(self):
        # Regression pin: the SELECT must name the canonical column
        # (menu_mode, per DDL + create INSERT), not bare ``mode`` --
        # mocks ignore SQL, so this asserts the SQL string itself.
        db = self.make_db()
        db.fetchone = AsyncMock(return_value={
            "menu_id": "m1", "guild_id": "999", "channel_id": "555",
            "message_id": "777", "menu_mode": "buttons",
        })
        menu = await db.get_role_menu("m1", 999)
        sql = db.fetchone.await_args.args[0]
        self.assertIn("menu_mode", sql)
        self.assertNotIn(", mode ", sql)
        self.assertNotIn(" mode FROM", sql)
        self.assertEqual(menu["mode"], "buttons")
        self.assertEqual(menu["menu_mode"], "buttons")

    async def test_get_menu_legacy_row_old_mode_key(self):
        # Legacy row keyed by the old column name (no menu_mode key)
        # must still read correctly via the dual-read fallback.
        db = self.make_db()
        db.fetchone = AsyncMock(return_value={
            "menu_id": "m2", "guild_id": "999", "channel_id": "555",
            "message_id": "777", "mode": "buttons",
        })
        menu = await db.get_role_menu("m2", 999)
        self.assertEqual(menu["mode"], "buttons")
        self.assertEqual(menu["menu_mode"], "buttons")
        self.assertEqual(menu["role_ids"], ["41", "42"])

    async def test_create_get_roundtrip_both_modes_real_sqlite(self):
        # True set->get round-trip through the REAL Database SQL path
        # (sqlite-backed fake pool): mock-only tests passed while the
        # live SELECT named a nonexistent column.
        tests_dir = os.path.dirname(os.path.abspath(__file__))
        if tests_dir not in sys.path:
            sys.path.insert(0, tests_dir)
        from test_db_execute_rowcount_contract import make_sqlite_database

        db, _raw = make_sqlite_database()
        await db._ensure_role_menu_tables()
        for mode in ("select", "buttons"):
            await db.create_role_menu(f"m-{mode}", 999, 555, 777, mode, 111, [41, 42])
            menu = await db.get_role_menu(f"m-{mode}", 999)
            self.assertIsNotNone(menu)
            self.assertEqual(menu["mode"], mode)
            self.assertEqual(menu["menu_mode"], mode)
            self.assertEqual(menu["role_ids"], ["41", "42"])

    async def test_get_menu_legacy_table_old_mode_column(self):
        # Pre-rename table (old ``mode`` column only, sqlite dev DB):
        # canonical SELECT fails, legacy SELECT fallback must read it.
        tests_dir = os.path.dirname(os.path.abspath(__file__))
        if tests_dir not in sys.path:
            sys.path.insert(0, tests_dir)
        from test_db_execute_rowcount_contract import make_sqlite_database

        db, raw = make_sqlite_database()
        raw.executescript(
            "CREATE TABLE role_menus (menu_id TEXT PRIMARY KEY, guild_id TEXT,"
            " channel_id TEXT, message_id TEXT, mode TEXT, created_by TEXT,"
            " created_at TEXT);"
            "CREATE TABLE role_menu_roles (menu_id TEXT, guild_id TEXT,"
            " role_id TEXT, PRIMARY KEY (menu_id, role_id));"
        )
        raw.execute(
            "INSERT INTO role_menus VALUES ('old1', '999', '555', '777', 'buttons', '111', NULL)"
        )
        raw.execute("INSERT INTO role_menu_roles VALUES ('old1', '999', '41')")
        raw.commit()
        menu = await db.get_role_menu("old1", 999)
        self.assertIsNotNone(menu)
        self.assertEqual(menu["mode"], "buttons")
        self.assertEqual(menu["menu_mode"], "buttons")
        self.assertEqual(menu["role_ids"], ["41"])

    async def test_list_role_menus_roundtrip_both_modes_real_sqlite(self):
        # list_role_menus through the REAL Database SQL path: create
        # select+buttons menus for one guild plus another guild's
        # menu, then assert guild isolation, ordering, canonical
        # mode/menu_mode dual keys and role_ids per menu.
        tests_dir = os.path.dirname(os.path.abspath(__file__))
        if tests_dir not in sys.path:
            sys.path.insert(0, tests_dir)
        from test_db_execute_rowcount_contract import make_sqlite_database

        db, _raw = make_sqlite_database()
        await db._ensure_role_menu_tables()
        self.assertEqual(await db.list_role_menus(999), [])
        await db.create_role_menu("m-buttons", 999, 556, 778, "buttons", 111, [43])
        await db.create_role_menu("m-select", 999, 555, 777, "select", 111, [41, 42])
        await db.create_role_menu("m-other", 888, 555, 777, "select", 111, [99])
        menus = await db.list_role_menus(999)
        self.assertEqual([m["menu_id"] for m in menus], ["m-buttons", "m-select"])
        by_id = {m["menu_id"]: m for m in menus}
        self.assertEqual(by_id["m-select"]["mode"], "select")
        self.assertEqual(by_id["m-select"]["menu_mode"], "select")
        self.assertEqual(by_id["m-select"]["role_ids"], ["41", "42"])
        self.assertEqual(by_id["m-select"]["channel_id"], "555")
        self.assertEqual(by_id["m-select"]["message_id"], "777")
        self.assertEqual(by_id["m-buttons"]["mode"], "buttons")
        self.assertEqual(by_id["m-buttons"]["menu_mode"], "buttons")
        self.assertEqual(by_id["m-buttons"]["role_ids"], ["43"])
        other = await db.list_role_menus(888)
        self.assertEqual([m["menu_id"] for m in other], ["m-other"])

    async def test_update_role_menu_roundtrip_real_sqlite(self):
        # update_role_menu through the REAL Database SQL path: mode +
        # roles are replaced guild-scoped; channel/message untouched;
        # wrong-guild / unknown menus are a no-op returning False.
        tests_dir = os.path.dirname(os.path.abspath(__file__))
        if tests_dir not in sys.path:
            sys.path.insert(0, tests_dir)
        from test_db_execute_rowcount_contract import make_sqlite_database

        db, _raw = make_sqlite_database()
        await db._ensure_role_menu_tables()
        await db.create_role_menu("m1", 999, 555, 777, "select", 111, [41, 42])
        self.assertTrue(await db.update_role_menu("m1", 999, [43], "buttons"))
        menu = await db.get_role_menu("m1", 999)
        self.assertEqual(menu["menu_mode"], "buttons")
        self.assertEqual(menu["mode"], "buttons")
        self.assertEqual(menu["role_ids"], ["43"])
        self.assertEqual(menu["channel_id"], "555")
        self.assertEqual(menu["message_id"], "777")
        # Wrong guild and unknown menu: no-op, row unchanged.
        self.assertFalse(await db.update_role_menu("m1", 888, [99], "select"))
        self.assertFalse(await db.update_role_menu("nope", 999, [99], "select"))
        menu = await db.get_role_menu("m1", 999)
        self.assertEqual(menu["menu_mode"], "buttons")
        self.assertEqual(menu["role_ids"], ["43"])

    async def test_auto_role_get_set(self):
        db = self.make_db()
        self.assertEqual(await db.get_guild_auto_role(999), "61")
        await db.set_guild_auto_role(999, None)
        self.assertEqual(db.execute.call_args.args[1:], ("999", None))

    async def test_ensure_swallows_errors(self):
        db = self.make_db()
        db.execute = AsyncMock(side_effect=Exception("ORA-00955 name is already used"))
        await db._ensure_role_menu_tables()
        db.execute = AsyncMock(side_effect=RuntimeError("baska hata"))
        await db._ensure_role_menu_tables()  # never raises


class TestSetupPanel(unittest.IsolatedAsyncioTestCase):
    def make_view(self, db=None):
        from Commands.administration.setup import RoleMenuSetupView

        bot = SimpleNamespace(db=db or fake_db())
        return RoleMenuSetupView(bot, loc="en"), bot

    def test_dropdown_has_roles_option(self):
        from Commands.administration.setup import SetupDropdown

        values = [o.value for o in SetupDropdown(MagicMock()).options]
        self.assertIn("roles", values)
        self.assertEqual(len(values), 14)  # GAP-B2: 14th category (verify)

    def test_panel_embed_shows_defaults(self):
        view, _bot = self.make_view()
        desc = view.build_embed().description
        self.assertIn("No roles selected yet", desc)

    async def test_unauthorized_interaction_denied(self):
        view, _bot = self.make_view()

        class _DB:
            async def fetchone(self, *a):
                return None

        ix = SimpleNamespace(
            user=SimpleNamespace(id=999, roles=[], guild_permissions=SimpleNamespace(administrator=False)),
            guild=SimpleNamespace(id=777, owner_id=111),
            client=SimpleNamespace(db=_DB()),
            locale="en",
            response=SimpleNamespace(send_message=AsyncMock()),
        )
        self.assertFalse(await view.interaction_check(ix))
        ix.response.send_message.assert_awaited_once()

    async def test_publish_without_roles_is_refused(self):
        view, bot = self.make_view()
        guild = fake_guild()
        channel = SimpleNamespace(id=555, mention="<#555>")
        channel.send = AsyncMock()
        ix = fake_interaction(bot, guild, SimpleNamespace(id=111, name="admin"), channel=channel)
        ix.user.guild_permissions = SimpleNamespace(administrator=True)
        await view.publish_callback(ix)
        channel.send.assert_not_called()
        bot.db.create_role_menu.assert_not_called()

    async def test_save_auto_role_writes_setting(self):
        view, bot = self.make_view()
        guild = fake_guild()
        role = fake_role(71, "Hosgeldin")
        view.auto_role = role
        ix = fake_interaction(bot, guild, SimpleNamespace(id=111, name="admin"))
        await view.save_auto_callback(ix)
        bot.db.set_guild_auto_role.assert_awaited_once_with("999", 71)
        self.assertEqual(bot.db.log_db_event.await_args.kwargs["event_type"], "auto_role_set")

    async def test_save_ineligible_auto_role_refused(self):
        view, bot = self.make_view()
        guild = fake_guild()
        view.auto_role = fake_role(72, "Botrolu", managed=True)
        ix = fake_interaction(bot, guild, SimpleNamespace(id=111, name="admin"))
        await view.save_auto_callback(ix)
        bot.db.set_guild_auto_role.assert_not_called()


if __name__ == "__main__":
    unittest.main()
