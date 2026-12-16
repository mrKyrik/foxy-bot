"""core/onboarding.py
--------------------
New-member welcome + button help tour (UX-C).

Design boundaries:
- Pure data/embed construction lives here; command and event hooks
  are in ``Commands/onboarding.py`` and ``Events/onboarding.py``.
- Panel responses are visible to a single user: category/demo
  responses are ephemeral and the view is owner-only.
- "Try with an Example" only shows the safe (read-only) example;
  it never runs a command on the user's behalf.
- Slash entry `/tur` (FINAL5-G6) and prefix `f.tur` both open this
  tour; new-member welcome flows use the same view.
"""

from __future__ import annotations

import math
import os

import logging
import re

import discord

from core.i18n import get_guild_override, has_key, normalize_locale
from core.i18n import t as _t

log = logging.getLogger(__name__)


def _loc(locale) -> str:
    # Legacy default: existing callers/tests that pass no locale keep TR.
    return normalize_locale(locale) if locale else "tr"


def _cat_label(cat: dict, loc: str) -> str:
    key = f"tour.category_{cat['key']}_label"
    return _t(key, loc) if (has_key(key, "en") or has_key(key, "tr")) else cat["label"]


def _entry_slug(usage: str) -> str:
    token = usage.strip()
    if token.startswith("f."):
        token = token[2:]
    token = token.lstrip("/")
    return re.sub(r"[^0-9A-Za-z_]+", "_", token).strip("_").lower()


INVITE_URL = (
    "https://discord.com/oauth2/authorize"
    f"?client_id={os.getenv('DISCORD_CLIENT_ID', '1514724443824328744')}"
    "&permissions=8&scope=bot%20applications.commands"
)

# Web panel (dashboard) URL shown on help/tour/setup/panel surfaces.
# No PANEL_URL env existed in the bot before this constant; the deployed
# host is the one hardcoded in web/landing (Navbar/Footer/Hero),
# web/docs/docusaurus.config.js and the dashboard docs page
# (admin-foxy.duckdns.org). Override in production with PANEL_URL.
PANEL_URL = os.getenv("PANEL_URL", "https://admin-foxy.duckdns.org").rstrip("/")

