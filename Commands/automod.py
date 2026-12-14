from __future__ import annotations
"""
Commands/automod.py
-------------------
Server-scoped auto-moderation: antilink, antispam, antiprofanity, antizalgo.

Storage: Data/automod.json (server settings stay in JSON - this is a
configuration file, not moved to SQL.)
Spam history is kept in memory (self.spam_history) and resets on bot restart.

Slash migration: admin commands are registered as `hybrid_group`/
`hybrid_command`; the same bodies run via `f.automod ...` and `/automod ...`.
Prefix names and aliases are preserved.
"""

from core.checks import evaluate_kumiho_permissions, kumiho_check
from core.embed import EmbedBuilder, bot_thumbnail, panel_denial_text, standard_embed, usage_embed
from core.i18n import normalize_locale, t
from discord.app_commands import locale_str
import datetime
import logging
import re
import time
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

from core.utils import json_load, json_save
from core.automod_rules import (
    caps_exceeded,
    count_in_window,
    count_message_mentions,
    duplicate_count,
    link_verdict,
    normalize_duplicate,
    validate_rule_config,
)

log = logging.getLogger(__name__)

DB_FILE = Path("Data/automod.json")
_DEFAULT = lambda: {"antilink": {}, "antispam": {}, "antiprofanity": {}, "antizalgo": {}, "antimention": {}, "anticaps": {}, "antiduplicate": {}, "whitelist": {}, "log_channels": {}, "ignored_roles": {}}

