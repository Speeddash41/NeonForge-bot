# bot.py
# Versão: Completa (A) — IA dinâmica, criação automática, anti-raid, tickets, painel, persistência e controle.
# Requisitos: python, discord.py 2.3+, python-dotenv
# Instalar no Termux:
# pkg update -y
# pkg upgrade -y
# pkg install python -y
# pip install discord.py python-dotenv

import os
import sys
import re
import time
import json
import asyncio
from dotenv import load_dotenv
import discord
from discord import app_commands
from discord.ext import commands

# -------------------------
# CARREGAR TOKEN E ARQUIVOS
# -------------------------
load_dotenv()
TOKEN = os.getenv("TOKEN")  # não inclua token no arquivo se vazou

DATA_FILE = "data.json"

def load_data():
    global MODE_PERMISSIONS
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({"mode_permissions": {}}, f)
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
    except Exception:
        data = {"mode_permissions": {}}
    # convert lists to sets
    MODE_PERMISSIONS = {k: set(v) for k, v in data.get("mode_permissions", {}).items()}

def save_data():
    data = {"mode_permissions": {k: list(v) for k, v in MODE_PERMISSIONS.items()}}
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass

# -------------------------
# CONFIGURAÇÕES GERAIS
# -------------------------
BOT_TAG = "[BOT]"                # prefixo para identificar itens criados pelo bot
ANTI_RAID_CHANNEL = "🔒・anti-raid"
TICKETS_CATEGORY = "🎫・Tickets"

JOIN_LIMIT = 6
JOIN_WINDOW = 8
CHANNEL_CREATE_LIMIT = 8
CHANNEL_CREATE_WINDOW = 10

# -------------------------
# INTENTS (habilite no portal)
# -------------------------
intents = discord.Intents.default()
intents.guilds = True
intents.members = True           # privileged
intents.messages = True
intents.message_content = True   # privileged

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# -------------------------
# ESTADOS
# -------------------------
JOIN_TRACK = {}            # guild_id -> [timestamps]
CHANNEL_CREATE_TRACK = {}  # guild_id -> [timestamps]
MODE_PERMISSIONS = {}      # mode_key -> set(user_id)
load_data()

# -------------------------
# PRESETS EXEMPLO (IA usa gerador dinâmico além desses)
# -------------------------
PRESETS = {
    "minecraft": {
        "emoji": "⛏️",
        "categories": [
            (f"{BOT_TAG} Informações", ["📜│regras", "📢│anúncios", "🕹️│ip-do-servidor"]),
            (f"{BOT_TAG} Comunidade", ["💭│chat-geral", "📸│screenshots"]),
            (f"{BOT_TAG} Servidor", ["📊│status", "📝│suporte"])
        ],
        "roles": ["⛏️ Minerador", "🛡️ Guardião", "🐉 VIP"]
    },
    "comunidade": {
        "emoji": "🌍",
        "categories": [
            (f"{BOT_TAG} Bem-vindo", ["👋│boas-vindas", "📜│regras"]),
            (f"{BOT_TAG} Geral", ["💬│bate-papo", "😂│memes"]),
            (f"{BOT_TAG} Staff", ["🛡️│moderação", "📝│notas"])
        ],
        "roles": ["🔴 Membro", "🟡 Moderador", "🔵 Admin"]
    },
    "anime": {
        "emoji": "✨",
        "categories": [
            (f"{BOT_TAG} Geral", ["💬│chat-otaku", "📸│fanarts"]),
            (f"{BOT_TAG} Multimídia", ["📼│episodios", "📝│reviews"])
        ],
        "roles": ["🌸 Otaku", "🔥 Protagonista"]
    },
    "tecnologia": {
        "emoji": "💻",
        "categories": [
            (f"{BOT_TAG} Programação", ["🐍│python", "🟨│javascript", "☕│java"]),
            (f"{BOT_TAG} Hardware", ["💻│pcs", "🎮│perifericos"])
        ],
        "roles": ["🟦 Programador", "🟩 Hacker Ético"]
    }
}

# -------------------------
# HELPERS
# -------------------------
def is_admin(obj) -> bool:
    """Recebe Interaction ou Member"""
    try:
        if isinstance(obj, discord.Interaction):
            return obj.user.guild_permissions.administrator
        elif isinstance(obj, discord.Member):
            return obj.guild_permissions.administrator
    except Exception:
        return False
    return False

def _normalize_text(s: str) -> str:
    return s.strip().lower()