# Category data: every entry was verified against real command names in the repo.
# usage: the example spelling shown to users (slash or prefix).
# NOTE: the strings below are English fallbacks; display text comes from
# the tour.* locale keys whenever they exist for the resolved locale.
CATEGORIES: tuple[dict, ...] = (
    {
        "key": "genel",
        "label": "General",
        "emoji": "🔧",
        "intro": "Safe information about the bot's status and your own profile.",
        "entries": (
            ("/ping", "The bot's response latency — harmless, try it now."),
            ("/about", "The bot's version and running status."),
            ("/avatar", "See your own avatar enlarged."),
            ("/userinfo", "Your own join date and roles."),
            ("/owners", "Bot sahipleri kimler?"),
            ("/oda-kurulum", "Admins set up private voice rooms with this command; every member then joins the create-a-room voice channel to get a personal room with an owner-only control panel."),
        ),
        "demo_usage": "/ping",
        "demo_kind": "ping",
        "demo_note": "This example only shows you the bot's latency; it sends nothing to anyone.",
    },
    {
        "key": "eglence",
        "label": "Fun",
        "emoji": "🎮",
        "intro": "Ask a question, get a fortune, see a meme — all for fun.",
        "entries": (
            ("/8ball", "Fortune answer to yes/no questions."),
            ("/trivia", "A trivia question."),
            ("/joke", "A random joke."),
            ("/meme", "A random meme image."),
            ("/dog", "A random dog photo."),
            ("/cat", "A random cat photo."),
            ("/giveaway", "Admins start giveaways with this command; everyone else enters by reacting with 🎉 to the giveaway message. An administrator can let an event role start giveaways with `f.permission add giveaway <role>` (a command permission, separate from the web-panel `panel-permission` grant)."),
        ),
        "demo_usage": "/8ball will the weather be nice tomorrow?",
        "demo_kind": "usage",
        "demo_note": "Try it with your own question; the answer comes from the bot's fortune list, harmless to you.",
    },
    {
        "key": "ekonomi",
        "label": "Economy",
        "emoji": "💰",
        "intro": "Earn virtual money and see your balance. Not real money.",
        "entries": (
            ("/daily", "Claim your daily reward."),
            ("/wallet", "See your own balance (you can look at someone else's too)."),
            ("/work", "Work to earn virtual money."),
            ("/profile", "Your economy profile and statistics."),
        ),
        "demo_usage": "/wallet",
        "demo_kind": "usage",
        "demo_note": "A balance lookup only shows information; it spends no money.",
    },
    {
        "key": "seviye",
        "label": "Leveling",
        "emoji": "📈",
        "intro": "Earn XP by chatting and climb the leaderboard. XP is points that accumulate as you chat; collect XP to level up.",
        "entries": (
            ("/rank", "Your own level card and XP status."),
            ("/leaderboard xp", "The server's XP leaderboard."),
            ("/level", "Button rank panel; edit your own card."),
        ),
        "demo_usage": "/rank",
        "demo_kind": "usage",
        "demo_note": "A rank lookup only shows information; your XP does not change.",
    },
    {
        "key": "bilet",
        "label": "Tickets",
        "emoji": "🎫",
        "intro": "Open a support ticket to get help.",
        "entries": (
            ("/ticket", "Ticket-system info: how to open a ticket and who helps."),
            ("/ticket setup", "Posts the ticket panel to a channel for admins (permission required)."),
        ),
        "demo_usage": "/ticket",
        "demo_kind": "usage",
        "demo_note": "This command only shows information. A ticket is opened via the panel button."
    },
    {
        "key": "moderasyon",
        "label": "Moderation",
        "emoji": "🛡️",
        "intro": "Only authorized members use these; if you lack permission the bot just says so — no need to worry.",
        "entries": (
            ("f.modpanel", "Button moderation panel; view recent actions via the History button (permission required)."),
            ("f.kick", "Kick a member from the server (permission required)."),
            ("f.ban", "Ban a member (permission required)."),
            ("f.purge", "Bulk-delete messages (permission required)."),
            ("f.warn", "Warns a member; undo with Undo when wrong (permission required)."),
            ("f.modlogs", "Shows moderation history; pick the last 7/30 days or all via the period filter (permission required)."),
            ("f.flow", "Logic flows: event -> condition -> action automations that admins set up with Manage Server permission (permission required)."),
            ("f.automod", "Automatic filters (anti-link, anti-spam, profanity and zalgo) plus a whitelist, toggled from one panel or with subcommands (permission required)."),
        ),
        "demo_usage": "f.modpanel",
        "demo_kind": "usage",
        "demo_note": "Opening the panel alone affects nobody; actions go through separate confirmation steps.",
    },
)

_CATEGORY_BY_KEY = {cat["key"]: cat for cat in CATEGORIES}


def get_category(key: str) -> dict | None:
    return _CATEGORY_BY_KEY.get(key)


def next_category(key: str) -> dict | None:
    """Next category in the fixed tour order; None at the last category."""
    for idx, cat in enumerate(CATEGORIES):
        if cat["key"] == key:
            return CATEGORIES[idx + 1] if idx + 1 < len(CATEGORIES) else None
    return None


def is_last_category(key: str) -> bool:
    return bool(CATEGORIES) and CATEGORIES[-1]["key"] == key


def build_landing_embed(title: str, description: str, locale=None, guild_id=None) -> discord.Embed:
    embed = discord.Embed(
        title=title,
        description=description,
        color=discord.Color.blurple(),
    )
    embed.set_footer(text=_t("tour.footer_private", _loc(locale), guild_id=guild_id))
    return embed


def build_tour_landing_embed(locale=None) -> discord.Embed:
    loc = _loc(locale)
    return build_landing_embed(
        _t("tour.landing_title", loc),
        _t("tour.landing_body", loc),
        locale=loc,
    )


def _format_welcome_text(text: str, member_name: str, guild_name: str, mention=None) -> str:
    """Fill guild-welcome placeholders via safe replace.

    ``str.format`` is not used: random braces in the text raise no
    KeyError/IndexError, and user text stays as-is.
    """
    return (
        text.replace("{mention}", mention or member_name)
        .replace("{member}", member_name)
        .replace("{guild}", guild_name)
    )


