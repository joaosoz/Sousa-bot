"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@bot.tree.command(
    name="top-aura",
    description="Exibe o Top de Aura Coin (1 a 100) Local ou Global com botões < e >",
)
@app_commands.describe(
    escopo="Local (este servidor) ou Global (todos os servidores)",
    posicao="Posição inicial de 1 a 100 (ex: 1, 6, 11...)",
)
@app_commands.choices(
    escopo=[
        app_commands.Choice(name="Local (Servidor)", value="local"),
        app_commands.Choice(name="Global", value="global"),
    ]
)
async def slash_top_aura(
    interaction: discord.Interaction,
    escopo: Optional[app_commands.Choice[str]] = None,
    posicao: Optional[app_commands.Range[int, 1, 100]] = 1,
):
    esc = escopo.value if escopo else ("global" if interaction.guild is None else "local")
    # Em mensagens diretas, o ranking de Aura Coin é sempre global.
    if interaction.guild is None:
        esc = "global"
    pos_ini = int(posicao or 1)
    await enviar_ranking_top5(
        interaction, modo="aura", escopo=esc, posicao_inicial=pos_ini
    )
@bot.tree.command(name="rank", description="Exibe o ranking de XP deste servidor")
@app_commands.describe(posicao="Posição inicial de 1 a 100")
async def slash_rank(
    interaction: discord.Interaction,
    posicao: Optional[app_commands.Range[int, 1, 100]] = 1,
):
    await enviar_ranking_top5(
        interaction, modo="xp", escopo="local", posicao_inicial=int(posicao or 1)
    )
