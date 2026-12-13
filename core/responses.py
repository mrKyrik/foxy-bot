from __future__ import annotations
"""
core/responses.py
-----------------
Unifies slash (interaction) and prefix (message) responses under one contract.

Rule (docs/slash-migration/PLAN.md §3.6):
  • ``defer()`` is the first line of long-running operations.
  • After defer, ``ctx.send`` is never used; use ``respond()`` or a followup.
  • ``ephemeral`` only applies to interaction responses; ignored for prefix.

Usage:
    await defer(ctx, ephemeral=True)
    await respond(ctx, embed=success("Operation Completed", "..."))
"""

import discord
from discord.ext import commands


async def respond(
    ctx: commands.Context,
    *,
    embed: discord.Embed | None = None,
    content: str | None = None,
    view: discord.ui.View | None = None,
    ephemeral: bool = False,
):
    """Send the first response/followup for interactions, a plain message for prefix.

    The returned object is an editable message (``Message`` / ``WebhookMessage`` /
    ``InteractionMessage``); game commands edit it afterwards.
    """
    if ctx.interaction is not None:
        interaction = ctx.interaction
        if interaction.response.is_done():
            return await interaction.followup.send(
                embed=embed, content=content, view=view, ephemeral=ephemeral, wait=True
            )
        await interaction.response.send_message(
            embed=embed, content=content, view=view, ephemeral=ephemeral
        )
        return await interaction.original_response()

    return await ctx.send(embed=embed, content=content, view=view)


async def defer(ctx: commands.Context, *, ephemeral: bool = False) -> bool:
    """Show "thinking..." on slash; silently pass on prefix.

    Never called twice on an already-responded/deferred interaction
    (prevents the ``InteractionResponded`` error).
    """
    if ctx.interaction is None:
        return False
    if ctx.interaction.response.is_done():
        return False
    await ctx.interaction.response.defer(ephemeral=ephemeral, thinking=True)
    return True