def detect_theme_from_text(text: str):
    """
    Detecta tema via palavras-chave; retorna (theme_key, cfg).
    Se não for preset conhecido, gera config dinâmica leve.
    """
    t = _normalize_text(text)
    # check presets
    for key in PRESETS.keys():
        if key in t:
            return key, PRESETS[key]
    # heuristics
    words = re.findall(r"[a-zA-ZÀ-ú0-9]+", t)
    if any(w in words for w in ["minecraft","pvp","survival"]):
        return "minecraft", PRESETS["minecraft"]
    if any(w in words for w in ["anime","manga","otaku"]):
        return "anime", PRESETS["anime"]
    if any(w in words for w in ["tech","tecnologia","dev","programa","programação"]):
        return "tecnologia", PRESETS["tecnologia"]
    if any(w in words for w in ["comunidade","social","community"]):
        return "comunidade", PRESETS["comunidade"]
    if any(w in words for w in ["fivem","rp","roleplay","gta"]):
        cfg = {
            "emoji": "🚓",
            "categories": [
                (f"{BOT_TAG} Polícia", ["📋│documentos", "🚔│rondas"]),
                (f"{BOT_TAG} Cidade", ["🏙️│roleplay", "🏪│comércio"])
            ],
            "roles": ["🔵 Polícia", "🟡 Civil"]
        }
        return "fivem", cfg
    # dynamic fallback
    emoji = "▫️"
    if any(w in words for w in ["dark","noite","preto","negro"]):
        emoji = "🌑"
    elif any(w in words for w in ["cute","kawaii","rosa","pink"]):
        emoji = "🌸"
    label = next((w for w in reversed(words) if len(w) > 3), "personalizado")
    cfg = {
        "emoji": emoji,
        "categories": [
            (f"{BOT_TAG} {label.capitalize()} Geral", [f"💬│chat-{label}", "📢│avisos"]),
            (f"{BOT_TAG} {label.capitalize()} Extras", ["📸│midias", "🔧│configs"])
        ],
        "roles": [f"{emoji} Membro", f"{emoji} Staff"]
    }
    return label, cfg

async def ensure_anti_raid_channel(guild: discord.Guild):
    """Cria canal oculto de anti-raid visível somente a administradores e ao bot."""
    ch = discord.utils.get(guild.text_channels, name=ANTI_RAID_CHANNEL)
    if ch:
        return ch
    try:
        ch = await guild.create_text_channel(ANTI_RAID_CHANNEL)
    except Exception:
        return None
    try:
        # hide from @everyone
        await ch.set_permissions(guild.default_role, view_channel=False, send_messages=False)
    except Exception:
        pass
    # allow admin roles (roles com permissão admin)
    for role in guild.roles:
        try:
            if role.permissions.administrator:
                try:
                    await ch.set_permissions(role, view_channel=True, send_messages=False)
                except Exception:
                    pass
        except Exception:
            pass
    # allow bot
    try:
        bot_member = guild.me
        if bot_member:
            await ch.set_permissions(bot_member, view_channel=True, send_messages=True)
    except Exception:
        pass
    return ch

async def safe_delete_bot_tagged(guild: discord.Guild):
    """Remove somente itens marcados pelo BOT_TAG (modo seguro)."""
    # channels
    for ch in list(guild.text_channels):
        try:
            if BOT_TAG.lower() in ch.name.lower() or ch.name.lower().startswith(BOT_TAG.lower()):
                await ch.delete()
        except Exception:
            pass
    # categories
    for cat in list(guild.categories):
        try:
            if BOT_TAG in cat.name or cat.name.startswith(BOT_TAG):
                await cat.delete()
        except Exception:
            pass
    # roles heuristic
    for role in list(guild.roles):
        try:
            if role.is_default() or role.managed:
                continue
            if role.name.startswith(BOT_TAG) or role.name[0] in "⛏️🚓✨💻🌍🎲⚔️📚🎭▫️":
                bot_member = guild.me
                if bot_member and role.position >= bot_member.top_role.position:
                    continue
                await role.delete()
        except Exception:
            pass

