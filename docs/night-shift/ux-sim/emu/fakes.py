"""Fake Discord interaction/message objects for the UX emulator.

These capture everything real view/modal callbacks emit (send_message,
send_modal, defer, followup.send, edit_original_response) into a plain
output list the engine turns into STATE messages. No network, no token.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

# FIX-R2-B4: outputs list of the act currently being dispatched.
# Set by FakeInteraction (button/select/modal acts) and
# InboundMessage (message acts) at act start; the engine runs acts
# sequentially on one loop. The Dene retry re-dispatches the original
# inbound message, whose own ``outputs`` still points at the earlier
# message act's list — EmuContext capture must land on the *current*
# act's list instead.
_ACTIVE_OUTPUTS = None


class FakeMessage:
    """Stand-in for the bot message a view lives on (interaction.message).

    ``state_message_id`` binds this fake to the STATE message dict the
    engine rendered it as, so edits (e.g. tour ``_retire``) land on the
    exact panel message instead of "the last message".
    """

    def __init__(self, outputs, message_id=99001, state_message_id=None,
                 *, content="", author=None, channel=None, guild=None,
                 mentions=None):
        self.id = message_id
        self.state_message_id = state_message_id
        self.outputs = outputs
        self.deleted = False
        # FIX-R3-H1 (R3-01): interaction-message surface. Product
        # confirm paths run bot.get_context(interaction.message),
        # which reads content/author and Context.__init__ stores
        # message._state verbatim; a one-attribute content patch
        # progressed straight into the _state crash. Populated to
        # InboundMessage depth (below); _interaction_for passes the
        # real session/entry values, bare constructions keep safe
        # defaults (embed-only bot messages carry content="").
        self.content = content or ""
        self.clean_content = self.content
        self.author = author
        self.channel = channel
        self.guild = guild
        self.mentions = list(mentions or [])
        self._state = SimpleNamespace(
            http=SimpleNamespace(), allowed_mentions=None)
        self.attachments = []
        self.reactions = []
        from datetime import datetime, timezone

        self.created_at = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
        self.edited_at = None
        self.flags = SimpleNamespace(value=0)
        try:
            import discord

            self.type = discord.MessageType.default
        except Exception:  # pragma: no cover - discord.py yoksa
            self.type = "default"

    async def edit(self, content=None, embed=None, view=None, **kwargs):
        self.outputs.append(
            {"kind": "edit", "content": content, "embed": embed, "view": view,
             "target_message_id": self.state_message_id,
             "ephemeral": bool(kwargs.get("ephemeral"))}
        )
        return self

    async def delete(self, **kwargs):
        # FIX-R2-B4 (R2-07): the suggestion "Dene" retry deletes the
        # suggestion message (main.py try_again, catching only
        # discord.HTTPException). Record the deletion on the fake
        # itself; like InboundMessage.delete below, no output is
        # appended (the engine would render it as a spurious empty
        # bot message and the STATE row removal is engine scope).
        self.deleted = True
        return None

    # FIX-R6-HA (H2, emu layer): capture_send/make_capture_send return
    # this FakeMessage for every bot send, including channel.send calls
    # whose return value product code reacts to (giveaway start adds
    # the entry reaction before writing its record; suggest send adds
    # vote reactions). Record reactions like fixtures.FakeSentMessage
    # so discord.utils.get(..., emoji=...) finds them on read-back.
    async def add_reaction(self, emoji, **kwargs):
        for reaction in self.reactions:
            if reaction.emoji == emoji:
                reaction.count += 1
                return reaction
        reaction = SimpleNamespace(emoji=emoji, count=1, me=True)
        self.reactions.append(reaction)
        return reaction

    async def remove_reaction(self, emoji, member=None, **kwargs):
        self.reactions = [r for r in self.reactions if r.emoji != emoji]
        return None

    async def clear_reactions(self, **kwargs):
        self.reactions = []
        return None

    async def clear_reaction(self, emoji, **kwargs):
        return await self.remove_reaction(emoji)

    async def fetch_message(self, message_id, **kwargs):
        channel = self.channel
        if channel is not None and hasattr(channel, "fetch_message"):
            return await channel.fetch_message(message_id, **kwargs)
        raise LookupError(f"unknown message {message_id}")


class _Response:
    def __init__(self, interaction):
        self._interaction = interaction
        self._done = False

    def is_done(self):
        return self._done

    async def defer(self, **kwargs):
        self._done = True
        self._interaction.deferred = True
        if kwargs.get("ephemeral"):
            self._interaction._ephemeral_response = True

    async def send_message(self, content=None, embed=None, view=None, **kwargs):
        self._done = True
        return self._interaction._emit("response", content, embed, view, kwargs)

    async def send_modal(self, modal):
        self._done = True
        return self._interaction._emit("modal", None, None, None, {}, modal=modal)

    async def edit_message(self, content=None, embed=None, view=None, **kwargs):
        self._done = True
        return self._interaction._emit("edit", content, embed, view, kwargs)


class _Followup:
    def __init__(self, interaction):
        self._interaction = interaction

    async def send(self, content=None, embed=None, view=None, **kwargs):
        return self._interaction._emit("followup", content, embed, view, kwargs)

    async def edit_message(self, message_id=None, content=None, embed=None,
                           view=None, **kwargs):
        return self._interaction._emit("edit", content, embed, view, kwargs)


class FakeInteraction:
    """Minimal discord.Interaction surface used by real product callbacks."""

    def __init__(self, *, user, guild, channel, bot=None, locale=None,
                 outputs=None, data=None, message=None):
        self.user = user
        self.author = user          # evaluate_kumiho_permissions ctx dalı
        self.client = bot           # interaction dalı (isinstance atlanır)
        self.guild = guild
        self.channel = channel
        self.bot = bot
        self.locale = locale
        self.guild_locale = locale
        self.data = dict(data or {})
        self.outputs = outputs if outputs is not None else []
        global _ACTIVE_OUTPUTS
        _ACTIVE_OUTPUTS = self.outputs
        self.deferred = False
        self._ephemeral_response = False
        self.response = _Response(self)
        self.followup = _Followup(self)
        self.message = message or FakeMessage(
            self.outputs, author=user, channel=channel, guild=guild)
        self.command = None
        self.namespace = SimpleNamespace()

    def _emit(self, kind, content, embed, view, kwargs, modal=None):
        out = {
            "kind": kind,
            "content": content,
            "embed": embed,
            "embeds": kwargs.get("embeds"),
            "view": view,
            "modal": modal,
            "file": kwargs.get("file"),
            # Ephemeral responses live on their own message in Discord;
            # the engine must never let them overwrite the main panel.
            "ephemeral": bool(kwargs.get("ephemeral") or self._ephemeral_response),
            "target_message_id": getattr(
                getattr(self, "message", None), "state_message_id", None),
        }
        self.outputs.append(out)
        return SimpleNamespace(id=99002, delete=AsyncMock())

    async def edit_original_response(self, content=None, embed=None, view=None, **kwargs):
        return self._emit("edit", content, embed, view, kwargs)

    async def delete_original_response(self, **kwargs):
        return None


class _TypingCM:
    """Async context manager returned by fake ``channel.typing()``."""

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


def make_capture_send(outputs, *, sent_log=None):
    """Channel/member ``send`` replacement capturing into ``outputs``.

    Accepts the full discord.py ``Messageable.send`` kwarg surface
    (Context.send forwards tts/embeds=None/... defaults); only the
    fields the emulator renders (content/embed/embeds/view) are kept.
    Returns a FakeMessage like a real send would.
    """

    counter = [99001]

    async def _send(content=None, *args, **kwargs):
        if content is None and args:
            content = args[0]
        if sent_log is not None:
            sent_log.append(
                (((content,), kwargs) if content is not None else ((), kwargs))
            )
        outputs.append(
            {
                "kind": "send",
                "content": content,
                "embed": kwargs.get("embed"),
                "embeds": kwargs.get("embeds"),
                "view": kwargs.get("view"),
                "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
            }
        )
        # FIX-R6-HA (H2): unique ids per captured send (first stays
        # 99001) so stored message_ids (giveaway/suggest rows) do not
        # collide across sends in one act.
        message = FakeMessage(outputs, message_id=counter[0])
        counter[0] += 1
        return message

    return _send


class InboundMessage:
    """Stand-in for a real inbound discord.Message.

    Carries only what ``Bot.get_context``/``Context``/converters read:
    content, author, channel, guild and ``_state`` (Context stores it
    verbatim). ``reply``/``edit`` capture into the act outputs exactly
    like a channel send would.
    """

    _seq = 0

    def __init__(self, *, content, author, channel, guild, outputs=None,
                 reference=None, mentions=None):
        InboundMessage._seq += 1
        self.id = 88000 + InboundMessage._seq
        self.content = content
        self.author = author
        self.channel = channel
        self.guild = guild
        self.outputs = outputs if outputs is not None else []
        global _ACTIVE_OUTPUTS
        _ACTIVE_OUTPUTS = self.outputs
        self.reference = reference
        self._state = SimpleNamespace(
            http=SimpleNamespace(), allowed_mentions=None)
        self.clean_content = content
        self.mentions = list(mentions or [])
        self.attachments = []
        self.reactions = []
        # Callback/global-check'lerin okudugu standart Message alanlari.
        from datetime import datetime, timezone

        self.created_at = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
        self.edited_at = None
        self.flags = SimpleNamespace(value=0)
        try:
            import discord

            self.type = discord.MessageType.default
        except Exception:
            self.type = "default"

    @property
    def jump_url(self):
        gid = self.guild.id if self.guild is not None else 0
        cid = getattr(self.channel, "id", 0)
        return f"https://discord.invalid/channels/{gid}/{cid}/{self.id}"

    async def reply(self, content=None, *args, **kwargs):
        return await make_capture_send(self.outputs)(content, *args, **kwargs)

    async def edit(self, content=None, embed=None, view=None, **kwargs):
        self.outputs.append(
            {"kind": "edit", "content": content, "embed": embed,
             "embeds": kwargs.get("embeds"), "view": view, "modal": None}
        )
        return self

    async def delete(self, **kwargs):
        return None

    async def add_reaction(self, *args, **kwargs):
        return None

    async def remove_reaction(self, *args, **kwargs):
        return None


try:
    from discord.ext import commands as _commands_mod

    class EmuContext(_commands_mod.Context):
        """Real Context whose send/reply capture into the act outputs.

        discord.py 2.7 ``Messageable.send`` serializes through
        ``state.http.send_message`` (embed/view objects would be lost as
        payload dicts), so the emulator captures at the Context seam --
        the seam discord.py itself documents for custom context classes
        (``Bot.get_context(cls=...)``). Checks, converters, groups and
        error dispatch all stay on the real invoke path.
        """

        def _capture(self, content, kwargs):
            # FIX-R2-B4: prefer the current act's outputs (see
            # _ACTIVE_OUTPUTS) — a re-dispatched original message
            # still carries the earlier act's list.
            outputs = _ACTIVE_OUTPUTS
            if outputs is None:
                outputs = getattr(self.message, "outputs", None)
            if outputs is None:
                outputs = []
                self.message.outputs = outputs
            outputs.append(
                {
                    "kind": "send",
                    "content": content,
                    "embed": kwargs.get("embed"),
                    "embeds": kwargs.get("embeds"),
                    "view": kwargs.get("view"),
                    "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
                }
            )
            return FakeMessage(outputs)

        def _patched_channel_send(self):
            # FIX-R2-B4: the Dene retry re-dispatches the *original*
            # inbound message (whose ``outputs`` list belongs to the
            # earlier message act) via ``bot.process_commands``. When
            # the engine has patched ``channel.send`` for the current
            # act, delegate to it so the retry renders in this act;
            # otherwise fall back to the message-outputs capture.
            ch = getattr(self, "channel", None)
            if ch is not None and "send" in getattr(ch, "__dict__", {}):
                return ch.__dict__["send"]
            return None

        async def send(self, content=None, **kwargs):
            patched = self._patched_channel_send()
            if patched is not None:
                return await patched(content, **kwargs)
            return self._capture(content, kwargs)

        async def reply(self, content=None, *args, **kwargs):
            patched = self._patched_channel_send()
            if patched is not None:
                return await patched(content, *args, **kwargs)
            return self._capture(content, kwargs)

        def typing(self, *args, **kwargs):
            return _TypingCM()

        async def trigger_typing(self, *args, **kwargs):
            return None

except Exception:  # pragma: no cover - discord.py unavailable
    EmuContext = None


class FakeDMChannel:
    """Stand-in for discord.DMChannel: guild'i olmayan ozel mesaj kanali.

    Gercek DM'de ``guild is None`` ve ``type == ChannelType.private``;
    bu fake de aynisini tasir ki guild-only kontrolleri ve
    ``ctx.guild`` erisimleri gercek davranisi uretsin (kusur gizlenmez).
    """

    def __init__(self, recipient=None, channel_id="dm", name="DM — Kumiho"):
        self.id = channel_id
        self.name = name
        self.recipient = recipient
        self.guild = None
        self.topic = ""
        self.mention = name
        self.sent = []  # (args, kwargs) kaydi
        try:
            import discord

            self.type = discord.ChannelType.private
        except Exception:
            self.type = "dm"

    async def send(self, *args, **kwargs):
        self.sent.append((args, kwargs))
        return SimpleNamespace(id=770099)

    def permissions_for(self, member):
        import discord

        return discord.Permissions.all()


def capture_send(outputs):
    """ctx.send replacement appending to `outputs` (fixtures.py pattern)."""

    async def _send(content=None, **kwargs):
        outputs.append(
            {
                "kind": "send",
                "content": content,
                "embed": kwargs.get("embed"),
                "embeds": kwargs.get("embeds"),
                "view": kwargs.get("view"),
                "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
            }
        )
        return FakeMessage(outputs)

    return _send


class CaptureDest:
    """HelpCommand destination (snapshot.py `_CaptureDest` pattern)."""

    def __init__(self, outputs):
        self.outputs = outputs

    async def send(self, content=None, **kwargs):
        self.outputs.append(
            {
                "kind": "send",
                "content": content,
                "embed": kwargs.get("embed"),
                "embeds": kwargs.get("embeds"),
                "view": kwargs.get("view"),
                "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
            }
        )
        return FakeMessage(self.outputs)