def build_welcome_embed(
    member_name: str,
    guild_name: str,
    locale=None,
    custom_message=None,
    mention=None,
    guild_id=None,
) -> discord.Embed:
    """Welcome embed. When ``custom_message`` is empty, the legacy fixed body is used.

    With custom text (guild setting) the body is that text; the
    ``{member}``/``{guild}``/``{mention}`` placeholders are filled.
    Both paths then append the localized first-steps guidance block
    (``tour.welcome_guidance``: reopen the tour with ``/tur``, full
    list via ``f.help``, language via ``/language``, invite button),
    so a newcomer always sees the same next steps; the guild text
    itself stays verbatim as the prefix and yields to the guidance
    only when the 4000-char embed limit would be exceeded.
    The title is always the localized default (the setup panel shows it).

    ``guild_id`` (GAP G16): when given, per-guild string overrides for
    the welcome keys win over the locale catalog (title, body,
    guidance, footer).

    Body precedence (flow13-stringfix): an explicitly-set
    ``tour.welcome_body`` override wins over the legacy
    ``welcome_settings.welcome_message`` (``custom_message`` here);
    the legacy text is only the fallback when no override is set, and
    the localized default is last. Clearing the override (blank =
    delete, ``core.i18n_store``) therefore resurfaces the legacy text
    before the locale default. Title/guidance/footer overrides apply
    regardless of which body source wins.

    Placeholder fills at this render site (member/guild/mention are
    all known here, so the body can be filled exactly like the legacy
    custom text): title fills ``{guild}``/``{member}`` via ``t()``
    (``{mention}`` stays literal); the body -- override, legacy or
    default -- fills ``{member}``/``{guild}``/``{mention}``; guidance
    and footer are appended verbatim (no fills). The dashboard
    preview mirrors this matrix per field.
    """
    loc = _loc(locale)
    custom = str(custom_message).strip() if custom_message is not None else ""
    guidance = _t("tour.welcome_guidance", loc, guild_id=guild_id) if (has_key("tour.welcome_guidance", loc) or get_guild_override(guild_id, "tour.welcome_guidance")) else ""
    override_body = get_guild_override(guild_id, "tour.welcome_body") if guild_id is not None else None
    if override_body is not None and str(override_body).strip():
        body = _format_welcome_text(str(override_body), member_name, guild_name, mention)
        if guidance:
            budget = max(0, 4000 - len(guidance) - 2)
            description = f"{body[:budget]}\n\n{guidance}"
        else:
            description = body[:4000]
    elif custom:
        body = _format_welcome_text(custom, member_name, guild_name, mention)
        if guidance:
            budget = max(0, 4000 - len(guidance) - 2)
            description = f"{body[:budget]}\n\n{guidance}"
        else:
            description = body[:4000]
    else:
        base = _t(
            "tour.welcome_body", loc, guild_id=guild_id,
            member=member_name, guild=guild_name,
            mention=mention or member_name,
        )
        description = f"{base}\n\n{guidance}" if guidance else base
    embed = build_landing_embed(
        _t("tour.welcome_title", loc, guild=guild_name, member=member_name, guild_id=guild_id),
        description,
        locale=loc,
        guild_id=guild_id,
    )
    return embed


async def fetch_welcome_settings(db, guild_id) -> tuple:
    """Guild welcome setting: ``(welcome_channel_id|None, welcome_message|None)``.

    Returns ``(None, None)`` when there is no setting, no DB, or the
    query fails for any reason: the welcome flow then falls back to the
    legacy behavior (fixed text + auto channel) exactly. The
    ``db.get_welcome_settings`` accessor is used when present (the real
    ``core.database``); otherwise a raw SELECT is tried (test fakes).
    """
    if db is None:
        return (None, None)
    try:
        getter = getattr(db, "get_welcome_settings", None)
        if callable(getter):
            row = await getter(str(guild_id))
        else:
            row = await db.fetchone(
                "SELECT welcome_channel_id, welcome_message "
                "FROM welcome_settings WHERE guild_id=?",
                str(guild_id),
            )
    except Exception as exc:  # missing table / fake DB / mock that cannot be awaited
        log.warning("welcome settings lookup failed (guild=%s): %s", guild_id, exc)
        return (None, None)
    if row is None:
        return (None, None)
    if isinstance(row, dict):
        channel_id = row.get("welcome_channel_id")
        message = row.get("welcome_message")
    elif isinstance(row, (tuple, list)):
        channel_id = row[0] if len(row) > 0 else None
        message = row[1] if len(row) > 1 else None
    else:  # accessor already normalizes the (channel, message) tuple; single object here
        channel_id = getattr(row, "welcome_channel_id", None)
        message = getattr(row, "welcome_message", None)
    channel_text = str(channel_id).strip() if channel_id is not None else ""
    message_text = str(message).strip() if message is not None else ""
    return (channel_text or None, message_text or None)


