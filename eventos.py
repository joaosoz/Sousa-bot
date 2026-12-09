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
    pasta_bg = _garantir_pasta_background()
    print(f"Bot conectado como {bot.user} (ID: {bot.user.id})")
    print(f"Pasta Background ativa: {pasta_bg}")
    print("Comandos de barra sincronizados!")
    print("-----------------------------------------")
async def on_member_join(member: discord.Member):
    cfg = get_server_cfg(member.guild.id)

    autorole_id = cfg.get("autorole_id")
    if autorole_id:
        cargo = member.guild.get_role(autorole_id)
        if cargo:
            try:
                await member.add_roles(cargo, reason="Auto-role ao entrar no servidor")
            except discord.HTTPException:
                pass

    boasvindas_id = cfg.get("boasvindas_id")
    if boasvindas_id:
        canal = member.guild.get_channel(boasvindas_id)
        if isinstance(canal, discord.TextChannel):
            embed = discord.Embed(
                title="👋 Bem-vindo(a)!",
                description=(
                    f"Olá {member.mention}, seja bem-vindo(a) ao **{member.guild.name}**!\n"
                    f"Agora somos **{member.guild.member_count}** membros."
                ),
                color=discord.Color.green(),
                timestamp=datetime.datetime.now(datetime.timezone.utc),
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            await canal.send(embed=embed)
async def on_member_remove(member: discord.Member):
    cfg = get_server_cfg(member.guild.id)
    boasvindas_id = cfg.get("boasvindas_id")
    if boasvindas_id:
        canal = member.guild.get_channel(boasvindas_id)
        if isinstance(canal, discord.TextChannel):
            embed = discord.Embed(
                title="👋 Até logo!",
                description=f"**{member.display_name}** (`{member.name}`) saiu do servidor.",
                color=discord.Color.orange(),
                timestamp=datetime.datetime.now(datetime.timezone.utc),
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            await canal.send(embed=embed)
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

    chave = (message.guild.id, message.author.id)
    agora = asyncio.get_running_loop().time()
    if agora - xp_cooldowns.get(chave, 0.0) >= 45.0:
        xp_cooldowns[chave] = agora
        lvl_data = get_level_user(message.guild.id, message.author.id)
        ganho_xp = random.randint(12, 24)
        lvl_data["xp"] += ganho_xp
        subiu = False

        while lvl_data["xp"] >= xp_para_proximo_nivel(lvl_data["level"]):
            lvl_data["xp"] -= xp_para_proximo_nivel(lvl_data["level"])
            lvl_data["level"] += 1
            subiu = True

        salvar_json(ARQUIVO_DADOS, dados_bot)

        if subiu:
            recompensa_aura = lvl_data["level"] * 25
            econ_data = get_econ_user(message.guild.id, message.author.id)
            econ_data["aura"] += recompensa_aura
            salvar_json(ARQUIVO_DADOS, dados_bot)
            try:
                await message.channel.send(
                    f"🌟 Parabéns {message.author.mention}! Você alcançou o **Nível {lvl_data['level']}** e ganhou **+{recompensa_aura} Aura Coin**!"
                )
            except discord.HTTPException:
                pass

    if message.content.lower() == "olá":
        await message.channel.send(
            f"Olá, {message.author.mention}! Como posso ajudar?"
        )

    await bot.process_commands(message)
