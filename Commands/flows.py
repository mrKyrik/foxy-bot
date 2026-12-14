"""Commands/flows.py — logic flows management cog + live executor.

Phase-1 surface (FLOW-IMPL-1): ``f.akıs`` group to create/list/delete
rules, dry-run them, and enable them; the live dispatcher executes
allowlisted actions only (send a sanitized message as the bot, grant/
revoke a bounded role, capped timeout). All security decisions live
in ``core/flows.py``; this cog resolves Discord objects, builds the
ceiling context, executes allowed decisions, and writes audit rows.

Emission: host listeners (leveling, voice, members) call
``emit_flow_event`` next to their existing handling. Emission never
raises into the host and never changes host behavior.
"""
from __future__ import annotations

import inspect
import logging
import re
import uuid
from datetime import timedelta

import discord
from discord.ext import commands

from core import flows as flow_core
from core.i18n import t

log = logging.getLogger(__name__)

_LEGACY_DEFAULT_LOCALE = "tr"
_CATEGORY = "Genel Araçlar"

_MENTION_RE = re.compile(r"<(?:@!?&|[@#])(\d+)>" )
_ID_RE = re.compile(r"\d{5,32}")


async def _resolve_loc(bot, user_id=None, guild_id=None, interaction=None) -> str:
    """Resolve the effective locale; legacy fallback matches ozelkomut.py."""
    db = getattr(bot, "db", None) if bot is not None else None
    getter = getattr(db, "get_user_locale", None) or getattr(db, "get_guild_locale", None)
    if getter is None or not inspect.iscoroutinefunction(getter):
        return _LEGACY_DEFAULT_LOCALE
    try:
        from core.i18n_store import resolve_locale

        return await resolve_locale(
            db, user_id=user_id, guild_id=guild_id, interaction=interaction
        )
    except Exception:
        log.exception("flows: locale resolution failed; continuing in tr")
        return _LEGACY_DEFAULT_LOCALE


def _extract_id(token, guild=None) -> str:
    """Snowflake from a mention (``<@&id>``/``<#id>``), a bare id, or a guild name.

    Name resolution (exact or case-insensitive, optional leading ``@``/``#``)
    runs against the guild's roles/channels when one is supplied, so admins
    can write ``role=Üye`` / ``channel=duyurular`` instead of only mentions.
    Bare digit ids that resolve to a guild role/channel are also accepted
    (the emulator's 4-digit fake ids); otherwise bare ids must look like
    snowflakes (5-32 digits), matching the previous guard.
    """
    if token is None:
        return ""
    text = str(token).strip()
    match = _MENTION_RE.search(text)
    if match:
        return match.group(1)
    if _ID_RE.fullmatch(text):
        return text
    if guild is None or not text:
        return ""
    name = text.lstrip("@#").strip()
    if not name:
        return ""
    lowered = name.lower()
    for role in getattr(guild, "roles", None) or ():
        role_name = str(getattr(role, "name", "") or "")
        if role_name == name or role_name.lower() == lowered:
            return str(role.id)
    for channel in getattr(guild, "channels", None) or ():
        channel_name = str(getattr(channel, "name", "") or "")
        if channel_name == name or channel_name.lower() == lowered:
            return str(channel.id)
    if text.isdigit():
        for role in getattr(guild, "roles", None) or ():
            if str(getattr(role, "id", "")) == text:
                return text
        get_channel = getattr(guild, "get_channel", None)
        if get_channel is not None:
            try:
                if get_channel(int(text)) is not None:
                    return text
            except Exception:
                pass
    return ""