# -------------------------
# ANTI-RAID EVENTS
# -------------------------
@bot.event
async def on_member_join(member: discord.Member):
    gid = member.guild.id
    now = time.time()
    JOIN_TRACK.setdefault(gid, [])
    JOIN_TRACK[gid].append(now)
    JOIN_TRACK[gid] = [t for t in JOIN_TRACK[gid] if now - t <= JOIN_WINDOW]
    ch = await ensure_anti_raid_channel(member.guild)
    if ch and len(JOIN_TRACK[gid]) >= JOIN_LIMIT:
        try:
            await member.guild.edit(verification_level=discord.VerificationLevel.high)
            await ch.send(f"[ANTI-RAID] Alta taxa de joins detectada ({len(JOIN_TRACK[gid])} em {JOIN_WINDOW}s). Verificação elevada.")
        except Exception:
            try:
                await ch.send("[ANTI-RAID] Possível raid detectado; falha ao aplicar verificação.")
            except Exception:
                pass

@bot.event
async def on_guild_channel_create(channel):
    guild = channel.guild
    gid = guild.id
    now = time.time()
    CHANNEL_CREATE_TRACK.setdefault(gid, [])
    CHANNEL_CREATE_TRACK[gid].append(now)
    CHANNEL_CREATE_TRACK[gid] = [t for t in CHANNEL_CREATE_TRACK[gid] if now - t <= CHANNEL_CREATE_WINDOW]
    ch = await ensure_anti_raid_channel(guild)
    if ch and len(CHANNEL_CREATE_TRACK[gid]) >= CHANNEL_CREATE_LIMIT:
        try:
            everyone = discord.utils.get(guild.roles, name="@everyone")
            if everyone:
                await everyone.edit(permissions=discord.Permissions(view_channel=True, send_messages=False, manage_channels=False))
            await ch.send("[ANTI-RAID] Muitas criações de canais detectadas. Restrições aplicadas.")
        except Exception:
            try:
                await ch.send("[ANTI-RAID] Tentativa de aplicar restrições falhou.")
            except Exception:
                pass

@bot.event
async def on_message(message: discord.Message):
    if not message.guild or message.author.bot:
        return
    text = message.content.lower()
    if "discord.gg/" in text or "discord.com/invite/" in text:
        try:
            await message.delete()
            ch = await ensure_anti_raid_channel(message.guild)
            if ch:
                await ch.send(f"[ANTI-INVITE] Mensagem de {message.author} removida por conter convite.")
        except Exception:
            pass
    await bot.process_commands(message)

# -------------------------
# TICKETS (completo)
# -------------------------
class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Abrir Ticket", style=discord.ButtonStyle.primary, custom_id="open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        cat_name = TICKETS_CATEGORY
        cat = discord.utils.get(guild.categories, name=cat_name)
        if cat is None:
            try:
                cat = await guild.create_category(cat_name)
            except Exception:
                await interaction.response.send_message("Erro ao criar categoria de tickets.", ephemeral=True)
                return
        base = f"ticket-{interaction.user.name}".lower().replace(" ", "-")
        name = base
        i = 0
        while discord.utils.get(guild.text_channels, name=name):
            i += 1
            name = f"{base}-{i}"
        try:
            ch = await guild.create_text_channel(name, category=cat, topic=f"Ticket de {interaction.user} ({interaction.user.id})")
            await ch.set_permissions(guild.default_role, view_channel=False)
            await ch.set_permissions(interaction.user, view_channel=True, send_messages=True)
            # allow admins to view (roles with admin perms)
            for role in guild.roles:
                try:
                    if role.permissions.administrator:
                        await ch.set_permissions(role, view_channel=True, send_messages=True)
                except Exception:
                    pass
            await ch.send(embed=discord.Embed(
                title="Ticket aberto",
                description=f"Olá {interaction.user.mention}, descreva seu problema. Staff será notificado.",
                color=0x2F3136
            ))
            await interaction.response.send_message(f"Ticket criado: {ch.mention}", ephemeral=True)
        except Exception:
            await interaction.response.send_message("Falha ao criar ticket.", ephemeral=True)

