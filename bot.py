# --- KEEP ALIVE (permet d'afficher la page dans le Preview Replit) ---
from flask import Flask
import threading
import os

app = Flask(__name__)


@app.route('/')
def home():
    return "🔥 Bot Redfox is alive and running smoothly!"


def run():
    app.run(host="0.0.0.0", port=8080, debug=False)


def keep_alive():
    # Démarre Flask dans un thread pour ne pas bloquer Discord
    thread = threading.Thread(target=run)
    thread.daemon = True
    thread.start()
    print("✅ Flask lancé sur le port 8080 (visible dans Preview)")


# ⚡ Ajout magique : Replit détecte maintenant le port pour Preview
os.environ["REPLIT_SERVER_PORT"] = "8080"

# Lance le serveur Flask au démarrage
keep_alive()

# bot.py (complet — achat / vente / don / historique / reset y|n / salon trésorerie)
import discord
from discord.ext import commands
from datetime import datetime
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import asyncio

# ---------------- CONFIG ----------------
import os
import json

TOKEN = os.environ.get("discord_token")  # <-- remplace par ton token
SHEET_NAME = "Trésorerie Redfox"  # <-- nom exact du Google Sheet
CREDENTIALS_FILE = "credentials.json"  # <-- ton fichier de service account
TRESORERIE_BASE = 200000  # réserve qui ne bouge pas

# If GOOGLE_CREDENTIALS_JSON env var is provided, write it to credentials.json
creds_env = os.environ.get("GOOGLE_CREDENTIALS_JSON")
if creds_env:
    try:
        # If it's a JSON string, ensure it's valid and write it
        parsed = json.loads(creds_env)
        with open(CREDENTIALS_FILE, "w", encoding="utf-8") as f:
            json.dump(parsed, f)
        print("✅ Wrote credentials.json from GOOGLE_CREDENTIALS_JSON environment variable")
    except Exception as e:
        # If not valid JSON, try writing raw (some UIs preserve newlines)
        try:
            with open(CREDENTIALS_FILE, "w", encoding="utf-8") as f:
                f.write(creds_env)
            print("✅ Wrote credentials.json from GOOGLE_CREDENTIALS_JSON environment variable (raw)")
        except Exception as e2:
            print("❌ Failed to write credentials.json from GOOGLE_CREDENTIALS_JSON:", e, e2)

# IDs salons Discord (remplace par tes IDs réels)
ID_TRESORERIE_ACTUELLE = 1434502355323326544  # salon qui affiche la trésorerie
ID_TRESORERIE_LOG = 1434520957585985709  # salon où le bot poste le détail des transactions

# ---------------- SETUP BOT ----------------
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='/', intents=intents)

# ---------------- GOOGLE SHEETS ----------------
scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]
creds = ServiceAccountCredentials.from_json_keyfile_name(
    CREDENTIALS_FILE, scope)
client = gspread.authorize(creds)

sheet = client.open(SHEET_NAME)
sheet_tresorerie = sheet.worksheet("Trésorerie")
sheet_ventes = sheet.worksheet("Ventes")
sheet_historique = sheet.worksheet("Historique")

# ---------------- DONNÉES EN MÉMOIRE ----------------
tresorerie_cell = sheet_tresorerie.acell("B1").value
tresorerie = int(tresorerie_cell) if tresorerie_cell and tresorerie_cell.strip(
) != "" else TRESORERIE_BASE

feuille_2 = {}
historique_transactions = []

reset_pending = False
dernier_message_tresorerie = None

# ---------------- PRIX UNITAIRES ----------------
PRIX_UNITAIRES = {
    "pot nebula": 1850,
    "kit de crochetage": 1200,
    "clé atm": 2100,
    "clé go fast": 2800,
    "pot violette": 2900
}


# ---------------- UTILITAIRES SHEETS ----------------
def ensure_headers():
    """S'assure que les feuilles ont bien des en-têtes (utile après un clear)."""
    try:
        if not sheet_ventes.row_values(1):
            sheet_ventes.append_row(["Joueur", "Total ajouté"])
    except Exception:
        pass
    try:
        if not sheet_historique.row_values(1):
            sheet_historique.append_row([
                "Date", "Joueur", "Type", "Objet", "Quantité", "Montant",
                "Trésorerie restante"
            ])
    except Exception:
        pass


ensure_headers()