def parse_add_rest(rest, *, guild_id=None, guild=None):
    """Parse ``f.akıs ekle`` arguments into a rule dict for validation.

    Grammar (``|`` separates segments, options are ``key=value``)::

        <name> | on=level_up | min_level=15 | action=grant_role role=@Role
        <name> | on=voice_join | action=send_message channel=#genel text=merhaba {user}
        <name> | on=voice_leave | action=timeout minutes=30
        <name> | on=member_join | has_role=@Rol | action=send_message text=hos geldin {user}

    ``text=`` consumes the rest of its segment (templates may contain
    spaces). Multiple ``action=`` segments build the action list.
    Returns ``(data, "")`` or ``(None, reason_key)``.
    """
    if not rest or not str(rest).strip():
        return None, "missing_name"
    segments = [s.strip() for s in str(rest).split("|")]
    name = segments[0].strip()
    if not name or len(name) > 64:
        return None, "bad_name"
    event_type = ""
    conditions = []
    actions = []
    cooldown = 0
    for segment in segments[1:]:
        if not segment:
            continue
        lowered = segment.lower()
        if lowered.startswith("on="):
            event_type = segment[3:].strip().lower()
        elif lowered.startswith("min_level="):
            level = _safe_int(segment.split("=", 1)[1])
            if level is None:
                return None, "bad_level"
            conditions.append({"kind": "level_at_least", "level": level})
        elif lowered.startswith("has_role="):
            role_id = _extract_id(segment.split("=", 1)[1], guild)
            if not role_id or str(role_id) == str(guild_id or ""):
                return None, "bad_role"
            conditions.append({"kind": "actor_has_role", "role_id": role_id})
        elif lowered.startswith("lacks_role="):
            role_id = _extract_id(segment.split("=", 1)[1], guild)
            if not role_id or str(role_id) == str(guild_id or ""):
                return None, "bad_role"
            conditions.append({"kind": "actor_lacks_role", "role_id": role_id})
        elif lowered.startswith("channel_is=") or lowered.startswith("kanal="):
            channel_id = _extract_id(segment.split("=", 1)[1], guild)
            if not channel_id:
                return None, "bad_channel"
            conditions.append({"kind": "channel_is", "channel_id": channel_id})
        elif lowered.startswith("cooldown="):
            value = _safe_int(segment.split("=", 1)[1])
            if value is None or value < 0 or value > 86400:
                return None, "bad_cooldown"
            cooldown = value
        elif lowered.startswith("action="):
            action, reason = _parse_action_segment(segment, guild_id=guild_id, guild=guild)
            if action is None:
                return None, reason
            actions.append(action)
        else:
            return None, "unknown_option"
    if not event_type:
        return None, "missing_event"
    if not actions:
        return None, "missing_action"
    return {
        "name": name,
        "event_type": event_type,
        "conditions": conditions,
        "actions": actions,
        "cooldown_seconds": cooldown,
    }, ""


def _safe_int(text):
    try:
        return int(str(text).strip())
    except (TypeError, ValueError):
        return None


def _parse_action_segment(segment, *, guild_id=None, guild=None):
    tokens = segment.split()
    body = tokens[1:] if tokens and tokens[0].lower().startswith("action=") else []
    kind = tokens[0].split("=", 1)[1].strip().lower() if tokens else ""
    options = {}
    text_value = None
    for index, token in enumerate(body):
        if token.lower().startswith("text="):
            # text= consumes the remainder of the segment verbatim.
            start = segment.lower().index("text=")
            text_value = segment[start + 5:]
            break
        if "=" in token:
            key, value = token.split("=", 1)
            options[key.strip().lower()] = value.strip()
    if kind == "send_message":
        template = text_value if text_value is not None else options.get("text", "")
        if not template.strip():
            return None, "bad_template"
        channel_id = _extract_id(options.get("channel"), guild) if options.get("channel") else None
        action = {"kind": kind, "template": template.strip()}
        if channel_id:
            action["channel_id"] = channel_id
        return action, ""
    if kind in ("grant_role", "revoke_role"):
        role_id = _extract_id(options.get("role"), guild)
        if not role_id or str(role_id) == str(guild_id or ""):
            return None, "bad_role"
        return {"kind": kind, "role_id": role_id}, ""
    if kind in ("timeout", "timeout_member"):
        minutes = _safe_int(options.get("minutes", ""))
        if minutes is None:
            return None, "bad_minutes"
        return {"kind": "timeout_member", "minutes": minutes}, ""
    return None, "action_not_allowlisted"


def _perm_flags(permissions) -> set:
    """Flag-name set for a discord.Permissions object, best effort."""
    flags = set()
    if permissions is None:
        return flags
    for name in (
        "administrator", "manage_guild", "manage_roles", "kick_members",
        "ban_members", "mention_everyone", "moderate_members",
        "send_messages", "view_channel",
    ):
        if getattr(permissions, name, False):
            flags.add(name)
    return flags


