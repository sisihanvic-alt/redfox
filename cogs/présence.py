# cogs/presence.py
import discord
from discord.ext import commands, tasks
from discord.ui import View, Button
import pytz
from datetime import datetime

PRESENCE_CHANNEL_NAME = "présences"  # Nom exact du salon texte
PRESENCE_HOUR = 12  # Heure FR pour envoi quotidien

# stockage en mémoire (réinitialisé tous les jours)
presence_message_id = None
presence_data = {
    "avant21h": set(),
    "soiree": set(),
    "tardive": set(),
    "absent": set()
}


def build_presence_embed():

    def format_list(lst):
        return "\n".join(f"- {name}" for name in lst) if lst else "Aucun"

    embed = discord.Embed(
        title=f"📅 Présence du {datetime.now().strftime('%d/%m/%Y')}",
        description=
        "Veuillez indiquer votre présence en cliquant sur un bouton ci-dessous 👇",
        color=0x2ecc71)
    embed.add_field(name="🟢 Présents avant 21h",
                    value=format_list(presence_data["avant21h"]),
                    inline=False)
    embed.add_field(name="🔵 Présents la soirée (21h et +)",
                    value=format_list(presence_data["soiree"]),
                    inline=False)
    embed.add_field(name="🟣 Présence tardive (après 23h)",
                    value=format_list(presence_data["tardive"]),
                    inline=False)
    embed.add_field(name="🔴 Absents",
                    value=format_list(presence_data["absent"]),
                    inline=False)
    embed.set_footer(text="RedFox - Gestion automatique des présences 🦊")
    return embed


class PresenceButton(Button):

    def __init__(self, label, key, parent_view):
        super().__init__(label=label, style=discord.ButtonStyle.primary)
        self.key = key
        self.parent_view = parent_view

    async def callback(self, interaction: discord.Interaction):
        user_name = interaction.user.display_name

        # --- TOGGLE CORRECT ---
        if user_name in presence_data[self.key]:
            # Si déjà présent → retire
            presence_data[self.key].remove(user_name)
        else:
            # Sinon retire des autres catégories et ajoute
            for cat in presence_data:
                presence_data[cat].discard(user_name)
            presence_data[self.key].add(user_name)
        # ---------------------

        embed = build_presence_embed()
        await interaction.response.edit_message(embed=embed,
                                                view=self.parent_view)


class PresenceButtons(View):

    def __init__(self):
        super().__init__(timeout=None)
        # on passe self (la vue complète) à chaque bouton
        self.add_item(PresenceButton("🟢 Présent avant 21h", "avant21h", self))
        self.add_item(
            PresenceButton("🔵 Présent la soirée (21h et +)", "soiree", self))
        self.add_item(
            PresenceButton("🟣 Présence tardive (après 23h)", "tardive", self))
        self.add_item(PresenceButton("🔴 Absent", "absent", self))


class PresenceCog(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        # démarre la tâche de vérification d'heure
        self.check_presence_time.start()

    async def send_presence_message(self):
        global presence_message_id, presence_data
        # choisit la première guild (adaptable si tu veux préciser)
        if not self.bot.guilds:
            print("❌ Le bot n'est dans aucun serveur.")
            return
        guild = self.bot.guilds[0]

        channel = discord.utils.get(guild.text_channels,
                                    name=PRESENCE_CHANNEL_NAME)
        if not channel:
            print(f"❌ Salon #{PRESENCE_CHANNEL_NAME} introuvable.")
            return

        # supprimer ancien message si existant
        if presence_message_id:
            try:
                old = await channel.fetch_message(presence_message_id)
                await old.delete()
            except Exception:
                pass

        # réinitialiser données
        for cat in presence_data:
            presence_data[cat].clear()

        embed = build_presence_embed()
        view = PresenceButtons()
        msg = await channel.send(content="@everyone", embed=embed, view=view)
        presence_message_id = msg.id
        print(
            f"✅ Message de présence envoyé à {datetime.now().strftime('%H:%M:%S')}"
        )

    @tasks.loop(minutes=1)
    async def check_presence_time(self):
        paris = pytz.timezone("Europe/Paris")
        now = datetime.now(paris)
        if now.hour == PRESENCE_HOUR and now.minute == 0:
            await self.send_presence_message()

    # arrêter proprement la task si le cog est déchargé
    def cog_unload(self):
        self.check_presence_time.cancel()


async def setup(bot):
    await bot.add_cog(PresenceCog(bot))