def update_tresorerie_sheet():
    """Met à jour B1 (total), B2 (base) et B3 (budget dépenses)."""
    sheet_tresorerie.update(values=[[tresorerie]], range_name="B1")
    sheet_tresorerie.update(values=[[TRESORERIE_BASE]], range_name="B2")
    sheet_tresorerie.update(values=[[tresorerie - TRESORERIE_BASE]],
                            range_name="B3")


def update_vente_joueur_sheet(joueur, montant):
    """Ajoute montant au total du joueur dans la feuille Ventes (ou crée la ligne)."""
    try:
        cell = sheet_ventes.find(joueur)
    except Exception:
        cell = None

    if cell:
        try:
            current = sheet_ventes.cell(cell.row, 2).value
            total = int(
                current) if current and str(current).strip() != "" else 0
        except Exception:
            total = 0
        sheet_ventes.update_cell(cell.row, 2, total + montant)
    else:
        sheet_ventes.append_row([joueur, montant])


def add_historique_sheet(date, joueur, type_tx, objet, quantite, montant,
                         treso_rest):
    qte = quantite if quantite is not None else ""
    sheet_historique.append_row(
        [date, joueur, type_tx, objet, qte, montant, treso_rest])


# ---------------- SALON TRESORERIE ----------------nasync def update_salon_tresorerie():
    global dernier_message_tresorerie
    salon = bot.get_channel(ID_TRESORERIE_ACTUELLE)
    if salon is None:
        return
    texte = (f"💰 **Trésorerie totale : {tresorerie}€**\n"
             f"📝 **Budget actuel : {tresorerie - TRESORERIE_BASE}€**\n\n"
             f"Dernière MAJ : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    try:
        if dernier_message_tresorerie:
            await dernier_message_tresorerie.delete()
            await asyncio.sleep(0.2)
    except Exception:
        pass
    try:
        dernier_message_tresorerie = await salon.send(texte)
    except Exception:
        dernier_message_tresorerie = None


# ---------------- COMMANDES ----------------
async def delete_user_message(ctx):
    try:
        await ctx.message.delete()
    except Exception:
        pass


@bot.command()
async def achat(ctx, *, args):
    await delete_user_message(ctx)
    global tresorerie
    try:
        parts = args.rsplit(" ", 1)
        nom_objet = parts[0].lower().strip()
        quantite = int(parts[1])
    except Exception:
        await ctx.send(
            "❌ Format invalide. Utilise : /achat <nom objet> <quantité>")
        return

    if nom_objet not in PRIX_UNITAIRES:
        await ctx.send(f"❌ Objet inconnu : {nom_objet}")
        return

    prix_total = PRIX_UNITAIRES[nom_objet] * quantite
    if tresorerie - prix_total < TRESORERIE_BASE:
        await ctx.send(
            f"❌ Achat impossible : budget dépenses insuffisant (il resterait {tresorerie - prix_total - TRESORERIE_BASE}€).")
        return

    tresorerie -= prix_total

    historique_transactions.append({
        "date":
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "joueur":
        ctx.author.display_name,
        "type":
        "achat",
        "objet":
        nom_objet,
        "quantite":
        quantite,
        "montant":
        prix_total,
        "treso_rest":
        tresorerie - TRESORERIE_BASE
    })

    update_tresorerie_sheet()
    add_historique_sheet(datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                         ctx.author.display_name, "achat", nom_objet, quantite,
                         prix_total, tresorerie - TRESORERIE_BASE)
    await update_salon_tresorerie()

    salon_log = bot.get_channel(ID_TRESORERIE_LOG)
    msg = f"🛒 *{ctx.author.display_name}* a acheté {quantite} × {nom_objet} pour {prix_total}€.\n💵 Budget dispo : {tresorerie - TRESORERIE_BASE}€"
    if salon_log:
        await salon_log.send(msg)
    await ctx.send(msg)


@bot.command()
async def vente(ctx, *, args):
    await delete_user_message(ctx)
    global tresorerie
    try:
        parts = args.rsplit(" ", 1)
        nom_objet = parts[0].strip()
        montant = int(parts[1])
    except Exception:
        await ctx.send(
            "❌ Format invalide. Utilise : /vente <nom objet> <montant>")
        return

    tresorerie += montant
    historique_transactions.append({
        "date":
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "joueur":
        ctx.author.display_name,
        "type":
        "vente",
        "objet":
        nom_objet,
        "quantite":
        None,
        "montant":
        montant,
        "treso_rest":
        tresorerie - TRESORERIE_BASE
    })

    update_tresorerie_sheet()
    add_historique_sheet(datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                         ctx.author.display_name, "vente", nom_objet, None,
                         montant, tresorerie - TRESORERIE_BASE)
    await update_vente_joueur_sheet(ctx.author.display_name, montant)
    await update_salon_tresorerie()

    salon_log = bot.get_channel(ID_TRESORERIE_LOG)
    msg = f"💰 *{ctx.author.display_name}* a vendu {nom_objet} pour {montant}€.\n💵 Budget dispo : {tresorerie - TRESORERIE_BASE}€"
    if salon_log:
        await salon_log.send(msg)
    await ctx.send(msg)


@bot.command()
async def don(ctx, montant: int):
    await delete_user_message(ctx)
    global tresorerie
    tresorerie += montant

    historique_transactions.append({
        "date":
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "joueur":
        ctx.author.display_name,
        "type":
        "don",
        "objet":
        "don au groupe",
        "quantite":
        None,
        "montant":
        montant,
        "treso_rest":
        tresorerie - TRESORERIE_BASE
    })

    update_tresorerie_sheet()
    add_historique_sheet(datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                         ctx.author.display_name, "don", "don au groupe", None,
                         montant, tresorerie - TRESORERIE_BASE)
    update_vente_joueur_sheet(ctx.author.display_name, montant)
    await update_salon_tresorerie()

    salon_log = bot.get_channel(ID_TRESORERIE_LOG)
    msg = f"🎁 *{ctx.author.display_name}* a fait un don de {montant}€.\n💵 Budget dispo : {tresorerie - TRESORERIE_BASE}€"
    if salon_log:
        await salon_log.send(msg)
    await ctx.send(msg)


@bot.command()
async def tresorerie_info(ctx):
    await delete_user_message(ctx)
    await ctx.send(
        f"💰 Trésorerie totale : {tresorerie}€ (Réserve : {TRESORERIE_BASE}€, Budget dispo : {tresorerie - TRESORERIE_BASE}€)"
    )


@bot.command()
async def feuille2(ctx):
    await delete_user_message(ctx)
    if not feuille_2:
        await ctx.send("Aucune donnée de ventes/dons par joueur en mémoire.")
        return
    msg = "📋 **Ventes / Dons par joueur (en mémoire)**\n"
    for j, total in feuille_2.items():
        msg += f"{j} : {total}€\n"
    await ctx.send(msg)


@bot.command()
async def historique(ctx, limit: int = 20):
    await delete_user_message(ctx)
    if not historique_transactions:
        await ctx.send("Aucune transaction enregistrée en mémoire.")
        return
    msg = "📋 **Historique (dernières)**\n"
    for t in historique_transactions[-limit:]:
        q = t['quantite'] if t['quantite'] is not None else "-"
        msg += f"{t['date']} - {t['joueur']} - {t['type']} - {t['objet']} - Q: {q} - {t['montant']}€ - Tres: {t['treso_rest']}€\n"
    await ctx.send(msg)


@bot.command()
async def presence(ctx):
    """Envoie le message de présence immédiatement"""
    cog = bot.get_cog("PresenceCog")  # Récupère le cog déjà chargé
    if not cog:
        await ctx.send("❌ Le cog de présence n'est pas chargé.")
        return

    await cog.send_presence_message()
    await ctx.send("✅ Message de présence envoyé !")

# (rest of file omitted for brevity in this query)

# ---------------- START ----------------
@bot.event
async def on_ready():
    print(f"✅ RedFox connecté en tant que {bot.user}")
    await bot.tree.sync()
    await update_salon_tresorerie()
    import os
    for filename in os.listdir("./cogs"):
        if filename.endswith(".py"):
            try:
                await bot.load_extension(f"cogs.{filename[:-3]}")
                print(f"✅ Cog chargé : {filename}")
            except Exception as e:
                print(f"❌ Erreur lors du chargement de {filename}: {e}")
    cog = bot.get_cog("PresenceCog")
    if cog:
        try:
            await cog.send_presence_message()
            print("✅ Message de présence envoyé au démarrage")
        except Exception as e:
            print(f"❌ Impossible d'envoyer le message de présence : {e}")


# ---------------- LANCEMENT BOT ----------------
if __name__ == "__main__":
    import os
    TOKEN = os.environ.get("discord_token")
    if TOKEN:
        bot.run(TOKEN)
    else:
        print(
            "❌ Erreur : discord_token non trouvé dans les variables d'environnement"
        )