_AUTOMOD_COLOR = discord.Color.orange()
_TOGGLE_CHOICES = [
    app_commands.Choice(name=locale_str("automod.toggle_enable"), value="enable"),
    app_commands.Choice(name=locale_str("automod.toggle_disable"), value="disable"),
]


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fake DBs keep 'tr' (main rule)."""
    import inspect as _inspect

    db = getattr(bot, "db", None) if bot is not None else None
    if db is None:
        return "tr"
    getter = getattr(db, "get_user_locale", None)
    if getter is None or not _inspect.iscoroutinefunction(getter):
        return "tr"
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("locale resolution failed; falling back to 'tr'")
        return "tr"


async def _ctx_loc(ctx) -> str:
    interaction = getattr(ctx, "interaction", None)
    bot = getattr(ctx, "bot", None)
    if bot is None and interaction is not None:
        bot = getattr(interaction, "client", None)
    return await _resolve_loc(
        bot,
        user_id=getattr(getattr(ctx, "author", None), "id", None),
        guild_id=getattr(getattr(ctx, "guild", None), "id", None),
        interaction=interaction,
    )


def _load() -> dict:
    data = json_load(DB_FILE)
    for key in ("antilink", "antispam", "antiprofanity", "antizalgo", "antimention", "anticaps", "antiduplicate", "whitelist", "log_channels", "ignored_roles"):
        data.setdefault(key, {})
    return data


def parse_toggle_action(action):
    """Normalize a toggle token to True/False, or None when unrecognized.

    Accepted (case-insensitive): ``enable``/``disable``, ``ac``/``kapat``
    (Turkish dotted forms included), ``on``/``off`` and ``1``/``0``.
    The usage texts list ``enable|disable``; these aliases are accepted
    so the text never promises a token the parser rejects.
    """
    if action is None:
        return None
    token = str(action).strip().lower().replace("ı", "i")
    if token in ("enable", "on", "ac", "aç", "1", "true"):
        return True
    if token in ("disable", "off", "kapat", "0", "false"):
        return False
    return None


async def _send(ctx: commands.Context, ephemeral: bool = True, **kwargs):
    """Reply after defer: followup on slash (visibility preserved), ctx.send on prefix."""
    interaction = getattr(ctx, "interaction", None)
    if interaction is not None:
        return await interaction.followup.send(ephemeral=ephemeral, **kwargs)
    return await ctx.send(**kwargs)


class AutoMod(commands.Cog):
    category = "Moderasyon"
    category_emoji = "🛡️"
    """
    State-of-the-art server-scoped auto-moderation spam, link, and profanity filtering.
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Moderasyon"
        self.category_emoji = "🛡️"
        self.bot = bot
        self.spam_history: dict[str, dict[str, list[float]]] = {}
        # GAP-B2 depth rules: mention timestamps and duplicate sightings,
        # kept in memory like spam history (reset on restart).
        self.mention_history: dict[str, dict[str, list[float]]] = {}
        self.duplicate_history: dict[str, dict[str, list[tuple[str, float]]]] = {}
        # Rate limit for sampled staff-exemption log lines:
        # (guild_id, user_id) -> epoch of the last line posted.
        self._exempt_log_at: dict[tuple[str, str], float] = {}

        self.invite_regex = re.compile(
            r"(discord\.gg|discord\.com/invite|discordapp\.com/invite)/[a-zA-Z0-9\-]+",
            re.IGNORECASE,
        )
        self.link_regex = re.compile(
            r"https?://[a-zA-Z0-9\-\.]+\.[a-zA-Z]{2,}", re.IGNORECASE
        )
        self.bad_words = [
            "fuck", "shit", "bitch", "bastard", "asshole", "cunt", "dick",
        ]

    async def cog_load(self):
        self.cleanup_spam_history.start()

    async def cog_unload(self):
        self.cleanup_spam_history.cancel()

    @tasks.loop(minutes=5)
    async def cleanup_spam_history(self):
        now = time.time()
        for g_id, users in list(self.spam_history.items()):
            for u_id, times in list(users.items()):
                self.spam_history[g_id][u_id] = [t for t in times if now - t <= 4.0]
                if not self.spam_history[g_id][u_id]:
                    del self.spam_history[g_id][u_id]
            if not self.spam_history[g_id]:
                del self.spam_history[g_id]
        # Prune sampled-exemption rate-limit stamps alongside the histories.
        _now = time.time()
        self._exempt_log_at = {
            k: ts for k, ts in self._exempt_log_at.items() if _now - ts <= 3600.0
        }
        # GAP-B2 histories: prune anything older than the maximum window.
        for g_id, users in list(self.mention_history.items()):
            for u_id, times in list(users.items()):
                self.mention_history[g_id][u_id] = [
                    t for t in times if now - t <= 300.0]
                if not self.mention_history[g_id][u_id]:
                    del self.mention_history[g_id][u_id]
            if not self.mention_history[g_id]:
                del self.mention_history[g_id]
        for g_id, users in list(self.duplicate_history.items()):
            for u_id, sightings in list(users.items()):
                self.duplicate_history[g_id][u_id] = [
                    pair for pair in sightings if now - pair[1] <= 300.0]
                if not self.duplicate_history[g_id][u_id]:
                    del self.duplicate_history[g_id][u_id]
            if not self.duplicate_history[g_id]:
                del self.duplicate_history[g_id]

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.content == after.content:
            return
        await self.on_message(after)

    async def _send_log(self, guild: discord.Guild, data: dict, embed: discord.Embed):
        g_id = str(guild.id)
        if g_id in data.get("log_channels", {}):
            channel_id = data["log_channels"][g_id]
            channel = guild.get_channel(int(channel_id))
            if channel:
                try:
                    await channel.send(embed=embed)
                except Exception:
                    log.exception(
                        "AutoMod log channel send failed (guild=%s channel=%s)",
                        guild.id, channel_id,
                    )

    # Sampled staff-exemption transparency: at most one mod-log line per
    # (guild, user) per 5 minutes, and only when an enabled stateless rule
    # would have caught the (passed) staff message.
    _EXEMPT_LOG_COOLDOWN = 300.0
    _RULE_LABEL_KEYS = {
        "anticaps": "automod.filter_caps",
        "antimention": "automod.filter_mention",
        "antilink": "automod.filter_antilink",
        "antiprofanity": "automod.filter_profanity",
        "antizalgo": "automod.filter_zalgo",
    }

    def _would_trigger_rule(self, message, data, g_id) -> str | None:
        """Return the first enabled stateless rule this message would trip.

        Stateful window rules (antispam/antiduplicate cumulative counts)
        are intentionally not replayed for exempt staff: recording their
        history would feed the very counters the exemption skips.
        """
        content = getattr(message, "content", "") or ""
        caps_cfg = validate_rule_config(data.get("anticaps", {}).get(g_id), "anticaps")
        if caps_cfg["enabled"] and caps_exceeded(content, caps_cfg["threshold"]):
            return "anticaps"
        mention_cfg = validate_rule_config(data.get("antimention", {}).get(g_id), "antimention")
        if mention_cfg["enabled"]:
            weight = count_message_mentions(
                len(getattr(message, "mentions", None) or []),
                len(getattr(message, "role_mentions", None) or []),
                bool(getattr(message, "mention_everyone", False)),
            )
            if weight > mention_cfg["threshold"]:
                return "antimention"
        if data.get("antilink", {}).get(g_id, False):
            has_link, allowed = link_verdict(content, data.get("whitelist", {}).get(g_id, []))
            if has_link and not allowed:
                return "antilink"
        if data.get("antiprofanity", {}).get(g_id, False):
            clean = re.sub(r"[\W_]+", "", content.lower())
            if any(w in clean for w in self.bad_words):
                return "antiprofanity"
        if data.get("antizalgo", {}).get(g_id, False):
            if re.search(r"[\u0300-\u036f]{4,}", content):
                return "antizalgo"
        return None

    async def _maybe_log_exempt(self, message, g_id, loc) -> None:
        """Post one sampled "exempt (staff)" line when a rule would have hit.

        Rate-limited per (guild, user) so a talkative staff member never
        floods the mod-log; failures are logged and swallowed.
        """
        key = (str(g_id), str(message.author.id))
        now = time.time()
        last = self._exempt_log_at.get(key)
        if last is not None and now - last < self._EXEMPT_LOG_COOLDOWN:
            return
        data = _load()
        rule = self._would_trigger_rule(message, data, str(g_id))
        if rule is None:
            return
        self._exempt_log_at[key] = now
        embed = discord.Embed(
            title=t("automod.exempt_log_title", loc),
            description=t(
                "automod.exempt_log_body", loc,
                user=message.author.mention,
                channel=message.channel.mention,
                rule=t(self._RULE_LABEL_KEYS[rule], loc),
                content=(getattr(message, "content", "") or "")[:200],
            ),
            color=discord.Color.orange(),
        )
        await self._send_log(message.guild, data, embed)

    async def _punish(self, message, data, loc, *, title_key, body_key,
                      body_kwargs=None, msg_key=None, msg_kwargs=None,
                      timeout_minutes=0, timeout_reason="AutoMod"):
        """Shared GAP-B2 action: delete + warn + optional timeout + log.

        The timeout is best-effort: a Forbidden/missing-permission
        failure is logged but never blocks the warning and mod-log.
        """
        g_id, u_id = str(message.guild.id), str(message.author.id)
        try:
            await message.delete()
        except Exception:
            log.exception(
                "AutoMod message could not be deleted (guild=%s user=%s message=%s)",
                g_id, u_id, message.id,
            )
            return False
        if timeout_minutes:
            try:
                await message.author.timeout(
                    datetime.timedelta(minutes=int(timeout_minutes)),
                    reason=timeout_reason,
                )
            except Exception:
                log.exception(
                    "AutoMod timeout failed (guild=%s user=%s minutes=%s)",
                    g_id, u_id, timeout_minutes,
                )
        if msg_key:
            try:
                await message.channel.send(
                    t(msg_key, loc, user=message.author.mention,
                      **(msg_kwargs or {})),
                    delete_after=5,
                )
            except Exception:
                log.exception(
                    "AutoMod warning send failed (guild=%s user=%s)",
                    g_id, u_id,
                )
        body_kwargs = dict(body_kwargs or {})
        body_kwargs.setdefault("user", message.author.mention)
        body_kwargs.setdefault("channel", message.channel.mention)
        embed = discord.Embed(
            title=t(title_key, loc),
            description=t(body_key, loc, **body_kwargs),
            color=discord.Color.red(),
        )
        await self._send_log(message.guild, data, embed)
        return True

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        # Staff is exempt: the message always passes, but a sampled,
        # rate-limited "exempt (staff)" mod-log line is posted when an
        # enabled rule would have caught it (transparency, no spam).
        _perms = getattr(message.author, "guild_permissions", None)
        if _perms is not None and getattr(_perms, "manage_messages", False):
            try:
                _loc = await _resolve_loc(
                    self.bot,
                    user_id=getattr(message.author, "id", None),
                    guild_id=getattr(message.guild, "id", None),
                )
                await self._maybe_log_exempt(message, str(message.guild.id), _loc)
            except Exception:
                log.exception("AutoMod staff-exemption log failed (guild=%s user=%s)",
                              message.guild.id, getattr(message.author, "id", "?"))
            return

        loc = await _resolve_loc(
            self.bot,
            user_id=getattr(message.author, "id", None),
            guild_id=getattr(message.guild, "id", None),
        )
        data = _load()
        g_id = str(message.guild.id)
        u_id = str(message.author.id)
        
        # Check ignored roles
        if g_id in data.get("ignored_roles", {}):
            ignored_role_id = data["ignored_roles"][g_id]
            if any(str(r.id) == str(ignored_role_id) for r in message.author.roles):
                return

        # ── 1. ANTISPAM ──────────────────────────────────────────────
        if data["antispam"].get(g_id, False):
            now = time.time()
            self.spam_history.setdefault(g_id, {}).setdefault(u_id, [])
            self.spam_history[g_id][u_id].append(now)
            self.spam_history[g_id][u_id] = [
                t for t in self.spam_history[g_id][u_id] if now - t <= 4.0
            ]
            if len(self.spam_history[g_id][u_id]) >= 5:
                try:
                    await message.delete()
                except Exception:
                    log.exception(
                        "AutoMod spam message could not be deleted (guild=%s user=%s message=%s)",
                        g_id, u_id, message.id,
                    )
                try:
                    await message.author.timeout(
                        datetime.timedelta(minutes=10), reason="AutoMod: Spam"
                    )
                    await message.channel.send(
                        t("automod.spam_muted_msg", loc, user=message.author.mention)
                    )
                    embed = discord.Embed(
                        title=t("automod.spam_log_title", loc),
                        description=t("automod.spam_log_body", loc, user=message.author.mention),
                        color=discord.Color.red()
                    )
                    await self._send_log(message.guild, data, embed)
                except Exception:
                    await message.channel.send(
                        t("automod.spam_stop_msg", loc, user=message.author.mention)
                    )
                return

        # ── 1b. ANTI-MENTION (GAP-B2) ────────────────────────────────
        mention_cfg = validate_rule_config(
            data.get("antimention", {}).get(g_id), "antimention")
        if mention_cfg["enabled"]:
            weight = count_message_mentions(
                len(getattr(message, "mentions", None) or []),
                len(getattr(message, "role_mentions", None) or []),
                bool(getattr(message, "mention_everyone", False)),
            )
            if weight:
                now = time.time()
                history = self.mention_history.setdefault(g_id, {}).setdefault(u_id, [])
                history.extend([now] * weight)
                if count_in_window(history, now, mention_cfg["window"]) > mention_cfg["threshold"]:
                    self.mention_history[g_id][u_id] = []
                    await self._punish(
                        message, data, loc,
                        title_key="automod.mention_log_title",
                        body_key="automod.mention_log_body",
                        body_kwargs={"count": weight},
                        msg_key="automod.mention_msg",
                        timeout_minutes=mention_cfg["timeout_minutes"],
                        timeout_reason="AutoMod: Mention spam",
                    )
                    return

        # ── 1c. ANTI-CAPS (GAP-B2) ───────────────────────────────────
        caps_cfg = validate_rule_config(
            data.get("anticaps", {}).get(g_id), "anticaps")
        if caps_cfg["enabled"] and caps_exceeded(message.content, caps_cfg["threshold"]):
            await self._punish(
                message, data, loc,
                title_key="automod.caps_log_title",
                body_key="automod.caps_log_body",
                body_kwargs={"content": message.content[:500]},
                msg_key="automod.caps_msg",
                timeout_minutes=caps_cfg["timeout_minutes"],
                timeout_reason="AutoMod: Caps",
            )
            return

        # ── 1d. ANTI-DUPLICATE (GAP-B2) ──────────────────────────────
        dup_cfg = validate_rule_config(
            data.get("antiduplicate", {}).get(g_id), "antiduplicate")
        if dup_cfg["enabled"]:
            normalized = normalize_duplicate(message.content)
            if normalized:
                now = time.time()
                history = self.duplicate_history.setdefault(g_id, {}).setdefault(u_id, [])
                repeats = duplicate_count(history, normalized, now, dup_cfg["window"])
                if repeats > dup_cfg["threshold"]:
                    self.duplicate_history[g_id][u_id] = []
                    await self._punish(
                        message, data, loc,
                        title_key="automod.duplicate_log_title",
                        body_key="automod.duplicate_log_body",
                        body_kwargs={"content": message.content[:500]},
                        msg_key="automod.duplicate_msg",
                        timeout_minutes=dup_cfg["timeout_minutes"],
                        timeout_reason="AutoMod: Duplicate message",
                    )
                    return

        # ── 2. ANTILINK ──────────────────────────────────────────────
        if data["antilink"].get(g_id, False):
            content = message.content
            # GAP-B2: every detected domain must be whitelisted (proper
            # subdomain matching); invites are never whitelisted.
            has_link, whitelisted = link_verdict(
                content, data["whitelist"].get(g_id, []))
            if has_link:
                if not whitelisted:
                    try:
                        await message.delete()
                        await message.channel.send(
                            t("automod.link_msg", loc, user=message.author.mention),
                            delete_after=5,
                        )
                        embed = discord.Embed(
                            title=t("automod.link_log_title", loc),
                            description=t("automod.link_log_body", loc, user=message.author.mention, channel=message.channel.mention, content=content),
                            color=discord.Color.red()
                        )
                        await self._send_log(message.guild, data, embed)
                    except Exception:
                        log.exception("AutoMod antilink operation failed (guild=%s user=%s message=%s)",
                            g_id, u_id, message.id,
                        )
                    return

        # ── 3. ANTIPROFANITY ─────────────────────────────────────────
        if data["antiprofanity"].get(g_id, False):
            content_lower = message.content.lower()
            clean_content = re.sub(r'[\W_]+', '', content_lower)
            word = next((w for w in self.bad_words if w in clean_content), None)
            if word:
                try:
                    await message.delete()
                    await message.channel.send(
                        t("automod.profanity_msg", loc, user=message.author.mention),
                        delete_after=5,
                    )
                    embed = discord.Embed(
                        title=t("automod.profanity_log_title", loc),
                        description=t("automod.profanity_log_body", loc, user=message.author.mention, channel=message.channel.mention, word=word),
                        color=discord.Color.red()
                    )
                    await self._send_log(message.guild, data, embed)
                except Exception:
                    log.exception("AutoMod antiprofanity operation failed (guild=%s user=%s message=%s)",
                        g_id, u_id, message.id,
                    )
                return

        # ── 4. ANTIZALGO ─────────────────────────────────────────────
        if data.get("antizalgo", {}).get(g_id, False):
            if re.search(r'[\u0300-\u036f]{4,}', message.content):
                try:
                    await message.delete()
                    await message.channel.send(
                        t("automod.zalgo_msg", loc, user=message.author.mention),
                        delete_after=5,
                    )
                    embed = discord.Embed(
                        title=t("automod.zalgo_log_title", loc),
                        description=t("automod.zalgo_log_body", loc, user=message.author.mention, channel=message.channel.mention),
                        color=discord.Color.red()
                    )
                    await self._send_log(message.guild, data, embed)
                except Exception:
                    log.exception("AutoMod antizalgo operation failed (guild=%s user=%s message=%s)",
                        g_id, u_id, message.id,
                    )
                return

    # ── Admin commands ────────────────────────────────────────────────

    @commands.hybrid_group(name="automod", invoke_without_command=True, description=app_commands.locale_str("cmd.automod.help"))
    @commands.guild_only()
    @kumiho_check("owner")
    async def automod_group(self, ctx: commands.Context) -> None:
        """Opens the auto-moderation setup panel.

**Usage:** `{prefix}automod` • `/automod <subcommand>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        from Commands.administration.setup import AutoModSetupView, with_save_hint
        embed = standard_embed(
            t("automod.group_title", loc),
            t("automod.group_body", loc),
            _AUTOMOD_COLOR,
            thumbnail_url=bot_thumbnail(ctx.bot),
            footer="Kumiho • /automod",
            fields=[
                (t("automod.group_subcommands_field", loc),
                 "`/automod antilink` · `/automod antispam` · `/automod antiprofanity` · "
                 "`/automod antizalgo` · `/automod antimention` · `/automod anticaps` · "
                 "`/automod antiduplicate` · `/automod whitelist`", False),
                (t("automod.field_exemption", loc),
                 t("automod.exempt_note", loc), False),
            ],
        )
        await _send(ctx, embed=with_save_hint(embed, loc), view=AutoModSetupView(self.bot, loc=loc))

    async def _toggle(self, ctx: commands.Context, key: str, action: str, label_key: str) -> None:
        loc = await _ctx_loc(ctx)
        label = t(label_key, loc)
        state = parse_toggle_action(action)
        if state is None:
            return await _send(ctx, embed=usage_embed(
                t("automod.toggle_usage_line", loc, filter_key=key),
                description=t("automod.toggle_usage_body", loc, label=label),
                locale=loc,
            ))
        data = _load()
        data[key][str(ctx.guild.id)] = state
        json_save(DB_FILE, data)
        await _send(ctx, embed=standard_embed(
            t("automod.toggle_updated_title", loc),
            t("automod.toggle_enabled_body" if state else "automod.toggle_disabled_body", loc, label=label),
            discord.Color.green() if state else discord.Color.red(),
            footer=f"Kumiho • /automod {key}",
            fields=[
                (t("automod.field_filter", loc), key, True),
                (t("automod.field_status", loc), t("automod.status_active" if state else "automod.status_disabled", loc), True),
                (t("automod.field_server", loc), f"`{ctx.guild.name}`", True),
                (t("automod.field_exemption", loc), t("automod.exempt_note", loc), False),
            ],
        ))

    async def _toggle_threshold(self, ctx: commands.Context, key: str, action: str,
                                label_key: str, threshold=None, timeout_minutes=None) -> None:
        """Toggle a GAP-B2 rule and optionally update threshold/timeout.

        Stored as a per-guild dict; values are clamped to the rule
        bounds by `validate_rule_config`. Omitting threshold/timeout
        keeps the currently stored values.
        """
        loc = await _ctx_loc(ctx)
        label = t(label_key, loc)
        state = parse_toggle_action(action)
        if state is None:
            return await _send(ctx, embed=usage_embed(
                t("automod.toggle_usage_line", loc, filter_key=key),
                description=t("automod.toggle_usage_body", loc, label=label),
                locale=loc,
            ))
        data = _load()
        cfg = validate_rule_config(data[key].get(str(ctx.guild.id)), key)
        cfg["enabled"] = state
        if threshold is not None:
            cfg["threshold"] = threshold
        if timeout_minutes is not None:
            cfg["timeout_minutes"] = timeout_minutes
        cfg = validate_rule_config(cfg, key)
        data[key][str(ctx.guild.id)] = cfg
        json_save(DB_FILE, data)
        fields = [
            (t("automod.field_filter", loc), key, True),
            (t("automod.field_status", loc), t("automod.status_active" if state else "automod.status_disabled", loc), True),
            (t("automod.field_server", loc), f"`{ctx.guild.name}`", True),
            (t("automod.field_threshold", loc), f"`{cfg['threshold']}`", True),
            (t("automod.field_timeout", loc), f"`{cfg['timeout_minutes']}`", True),
            (t("automod.field_exemption", loc), t("automod.exempt_note", loc), False),
        ]
        await _send(ctx, embed=standard_embed(
            t("automod.toggle_updated_title", loc),
            t("automod.toggle_enabled_body" if state else "automod.toggle_disabled_body", loc, label=label),
            discord.Color.green() if state else discord.Color.red(),
            footer=f"Kumiho • /automod {key}",
            fields=fields,
        ))

    @automod_group.command(name="antilink", description=app_commands.locale_str("cmd.antilink.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=locale_str("automod.param_action"))
    async def automod_antilink(self, ctx: commands.Context, action: str = None) -> None:
        """Toggles the anti-link filter on or off.

