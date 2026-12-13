import discord
from discord.ext import commands, tasks
import time
import json
import logging
import re

from core.i18n import t
from core.i18n_store import resolve_locale

log = logging.getLogger(__name__)


async def _resolve_loc(bot, user_id=None, guild_id=None) -> str:
    """Resolve locale (user > guild > en); legacy "tr" for a fake/missing db.

    Mirrors main._resolve_ctx_locale: a db without coroutine locale getters
    (e.g. MagicMock fakes) does not behave like a real DB, so the legacy
    Turkish behaviour is preserved instead of silently falling back to en.
    """
    db = getattr(bot, "db", None)
    if db is None:
        return "tr"
    import inspect

    usable = any(
        inspect.iscoroutinefunction(getattr(db, name, None))
        for name in ("get_user_locale", "get_guild_locale")
    )
    if not usable:
        return "tr"
    try:
        return await resolve_locale(db, user_id=user_id, guild_id=guild_id)
    except Exception as exc:  # resolve_locale is documented not to raise
        log.warning("offline_forms: locale resolution failed (guild=%s): %s", guild_id, exc)
        return "tr"

class OfflineForms(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.random_publish_loop.start()

    def cog_unload(self):
        self.random_publish_loop.cancel()

    @tasks.loop(seconds=30.0)
    async def random_publish_loop(self):
        """Runs every 30s and publishes forms whose publish_at time has expired."""
        try:
            if not getattr(self.bot, 'db', None):
                return
            
            now = time.time()
            rows = await self.bot.db.fetchall("SELECT * FROM pending_offline_forms WHERE publish_mode='random' AND publish_at <= ?", now)
            
            for row in rows:
                await self._publish_form(row)
        except Exception as e:
            log.error("random_publish_loop failed: %s", e, exc_info=True)

    @random_publish_loop.before_loop
    async def before_random_publish_loop(self):
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_presence_update(self, before: discord.Member, after: discord.Member):
        """Publishes the user's pending forms when they go offline."""
        if before.status == after.status:
            return
            
        if after.status == discord.Status.offline:
            try:
                if not getattr(self.bot, 'db', None):
                    return
                
                rows = await self.bot.db.fetchall("SELECT * FROM pending_offline_forms WHERE publish_mode='offline' AND submitter_id=?", str(after.id))
                
                for row in rows:
                    await self._publish_form(row)
            except Exception as e:
                log.error("on_presence_update (offline forms) failed: %s", e, exc_info=True)

    async def _publish_form(self, row):
        guild_id = channel_id = form_id = None
        try:
            guild_id = row["guild_id"]
            channel_id = row["channel_id"]
            embed_json_str = row["embed_json"]
            form_id = row["id"]
            
            guild = self.bot.get_guild(int(guild_id))
            if not guild:
                log.warning(
                    "Deleting delayed form (guild not found): guild_id=%s channel_id=%s form_id=%s",
                    guild_id, channel_id, form_id,
                )
                await self.bot.db.execute("DELETE FROM pending_offline_forms WHERE id=?", form_id)
                return
                
            channel = guild.get_channel(int(channel_id))
            if not channel:
                log.warning(
                    "Deleting delayed form (channel not found): guild_id=%s channel_id=%s form_id=%s",
                    guild_id, channel_id, form_id,
                )
                await self.bot.db.execute("DELETE FROM pending_offline_forms WHERE id=?", form_id)
                return
                
            embed_dict = json.loads(embed_json_str)
            embed = discord.Embed.from_dict(embed_dict)
            
            # Try to read the form ID from the embed footer
            form_db_id = None
            if embed.footer and embed.footer.text:
                form_id_match = re.search(r'Form ID: (\S+)', embed.footer.text)
                if form_id_match:
                    form_db_id = form_id_match.group(1)
            
            # RACE CONDITION FIX: Delete the row first to avoid duplicates
            await self.bot.db.execute("DELETE FROM pending_offline_forms WHERE id=?", form_id)
            
            if form_db_id:
                # Also add the original trigger button
                loc = await _resolve_loc(self.bot, guild_id=guild_id)
                pub_view = discord.ui.View()
                pub_view.add_item(discord.ui.Button(
                    label=t("events.offline_forms.confession_button", loc),
                    style=discord.ButtonStyle.primary,
                    custom_id=f"trigger_btn_{form_db_id}"
                ))
                await channel.send(embed=embed, view=pub_view)
            else:
                await channel.send(embed=embed)
                
            log.info("Delayed form published successfully: %s", form_id)
        except Exception as e:
            log.error(
                "Error publishing form: guild_id=%s channel_id=%s form_id=%s: %s",
                guild_id, channel_id, form_id, e, exc_info=True,
            )

async def setup(bot):
    await bot.add_cog(OfflineForms(bot))
