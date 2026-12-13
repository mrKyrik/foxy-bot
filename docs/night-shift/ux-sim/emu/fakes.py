"""Fake Discord interaction/message objects for the UX emulator.

These capture everything real view/modal callbacks emit (send_message,
send_modal, defer, followup.send, edit_original_response) into a plain
output list the engine turns into STATE messages. No network, no token.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock


class FakeMessage:
    """Stand-in for the bot message a view lives on (interaction.message)."""

    def __init__(self, outputs, message_id=99001):
        self.id = message_id
        self.outputs = outputs

    async def edit(self, content=None, embed=None, view=None, **kwargs):
        self.outputs.append(
            {"kind": "edit", "content": content, "embed": embed, "view": view}
        )
        return self


class _Response:
    def __init__(self, interaction):
        self._interaction = interaction
        self._done = False

    def is_done(self):
        return self._done

    async def defer(self, **kwargs):
        self._done = True
        self._interaction.deferred = True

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
        self.deferred = False
        self.response = _Response(self)
        self.followup = _Followup(self)
        self.message = message or FakeMessage(self.outputs)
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
        }
        self.outputs.append(out)
        return SimpleNamespace(id=99002, delete=AsyncMock())

    async def edit_original_response(self, content=None, embed=None, view=None, **kwargs):
        return self._emit("edit", content, embed, view, kwargs)

    async def delete_original_response(self, **kwargs):
        return None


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
            }
        )
        return FakeMessage(self.outputs)
