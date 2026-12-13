"""``/language`` (``f.dil``) — kullanici dil tercihi paneli (I18N-S1).

Panel ephemeraldir, 120 sn sonra butonlar disable edilir (mesaj silinmez).
Secim ``core.i18n_store.set_user_locale(..., 'explicit')`` ile yazilir
(store cache'i de tazeler); onay yalniz yeni dilde tek satir gelir ve
tek tiklik "onceki dile don" butonu sunulur (EMU-16: eski dilin onay
satiri kaldirildi, celiskili gorunuyordu). Reset tercihi siler; artik
sunucu varsayilani (yoksa Ingilizce) gecerlidir.

``manage_guild`` yetkisi olan kullaniciya panelde sunucu varsayilani
satiri/butonlari da gorunur (yetkisizde hic gorunmez); degisiklik onay
adimlidir (ModConfirmView deseni) ve mod log kanalina best-effort audit
embed'i atilir.

Acilista bir kez (process basina bayrak) mevcut guild'lere
``guild_preferences(default_locale='tr')`` backfill'i kosulur; satiri olan
guild ezilmez. Yeni guild'ler satirsiz kalir ve zincir EN'e duser.
"""

from __future__ import annotations

import logging

import discord
from discord.ext import commands

from core import i18n_store
from core.checks import evaluate_kumiho_permissions
from core.i18n import normalize_locale, t
from core.responses import respond

log = logging.getLogger(__name__)

ENDONYMS = {"tr": "Türkçe", "en": "English", "de": "Deutsch", "fr": "Français"}
SUPPORTED = ("tr", "en", "de", "fr")  # buton sirasi (katalogdaki 4 dil, EMU-16)

CONFIRM_LINES = {
    "tr": "✅ Dil Türkçe olarak ayarlandı.",
    "en": "✅ Language set to English.",
    "de": "✅ Sprache auf Deutsch eingestellt.",
    "fr": "✅ Langue définie sur le français.",
}

PANEL_TIMEOUT = 120


def _row_get(row, key, index=0):
    if row is None:
        return None
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        try:
            return row[index]
        except (IndexError, TypeError):
            return None


def _user_guild_of(obj):
    user = getattr(obj, "user", None) or getattr(obj, "author", None)
    guild = getattr(obj, "guild", None)
    return user, guild


async def can_manage_guild(obj) -> bool:
    """Sunucu varsayilani degistirme yetkisi: manage_guild/administrator
    dogrudan, guild sahibi dogrudan; degilse ``setup`` komutunun DB rol
    kontrolu (evaluate_kumiho_permissions). Hata durumunda fail-closed."""
    user, guild = _user_guild_of(obj)
    if user is None or guild is None:
        return False
    perms = getattr(user, "guild_permissions", None)
    if perms is not None and (
        getattr(perms, "manage_guild", False) or getattr(perms, "administrator", False)
    ):
        return True
    if getattr(user, "id", None) is not None and user.id == getattr(guild, "owner_id", None):
        return True
    try:
        return bool(await evaluate_kumiho_permissions(obj, "setup", "owner"))
    except Exception:
        return False


async def send_guild_locale_audit(bot, guild, actor, old_locale, new_locale, locale=None) -> bool:
    """Guild dili degisimini mod log kanalina yazar (best-effort).

    Kanal ayarlanmamis/yoksa ya da herhangi bir hata olursa sessizce
    ``False`` doner; degisimin kendisi audit hatasindan etkilenmez.
    Embed dili ``locale`` verilirse ondan, yoksa yeni dilden alinir.
    """
    try:
        if guild is None or bot is None:
            return False
        db = getattr(bot, "db", None)
        if db is None:
            return False
        row = await db.fetchone(
            "SELECT mod_channel FROM log_settings WHERE guild_id=?", str(guild.id)
        )
        channel_id = _row_get(row, "mod_channel", 0)
        if not channel_id:
            return False
        channel = guild.get_channel(int(channel_id))
        if channel is None:
            channel = await guild.fetch_channel(int(channel_id))
        if channel is None:
            return False
        old_text = ENDONYMS.get(normalize_locale(old_locale), str(old_locale)) if old_locale else "—"
        new_text = ENDONYMS.get(normalize_locale(new_locale), str(new_locale))
        audit_loc = normalize_locale(locale) if locale else normalize_locale(new_locale)
        embed = discord.Embed(
            title=t("lang.audit_title", audit_loc),
            description=(
                f"{old_text} → **{new_text}**\n"
                f"{t('lang.audit_changed_by', audit_loc)}: <@{getattr(actor, 'id', '')}>"
            ),
            color=discord.Color.blurple(),
        )
        await channel.send(embed=embed)
        return True
    except Exception:
        log.warning(
            "guild locale audit logu gonderilemedi (guild=%s)",
            getattr(guild, "id", None),
            exc_info=True,
        )
        return False


