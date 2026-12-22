"""Sistema centralizado de XP do Sousa Bot.

Importe este módulo uma única vez durante o carregamento dos módulos do bot.
Mantém XP separado por servidor e utiliza a estrutura já existente em bot_data.json.
"""
import random
import asyncio
import discord
from discord import app_commands
from discord.ext import commands
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

XP_MINIMO = 12
XP_MAXIMO = 24
XP_COOLDOWN_SEGUNDOS = 45.0

MENSAGENS_MOTIVACIONAIS = [
    "Continue assim! Cada mensagem é mais um passo rumo ao topo. 🚀",
    "Sua jornada está só começando. Não pare agora! ✨",
    "A dedicação de hoje constrói o seu próximo nível. 💪",
    "Você está evoluindo! Continue participando da comunidade. 🌟",
    "Mais experiência, novas conquistas. O próximo nível espera por você! 🏆",
    "Seu esforço está fazendo a diferença. Continue brilhando! 💫",
]

_xp_cooldowns = {}


def obter_xp_total(guild_id: int, user_id: int) -> int:
    registro = get_level_user(guild_id, user_id)
    return xp_total_acumulado(int(registro.get("level", 1)), int(registro.get("xp", 0)))


def conceder_xp(guild_id: int, user_id: int, quantidade: int) -> tuple[dict, bool]:
    registro = get_level_user(guild_id, user_id)
    total = obter_xp_total(guild_id, user_id) + max(0, int(quantidade))
    subiu = aplicar_xp_total(registro, total)
    return registro, subiu


def definir_xp_total(guild_id: int, user_id: int, total: int) -> tuple[dict, bool]:
    registro = get_level_user(guild_id, user_id)
    subiu = aplicar_xp_total(registro, max(0, int(total)))
    return registro, subiu


def limpar_xp_membro(guild_id: int, user_id: int) -> bool:
    """Remove somente o registro de XP do membro no servidor informado."""
    servidores = dados_bot.setdefault("levels", {})
    usuarios = servidores.get(str(guild_id))
    if not isinstance(usuarios, dict):
        return False
    removido = usuarios.pop(str(user_id), None) is not None
    if not usuarios:
        servidores.pop(str(guild_id), None)
    if removido:
        salvar_json(ARQUIVO_DADOS, dados_bot)
    _xp_cooldowns.pop((int(guild_id), int(user_id)), None)
    return removido


async def processar_mensagem_xp(message: discord.Message):
    if not message.guild or message.author.bot:
        return
    chave = (message.guild.id, message.author.id)
    agora = asyncio.get_running_loop().time()
    if agora - _xp_cooldowns.get(chave, 0.0) < XP_COOLDOWN_SEGUNDOS:
        return
    _xp_cooldowns[chave] = agora

    ganho = random.randint(XP_MINIMO, XP_MAXIMO)
    registro, subiu = conceder_xp(message.guild.id, message.author.id, ganho)
    salvar_json(ARQUIVO_DADOS, dados_bot)

    if subiu:
        recompensa = int(registro["level"]) * 25
        carteira = get_econ_user(message.guild.id, message.author.id)
        carteira["aura"] = int(carteira.get("aura", 0)) + recompensa
        salvar_json(ARQUIVO_DADOS, dados_bot)
        try:
            await message.channel.send(
                f"🌟 Parabéns {message.author.mention}! Você alcançou o "
                f"**Nível {registro['level']}** e ganhou **+{recompensa} Aura Coin**!"
            )
        except discord.HTTPException:
            pass


@bot.listen("on_message")
async def _listener_mensagem_conceder_xp(message: discord.Message):
    """Concede XP sem substituir o on_message principal do bot."""
    try:
        await processar_mensagem_xp(message)
    except Exception as erro:
        print(f"[XP] Erro ao processar mensagem: {erro!r}")


async def verificar_membros_xp_ausentes():
    """Remove XP somente após confirmar que o usuário não está no servidor."""
    levels = dados_bot.setdefault("levels", {})
    alterado = False

    for guild in list(bot.guilds):
        usuarios = levels.get(str(guild.id))
        if not isinstance(usuarios, dict) or not usuarios:
            continue

        for user_id_txt in list(usuarios.keys()):
            try:
                user_id = int(user_id_txt)
            except (TypeError, ValueError):
                # Registro inválido: não apagar automaticamente.
                continue

            if guild.get_member(user_id) is not None:
                continue

            try:
                await guild.fetch_member(user_id)
            except discord.NotFound:
                usuarios.pop(user_id_txt, None)
                _xp_cooldowns.pop((guild.id, user_id), None)
                alterado = True
            except (discord.Forbidden, discord.HTTPException):
                # Falha de consulta não prova que o usuário saiu.
                continue

        if not usuarios:
            levels.pop(str(guild.id), None)

    if alterado:
        salvar_json(ARQUIVO_DADOS, dados_bot)


async def _rotina_verificacao_membros_xp():
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            await verificar_membros_xp_ausentes()
        except Exception as erro:
            print(f"[XP] Erro ao verificar membros dos servidores: {erro!r}")
        await asyncio.sleep(6 * 60 * 60)


def iniciar_verificacao_membros_xp():
    """Inicia a verificação periódica uma única vez."""
    global _xp_verificacao_task
    if _xp_verificacao_task is None or _xp_verificacao_task.done():
        _xp_verificacao_task = asyncio.create_task(
            _rotina_verificacao_membros_xp()
        )


_xp_verificacao_task = None