class Flows(commands.Cog):
    """Logic flows: rule management commands and the live executor."""

    def __init__(self, bot):
        self.bot = bot
        self.category = _CATEGORY
        self.category_emoji = "🔀"
        self.bot_ref = bot
        self.limiter = flow_core.FlowLimiter()
        self.breakers = flow_core.BreakerTracker()

    # -- locale / gate ------------------------------------------------------

    async def _loc(self, ctx) -> str:
        return await _resolve_loc(
            getattr(ctx, "bot", None) or self.bot,
            user_id=getattr(getattr(ctx, "author", None), "id", None),
            guild_id=getattr(getattr(ctx, "guild", None), "id", None),
        )

    async def _require_manager(self, ctx) -> bool:
        """Gate the management group: guild-only plus Manage Server."""
        loc = await self._loc(ctx)
        if getattr(ctx, "guild", None) is None:
            await ctx.send(t("flows.guild_only", loc))
            return False
        perms = getattr(getattr(ctx, "author", None), "guild_permissions", None)
        if perms is None or not getattr(perms, "manage_guild", False):
            await ctx.send(t("flows.no_permission", loc))
            return False
        return True

    # -- ceiling context ------------------------------------------------------

    def _ceiling_ctx(self, guild, rule, action, member):
        """Build the plain-dict ceiling context from live objects."""
        owner_id = rule.get("created_by")
        owner = guild.get_member(int(owner_id)) if owner_id and str(owner_id).isdigit() else None
        bot_member = guild.me
        role = None
        if action.get("role_id"):
            role = guild.get_role(int(action["role_id"]))
        return {
            "owner_is_member": owner is not None,
            "owner_is_guild_owner": bool(owner_id and str(owner_id) == str(guild.owner_id)),
            "owner_top_position": owner.top_role.position if owner else None,
            "owner_role_ids": {str(r.id) for r in (owner.roles if owner else ())},
            "snapshot_owner_role_ids": set(rule.get("owner_role_ids_snapshot") or ()),
            "owner_permissions": _perm_flags(owner.guild_permissions) if owner else set(),
            "bot_top_position": bot_member.top_role.position if bot_member else None,
            "bot_permissions": _perm_flags(bot_member.guild_permissions) if bot_member else set(),
            "target_role_position": getattr(role, "position", None) if role else None,
            "target_role_permissions": _perm_flags(getattr(role, "permissions", None)) if role else set(),
            "target_is_guild_owner": bool(member is not None and str(member.id) == str(guild.owner_id)),
        }

    def _send_ctx(self, guild, rule, action, event_channel):
        """Send-message permission context for the concrete channel."""
        ctx = self._ceiling_ctx(guild, rule, action, None)
        channel_id = action.get("channel_id") or (event_channel.id if event_channel else None)
        channel = guild.get_channel(int(channel_id)) if channel_id else None
        perms = bot_member_perms = None
        if channel is not None and guild.me is not None:
            try:
                perms = channel.permissions_for(guild.me)
            except Exception:
                perms = None
        flags = _perm_flags(perms)
        ctx["bot_permissions"] = flags if channel is not None else set()
        return ctx, channel

    # -- dispatch + audit -------------------------------------------------------

    async def handle_event(self, event, guild, member, channel=None, *, dry_run=False, rules=None):
        """Evaluate rules for one event, execute allowed actions, audit all.

        Returns the decision list (dry-run previews included). Never
        raises into the host listener.
        """
        db = getattr(self.bot, "db", None)
        if db is None or guild is None:
            return []
        if rules is None:
            getter = getattr(db, "get_flow_rules", None)
            if getter is None:
                return []
            states = flow_core.DRY_RUN_STATES if dry_run else (flow_core.LIVE_STATE,)
            try:
                rules = await getter(str(guild.id), states=states)
            except Exception:
                log.exception("flows: rule load failed; event dropped")
                return []
        if not rules:
            return []

        panic_locked = await self._panic_locked(guild)
        daily_count = 0
        counter = getattr(db, "count_flow_executions_today", None)
        if counter is not None and not dry_run:
            try:
                daily_count = await counter(str(guild.id))
            except Exception:
                daily_count = flow_core.DAILY_GUILD_CAP  # fail closed

        ctx_cache = {}

        def ctx_for(rule, action, ev):
            # Key must include the concrete target: two grant_role
            # actions on different roles need different contexts.
            key = (str(rule.get("id")), action.get("kind"),
                   str(action.get("role_id") or ""), str(action.get("channel_id") or ""))
            if key not in ctx_cache:
                if action.get("kind") == "send_message":
                    ctx, _ch = self._send_ctx(guild, rule, action, channel)
                    ctx["panic_locked"] = panic_locked
                else:
                    ctx = self._ceiling_ctx(guild, rule, action, member)
                    ctx["panic_locked"] = panic_locked
                ctx_cache[key] = ctx
            return ctx_cache[key]

        decisions, _visited = flow_core.dispatch_decisions(
            event, rules, ctx_for=ctx_for, limiter=self.limiter,
            dry_run=dry_run,
            global_off=flow_core.global_kill_switch_active(),
            guild_suspended=_guild_suspended(guild.id),
            panic_locked=panic_locked,
            daily_count=daily_count,
        )
        for decision in decisions:
            await self._apply_decision(decision, guild, member, channel, event)
        return decisions

    async def _panic_locked(self, guild) -> bool:
        try:
            from core.anti_nuke import is_guild_locked

            return bool(await is_guild_locked(self.bot.db, str(guild.id)))
        except Exception:
            # Fail closed for punitive actions: unknown lock = locked.
            return True

    async def _apply_decision(self, decision, guild, member, channel, event):
        rule_id = decision.get("rule_id")
        rule = None
        action = decision.get("action") or {}
        outcome = decision.get("outcome")
        reason = decision.get("reason") or ""
        if rule_id:
            rule = await self._load_rule(guild.id, rule_id)
        if outcome == "executed" and not decision.get("dry_run"):
            ok = await self._execute(action, guild, member, channel, decision, rule_id)
            if not ok:
                outcome = "discord_error"
                reason = "discord_error"
                if rule_id and self.breakers.record_error(rule_id):
                    await self._suspend_rule(guild, rule, "breaker_discord_errors")
            elif rule_id:
                self.breakers.record_error(rule_id, success=True)
        if outcome in ("denied_rate", "denied_ceiling", "denied_depth", "denied_loop") \
                and not decision.get("dry_run"):
            if rule_id and self.breakers.record_denial(rule_id):
                await self._suspend_rule(guild, rule, "breaker_denials")
                outcome = "breaker_trip"
        if decision.get("suspend_rule") and rule_id and outcome != "breaker_trip":
            await self._suspend_rule(guild, rule, "ceiling")
        await self._audit(guild, rule, action, outcome, reason, decision, event, member)

    async def _load_rule(self, guild_id, rule_id):
        getter = getattr(self.bot.db, "get_flow_rule", None)
        if getter is None:
            return None
        try:
            return await getter(str(guild_id), str(rule_id))
        except Exception:
            return None

    async def _suspend_rule(self, guild, rule, why):
        if not rule:
            return
        log.warning("flows: rule %s suspended (%s) in guild %s", rule.get("id"), why, guild.id)
        rule = dict(rule)
        rule["state"] = "suspended"
        updater = getattr(self.bot.db, "update_flow_rule", None)
        if updater is not None:
            try:
                await updater(str(guild.id), str(rule["id"]), rule)
            except Exception:
                log.exception("flows: suspend persist failed for rule %s", rule.get("id"))

    async def _audit(self, guild, rule, action, outcome, reason, decision, event, member):
        recorder = getattr(self.bot.db, "record_flow_execution", None)
        if recorder is None:
            return
        rendered = decision.get("rendered")
        target_name = None
        if member is not None:
            target_name = str(getattr(member, "display_name", "") or "")
        try:
            await recorder(str(guild.id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": rule.get("id") if rule else decision.get("rule_id"),
                "rule_version": rule.get("version") if rule else None,
                "trace_id": event.get("trace_id"),
                "depth": event.get("depth", 0),
                "trigger_type": event.get("type"),
                "trigger_actor_id": str(event["actor_id"]) if event.get("actor_id") else None,
                "rule_owner_id": rule.get("created_by") if rule else None,
                "action_kind": action.get("kind"),
                "action_tier": flow_core.ACTION_TIERS.get(action.get("kind") or ""),
                "target_member_id": str(member.id) if member is not None else None,
                "target_channel_id": _target_channel_id(action, event),
                "target_role_id": action.get("role_id"),
                "outcome": outcome,
                "reason_code": reason,
                "rendered_preview_hash": flow_core.preview_hash(rendered) if rendered else None,
                "rendered_preview_len": len(rendered) if rendered else None,
                "target_name": target_name,
            })
        except Exception:
            log.exception("flows: audit write failed (rule=%s)", decision.get("rule_id"))

    async def _execute(self, action, guild, member, channel, decision, rule_id) -> bool:
        """Execute one allowed action; False on any Discord failure."""
        kind = action.get("kind")
        reason = f"flow:{rule_id}"[:512]
        try:
            if kind == "send_message":
                rendered = decision.get("rendered")
                if rendered is None:
                    return False
                target = None
                if action.get("channel_id"):
                    target = guild.get_channel(int(action["channel_id"]))
                target = target or channel
                if target is None:
                    return False
                await target.send(
                    content=rendered,
                    allowed_mentions=discord.AllowedMentions(
                        everyone=False, users=False, roles=False
                    ),
                )
                return True
            if member is None:
                return False
            if kind in ("grant_role", "revoke_role"):
                role = guild.get_role(int(action["role_id"]))
                if role is None:
                    return False
                if kind == "grant_role":
                    await member.add_roles(role, reason=reason)
                else:
                    await member.remove_roles(role, reason=reason)
                return True
            if kind == "timeout_member":
                minutes = int(action.get("minutes") or 0)
                if minutes < 1 or minutes > flow_core.TIMEOUT_MAX_MINUTES:
                    return False
                await member.timeout(
                    discord.utils.utcnow() + timedelta(minutes=minutes), reason=reason
                )
                return True
        except Exception:
            log.exception("flows: action %s failed (rule=%s)", kind, rule_id)
            return False
        return False

    # -- commands ---------------------------------------------------------------

    @commands.group(
        name="akıs", aliases=("akis", "flow", "flows"), invoke_without_command=True
    )
    async def akis(self, ctx, *, rest=""):
        """Logic flows: event -> condition -> action automations."""
        loc = await self._loc(ctx)
        words = str(rest or "").split()
        if words:
            # Unknown subcommand typed at the group: name it instead of
            # silently reprinting the bare usage (blind-audit friction F5).
            await ctx.send(
                t("flows.unknown_subcommand", loc, name=words[0])
                + "\n" + t("flows.help", loc)
            )
            return
        await ctx.send(t("flows.help", loc))

    async def _db_or_none(self, ctx):
        if getattr(self.bot, "db", None) is None:
            loc = await self._loc(ctx)
            await ctx.send(t("flows.db_unavailable", loc))
            return None
        return self.bot.db

    @akis.command(name="ekle", aliases=("add", "create", "kur"))
    async def akis_ekle(self, ctx, *, rest=""):
        """Create a draft rule: f.akıs ekle <name> | on=... | action=..."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        data, reason_key = parse_add_rest(rest, guild_id=ctx.guild.id, guild=ctx.guild)
        if data is None:
            # Locale keys are flows.<reason> (no invalid_ infix); the
            # previous flows.invalid_<reason> lookup missed every locale
            # key and printed the raw key to the admin (blind audit F2).
            await ctx.send(t(f"flows.{reason_key}", loc))
            return
        ok, reason, normalised = flow_core.validate_rule(data)
        if not ok:
            await ctx.send(t("flows.invalid_rule", loc, reason=reason))
            return
        try:
            existing_count = await db.count_flow_rules(str(ctx.guild.id))
        except Exception:
            existing_count = flow_core.MAX_RULES_PER_GUILD
        if existing_count is None:
            # Some DB backends (e.g. the emulator FakeDB) return None for
            # an empty count instead of 0; never crash the create path on
            # it (blind audit F1). Exceptions above stay fail-closed.
            existing_count = 0
        if existing_count >= flow_core.MAX_RULES_PER_GUILD:
            await ctx.send(t("flows.rule_cap", loc))
            return
        record = {
            "id": uuid.uuid4().hex[:32],
            "name": normalised["name"],
            "event_type": normalised["event_type"],
            "conditions": normalised["conditions"],
            "actions": normalised["actions"],
            "state": "draft",
            "created_by": str(ctx.author.id),
            "owner_role_ids_snapshot": [],
            "tier": "",
            "version": "",
            "cooldown_seconds": int(data.get("cooldown_seconds") or 0),
        }
        record["tier"] = flow_core.rule_tier(record)
        record["version"] = flow_core.rule_version(record)
        # Static cycle check at save time (RES-1 §4.2 Layer 2).
        try:
            siblings = await db.get_flow_rules(str(ctx.guild.id))
        except Exception:
            siblings = []
        siblings = siblings or []  # a None-returning backend must not crash the + below
        cycle = flow_core.find_cycle(siblings + [record])
        if cycle:
            await ctx.send(t("flows.cycle_rejected", loc, cycle=" -> ".join(str(c) for c in cycle)))
            return
        # Duplicate names make test/enable/sil ambiguous (blind audit:
        # a second LV1 was silently created); reject with guidance.
        try:
            existing_named = await db.get_flow_rule_by_name(
                str(ctx.guild.id), normalised["name"])
        except Exception:
            existing_named = None
        if existing_named is not None:
            await ctx.send(t("flows.duplicate_name", loc, name=normalised["name"]))
            return
        try:
            await db.create_flow_rule(str(ctx.guild.id), record)
        except Exception:
            log.exception("flows: create failed")
            await ctx.send(t("flows.db_unavailable", loc))
            return
        await ctx.send(t("flows.added_ok", loc, name=record["name"], tier=record["tier"]))

    @akis.command(name="liste", aliases=("list",))
    async def akis_liste(self, ctx):
        """List this guild's flow rules."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        try:
            records = await db.get_flow_rules(str(ctx.guild.id))
        except Exception:
            records = []
        if not records:
            await ctx.send(t("flows.list_empty", loc))
            return
        lines = [
            t(
                "flows.list_line", loc,
                name=r.get("name") or r.get("id"),
                event=r.get("event_type"),
                state=r.get("state"),
                tier=r.get("tier"),
            )
            for r in records
        ]
        embed = discord.Embed(title=t("flows.list_title", loc), description="\n".join(lines)[:4000])
        await ctx.send(embed=embed)

    @akis.command(name="sil", aliases=("delete", "remove"))
    async def akis_sil(self, ctx, *, name=""):
        """Delete a flow rule by name."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        if not str(name or "").strip():
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        try:
            deleted = await db.delete_flow_rule(str(ctx.guild.id), str(record["id"]))
        except Exception:
            deleted = False
        await ctx.send(t("flows.deleted_ok" if deleted else "flows.not_found", loc, name=name))

    @akis.command(name="test", aliases=("dryrun", "deneme"))
    async def akis_test(self, ctx, *, name=""):
        """Dry-run a rule with a synthetic event (no Discord mutation)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        if not str(name or "").strip():
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        event = _synthetic_event(record, ctx)
        eval_record = dict(record)
        if eval_record.get("state") == "draft":
            eval_record["state"] = "testing"
        decisions = await self.handle_event(
            event, ctx.guild, _synthetic_member(ctx), _event_channel(ctx), dry_run=True, rules=[eval_record]
        )
        # A successful dry-run moves a draft into testing (RES-1 §4.5);
        # enablement still requires the recorded dry-run count.
        if record.get("state") == "draft" and any(
            d.get("outcome") == "dry_run" for d in decisions
        ):
            promoted = dict(record)
            promoted["state"] = "testing"
            try:
                await db.update_flow_rule(str(ctx.guild.id), str(record["id"]), promoted)
            except Exception:
                log.exception("flows: dry-run state promotion failed")
        previews = []
        for decision in decisions:
            action = decision.get("action") or {}
            line = t("flows.test_line", loc, kind=action.get("kind") or "?",
                     outcome=decision.get("outcome"), reason=decision.get("reason"))
            if decision.get("rendered"):
                line += f"\n> {decision['rendered'][:500]}"
            previews.append(line)
        if not previews:
            previews.append(t("flows.test_no_match", loc))
        await ctx.send("\n".join(previews)[:4000])

    @akis.command(name="enable", aliases=("ac", "etkinlestir"))
    async def akis_enable(self, ctx, *, rest=""):
        """Enable a tested rule (snapshot ceiling + graph re-check)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        parts = str(rest or "").split()
        name = parts[0] if parts else ""
        bypass = len(parts) > 1 and parts[1].lower() == "bypass"
        if not name:
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        try:
            siblings = await db.get_flow_rules(str(ctx.guild.id))
            dry_runs = await db.count_flow_dry_runs(
                str(ctx.guild.id), str(record["id"]), str(record.get("version") or "")
            )
        except Exception:
            siblings, dry_runs = [], 0
        siblings = siblings or []
        dry_runs = dry_runs or 0
        cycle = flow_core.find_cycle(siblings)
        if cycle:
            await ctx.send(t("flows.cycle_rejected", loc, cycle=" -> ".join(str(c) for c in cycle)))
            return
        record = dict(record)
        if bypass and record.get("tier") == "L0":
            record["_l0_bypass"] = True
        allowed, reason = flow_core.can_enable(record, dry_runs_for_version=dry_runs)
        if not allowed:
            await ctx.send(t("flows.enable_denied", loc, reason=reason))
            return
        # Enable-time ceiling pre-check (RES-1 R4): a rule whose owner
        # currently lacks authority for any action must not go live;
        # the same ceiling is re-checked at every fire. Panic state
        # is a fire-time gate, so it is neutral here.
        for action in record.get("actions") or ():
            ctx_ceiling = self._ceiling_ctx(ctx.guild, record, action, None)
            if action.get("kind") == "send_message" and ctx.guild.me is not None:
                ctx_ceiling["bot_permissions"] = ctx_ceiling.get("bot_permissions", set()) | _perm_flags(
                    ctx.guild.me.guild_permissions
                )
            ctx_ceiling["panic_locked"] = False
            denial = flow_core.ceiling_denial(record, action, ctx_ceiling)
            if denial:
                await ctx.send(t("flows.enable_denied", loc, reason=denial))
                return
        owner = ctx.guild.get_member(int(record["created_by"])) if str(record.get("created_by") or "").isdigit() else None
        record["owner_role_ids_snapshot"] = [str(r.id) for r in (owner.roles if owner else ())]
        record["state"] = "enabled"
        record.pop("_l0_bypass", None)
        try:
            await db.update_flow_rule(str(ctx.guild.id), str(record["id"]), record)
        except Exception:
            log.exception("flows: enable persist failed")
            await ctx.send(t("flows.db_unavailable", loc))
            return
        if bypass:
            await self._audit_enable_bypass(ctx.guild, record)
        await ctx.send(t("flows.enabled_ok", loc, name=record.get("name") or name))

    @akis.command(name="disable", aliases=("kapat", "pasif"))
    async def akis_disable(self, ctx, *, name=""):
        """Disable a flow rule (preserved, never fires)."""
        if not await self._require_manager(ctx):
            return
        db = await self._db_or_none(ctx)
        if db is None:
            return
        loc = await self._loc(ctx)
        if not str(name or "").strip():
            await ctx.send(t("flows.missing_rule_name", loc))
            return
        record = await self._find_rule(db, ctx.guild.id, name)
        if record is None:
            await ctx.send(t("flows.not_found", loc, name=name))
            return
        record = dict(record)
        record["state"] = "disabled"
        try:
            await db.update_flow_rule(str(ctx.guild.id), str(record["id"]), record)
        except Exception:
            await ctx.send(t("flows.db_unavailable", loc))
            return
        await ctx.send(t("flows.disabled_ok", loc, name=record.get("name") or name))

    async def _find_rule(self, db, guild_id, name):
        if not name:
            return None
        getter = getattr(db, "get_flow_rule_by_name", None)
        if getter is None:
            return None
        try:
            record = await getter(str(guild_id), str(name))
        except Exception:
            return None
        if record is not None:
            return record
        # Allow lookup by id prefix.
        id_getter = getattr(db, "get_flow_rules", None)
        if id_getter is None:
            return None
        try:
            for candidate in await id_getter(str(guild_id)):
                if str(candidate.get("id") or "").startswith(str(name)):
                    return candidate
        except Exception:
            return None
        return None

    async def _audit_enable_bypass(self, guild, record):
        recorder = getattr(self.bot.db, "record_flow_execution", None)
        if recorder is None:
            return
        try:
            await recorder(str(guild.id), {
                "execution_id": uuid.uuid4().hex,
                "rule_id": record.get("id"),
                "rule_version": record.get("version"),
                "rule_owner_id": record.get("created_by"),
                "outcome": "executed",
                "reason_code": "enabled_l0_bypass",
            })
        except Exception:
            log.exception("flows: enable-bypass audit failed")


def _target_channel_id(action, event):
    if action.get("channel_id"):
        return str(action["channel_id"])
    if event.get("channel_id"):
        return str(event["channel_id"])
    return None


def _guild_suspended(guild_id) -> bool:
    """Guild kill switch (layer 2, RES-1 §4.8): bot-owner env list."""
    raw = ""
    try:
        import os

        raw = os.getenv("FLOW_SUSPENDED_GUILDS", "")
    except Exception:
        raw = ""
    suspended = {part.strip() for part in str(raw).split(",") if part.strip()}
    return str(guild_id) in suspended


def _event_channel(ctx):
    author = getattr(ctx, "author", None)
    voice = getattr(author, "voice", None)
    if voice is not None and getattr(voice, "channel", None) is not None:
        return voice.channel
    return getattr(ctx, "channel", None)


def _synthetic_member(ctx):
    """Actor shape for a dry-run: the author, or another ordinary member
    when the author is the guild owner (grant/timeout rules deny the
    guild-owner target, so an owner-authored rule could never record a
    successful dry-run against themselves and could never enable).
    The permission ceiling still evaluates the rule owner separately.
    """
    guild = getattr(ctx, "guild", None)
    member = getattr(ctx, "author", None)
    if member is None or guild is None:
        return member
    if str(getattr(member, "id", "")) != str(getattr(guild, "owner_id", "")):
        return member
    for candidate in getattr(guild, "members", None) or ():
        if getattr(candidate, "bot", False):
            continue
        if str(getattr(candidate, "id", "")) == str(guild.owner_id):
            continue
        return candidate
    return member


def _synthetic_event(record, ctx):
    """Build a synthetic event that satisfies the rule's own conditions."""
    guild = ctx.guild
    member = _synthetic_member(ctx)
    level_value = 15
    old_level = 14
    channel = _event_channel(ctx)
    for condition in record.get("conditions") or ():
        if condition.get("kind") == "level_at_least":
            level_value = int(condition.get("level") or 15)
            old_level = level_value - 1
        elif condition.get("kind") == "channel_is" and condition.get("channel_id"):
            found = guild.get_channel(int(condition["channel_id"]))
            if found is not None:
                channel = found
    role_id = None
    for action in record.get("actions") or ():
        if action.get("role_id"):
            role_id = str(action["role_id"])
            break
    actor_role_ids = {str(r.id) for r in getattr(member, "roles", ()) or ()}
    for condition in record.get("conditions") or ():
        if condition.get("kind") == "actor_has_role":
            actor_role_ids.add(str(condition["role_id"]))
    return {
        "type": record.get("event_type"),
        "guild_id": str(guild.id),
        "actor_id": str(member.id),
        "actor_is_bot": bool(getattr(member, "bot", False)),
        "actor_role_ids": actor_role_ids,
        "channel_id": str(channel.id) if channel else None,
        "level": level_value,
        "old_level": old_level,
        "trace_id": f"test:{record.get('id')}",
        "depth": 0,
        "origin": "user",
        "values": {
            "user_id": str(member.id),
            "user_name": str(getattr(member, "display_name", "") or ""),
            "server_name": str(guild.name or ""),
            "channel_id": str(channel.id) if channel else None,
            "channel_name": str(getattr(channel, "name", "") or ""),
            "role_id": role_id,
            "level": level_value,
        },
    }