class GuildLocaleConfirmView(discord.ui.View):
    """Sunucu varsayilani degisimi icin onay gorunumu (ModConfirmView deseni).

    Sahibi disindaki kullanici butonlari kullanamaz; yetki onay aninda
    yeniden degerlendirilir. Vazgec/onay sonrasi panel geri yuklenir.
    """

    def __init__(self, bot, owner_id, target_locale, panel_view, timeout=PANEL_TIMEOUT, loc=None):
        super().__init__(timeout=timeout)
        self.bot = bot
        self.owner_id = owner_id
        self.target_locale = normalize_locale(target_locale)
        self.panel_view = panel_view
        self.loc = normalize_locale(loc) if loc else normalize_locale(
            getattr(panel_view, "active_locale", None)
        )
        self.done = False

        confirm_btn = discord.ui.Button(
            label=t("lang.guild_confirm_yes", self.loc, name=ENDONYMS[self.target_locale]),
            style=discord.ButtonStyle.success,
            custom_id="guild_locale_confirm",
        )
        confirm_btn.callback = self._confirm_callback
        self.add_item(confirm_btn)

        cancel_btn = discord.ui.Button(
            label=t("lang.guild_confirm_cancel", self.loc),
            style=discord.ButtonStyle.secondary,
            custom_id="guild_locale_cancel",
        )
        cancel_btn.callback = self._cancel_callback
        self.add_item(cancel_btn)

    def build_embed(self) -> discord.Embed:
        target = ENDONYMS[self.target_locale]
        # {other} = panelin bildigi mevcut sunucu varsayilani; bilinmiyor
        # ya da hedefle ayniysa ikili varsayilana (en/tr) dus (EMU-16 sonrasi
        # 4 dilde hedef-artligi: sabit "tr <-> en" ciftini kullanma).
        other_locale = normalize_locale(getattr(self.panel_view, "guild_locale", None) or "")
        if not other_locale or other_locale == self.target_locale:
            other_locale = "en" if self.target_locale != "en" else "tr"
        other = ENDONYMS[other_locale]
        return discord.Embed(
            title=t("lang.guild_confirm_title", self.loc),
            description=t(
                "lang.guild_confirm_body", self.loc, target=target, other=other
            ),
            color=discord.Color.orange(),
        )

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.owner_id:
            return True
        try:
            await interaction.response.send_message(
                t("lang.only_confirmer", self.loc),
                ephemeral=True,
            )
        except Exception:
            pass
        return False

    async def _confirm_callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(
                t("lang.only_confirmer", self.loc), ephemeral=True
            )
        if self.done:
            return await interaction.followup.send(
                t("lang.confirm_already_used", self.loc), ephemeral=True
            )
        if not await can_manage_guild(interaction):
            return await interaction.followup.send(
                t("lang.guild_no_permission", self.loc), ephemeral=True
            )
        self.done = True
        self.stop()
        old_locale = self.panel_view.guild_locale
        code = await i18n_store.set_guild_locale(
            self.bot.db, self.panel_view.guild_id, self.target_locale
        )
        self.panel_view.guild_locale = code
        await send_guild_locale_audit(
            self.bot, interaction.guild, interaction.user, old_locale, code, locale=self.loc
        )
        self.panel_view._refresh_buttons()
        notice = t(
            "lang.guild_confirm_done", self.loc, name=ENDONYMS.get(code, code)
        )
        await interaction.edit_original_response(
            embed=self.panel_view.build_embed(notice=notice),
            view=self.panel_view,
        )

    async def _cancel_callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        if interaction.user.id != self.owner_id:
            return await interaction.followup.send(
                t("lang.only_confirmer", self.loc), ephemeral=True
            )
        if self.done:
            return await interaction.followup.send(
                t("lang.confirm_already_used", self.loc), ephemeral=True
            )
        self.done = True
        self.stop()
        await interaction.edit_original_response(
            embed=self.panel_view.build_embed(), view=self.panel_view
        )


