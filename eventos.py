"""Eventos do bot Discord."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

async def on_app_command_error(
    interaction: discord.Interaction, error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.MissingPermissions):
        msg = "❌ Você não tem permissão para usar este comando."
    elif isinstance(error, app_commands.BotMissingPermissions):
        msg = "❌ Eu não tenho permissões suficientes para executar esta ação."
    else:
        msg = f"❌ Ocorreu um erro ao executar o comando: `{error}`"

    if interaction.response.is_done():
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.response.send_message(msg, ephemeral=True)
async def on_ready():
    from bot.sistemas.xp import iniciar_verificacao_membros_xp
    iniciar_verificacao_membros_xp()

    pasta_bg = _garantir_pasta_background()
    print(f"Bot conectado como {bot.user} (ID: {bot.user.id})")
    print(f"Pasta Background ativa: {pasta_bg}")
    print("Comandos de barra sincronizados!")
    print("-----------------------------------------")
async def _enviar_mensagem_boasvindas(member: discord.Member, saida: bool = False):
    cfg = get_server_cfg(member.guild.id)
    if saida:
        if not cfg.get("goodbye_enabled", True):
            return
    elif not cfg.get("welcome_enabled", True):
        return
    canal_id = cfg.get("boasvindas_id")
    canal = member.guild.get_channel(canal_id) if canal_id else None
    if not isinstance(canal, discord.TextChannel):
        return
    w = cfg.get("welcome_message", {})
    padrao = (f"**{member.display_name}** saiu do servidor." if saida else
              "Olá {user}, seja bem-vindo(a) ao **{server}**! Agora somos **{member_count}** membros.")
    texto = (w.get("description") or padrao)
    texto = (texto.replace("{user}", member.mention)
                  .replace("{username}", member.name)
                  .replace("{server}", member.guild.name)
                  .replace("{member_count}", str(member.guild.member_count or 0)))
    if saida:
        embed = discord.Embed(title="👋 Até logo!", description=texto,
                              color=discord.Color.orange(), timestamp=datetime.datetime.now(datetime.timezone.utc))
        if cfg.get("welcome_show_avatar", True):
            embed.set_thumbnail(url=member.display_avatar.url)
        try:
            await canal.send(embed=embed if cfg.get("welcome_embed", True) else None,
                             content=None if cfg.get("welcome_embed", True) else texto)
        except discord.HTTPException:
            pass
        return
    if cfg.get("welcome_embed", True):
        embed = discord.Embed(title=w.get("title") or None, description=texto or None,
                              color=discord.Color.green(), timestamp=datetime.datetime.now(datetime.timezone.utc))
        if w.get("footer"):
            embed.set_footer(text=w["footer"])
        if cfg.get("welcome_show_avatar", True):
            embed.set_thumbnail(url=member.display_avatar.url)
        elif w.get("thumbnail"):
            embed.set_thumbnail(url=w["thumbnail"])
        if w.get("image"):
            embed.set_image(url=w["image"])
        try:
            await canal.send(embed=embed)
        except discord.HTTPException:
            pass
    else:
        try:
            await canal.send(texto)
        except discord.HTTPException:
            pass


async def on_member_join(member: discord.Member):
    cfg = get_server_cfg(member.guild.id)
    autorole_id = cfg.get("autorole_id")
    if cfg.get("autorole_enabled", True) and autorole_id:
        cargo = member.guild.get_role(autorole_id)
        if cargo:
            try:
                await member.add_roles(cargo, reason="Auto-role ao entrar no servidor")
            except discord.HTTPException:
                pass
    await _enviar_mensagem_boasvindas(member, saida=False)


async def on_member_remove(member: discord.Member):
    # A limpeza do XP é feita pela verificação periódica de presença no servidor.
    await _enviar_mensagem_boasvindas(member, saida=True)

async def on_message_delete(message: discord.Message):
    if not message.guild or message.author.bot:
        return
    embed = discord.Embed(
        title="🗑️ Mensagem Apagada",
        color=discord.Color.red(),
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.add_field(name="Autor", value=message.author.mention, inline=True)
    embed.add_field(name="Canal", value=message.channel.mention, inline=True)
    embed.add_field(
        name="Conteúdo",
        value=message.content[:1024] if message.content else "*[Sem texto]*",
        inline=False,
    )
    await enviar_modlog(message.guild, embed)
async def on_message_edit(before: discord.Message, after: discord.Message):
    if not before.guild or before.author.bot or before.content == after.content:
        return
    embed = discord.Embed(
        title="✏️ Mensagem Editada",
        color=discord.Color.gold(),
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    embed.add_field(name="Autor", value=before.author.mention, inline=True)
    embed.add_field(name="Canal", value=before.channel.mention, inline=True)
    embed.add_field(
        name="Antes",
        value=before.content[:1024] if before.content else "*[Vazio]*",
        inline=False,
    )
    embed.add_field(
        name="Depois",
        value=after.content[:1024] if after.content else "*[Vazio]*",
        inline=False,
    )
    await enviar_modlog(before.guild, embed)
async def on_message(message: discord.Message):
    if message.author.bot or not message.guild:
        return

    from bot.sistemas.xp import processar_mensagem_xp
    await processar_mensagem_xp(message)

    if message.content.lower() == "olá":
        await message.channel.send(
            f"Olá, {message.author.mention}! Como posso ajudar?"
        )

    await bot.process_commands(message)