def build_tour_done_embed(locale=None) -> discord.Embed:
    loc = _loc(locale)
    body = _t("tour.done_body", loc)
    # Final tour step carries the panel URL line (link button lives on
    # the HelpTourView reused for this step as well).
    panel_line = _t("panel.body", loc, url=PANEL_URL)
    if panel_line and PANEL_URL not in body:
        body = f"{body}\n\n{panel_line}"
    return build_landing_embed(
        _t("tour.done_title", loc),
        body,
        locale=loc,
    )



def build_language_gate_embed() -> discord.Embed:
    # Bilingual fixed gate: labels are endonyms, body carries both languages.
    embed = discord.Embed(
        title=_t("tour.gate_title", "tr"),
        description=_t("tour.gate_body", "tr"),
        color=discord.Color.blurple(),
    )
    embed.set_footer(text=_t("tour.footer_private", "tr"))
    return embed


def build_category_embed(key: str, locale=None) -> discord.Embed | None:
    loc = _loc(locale)
    cat = get_category(key)
    if cat is None:
        return None
    intro_key = f"tour.category_{key}_intro"
    embed = discord.Embed(
        title=_t("tour.category_title", loc, emoji=cat["emoji"], label=_cat_label(cat, loc)),
        description=_t(intro_key, loc) if has_key(intro_key, loc) else cat["intro"],
        color=discord.Color.blue(),
    )
    for usage, desc in cat["entries"]:
        ekey = f"tour.entry_{_entry_slug(usage)}"
        embed.add_field(
            name=f"`{usage}`",
            value=_t(ekey, loc) if (has_key(ekey, "en") or has_key(ekey, "tr")) else desc,
            inline=False,
        )
    embed.set_footer(text=_t("tour.category_footer", loc))
    return embed


def build_demo_embed(key: str, bot=None, locale=None) -> discord.Embed | None:
    loc = _loc(locale)
    cat = get_category(key)
    if cat is None:
        return None
    note_key = f"tour.demo_note_{key}"
    note = _t(note_key, loc) if has_key(note_key, loc) else cat["demo_note"]
    usage_key = f"tour.demo_usage_{key}"
    demo_usage = _t(usage_key, loc) if has_key(usage_key, loc) else cat["demo_usage"]
    embed = discord.Embed(
        title=_t("tour.demo_title", loc, emoji=cat["emoji"], label=_cat_label(cat, loc)),
        description=(
            f"{_t('tour.demo_intro', loc)}\n```\n{demo_usage}\n```\n"
            f"{note}"
        ),
        color=discord.Color.green(),
    )
    if cat.get("demo_kind") == "ping" and bot is not None:
        raw = getattr(bot, "latency", float("nan"))
        try:
            # discord.py returns float('inf') before the heartbeat is set;
            # round(inf) raises OverflowError -> treated as 'unmeasurable'.
            latency_text = (
                _t("tour.demo_latency_unmeasured", loc)
                if not math.isfinite(raw)
                else f"{round(raw * 1000)} ms"
            )
        except (TypeError, ValueError, OverflowError):
            latency_text = _t("tour.demo_latency_unmeasured", loc)
        embed.add_field(name=_t("tour.demo_latency_label", loc), value=f"`{latency_text}`", inline=True)
        # R4FIX3 F4: when latency is unmeasurable the status line must not
        # say "Online" either (P2-6 V2 contradiction); the measured path is unchanged.
        _unmeasured = latency_text == _t("tour.demo_latency_unmeasured", loc)
        _status_key = "tour.demo_status_unknown" if _unmeasured else "tour.demo_status_online"
        embed.add_field(name=_t("tour.demo_status_label", loc), value=_t(_status_key, loc), inline=True)
        # E5-B8: unmeasurable case shows a "what should I do / whom should I tell"
        # hint; the measured path shows no hint.
        if _unmeasured:
            embed.description = f"{embed.description}\n\n{_t('tour.demo_offline_hint', loc)}"
    embed.set_footer(text=_t("tour.demo_footer", loc))
    return embed