class LanguagePanelView(discord.ui.View):
    """Kisisel dil tercihi paneli; manage_guild varsa guild satiri da eklenir."""

    def __init__(
        self,
        bot,
        owner_id,
        active_locale,
        user_locale=None,
        guild_locale=None,
        guild_id=None,
        can_manage=False,
        timeout=PANEL_TIMEOUT,
    ):
        super().__init__(timeout=timeout)
        self.bot = bot
        self.owner_id = owner_id
        self.active_locale = normalize_locale(active_locale)
        self.user_locale = normalize_locale(user_locale) if user_locale else None
        self.guild_locale = normalize_locale(guild_locale) if guild_locale else None
        self.guild_id = str(guild_id) if guild_id is not None else None
        self.can_manage = bool(can_manage and guild_id is not None)
        self.previous_locale = None
        self.message = None
        self._refresh_buttons()

    @property
    def loc(self) -> str:
        return self.active_locale

    # -- embed ------------------------------------------------------------
    def build_embed(self, notice: str | None = None) -> discord.Embed:
        active_name = ENDONYMS.get(self.active_locale, self.active_locale)
        guild_name = ENDONYMS.get(self.guild_locale or "en", self.guild_locale or "en")
        if self.user_locale:
            current_key = "lang.panel_current_preference"
        elif self.guild_locale:
            current_key = "lang.panel_current_server"
        else:
            current_key = "lang.panel_current_default"
        lines = [
            t(current_key, self.loc, name=active_name, guild=guild_name),
        ]
        if notice:
            lines.append(notice)
        lines.append(t("lang.panel_pick", self.loc))
        return discord.Embed(
            title=t("lang.panel_title", self.loc),
            description="\n\n".join(lines),
            color=discord.Color.blurple(),
        )

    # -- butonlar ---------------------------------------------------------
    def _refresh_buttons(self):
        self.clear_items()
        for code in SUPPORTED:
            is_active = code == self.active_locale
            btn = discord.ui.Button(
                label=f"{ENDONYMS[code]} ✅" if is_active else ENDONYMS[code],
                style=discord.ButtonStyle.success if is_active else discord.ButtonStyle.secondary,
                custom_id=f"lang_{code}",
                disabled=is_active,
                row=0,
            )
            btn.callback = self._make_select_callback(code)
            self.add_item(btn)

        reset_btn = discord.ui.Button(
            label=t("lang.reset_button", self.loc),
            style=discord.ButtonStyle.danger,
            custom_id="lang_reset",
            disabled=self.user_locale is None,
            row=0,
        )
        reset_btn.callback = self._reset_callback
        self.add_item(reset_btn)

        if self.can_manage:
            for code in SUPPORTED:
                is_guild_default = self.guild_locale is not None and code == normalize_locale(self.guild_locale)
                btn = discord.ui.Button(
                    label=f"{t('lang.guild_button_label', self.loc, name=ENDONYMS[code])} ✅" if is_guild_default else t("lang.guild_button_label", self.loc, name=ENDONYMS[code]),
                    style=discord.ButtonStyle.primary if is_guild_default else discord.ButtonStyle.secondary,
                    custom_id=f"guild_{code}",
                    disabled=is_guild_default,
                    row=1,
                )
                btn.callback = self._make_guild_callback(code)
                self.add_item(btn)

        if self.previous_locale:
            undo_btn = discord.ui.Button(
                label=t("lang.undo_button", self.loc),
                style=discord.ButtonStyle.secondary,
                custom_id="lang_undo",
                row=2,
            )
            undo_btn.callback = self._undo_callback
            self.add_item(undo_btn)

    def _make_select_callback(self, code):
        async def callback(interaction: discord.Interaction):
            await self.select_locale(interaction, code)

        return callback

    def _make_guild_callback(self, code):
        async def callback(interaction: discord.Interaction):
            await self.open_guild_confirm(interaction, code)

        return callback

    # -- akislar ----------------------------------------------------------
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.owner_id:
            return True
        try:
            await interaction.response.send_message(
                t("lang.only_owner", self.loc),
                ephemeral=True,
            )
        except Exception:
            pass
        return False

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except Exception:
                log.debug("language panel timeout edit basarisiz", exc_info=True)

    async def select_locale(self, interaction: discord.Interaction, locale: str) -> str:
        previous = self.active_locale
        code = await i18n_store.set_user_locale(
            self.bot.db, self.owner_id, locale, "explicit"
        )
        self.user_locale = code
        self.active_locale = code
        self.previous_locale = previous if previous != code else None
        self._refresh_buttons()
        # EMU-16: onay TEK satir, yeni dilde. Eski dilin onay satiri
        # etiketsiz ikinci satir olarak celiskili gorunuyordu; geri donus
        # yalniz "onceki dile don" butonuyla sunulur (previous_locale).
        lines = [CONFIRM_LINES.get(code, CONFIRM_LINES["en"])]
        await interaction.response.edit_message(
            embed=self.build_embed(notice="\n".join(lines)), view=self
        )
        return code

    async def _undo_callback(self, interaction: discord.Interaction):
        previous = self.previous_locale
        if not previous:
            return await interaction.response.send_message(
                t("lang.undo_unavailable", self.loc), ephemeral=True
            )
        code = await i18n_store.set_user_locale(
            self.bot.db, self.owner_id, previous, "explicit"
        )
        self.user_locale = code
        self.active_locale = code
        self.previous_locale = None
        self._refresh_buttons()
        notice = "\n".join(
            [
                CONFIRM_LINES.get(code, CONFIRM_LINES["en"]),
                t("lang.undo_notice", self.loc),
            ]
        )
        await interaction.response.edit_message(
            embed=self.build_embed(notice=notice), view=self
        )

    async def reset_locale(self, interaction: discord.Interaction) -> str:
        await i18n_store.delete_user_locale(self.bot.db, self.owner_id)
        self.user_locale = None
        self.previous_locale = None
        if self.guild_id is not None:
            try:
                stored = await self.bot.db.get_guild_locale(self.guild_id)
            except Exception:
                stored = self.guild_locale
            self.guild_locale = normalize_locale(stored) if stored else None
        self.active_locale = await i18n_store.resolve_locale(
            self.bot.db, user_id=self.owner_id, guild_id=self.guild_id
        )
        self._refresh_buttons()
        guild_name = ENDONYMS.get(self.guild_locale or "en", self.guild_locale or "en")
        notice = t("lang.reset_notice", self.loc, guild=guild_name)
        await interaction.response.edit_message(
            embed=self.build_embed(notice=notice), view=self
        )
        return self.active_locale

    async def _reset_callback(self, interaction: discord.Interaction):
        await self.reset_locale(interaction)

    async def open_guild_confirm(self, interaction: discord.Interaction, target_locale: str):
        if not await can_manage_guild(interaction):
            return await interaction.response.send_message(
                t("lang.guild_no_permission", self.loc), ephemeral=True
            )
        confirm_view = GuildLocaleConfirmView(
            self.bot, self.owner_id, target_locale, self
        )
        await interaction.response.edit_message(
            embed=confirm_view.build_embed(), view=confirm_view
        )
        return confirm_view