def montar_embed_xp(guild: discord.Guild, membro: discord.Member) -> discord.Embed:
    registro = get_level_user(guild.id, membro.id)
    nivel = int(registro.get("level", 1))
    xp_atual = int(registro.get("xp", 0))
    necessario = xp_para_proximo_nivel(nivel)
    total = xp_total_acumulado(nivel, xp_atual)

    usuarios = dados_bot.setdefault("levels", {}).get(str(guild.id), {})
    ordenados = sorted(
        ((int(v.get("level", 1)), int(v.get("xp", 0)), int(uid))
         for uid, v in usuarios.items() if isinstance(v, dict)),
        key=lambda x: (x[0], x[1]),
        reverse=True,
    )
    posicao = next((i for i, (_, _, uid) in enumerate(ordenados, 1) if uid == membro.id), None)
    progresso = max(0.0, min(1.0, xp_atual / necessario if necessario else 0.0))
    preenchido = int(progresso * 12)
    barra = "🟩" * preenchido + "⬛" * (12 - preenchido)

    embed = discord.Embed(
        title=f"⭐ Cartão de XP — {membro.display_name}",
        description=random.choice(MENSAGENS_MOTIVACIONAIS),
        color=discord.Color.gold(),
    )
    embed.set_thumbnail(url=membro.display_avatar.url)
    embed.add_field(name="🏅 Nível", value=f"**{nivel}**", inline=True)
    embed.add_field(name="✨ XP", value=f"**{xp_atual:,} / {necessario:,}**", inline=True)
    embed.add_field(name="🏆 Posição", value=f"**#{posicao or '—'}**", inline=True)
    embed.add_field(name="📊 Progresso", value=f"{barra} **{progresso * 100:.1f}%**", inline=False)
    embed.add_field(name="🎯 XP restante", value=f"**{max(0, necessario - xp_atual):,} XP**", inline=True)
    embed.add_field(name="📈 XP total", value=f"**{total:,} XP**", inline=True)
    embed.set_footer(text=f"Servidor: {guild.name}")
    return embed


xp_group = app_commands.Group(name="xp", description="Consulte e administre o XP")


@xp_group.command(name="consultar", description="Mostra o cartão de XP de um membro")
@app_commands.describe(membro="Membro para consultar (opcional)")
async def slash_xp_consultar(
    interaction: discord.Interaction,
    membro: discord.Member = None,
):
    if interaction.guild is None:
        return await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)
    alvo = membro or interaction.user
    await interaction.response.send_message(embed=montar_embed_xp(interaction.guild, alvo))


@xp_group.command(name="editar", description="Adiciona, define ou remove XP de um membro")
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(
    tipo="Operação que será realizada",
    membro="Membro que receberá a alteração",
    quantidade="Quantidade de XP (para adicionar/remover) ou total (para editar)",
)
@app_commands.choices(tipo=[
    app_commands.Choice(name="Adicionar", value="add"),
    app_commands.Choice(name="Editar XP total", value="editar"),
    app_commands.Choice(name="Remover", value="remover"),
])
async def slash_xp_editar(
    interaction: discord.Interaction,
    tipo: app_commands.Choice[str],
    membro: discord.Member,
    quantidade: app_commands.Range[int, 0, 10_000_000],
):
    guild_id = interaction.guild_id
    if not guild_id:
        return await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)

    operacao = tipo.value
    atual = obter_xp_total(guild_id, membro.id)
    if operacao == "add":
        novo_total = atual + quantidade
        verbo = f"Adicionados **{quantidade:,} XP**"
    elif operacao == "remover":
        novo_total = max(0, atual - quantidade)
        verbo = f"Removidos **{quantidade:,} XP**"
    else:
        novo_total = quantidade
        verbo = f"XP total definido para **{quantidade:,}**"

    registro, subiu = definir_xp_total(guild_id, membro.id, novo_total)
    salvar_json(ARQUIVO_DADOS, dados_bot)
    msg = (
        f"✅ {verbo} de {membro.mention}.\n"
        f"Agora: **Nível {registro['level']}** — "
        f"**{registro['xp']:,}/{xp_para_proximo_nivel(registro['level']):,} XP** "
        f"(total: **{novo_total:,} XP**)."
    )
    if subiu:
        msg += "\n🎉 O membro avançou de nível."
    await interaction.response.send_message(msg, ephemeral=True)


bot.tree.add_command(xp_group)


@bot.command(name="xp")
async def prefix_xp(ctx: commands.Context, membro: discord.Member = None):
    """s!xp [membro]"""
    if not ctx.guild:
        return
    alvo = membro or ctx.author
    await ctx.send(embed=montar_embed_xp(ctx.guild, alvo))


@bot.command(name="rank")
async def prefix_rank(ctx: commands.Context, posicao: int = 1):
    """s!rank [posição] — ranking local de XP."""
    if not ctx.guild:
        return
    pos = max(1, min(MAX_POSICAO_RANKING, int(posicao)))
    await enviar_ranking_top5(
        _InteractionPrefixo(ctx), modo="xp", escopo="local", posicao_inicial=pos
    )


class _InteractionPrefixo:
    """Adaptador mínimo para reutilizar a paginação existente no comando de prefixo."""
    def __init__(self, ctx):
        self._ctx = ctx
        self.user = ctx.author
        self.guild = ctx.guild
        self.response = self
        self.followup = self

    async def defer(self):
        return None

    def is_done(self):
        return True

    async def send(self, **kwargs):
        await self._ctx.send(**kwargs)