def _can_post(channel, guild) -> bool:
    me = getattr(guild, "me", None)
    if me is None or channel is None:
        return channel is not None
    try:
        perms = channel.permissions_for(me)
    except Exception:
        # Fail-closed (UX-H): izin sorgulanamayan kanal atlanir, sonraki
        # uygun kanal denenir; eskiden True donup yazilamayan kanal seciliyordu.
        return False
    return bool(
        getattr(perms, "send_messages", True) and getattr(perms, "embed_links", True)
    )


def pick_welcome_channel(guild, channel_id=None) -> discord.abc.GuildChannel | None:
    """The channel the welcome message goes to.

    When ``channel_id`` (guild setting) is given, that channel is tried
    first: found in the guild and writable by the bot, it is returned.
    Without a configured channel — or when it is missing/unwritable —
    the legacy auto-selection runs exactly (system channel, else the
    first writable text channel). Log channels are deliberately never
    auto-selected.
    """
    if channel_id not in (None, ""):
        wanted = str(channel_id).strip()
        pool = [getattr(guild, "system_channel", None)]
        pool.extend(getattr(guild, "text_channels", []) or [])
        for channel in pool:
            if channel is not None and str(getattr(channel, "id", "")) == wanted:
                if _can_post(channel, guild):
                    return channel
                break  # configured channel not writable: fall back to auto-selection
        else:
            get_channel = getattr(guild, "get_channel", None)
            if callable(get_channel):
                try:
                    configured = get_channel(int(wanted))
                except (TypeError, ValueError):
                    configured = None
                if configured is not None and _can_post(configured, guild):
                    return configured
    seen: set = set()
    candidates = [getattr(guild, "system_channel", None)]
    candidates.extend(getattr(guild, "text_channels", []) or [])
    for channel in candidates:
        if channel is None or getattr(channel, "id", None) in seen:
            continue
        seen.add(channel.id)
        if _can_post(channel, guild):
            return channel
    return None


class _OwnerOnlyView(discord.ui.View):
    """Only the member who opened the panel may interact; others get an ephemeral refusal."""

    def __init__(self, owner_id: int, bot=None, timeout: float = 300, locale=None):
        super().__init__(timeout=timeout)
        self.owner_id = owner_id
        self.tour_bot = bot
        self.locale = _loc(locale)
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                _t("tour.owner_only", self.locale),
                ephemeral=True,
            )
            return False
        return True

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


class CategoryActionView(_OwnerOnlyView):
    """After a category is picked: Try with an Example / Back to Categories."""

    def __init__(self, owner_id: int, category_key: str, bot=None, locale=None):
        super().__init__(owner_id, bot=bot, locale=locale)
        self.category_key = category_key

        try_btn = discord.ui.Button(
            label=_t("tour.try_button", self.locale), style=discord.ButtonStyle.success, emoji="▶️"
        )
        try_btn.callback = self._try_demo
        self.add_item(try_btn)
        # Fixed order: next category / finish the tour at the last one (E29).
        if get_category(category_key) is not None:
            if is_last_category(category_key):
                advance_btn = discord.ui.Button(
                    label=_t("tour.complete_button", self.locale),
                    style=discord.ButtonStyle.success,
                    emoji="🎉",
                )
            else:
                advance_btn = discord.ui.Button(
                    label=_t("tour.next_button", self.locale),
                    style=discord.ButtonStyle.primary,
                    emoji="➡️",
                )
            advance_btn.callback = self._advance
            self.add_item(advance_btn)
        back_btn = discord.ui.Button(
            label=_t("tour.back_button", self.locale), style=discord.ButtonStyle.secondary, emoji="↩️"
        )
        back_btn.callback = self._back
        self.add_item(back_btn)

    async def _try_demo(self, interaction: discord.Interaction) -> None:
        embed = build_demo_embed(self.category_key, bot=self.tour_bot, locale=self.locale)
        if embed is None:
            await interaction.response.send_message(
                _t("tour.category_not_found_retry", self.locale),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def _advance(self, interaction: discord.Interaction) -> None:
        nxt = next_category(self.category_key)
        if nxt is None:
            # Last category: completion variant ("tour complete") + back to categories.
            await interaction.response.send_message(
                embed=build_tour_done_embed(self.locale),
                view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=self.locale),
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                embed=build_category_embed(nxt["key"], locale=self.locale),
                view=CategoryActionView(
                    self.owner_id, nxt["key"], bot=self.tour_bot, locale=self.locale
                ),
                ephemeral=True,
            )
        await self._retire(interaction)

    async def _retire(self, interaction: discord.Interaction) -> None:
        self.stop()
        for item in self.children:
            item.disabled = True
        try:
            await interaction.message.edit(view=self)
        except Exception:
            pass

    async def _back(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            embed=build_tour_landing_embed(self.locale),
            view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=self.locale),
            ephemeral=True,
        )
        # Yeni landing acildi: eski kategori paneli oldurulur (UX-H),
        # yoksa iki panel ayni anda canli kalip ust uste biner.
        self.stop()
        for item in self.children:
            item.disabled = True
        try:
            await interaction.message.edit(view=self)
        except Exception:
            pass