class Language(commands.Cog):
    category = "Yönetim ve Ayarlar"
    category_emoji = "⚙️"

    def __init__(self, bot: commands.Bot) -> None:
        self.category = "Yönetim ve Ayarlar"
        self.category_emoji = "⚙️"
        self.bot = bot
        self._backfill_done = False

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        # Process basina bir kez: mevcut guild'lere 'tr' backfill (var olan
        # satir ezilmez). on_ready cok kez ateslenebilir; bayrak bunu keser.
        if self._backfill_done:
            return
        self._backfill_done = True
        db = getattr(self.bot, "db", None)
        if db is None:
            return
        guild_ids = [guild.id for guild in self.bot.guilds]
        if not guild_ids:
            return
        try:
            count = await i18n_store.backfill_guild_locales(db, guild_ids, "tr")
        except Exception:
            log.exception("guild locale backfill basarisiz; tekrar denenmeyecek")
            return
        log.info("guild locale backfill tamamlandi (%s guild islendi, default='tr')", count)

    @commands.hybrid_command(
        name="language",
        aliases=["dil"],
        description="Botun dilini sec / Choose your language.",
    )
    async def language_cmd(self, ctx: commands.Context) -> None:
        """Open the language panel (ephemeral).

        **Usage:** `{prefix}language` • `/language`"""
        db = self.bot.db
        user_id = ctx.author.id
        guild = ctx.guild
        guild_id = guild.id if guild is not None else None

        try:
            stored = await db.get_user_locale(user_id)
        except Exception:
            log.warning("language: kullanici tercihi okunamadi", exc_info=True)
            stored = None
        user_locale = stored[0] if stored else None

        guild_locale = None
        if guild_id is not None:
            try:
                guild_locale = await db.get_guild_locale(guild_id)
            except Exception:
                log.warning("language: guild varsayilani okunamadi", exc_info=True)
                guild_locale = None

        active = await i18n_store.resolve_locale(
            db,
            user_id=user_id,
            guild_id=guild_id,
            interaction=getattr(ctx, "interaction", None),
        )
        if user_locale is None and stored is None:
            # resolve auto-record yazmis olabilir (slash); paneli guncelle.
            try:
                stored_after = await db.get_user_locale(user_id)
            except Exception:
                stored_after = None
            if stored_after:
                user_locale = stored_after[0]

        can_manage = await can_manage_guild(ctx) if guild_id is not None else False
        view = LanguagePanelView(
            self.bot,
            owner_id=user_id,
            active_locale=active,
            user_locale=user_locale,
            guild_locale=guild_locale,
            guild_id=guild_id,
            can_manage=can_manage,
        )
        message = await respond(
            ctx, embed=view.build_embed(), view=view, ephemeral=True
        )
        view.message = message


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Language(bot))
