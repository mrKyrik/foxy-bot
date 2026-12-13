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

# FIX-R7-H1: capture-send ids are allocated from ONE module-level
# counter, never reset per act/install. Stored ids (giveaway and
# suggestion rows keep the id returned by channel.send) must stay
# unique and fetchable in later acts; the old per-install counter
# restarted at 99001 every act, so records collided across sends.
_NEXT_CAPTURE_ID = [99001]


def _next_capture_id():
    value = _NEXT_CAPTURE_ID[0]
    _NEXT_CAPTURE_ID[0] += 1
    return value


def _register_sent(channel, message):
    """Register a captured send in ``channel._sent_messages``.

    ``fixtures.FakeChannel.fetch_message`` searches only that list,
    so a capture send that never lands there makes every later
    fetch (giveaway end/reroll/edit, suggest status) a NotFound.
    Channels without the registry (DM stand-in) get one on demand.
    """
    if channel is None:
        return
    try:
        registry = getattr(channel, "_sent_messages", None)
        if registry is None:
            registry = []
            channel._sent_messages = registry
        registry.append(message)
    except Exception:
        pass
    try:
        channel.last_message = message
    except Exception:
        pass


class FakeCaptureReaction:
    """Stand-in for ``discord.Reaction`` on a captured message.

    Product code reads entrants/voters via ``reaction.users()``
    (giveaway end/reroll filter ``not u.bot``), so the reacting
    users are recorded here, not just a count. ``users()`` is an
    async generator like discord.py's.
    """

    def __init__(self, emoji, users=(), me=True):
        self.emoji = emoji
        self._users = list(users)
        self.me = me

    @property
    def count(self):
        return len(self._users)

    async def users(self):
        for user in list(self._users):
            yield user

    def __repr__(self):  # pragma: no cover - debug yardimi
        return f"<FakeCaptureReaction {self.emoji!r} x{self.count}>"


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
        # FIX-R7-H1: a fetched capture message must read back what
        # was sent/edited (suggest card status, giveaway end embed),
        # so the payload is kept on the fake itself, like
        # fixtures.FakeSentMessage.
        self.embed = None
        self.embeds = []
        self.edits = []
        self.pinned = False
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
        # FIX-R7-H1: keep the fake's own payload in sync so a later
        # fetch_message read-back sees the edited card, and record
        # the edit like fixtures.FakeSentMessage does.
        self.edits.append((content, embed, kwargs))
        if content is not None:
            self.content = content
            self.clean_content = content
        if embed is not None:
            self.embed = embed
            self.embeds = [embed]
        if kwargs.get("embeds") is not None:
            self.embeds = list(kwargs["embeds"])
            self.embed = self.embeds[0] if self.embeds else None
        # FIX-R7-H1: route the edit output to the CURRENT act's
        # outputs (like FakeInteraction._emit) — self.outputs is
        # the send act's stale list, so a fetched message edited
        # in a later act (giveaway end, suggest status) would
        # otherwise vanish from STATE entirely.
        outputs = _ACTIVE_OUTPUTS if _ACTIVE_OUTPUTS is not None else self.outputs
        outputs.append(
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
    async def add_reaction(self, emoji, user=None, **kwargs):
        # FIX-R7-H1: record the reacting user (product adds its own
        # reaction with no user -> the bot author; the engine's
        # reaction act passes the session member) so
        # reaction.users() yields entrants/voters, de-duplicated
        # per user like real Discord.
        reactor = user
        if reactor is None:
            reactor = self.author or SimpleNamespace(
                id=0, name="Kumiho", display_name="Kumiho",
                bot=True, mention="@Kumiho")
        for reaction in self.reactions:
            if reaction.emoji == emoji:
                if not any(
                        getattr(u, "id", None) == getattr(reactor, "id", None)
                        for u in reaction._users):
                    reaction._users.append(reactor)
                return reaction
        reaction = FakeCaptureReaction(
            emoji, users=[reactor], me=user is None)
        self.reactions.append(reaction)
        return reaction

    async def remove_reaction(self, emoji, member=None, **kwargs):
        # FIX-R7-H1: with a member, drop only that user's vote;
        # without one, keep the old whole-reaction removal.
        kept = []
        for reaction in self.reactions:
            if reaction.emoji != emoji:
                kept.append(reaction)
            elif member is not None:
                reaction._users = [
                    u for u in reaction._users
                    if getattr(u, "id", None) != getattr(member, "id", None)]
                if reaction._users:
                    kept.append(reaction)
        self.reactions = kept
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
        # FIX-R7-H1: mirror FakeChannel.fetch_message's NotFound so
        # product ``except discord.NotFound`` branches behave the
        # same on messages without a fetchable channel.
        try:
            import discord

            raise discord.NotFound(
                SimpleNamespace(status=404, reason="Not Found"),
                "Unknown Message")
        except ImportError:  # pragma: no cover - discord.py yoksa
            raise LookupError(f"unknown message {message_id}") from None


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
        # FIX-R7-H1: interaction responses also draw from the single
        # capture-id counter (was a constant 99002 per emit).
        return SimpleNamespace(id=_next_capture_id(), delete=AsyncMock())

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


def make_capture_send(outputs, *, sent_log=None, channel=None, author=None,
                      guild=None):
    """Channel/member ``send`` replacement capturing into ``outputs``.

    Accepts the full discord.py ``Messageable.send`` kwarg surface
    (Context.send forwards tts/embeds=None/... defaults); only the
    fields the emulator renders (content/embed/embeds/view) are kept.
    Returns a FakeMessage like a real send would.

    FIX-R7-H1: the returned message is registered in the bound
    channel's ``_sent_messages`` (when one is given) with an id from
    the single module-level counter, so later acts can fetch it by
    the stored id and edits/reactions land on that same object.
    The output row carries ``sent_message``/``message_id`` so the
    engine can bind the fake to its STATE message at render time.
    """

    async def _send(content=None, *args, **kwargs):
        if content is None and args:
            content = args[0]
        if sent_log is not None:
            sent_log.append(
                (((content,), kwargs) if content is not None else ((), kwargs))
            )
        resolved_guild = guild or getattr(channel, "guild", None)
        resolved_author = author or getattr(resolved_guild, "me", None)
        message = FakeMessage(
            outputs, message_id=_next_capture_id(),
            content=content or "", author=resolved_author,
            channel=channel, guild=resolved_guild)
        message.embed = kwargs.get("embed")
        message.embeds = list(
            kwargs.get("embeds")
            or ([message.embed] if message.embed is not None else []))
        outputs.append(
            {
                "kind": "send",
                "content": content,
                "embed": kwargs.get("embed"),
                "embeds": kwargs.get("embeds"),
                "view": kwargs.get("view"),
                "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
                "message_id": message.id,
                "sent_message": message,
            }
        )
        _register_sent(channel, message)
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
        # FIX-R7-H1: a reply is a channel send — register it there
        # so it is fetchable by its allocated id like any other.
        return await make_capture_send(
            self.outputs, channel=self.channel,
            author=getattr(self.guild, "me", None))(content, *args, **kwargs)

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
            # FIX-R7-H1: ctx.send lands on the context channel like
            # a real send — allocate from the single counter and
            # register there so the returned message is fetchable
            # and bindable to its STATE row at render time.
            channel = getattr(self, "channel", None)
            guild = getattr(self, "guild", None)
            message = FakeMessage(
                outputs, message_id=_next_capture_id(),
                content=content or "",
                author=getattr(guild, "me", None),
                channel=channel, guild=guild)
            message.embed = kwargs.get("embed")
            message.embeds = list(
                kwargs.get("embeds")
                or ([message.embed] if message.embed is not None else []))
            outputs.append(
                {
                    "kind": "send",
                    "content": content,
                    "embed": kwargs.get("embed"),
                    "embeds": kwargs.get("embeds"),
                    "view": kwargs.get("view"),
                    "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
                "message_id": message.id,
                "sent_message": message,
                }
            )
            _register_sent(channel, message)
            return message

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
        # FIX-R7-H1: same fetch registry as FakeChannel so DM sends
        # captured through _install_capture stay fetchable.
        self._sent_messages = []
        try:
            import discord

            self.type = discord.ChannelType.private
        except Exception:
            self.type = "dm"

    async def send(self, *args, **kwargs):
        self.sent.append((args, kwargs))
        # FIX-R7-H1: return a real captured FakeMessage (unique id,
        # registered fetchable) instead of a constant-id namespace.
        content = kwargs.get("content") or (
            args[0] if args and isinstance(args[0], str) else "")
        message = FakeMessage(
            [], message_id=_next_capture_id(), content=content,
            author=None, channel=self, guild=None)
        message.embed = kwargs.get("embed")
        message.embeds = list(
            kwargs.get("embeds")
            or ([message.embed] if message.embed is not None else []))
        _register_sent(self, message)
        return message

    async def fetch_message(self, message_id, **kwargs):
        try:
            wanted = int(message_id)
        except (TypeError, ValueError):
            wanted = message_id
        for message in getattr(self, "_sent_messages", []):
            if message.id == wanted and not message.deleted:
                return message
        try:
            import discord

            raise discord.NotFound(
                SimpleNamespace(status=404, reason="Not Found"),
                "Unknown Message")
        except ImportError:  # pragma: no cover - discord.py yoksa
            raise LookupError(f"unknown message {message_id}") from None

    def permissions_for(self, member):
        import discord

        return discord.Permissions.all()


def capture_send(outputs, *, channel=None, author=None, guild=None):
    """ctx.send replacement appending to `outputs` (fixtures.py pattern).

    FIX-R7-H1: allocates from the single capture-id counter and,
    when a channel is bound, registers fetchable there (mirrors
    make_capture_send).
    """

    async def _send(content=None, **kwargs):
        resolved_guild = guild or getattr(channel, "guild", None)
        message = FakeMessage(
            outputs, message_id=_next_capture_id(),
            content=content or "",
            author=author or getattr(resolved_guild, "me", None),
            channel=channel, guild=resolved_guild)
        message.embed = kwargs.get("embed")
        message.embeds = list(
            kwargs.get("embeds")
            or ([message.embed] if message.embed is not None else []))
        outputs.append(
            {
                "kind": "send",
                "content": content,
                "embed": kwargs.get("embed"),
                "embeds": kwargs.get("embeds"),
                "view": kwargs.get("view"),
                "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
                "message_id": message.id,
                "sent_message": message,
            }
        )
        _register_sent(channel, message)
        return message

    return _send


class CaptureDest:
    """HelpCommand destination (snapshot.py `_CaptureDest` pattern)."""

    def __init__(self, outputs):
        self.outputs = outputs

    async def send(self, content=None, **kwargs):
        # FIX-R7-H1: unique id from the single counter (was the
        # FakeMessage default 99001 on every help send).
        message = FakeMessage(
            self.outputs, message_id=_next_capture_id(),
            content=content or "")
        message.embed = kwargs.get("embed")
        message.embeds = list(
            kwargs.get("embeds")
            or ([message.embed] if message.embed is not None else []))
        self.outputs.append(
            {
                "kind": "send",
                "content": content,
                "embed": kwargs.get("embed"),
                "embeds": kwargs.get("embeds"),
                "view": kwargs.get("view"),
                "modal": kwargs.get("modal"),
                "file": kwargs.get("file"),
                "message_id": message.id,
                "sent_message": message,
            }
        )
        return message