# -------------------------
# PANEL (preview/create/ticket)
# -------------------------
class PanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Preview Tema", style=discord.ButtonStyle.secondary, custom_id="panel_preview")
    async def preview(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Use `/preview pedido:<texto>` ou `/ia pedido:<texto> preview:true`.", ephemeral=True)

    @discord.ui.button(label="Criar (IA)", style=discord.ButtonStyle.green, custom_id="panel_create")
    async def create(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Use `/ia pedido:<texto> confirm_destructive:false` para criar (safe) ou `confirm_destructive:true` para solicitar destrutivo (admins confirmam).", ephemeral=True)

    @discord.ui.button(label="Abrir Ticket", style=discord.ButtonStyle.primary, custom_id="panel_ticket")
    async def ticket_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Abrir ticket:", view=TicketView(), ephemeral=True)

# -------------------------
# Confirm view for destructive actions
# -------------------------
class ConfirmDestructiveView(discord.ui.View):
    def __init__(self, guild: discord.Guild, theme_key: str, cfg: dict, requester_id: int):
        super().__init__(timeout=300)  # 5 minutes
        self.guild = guild
        self.theme_key = theme_key
        self.cfg = cfg
        self.requester_id = requester_id
        self.result = None

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

    @discord.ui.button(label="Confirmar (Admins)", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_admin(interaction):
            return await interaction.response.send_message("Apenas administradores podem confirmar.", ephemeral=True)
        await interaction.response.send_message("Confirmado — ação destrutiva autorizada.", ephemeral=True)
        self.result = True
        self.stop()

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.requester_id and not is_admin(interaction):
            return await interaction.response.send_message("Somente o solicitante ou um admin pode cancelar.", ephemeral=True)
        await interaction.response.send_message("Operação cancelada.", ephemeral=True)
        self.result = False
        self.stop()

# -------------------------
# IA ACTION (principal)
# -------------------------
@tree.command(name="ia", description="IA dinâmica: descreva um servidor e o bot criará automaticamente.")
@app_commands.describe(
    pedido="Descrição do servidor (ex: 'crie um servidor comunidade kawaii')",
    preview="Se true, só mostra a pré-visualização",
    confirm_destructive="Se true, solicitará confirmação admin antes de destruir o servidor"
)
async def ia(interaction: discord.Interaction, pedido: str, preview: bool = False, confirm_destructive: bool = False):
    await interaction.response.defer(thinking=True)
    guild = interaction.guild
    user = interaction.user

    theme_key, cfg = detect_theme_from_text(pedido)

    # montar preview textual
    preview_text = f"**Pedido:** {pedido}\n**Tema detectado:** {theme_key}\n\n**Cargos sugeridos:**\n"
    preview_text += ", ".join(cfg.get("roles", [])) if cfg.get("roles") else "Nenhum"
    preview_text += "\n\n**Categorias e canais sugeridos:**\n"
    for cat, chans in cfg.get("categories", []):
        preview_text += f"- {cat}\n"
        for c in chans:
            preview_text += f"    • {c}\n"

    if preview:
        await interaction.followup.send(preview_text, ephemeral=True)
        return

    # permission check: admin or permitido
    if not is_admin(interaction):
        allowed = False
        if theme_key in MODE_PERMISSIONS and user.id in MODE_PERMISSIONS[theme_key]:
            allowed = True
        if not allowed:
            return await interaction.followup.send("Você não tem permissão. Peça um administrador para autorizar com `/permitir`.", ephemeral=True)

    # se destrutivo solicitado -> precisa confirmação admin via botão (ConfirmDestructiveView)
    destructive = False
    if confirm_destructive:
        view = ConfirmDestructiveView(guild, theme_key, cfg, requester_id=user.id)
        notice = f"{user.mention} solicitou criação destrutiva para tema **{theme_key}**. Administradores: confirme para prosseguir."
        await interaction.followup.send(notice, view=view, ephemeral=False)
        await view.wait()
        if not view.result:
            return await interaction.followup.send("Operação destrutiva não confirmada. Nenhuma alteração realizada.", ephemeral=True)
        destructive = True

    # criação propriamente dita
    try:
        if destructive:
            # apagar tudo (canais e cargos) exceto @everyone e managed, e sem deletar cargos acima do bot
            for ch in list(guild.channels):
                try:
                    await ch.delete()
                except Exception:
                    pass
            for role in list(guild.roles):
                try:
                    if role.is_default() or role.managed:
                        continue
                    bot_member = guild.me
                    if bot_member and role.position >= bot_member.top_role.position:
                        continue
                    await role.delete()
                except Exception:
                    pass
        else:
            # limpeza segura só de itens marcados com BOT_TAG ou heurística
            await safe_delete_bot_tagged(guild)

        # criar cargos
        for rname in cfg.get("roles", []):
            try:
                await guild.create_role(name=rname)
            except Exception:
                pass

        # criar categorias e canais
        for cat_name, channels in cfg.get("categories", []):
            try:
                category = await guild.create_category(cat_name)
                for ch_name in channels:
                    try:
                        await guild.create_text_channel(ch_name, category=category)
                    except Exception:
                        pass
            except Exception:
                pass

        # criar canal anti-raid oculto (se não existir)
        await ensure_anti_raid_channel(guild)
        # criar categoria de tickets se não existir
        if not discord.utils.get(guild.categories, name=TICKETS_CATEGORY):
            try:
                await guild.create_category(TICKETS_CATEGORY)
            except Exception:
                pass

        await interaction.followup.send(f"✅ Criação finalizada: tema **{theme_key}** aplicado. (destructive={destructive})", ephemeral=False)
    except Exception as e:
        await interaction.followup.send("❌ Erro durante a criação. Verifique permissões do bot.", ephemeral=True)
        # notificar canal anti-raid sobre erro (somente lá)
        ch = await ensure_anti_raid_channel(guild)
        if ch:
            try:
                await ch.send(f"[IA CREATE ERROR] Erro ao criar tema {theme_key}: {e}")
            except Exception:
                pass

# -------------------------
# Preview / Painel / Permitir / Bot Control
# -------------------------
@tree.command(name="preview", description="Preview rápido do que a IA geraria (não cria).")
@app_commands.describe(pedido="Descrição do servidor desejado")
async def preview(interaction: discord.Interaction, pedido: str):
    theme_key, cfg = detect_theme_from_text(pedido)
    text = f"**Tema detectado:** {theme_key}\n**Cargos:**\n"
    text += ", ".join(cfg.get("roles", [])) + "\n\n**Categorias e canais:**\n"
    for cat, chans in cfg.get("categories", []):
        text += f"- {cat}\n"
        for c in chans:
            text += f"    • {c}\n"
    await interaction.response.send_message(text, ephemeral=True)

@tree.command(name="painel", description="Abre painel compacto do bot (admins).")
async def painel(interaction: discord.Interaction):
    if not is_admin(interaction):
        return await interaction.response.send_message("Somente administradores podem abrir o painel.", ephemeral=True)
    await interaction.response.send_message("Painel do bot:", view=PanelView(), ephemeral=True)

@tree.command(name="permitir", description="Permitir um usuário usar um modo (admins).")
@app_commands.describe(membro="Membro a permitir", modo="Nome do modo/theme key")
async def permitir(interaction: discord.Interaction, membro: discord.Member, modo: str):
    if not is_admin(interaction):
        return await interaction.response.send_message("Apenas administradores podem usar /permitir.", ephemeral=True)
    key = modo.lower()
    MODE_PERMISSIONS.setdefault(key, set()).add(membro.id)
    save_data()
    await interaction.response.send_message(f"{membro.mention} autorizado para modo {key}.", ephemeral=True)
    # notificar anti-raid channel (somente lá) sobre a permissão concedida
    ch = await ensure_anti_raid_channel(interaction.guild)
    if ch:
        try:
            await ch.send(f"[PERMIT] {membro} autorizado para modo {key} por {interaction.user}")
        except Exception:
            pass

@tree.command(name="bot", description="Controlar o estado do bot (admins).")
@app_commands.describe(acao="off = desligar | reboot = reiniciar")
async def bot_control(interaction: discord.Interaction, acao: str):
    if not is_admin(interaction):
        return await interaction.response.send_message("Apenas administradores podem controlar o bot.", ephemeral=True)
    if acao.lower() == "off":
        await interaction.response.send_message("🛑 Bot desligando...", ephemeral=False)
        await bot.close()
        return
    if acao.lower() == "reboot":
        await interaction.response.send_message("🔁 Reiniciando...", ephemeral=False)
        await bot.close()
        # reinicia usando execv (se o ambiente permitir)
        try:
            os.execv(sys.executable, ['python'] + sys.argv)
        except Exception:
            # se execv falhar, apenas finalize (admin deverá reiniciar manualmente)
            return
    await interaction.response.send_message("Opções válidas: `off`, `reboot`", ephemeral=True)

# -------------------------
# Events message edit/delete omitted (no visible logs)
# -------------------------
# intentionally not logging message edits/deletes to avoid visible logs

# -------------------------
# on_ready: sync commands and announce in console
# -------------------------
@bot.event
async def on_ready():
    try:
        await tree.sync()
    except Exception:
        pass
    print(f"Bot online: {bot.user} (ID: {bot.user.id})")
    # reload persistent data (safety)
    load_data()

# -------------------------
# Start bot
# -------------------------
if not TOKEN:
    print("ERRO: TOKEN não encontrado. Crie um arquivo .env com: TOKEN=SEU_TOKEN_AQUI")
else:
    try:
        bot.run(TOKEN)
    except Exception as e:
        print("Erro ao iniciar o bot:", e)
