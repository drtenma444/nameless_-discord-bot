import importlib
import logging
import os

import discord
from discord import app_commands
from discord.ext import commands

from checks import owner_only

log = logging.getLogger("nameless")

MODULES = ["persona", "websearch"]   # plain files, reloaded before the cogs
SKIP = {"cogs.dev"}                  # never reload the cog that runs this command


class Dev(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="reload", description="Reload persona and cogs without restarting (owner only)."
    )
    @app_commands.describe(everything="Also reload UNO (this ends running games)")
    @owner_only()
    async def reload(self, interaction: discord.Interaction, everything: bool = False):
        await interaction.response.defer(ephemeral=True)
        lines = []

        for name in MODULES:
            try:
                importlib.reload(importlib.import_module(name))
                lines.append(f"✅ {name}")
            except Exception as e:
                log.exception("Reload of module %s failed", name)
                lines.append(f"❌ {name}: {e}")

        for ext in list(self.bot.extensions):
            if ext in SKIP or (ext == "cogs.uno" and not everything):
                continue
            try:
                await self.bot.reload_extension(ext)
                lines.append(f"✅ {ext}")
            except Exception as e:
                log.exception("Reload of %s failed", ext)
                lines.append(f"❌ {ext}: {e}")

        try:
            guild_id = os.getenv("TEST_GUILD_ID")
            if guild_id:
                guild = discord.Object(id=int(guild_id))
                self.bot.tree.copy_global_to(guild=guild)
                await self.bot.tree.sync(guild=guild)
            else:
                await self.bot.tree.sync()
            lines.append("✅ commands synced")
        except Exception as e:
            log.exception("Command sync after reload failed")
            lines.append(f"❌ command sync: {e}")

        log.info("Reload done by %s", interaction.user)
        await interaction.followup.send("\n".join(lines)[:1900], ephemeral=True)

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ):
        if isinstance(error, app_commands.CheckFailure):
            msg = "Only the bot owner can use that command."
        else:
            log.exception("Reload command error", exc_info=error)
            msg = "Something went wrong on my end."

        if interaction.response.is_done():
            await interaction.followup.send(msg, ephemeral=True)
        else:
            await interaction.response.send_message(msg, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Dev(bot))
