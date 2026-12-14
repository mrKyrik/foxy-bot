"""Tests proving that the silent error points in Events/members are logged.

t_860509c8: at 5 points (remove/join/update/ban/unban audit+add_roles) errors
are no longer silent; permission/state behavior must stay exactly the same
(the fallthrough after logging is preserved, the saved_roles DELETE runs unconditionally).
"""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

from Events.members import Members

GUILD_ID = 111
MEMBER_ID = 222
BOT_USER_ID = 999


def _raising_audit_logs(**kwargs):
    async def _gen():
        raise RuntimeError("audit unavailable")
        yield  # pragma: no cover - async generator marker

    return _gen()


def _guild():
    return SimpleNamespace(
        id=GUILD_ID,
        me=SimpleNamespace(
            guild_permissions=SimpleNamespace(view_audit_log=True)
        ),
        audit_logs=_raising_audit_logs,
        get_role=MagicMock(return_value=None),
    )


def _bot(db=None):
    db = db or MagicMock(
        fetchone=AsyncMock(return_value=None),
        fetchall=AsyncMock(return_value=[]),
        execute=AsyncMock(),
        log_admin_event=AsyncMock(),
        log_db_event=AsyncMock(),
        add_user_role=AsyncMock(),
        remove_user_role=AsyncMock(),
    )
    return SimpleNamespace(db=db, user=SimpleNamespace(id=BOT_USER_ID))


class MembersSilentLogTest(unittest.IsolatedAsyncioTestCase):
    async def test_remove_audit_failure_logged_and_flow_continues(self):
        guild = _guild()
        member = SimpleNamespace(id=MEMBER_ID, guild=guild, roles=[])
        cog = Members(_bot())
        with self.assertLogs("Events.members", level="WARNING") as cm:
            await cog.on_member_remove(member)  # roles empty -> return, error does not leak
        output = "\n".join(cm.output)
        self.assertIn(str(GUILD_ID), output)
        self.assertIn(str(MEMBER_ID), output)
        self.assertIn("kick", output.lower())

    async def test_join_add_roles_failure_logged_and_saved_roles_deleted(self):
        role = SimpleNamespace(id=333, mention="<@&333>")
        guild = _guild()
        guild.get_role = MagicMock(return_value=role)
        http_err = discord.HTTPException(
            MagicMock(status=500, reason="Internal", headers={}), "add failed"
        )
        member = SimpleNamespace(
            id=MEMBER_ID,
            guild=guild,
            add_roles=AsyncMock(side_effect=http_err),
        )
        db = MagicMock(
            fetchone=AsyncMock(return_value=None),  # get_log_channel -> None
            fetchall=AsyncMock(return_value=[{"role_id": "333"}]),
            execute=AsyncMock(),
        )
        cog = Members(_bot(db))
        with self.assertLogs("Events.members", level="WARNING") as cm:
            await cog.on_member_join(member)
        output = "\n".join(cm.output)
        self.assertIn(str(GUILD_ID), output)
        self.assertIn(str(MEMBER_ID), output)
        self.assertIn("333", output)
        # Behavior unchanged: add_roles was attempted and saved_roles was deleted unconditionally
        member.add_roles.assert_awaited_once()
        delete_sql = db.execute.await_args.args[0]
        self.assertIn("DELETE FROM saved_roles", delete_sql)

    async def test_update_audit_failure_logged_and_role_logging_continues(self):
        guild = _guild()
        common = SimpleNamespace(id=1, name="common", mention="<@&1>")
        added = SimpleNamespace(id=444, name="newrole", mention="<@&444>")
        before = SimpleNamespace(
            id=MEMBER_ID, guild=guild, roles=[common],
            name="U", mention="<@222>", display_avatar=None,
        )
        after = SimpleNamespace(
            id=MEMBER_ID, guild=before.guild, roles=[common, added],
            name="U", mention="<@222>", display_avatar=None,
        )
        # get_mod_settings: fetchone None -> (None, None), discord_on False
        bot = _bot()
        bot.db.fetchone = AsyncMock(return_value=None)
        cog = Members(bot)
        with self.assertLogs("Events.members", level="WARNING") as cm:
            await cog.on_member_update(before, after)
        output = "\n".join(cm.output)
        self.assertIn(str(GUILD_ID), output)
        self.assertIn(str(MEMBER_ID), output)
        # Fallthrough: even though audit failed, the role DB log ran
        bot.db.log_db_event.assert_awaited()

    async def test_ban_audit_failure_logged(self):
        cog = Members(_bot())
        user = SimpleNamespace(id=MEMBER_ID)
        with self.assertLogs("Events.members", level="WARNING") as cm:
            await cog.on_member_ban(_guild(), user)
        output = "\n".join(cm.output)
        self.assertIn(str(GUILD_ID), output)
        self.assertIn(str(MEMBER_ID), output)
        self.assertIn("ban", output.lower())

    async def test_unban_audit_failure_logged(self):
        cog = Members(_bot())
        user = SimpleNamespace(id=MEMBER_ID)
        with self.assertLogs("Events.members", level="WARNING") as cm:
            await cog.on_member_unban(_guild(), user)
        output = "\n".join(cm.output)
        self.assertIn(str(GUILD_ID), output)
        self.assertIn(str(MEMBER_ID), output)
        self.assertIn("unban", output.lower())


if __name__ == "__main__":
    unittest.main()