Blocks URLs and Discord invites; add allowed domains with `{prefix}automod whitelist add`.

**Usage:** `{prefix}automod antilink <enable|disable>` • `/automod antilink action:<Enable|Disable>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antilink", action, "automod.filter_antilink")

    @automod_group.command(name="antispam", description=app_commands.locale_str("cmd.antispam.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=locale_str("automod.param_action"))
    async def automod_antispam(self, ctx: commands.Context, action: str = None) -> None:
        """Toggles the anti-spam filter on or off.

Deletes rapid consecutive messages and temporarily times out spammers.

**Usage:** `{prefix}automod antispam <enable|disable>` • `/automod antispam action:<Enable|Disable>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antispam", action, "automod.filter_antispam")

    @automod_group.command(name="antiprofanity", description=app_commands.locale_str("cmd.antiprofanity.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=locale_str("automod.param_action"))
    async def automod_antiprofanity(self, ctx: commands.Context, action: str = None) -> None:
        """Toggles the profanity filter on or off.

Deletes and logs messages containing inappropriate words.

**Usage:** `{prefix}automod antiprofanity <enable|disable>` • `/automod antiprofanity action:<Enable|Disable>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antiprofanity", action, "automod.filter_profanity")

    @automod_group.command(name="antizalgo", description=app_commands.locale_str("cmd.antizalgo.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=locale_str("automod.param_action"))
    async def automod_antizalgo(self, ctx: commands.Context, action: str = None) -> None:
        """Toggles the zalgo (corrupted-character) filter on or off.

Blocks messages with excessive combining characters (corrupted-looking text).

**Usage:** `{prefix}automod antizalgo <enable|disable>` • `/automod antizalgo action:<Enable|Disable>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle(ctx, "antizalgo", action, "automod.filter_zalgo")

    @automod_group.command(name="antimention", description=app_commands.locale_str("cmd.antimention.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=locale_str("automod.param_action"), threshold=locale_str("automod.param_threshold"), timeout_minutes=locale_str("automod.param_timeout_minutes"))
    async def automod_antimention(self, ctx: commands.Context, action: str = None, threshold: int = None, timeout_minutes: int = None) -> None:
        """Toggles the mention-rate filter on or off.

Deletes (and optionally times out) messages when a member mentions too many users/roles inside a short window.

**Usage:** `{prefix}automod antimention <enable|disable> [threshold] [timeout_minutes]` • `/automod antimention action:<Enable|Disable> threshold:<max mentions>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle_threshold(ctx, "antimention", action, "automod.filter_mention", threshold=threshold, timeout_minutes=timeout_minutes)

    @automod_group.command(name="anticaps", description=app_commands.locale_str("cmd.anticaps.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=locale_str("automod.param_action"), threshold=locale_str("automod.param_threshold"), timeout_minutes=locale_str("automod.param_timeout_minutes"))
    async def automod_anticaps(self, ctx: commands.Context, action: str = None, threshold: int = None, timeout_minutes: int = None) -> None:
        """Toggles the caps-ratio filter on or off.

Deletes (and optionally times out) long messages whose uppercase letter share exceeds the threshold percent.

**Usage:** `{prefix}automod anticaps <enable|disable> [threshold] [timeout_minutes]` • `/automod anticaps action:<Enable|Disable> threshold:<max caps percent>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle_threshold(ctx, "anticaps", action, "automod.filter_caps", threshold=threshold, timeout_minutes=timeout_minutes)

    @automod_group.command(name="antiduplicate", description=app_commands.locale_str("cmd.antiduplicate.help"))
    @kumiho_check("owner")
    @app_commands.choices(action=_TOGGLE_CHOICES)
    @app_commands.describe(action=locale_str("automod.param_action"), threshold=locale_str("automod.param_threshold"), timeout_minutes=locale_str("automod.param_timeout_minutes"))
    async def automod_antiduplicate(self, ctx: commands.Context, action: str = None, threshold: int = None, timeout_minutes: int = None) -> None:
        """Toggles the duplicate-message filter on or off.

Deletes (and optionally times out) messages when a member repeats the same message too many times within a short window.

**Usage:** `{prefix}automod antiduplicate <enable|disable> [threshold] [timeout_minutes]` • `/automod antiduplicate action:<Enable|Disable> threshold:<max repeats>`"""
        await ctx.defer(ephemeral=True)
        await self._toggle_threshold(ctx, "antiduplicate", action, "automod.filter_duplicate", threshold=threshold, timeout_minutes=timeout_minutes)

    @automod_group.group(name="whitelist", invoke_without_command=True, description=app_commands.locale_str("cmd.whitelist.help"))
    @kumiho_check("owner")
    async def whitelist_group(self, ctx: commands.Context) -> None:
        """Manages the link whitelist.

**Usage:** `{prefix}automod whitelist <add|remove> <domain>` • `/automod whitelist add|remove domain:<domain>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        await _send(ctx, embed=standard_embed(
            t("automod.whitelist_group_title", loc),
            t("automod.whitelist_group_body", loc),
            _AUTOMOD_COLOR,
            footer="Kumiho • /automod whitelist",
            fields=[
                (t("automod.whitelist_field_add_label", loc), t("automod.whitelist_field_add_value", loc), False),
                (t("automod.whitelist_field_remove_label", loc), t("automod.whitelist_field_remove_value", loc), False),
                (t("automod.whitelist_field_example_label", loc), "`google.com`", False),
            ],
        ))

    @whitelist_group.command(name="add", description=app_commands.locale_str("cmd.automod-whitelist-add.help"))
    @kumiho_check("owner")
    @app_commands.describe(domain=locale_str("automod.param_domain_add"))
    async def whitelist_add(self, ctx: commands.Context, domain: str = None) -> None:
        """Adds a domain to the whitelist.

Links containing this domain are not deleted by the anti-link filter.

**Usage:** `{prefix}automod whitelist add <domain>` • `/automod whitelist add domain:<domain>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if not domain:
            return await _send(ctx, embed=usage_embed(
                t("automod.whitelist_add_usage_line", loc),
                description=t("automod.whitelist_add_missing_body", loc),
                locale=loc,
            ))
        data = _load()
        g_id = str(ctx.guild.id)
        domain = domain.lower().strip()
        data["whitelist"].setdefault(g_id, [])
        if domain not in data["whitelist"][g_id]:
            data["whitelist"][g_id].append(domain)
            json_save(DB_FILE, data)
            await _send(ctx, embed=standard_embed(
                t("automod.whitelist_added_title", loc),
                t("automod.whitelist_added_body", loc, domain=domain),
                discord.Color.green(),
                footer="Kumiho • /automod whitelist add",
                fields=[(t("automod.field_domain", loc), f"`{domain}`", True), (t("automod.field_server", loc), f"`{ctx.guild.name}`", True)],
            ))
        else:
            await _send(ctx, embed=standard_embed(
                t("automod.whitelist_exists_title", loc),
                t("automod.whitelist_exists_body", loc, domain=domain),
                discord.Color.red(),
                footer="Kumiho • /automod whitelist add",
            ))

    @whitelist_group.command(name="remove", description=app_commands.locale_str("cmd.automod-whitelist-remove.help"))
    @kumiho_check("owner")
    @app_commands.describe(domain=locale_str("automod.param_domain_remove"))
    async def whitelist_remove(self, ctx: commands.Context, domain: str = None) -> None:
        """Removes a domain from the whitelist.

The removed domain is blocked by the anti-link filter again.

**Usage:** `{prefix}automod whitelist remove <domain>` • `/automod whitelist remove domain:<domain>`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        if not domain:
            return await _send(ctx, embed=usage_embed(
                t("automod.whitelist_remove_usage_line", loc),
                description=t("automod.whitelist_remove_missing_body", loc),
                locale=loc,
            ))
        data = _load()
        g_id = str(ctx.guild.id)
        domain = domain.lower().strip()
        if g_id in data["whitelist"] and domain in data["whitelist"][g_id]:
            data["whitelist"][g_id].remove(domain)
            json_save(DB_FILE, data)
            await _send(ctx, embed=standard_embed(
                t("automod.whitelist_removed_title", loc),
                t("automod.whitelist_removed_body", loc, domain=domain),
                discord.Color.green(),
                footer="Kumiho • /automod whitelist remove",
                fields=[(t("automod.field_domain", loc), f"`{domain}`", True), (t("automod.field_server", loc), f"`{ctx.guild.name}`", True)],
            ))
        else:
            await _send(ctx, embed=standard_embed(
                t("automod.whitelist_notfound_title", loc),
                t("automod.whitelist_notfound_body", loc, domain=domain),
                discord.Color.red(),
                footer="Kumiho • /automod whitelist remove",
            ))

    @commands.command(name="whitelistpanel")
    @commands.guild_only()
    @kumiho_check("owner")
    async def whitelist_panel(self, ctx: commands.Context) -> None:
        """Manages whitelist domains from a panel (button/modal/select).

        Instead of typing a domain, the Add button opens a modal and the
        Remove button picks from the list. Prefix-only; adds no slash node.

**Usage:** `{prefix}whitelistpanel`"""
        await ctx.defer(ephemeral=True)
        loc = await _ctx_loc(ctx)
        data = _load()
        domains = list(data.get("whitelist", {}).get(str(ctx.guild.id), []) or [])
        liste = "\n".join(f"`{d}`" for d in domains[:25]) or t("automod.panel_empty_list", loc)
        embed = _whitelist_panel_embed(
            t("automod.panel_title", loc),
            t("automod.panel_body", loc),
            _AUTOMOD_COLOR,
            fields=[(t("automod.panel_field_domains", loc), liste, False)],
            locale=loc,
        )
        await _send(
            ctx,
            embed=embed,
            view=AutoModWhitelistPanelView(self.bot, ctx.author.id, ctx.guild.id, locale=loc),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AutoMod(bot))


# ── UX-N: AutoMod whitelist domain panel (prefix-only, end of file) ─────────
# Adds no slash node (+0): the entry is a plain `@commands.command` (not
# hybrid); button/modal/select views live in this block. The role whitelist
# of AutoModSetupView is untouched; the write path uses the same
# `_load()`/`json_save(DB_FILE, data)` route as `whitelist_add`/`whitelist_remove`.

_DOMAIN_RE = re.compile(
    r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$"
)
_PANEL_TIMEOUT = 180


def _whitelist_panel_embed(title, description, color, bot=None, fields=None, locale="tr"):
    builder = EmbedBuilder(title=title, description=description, color=color)
    for name, value, inline in fields or []:
        builder.add_field(name, value, inline=inline)
    thumb = bot_thumbnail(bot) if bot is not None else None
    if isinstance(thumb, str) and thumb:
        builder.set_thumbnail(thumb)
    return builder.set_footer(t("automod.panel_footer", locale)).set_timestamp().build()


def _normalize_whitelist_domain(raw) -> str | None:
    """Validate and normalize modal input; None when invalid.

    For inputs like `https://www.google.com/page` the scheme/path is
    dropped, the domain is lowercased and a trailing dot is removed.
    Spaces, asterisks or lenient forms are rejected.
    """
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if not value or any(ch.isspace() for ch in value):
        return None
    for scheme in ("https://", "http://"):
        if value.startswith(scheme):
            value = value[len(scheme):]
            break
    value = value.split("/")[0].split("?")[0].split("#")[0].split(":")[0].rstrip(".")
    if not value or ".." in value or "*" in value:
        return None
    if not _DOMAIN_RE.match(value):
        return None
    return value


async def _panel_can_manage(interaction, owner_id: int) -> bool:
    """Panel gate: panel opener first, then the kumiho owner gate."""
    if getattr(getattr(interaction, "user", None), "id", None) != owner_id:
        return False
    try:
        return bool(await evaluate_kumiho_permissions(interaction, "automod", "owner"))
    except Exception:
        return False


def _whitelist_domains(guild_id) -> list:
    data = _load()
    return list(data.get("whitelist", {}).get(str(guild_id), []) or [])


class _WhitelistDomainModal(discord.ui.Modal, title="Add Domain to Whitelist"):
    domain_input = discord.ui.TextInput(
        label="Domain",
        placeholder="e.g. google.com",
        required=True,
        max_length=253,
    )

    def __init__(self, bot, owner_id: int, guild_id, locale="tr") -> None:
        self.locale = normalize_locale(locale)
        super().__init__(title=t("automod.modal_title", self.locale), timeout=_PANEL_TIMEOUT)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id
        self.domain_input.label = t("automod.modal_label_domain", self.locale)
        self.domain_input.placeholder = t("automod.modal_placeholder_domain", self.locale)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.unauthorized_title", self.locale),
                    panel_denial_text("automod.unauthorized_body", self.locale, required_key="errors.panel_required_admin_role"),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        domain = _normalize_whitelist_domain(self.domain_input.value)
        if domain is None:
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.modal_invalid_title", self.locale),
                    t("automod.modal_invalid_body", self.locale),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        data = _load()
        g_id = str(self.guild_id)
        data["whitelist"].setdefault(g_id, [])
        if domain in data["whitelist"][g_id]:
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.whitelist_exists_title", self.locale),
                    t("automod.whitelist_exists_body", self.locale, domain=domain),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        data["whitelist"][g_id].append(domain)
        json_save(DB_FILE, data)
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                t("automod.whitelist_added_title", self.locale),
                t("automod.whitelist_added_body", self.locale, domain=domain),
                discord.Color.green(), bot=self.bot,
                fields=[(t("automod.field_domain", self.locale), f"`{domain}`", True)], locale=self.locale),
            ephemeral=True)


class _WhitelistRemoveSelect(discord.ui.Select):
    def __init__(self, bot, owner_id: int, guild_id, domains: list, locale="tr") -> None:
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id
        self.locale = normalize_locale(locale)
        options = [
            discord.SelectOption(label=str(d)[:100], value=str(d)[:100])
            for d in domains[:25]
        ]
        super().__init__(
            placeholder=t("automod.select_placeholder", self.locale),
            min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.unauthorized_title", self.locale),
                    panel_denial_text("automod.unauthorized_body", self.locale, required_key="errors.panel_required_admin_role"),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        domain = self.values[0] if self.values else None
        if domain is None or domain not in _whitelist_domains(self.guild_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.whitelist_notfound_title", self.locale),
                    t("automod.select_notfound_body", self.locale),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                t("automod.confirm_prompt_title", self.locale),
                t("automod.confirm_prompt_body", self.locale, domain=domain),
                discord.Color.orange(), bot=self.bot, locale=self.locale),
            view=_WhitelistRemoveConfirmView(self.bot, self.owner_id, self.guild_id, domain, locale=self.locale),
            ephemeral=True)
        if self.view is not None:
            self.view.stop()


class _WhitelistRemoveConfirmView(discord.ui.View):
    def __init__(self, bot, owner_id: int, guild_id, domain: str, locale="tr") -> None:
        super().__init__(timeout=_PANEL_TIMEOUT)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id
        self.domain = domain
        self._finished = False
        self.locale = normalize_locale(locale)
        self.btn_confirm.label = t("automod.btn_confirm", self.locale)
        self.btn_cancel.label = t("automod.btn_cancel", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    def _finish(self) -> None:
        self._finished = True
        for child in self.children:
            child.disabled = True
        self.stop()

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def btn_confirm(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._finished:
            return
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.unauthorized_title", self.locale),
                    panel_denial_text("automod.unauthorized_body", self.locale, required_key="errors.panel_required_admin_role"),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        data = _load()
        g_id = str(self.guild_id)
        if self.domain not in data.get("whitelist", {}).get(g_id, []):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.whitelist_notfound_title", self.locale),
                    t("automod.whitelist_notfound_body", self.locale, domain=self.domain),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        data["whitelist"][g_id].remove(self.domain)
        json_save(DB_FILE, data)
        self._finish()
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                t("automod.whitelist_removed_title", self.locale),
                t("automod.whitelist_removed_body", self.locale, domain=self.domain),
                discord.Color.green(), bot=self.bot,
                fields=[(t("automod.field_domain", self.locale), f"`{self.domain}`", True)], locale=self.locale),
            ephemeral=True)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary, emoji="↩️")
    async def btn_cancel(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        if self._finished:
            return
        self._finish()
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                t("automod.cancelled_title", self.locale),
                t("automod.cancelled_body", self.locale, domain=self.domain),
                discord.Color.orange(), bot=self.bot, locale=self.locale),
            ephemeral=True)


class AutoModWhitelistPanelView(discord.ui.View):
    """Entry panel carrying the Add (modal) / Remove (select + confirm) buttons."""

    def __init__(self, bot, owner_id: int, guild_id, locale="tr") -> None:
        super().__init__(timeout=_PANEL_TIMEOUT)
        self.bot = bot
        self.owner_id = owner_id
        self.guild_id = guild_id
        self.locale = normalize_locale(locale)
        self.btn_add.label = t("automod.btn_add", self.locale)
        self.btn_remove.label = t("automod.btn_remove", self.locale)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="Add", style=discord.ButtonStyle.green, emoji="➕")
    async def btn_add(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        # The first response on a modal-opening button must be send_modal (no defer).
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.response.send_message(
                embed=_whitelist_panel_embed(
                    t("automod.unauthorized_title", self.locale),
                    panel_denial_text("automod.unauthorized_body", self.locale, required_key="errors.panel_required_admin_role"),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        await interaction.response.send_modal(
            _WhitelistDomainModal(self.bot, self.owner_id, self.guild_id, locale=self.locale))

    @discord.ui.button(label="Remove", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def btn_remove(self, interaction: discord.Interaction, button: discord.ui.Button = None) -> None:
        await interaction.response.defer(ephemeral=True)
        if not await _panel_can_manage(interaction, self.owner_id):
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.unauthorized_title", self.locale),
                    panel_denial_text("automod.unauthorized_body", self.locale, required_key="errors.panel_required_admin_role"),
                    discord.Color.red(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        domains = _whitelist_domains(self.guild_id)
        if not domains:
            return await interaction.followup.send(
                embed=_whitelist_panel_embed(
                    t("automod.list_empty_title", self.locale),
                    t("automod.list_empty_body", self.locale),
                    discord.Color.orange(), bot=self.bot, locale=self.locale),
                ephemeral=True)
        select_view = discord.ui.View(timeout=_PANEL_TIMEOUT)
        select_view.add_item(_WhitelistRemoveSelect(self.bot, self.owner_id, self.guild_id, domains, locale=self.locale))
        await interaction.followup.send(
            embed=_whitelist_panel_embed(
                t("automod.remove_title", self.locale),
                t("automod.remove_body", self.locale),
                discord.Color.orange(), bot=self.bot, locale=self.locale),
            view=select_view,
            ephemeral=True)