class HelpTourView(_OwnerOnlyView):
    """Tour landing panel containing the category buttons."""

    def __init__(self, owner_id: int, bot=None, locale=None):
        super().__init__(owner_id, bot=bot, locale=locale)
        for idx, cat in enumerate(CATEGORIES):
            btn = discord.ui.Button(
                label=_cat_label(cat, self.locale),
                emoji=cat["emoji"],
                style=discord.ButtonStyle.primary,
                row=idx // 5,
            )
            btn.callback = self._make_category_callback(cat["key"])
            self.add_item(btn)
        self.add_item(
            discord.ui.Button(
                label=_t("tour.invite_button", self.locale),
                emoji="🤖",
                style=discord.ButtonStyle.link,
                url=INVITE_URL,
                row=2,
            )
        )
        self.add_item(
            discord.ui.Button(
                label=_t("panel.button", self.locale),
                emoji="🌐",
                style=discord.ButtonStyle.link,
                url=PANEL_URL,
                row=2,
            )
        )

    def _make_category_callback(self, key: str):
        async def _callback(interaction: discord.Interaction) -> None:
            embed = build_category_embed(key, locale=self.locale)
            if embed is None:
                await interaction.response.send_message(
                    _t("tour.category_not_found", self.locale), ephemeral=True
                )
                return
            await interaction.response.send_message(
                embed=embed,
                view=CategoryActionView(self.owner_id, key, bot=self.tour_bot, locale=self.locale),
                ephemeral=True,
            )

        return _callback


async def needs_language_gate(db, user_id) -> bool:
    """True when the user has no stored locale preference (tour gate condition).

    DB yoksa/erisim basarisizsa False: kapisiz eski akis surer.
    """
    if db is None:
        return False
    try:
        entry = await db.get_user_locale(user_id)
    except Exception as exc:
        log.warning("needs_language_gate: user locale lookup failed: %s", exc)
        return False
    return entry is None


class LanguageGateView(_OwnerOnlyView):
    """Tour gate: [Turkish] [English] [Skip].

    The choice is saved with source='tour' and the tour continues in
    that language. Skip saves nothing; the tour continues in the
    resolved language.
    """

    def __init__(self, owner_id: int, bot=None, resolved_locale=None):
        super().__init__(owner_id, bot=bot, locale="tr")
        self.resolved_locale = _loc(resolved_locale)
        for code, label_key, style in (
            ("tr", "tour.gate_turkce", discord.ButtonStyle.primary),
            ("en", "tour.gate_english", discord.ButtonStyle.primary),
        ):
            btn = discord.ui.Button(label=_t(label_key, "tr"), style=style)
            btn.callback = self._make_pick_callback(code)
            self.add_item(btn)
        skip_btn = discord.ui.Button(
            label=_t("tour.gate_skip", "tr"), style=discord.ButtonStyle.secondary
        )
        skip_btn.callback = self._skip
        self.add_item(skip_btn)

    def _make_pick_callback(self, code: str):
        async def _callback(interaction: discord.Interaction) -> None:
            db = getattr(self.tour_bot, "db", None) if self.tour_bot is not None else None
            if db is not None:
                try:
                    from core.i18n_store import set_user_locale as _store_set

                    await _store_set(db, self.owner_id, code, "tour")
                except Exception as exc:
                    log.warning("language gate: locale save failed: %s", exc)
            await interaction.response.send_message(
                embed=build_tour_landing_embed(code),
                view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=code),
                ephemeral=True,
            )
            self.stop()

        return _callback

    async def _skip(self, interaction: discord.Interaction) -> None:
        # Skip saves nothing; the tour continues in the resolved language.
        await interaction.response.send_message(
            embed=build_tour_landing_embed(self.resolved_locale),
            view=HelpTourView(self.owner_id, bot=self.tour_bot, locale=self.resolved_locale),
            ephemeral=True,
        )
        self.stop()