def build_event(event_type, guild, member, channel=None, *, level=0, old_level=0,
                bot_initiated=False):
    """Build a core event dict from live objects for host listeners."""
    return {
        "type": event_type,
        "guild_id": str(guild.id),
        "actor_id": str(member.id) if member else None,
        "actor_is_bot": bool(getattr(member, "bot", False)),
        "actor_role_ids": {str(r.id) for r in getattr(member, "roles", ()) or ()},
        "channel_id": str(channel.id) if channel else None,
        "level": int(level or 0),
        "old_level": int(old_level or 0),
        "trace_id": uuid.uuid4().hex,
        "depth": 0,
        "origin": "bot" if getattr(member, "bot", False) else "user",
        "bot_initiated": bool(bot_initiated),
        "values": {
            "user_id": str(member.id) if member else None,
            "user_name": str(getattr(member, "display_name", "") or ""),
            "server_name": str(getattr(guild, "name", "") or ""),
            "channel_id": str(channel.id) if channel else None,
            "channel_name": str(getattr(channel, "name", "") or ""),
            "level": int(level or 0),
        },
    }


async def emit_flow_event(bot, event_type, guild, member, channel=None, **kwargs):
    """Emission entry point for host listeners. Never raises."""
    try:
        cog = bot.get_cog("Flows") if bot is not None else None
        if cog is None:
            return
        event = build_event(event_type, guild, member, channel, **kwargs)
        # Template role placeholder: the rule's configured role is
        # filled per action at render time by the dispatcher values;
        # hosts only know the actor, so enrich from the first grant.
        await cog.handle_event(event, guild, member, channel)
    except Exception:
        log.exception("flows: emission failed for %s (host unaffected)", event_type)


async def setup(bot):
    await bot.add_cog(Flows(bot))
