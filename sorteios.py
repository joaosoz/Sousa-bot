"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@bot.tree.command(
    name="sorteio-menu",
    description="Abre o menu interativo de criação de sorteio com templates",
)
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(template="Nome de um template salvo para carregar ao abrir")
async def slash_sorteio_menu(
    interaction: discord.Interaction, template: Optional[str] = None
):
    if not interaction.guild:
        await interaction.response.send_message(
            "❌ Use este comando em um servidor.", ephemeral=True
        )
        return

    rascunho_inicial = {
        "premio": "",
        "duracao": "",
        "vencedores": 1,
        "descricao": "",
        "cor": "#FF55AA",
        "thumbnail": "",
        "imagem": "",
        "entradas_cargos": "",
        "cargos_requisitos": "",
        "canal_id": interaction.channel.id
        if isinstance(interaction.channel, discord.TextChannel)
        else None,
        "template_ativo": None,
    }

    aviso = None
    if template:
        chave_tpl = template.strip().lower()
        tpl_guild = obter_templates_sorteio(interaction.guild.id)
        dados_tpl = tpl_guild.get(chave_tpl)
        if isinstance(dados_tpl, dict):
            rascunho_inicial.update(dados_tpl)
            rascunho_inicial["template_ativo"] = chave_tpl
        else:
            aviso = f"⚠️ Template `{template.strip()}` não encontrado; abri o menu em branco."

    view = MenuCriacaoSorteioView(
        guild=interaction.guild,
        autor_id=interaction.user.id,
        rascunho_inicial=rascunho_inicial,
    )
    embed = montar_embed_rascunho_sorteio(interaction.guild, rascunho_inicial)
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    if aviso:
        await interaction.followup.send(aviso, ephemeral=True)
@bot.tree.command(
    name="sorteio-entradas",
    description="Exibe o registro de participantes e a quantidade de entradas de um sorteio",
)
@app_commands.describe(mensagem_id="ID da mensagem do sorteio")
async def slash_sorteio_entradas(interaction: discord.Interaction, mensagem_id: str):
    gid = str(interaction.guild.id)
    mid = mensagem_id.strip()
    dados_g = dados_bot.get("giveaways", {}).get(gid, {}).get(mid)
    if not isinstance(dados_g, dict):
        await interaction.response.send_message(
            "❌ Sorteio não encontrado com esse ID de mensagem.", ephemeral=True
        )
        return

    participantes_map = dados_g.get("participantes", {})
    registro_txt, tot_participantes, tot_entradas = montar_registro_participantes_sorteio(
        interaction.guild, participantes_map
    )
    status_txt = "🟢 Ativo" if dados_g.get("ativo", False) else "🔴 Encerrado"

    embed = discord.Embed(
        title=f"🎟️ Entradas — {dados_g.get('premio', 'Sorteio')}",
        description=(
            f"**Status:** {status_txt}\n"
            f"**Participantes:** `{tot_participantes}` | **Total de entradas:** `{tot_entradas}`\n\n"
            f"{registro_txt[:3500]}"
        ),
        color=discord.Color.fuchsia(),
    )
    embed.set_footer(text=f"ID do Sorteio: {mid}")
    await interaction.response.send_message(embed=embed, ephemeral=True)
@bot.tree.command(
    name="sorteio",
    description="Inicia um sorteio personalizável (entradas extras, requisitos, cores, imagens e templates)",
)
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(
    duracao="Duração (ex: 30s, 10m, 2h, 1d) — opcional se usar um template com duração",
    vencedores="Quantidade de vencedores (opcional se usar template)",
    premio="Prêmio do sorteio (opcional se usar template)",
    template="Nome de um template salvo para preencher padrões",
    descricao="Descrição personalizada no sorteio",
    cor="Cor hexadecimal (ex: #FF00AA)",
    thumbnail="URL da thumbnail (miniatura) do embed",
    imagem="URL da imagem principal (banner) do embed",
    entradas_cargos="Entradas extras por cargo (ex: @VIP:3, @Booster:2)",
    cargos_requisitos="Cargos obrigatórios para participar (ex: @Membro, @Verificado)",
    canal="Canal onde o sorteio será publicado (padrão: canal atual)",
)
async def slash_sorteio(
    interaction: discord.Interaction,
    duracao: Optional[str] = None,
    vencedores: Optional[app_commands.Range[int, 1, 20]] = None,
    premio: Optional[str] = None,
    template: Optional[str] = None,
    descricao: Optional[str] = None,
    cor: Optional[str] = None,
    thumbnail: Optional[str] = None,
    imagem: Optional[str] = None,
    entradas_cargos: Optional[str] = None,
    cargos_requisitos: Optional[str] = None,
    canal: Optional[discord.TextChannel] = None,
):
    gid = str(interaction.guild.id)
    tpl_data = {}
    if template:
        tpl_data = (
            dados_bot["giveaway_templates"]
            .get(gid, {})
            .get(template.strip().lower(), {})
        )
        if not tpl_data:
            await interaction.response.send_message(
                f"❌ Template `{template}` não encontrado neste servidor.",
                ephemeral=True,
            )
            return

    duracao_final = duracao or tpl_data.get("duracao")
    vencedores_final = int(vencedores or tpl_data.get("vencedores", 1))
    premio_final = (premio or tpl_data.get("premio") or "").strip()

    if not duracao_final or not premio_final:
        await interaction.response.send_message(
            "❌ Informe **duracao** e **premio** (ou use um template que já contenha esses campos).",
            ephemeral=True,
        )
        return

    delta = parse_duracao(duracao_final)
    if not delta:
        await interaction.response.send_message(
            "❌ Duração inválida! Use formatos como `30s`, `10m`, `2h` ou `1d`.",
            ephemeral=True,
        )
        return

    desc_final = (
        descricao
        if descricao is not None
        else (tpl_data.get("descricao") or "")
    ).strip()
    cor_final = (cor or tpl_data.get("cor") or "#FF00AA").strip()
    thumb_final = (
        thumbnail
        if thumbnail is not None
        else (tpl_data.get("thumbnail") or "")
    ).strip()
    img_final = (
        imagem if imagem is not None else (tpl_data.get("imagem") or "")
    ).strip()

    bonus_cargos = parse_entradas_cargos(
        entradas_cargos
        if entradas_cargos is not None
        else tpl_data.get("entradas_cargos")
    )
    req_cargos = parse_ids_cargos(
        cargos_requisitos
        if cargos_requisitos is not None
        else tpl_data.get("cargos_requisitos")
    )

    canal_destino = canal or interaction.channel
    if not isinstance(canal_destino, discord.TextChannel):
        await interaction.response.send_message(
            "❌ Selecione um canal de texto válido.", ephemeral=True
        )
        return

    agora_ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    fim_ts = int(agora_ts + delta.total_seconds())

    dados_g = {
        "id": "pendente",
        "premio": premio_final,
        "descricao": desc_final,
        "vencedores": vencedores_final,
        "cor": cor_final,
        "thumbnail_url": thumb_final,
        "imagem_url": img_final,
        "bonus_cargos": bonus_cargos,
        "requisitos_ids": req_cargos,
        "canal_id": canal_destino.id,
        "organizador_id": interaction.user.id,
        "criador_id": interaction.user.id,
        "inicio_ts": agora_ts,
        "fim_ts": fim_ts,
        "ativo": True,
        "participantes": {},
        "vencedores_ids": [],
    }

    embed_sorteio = montar_embed_sorteio(interaction.guild, dados_g)
    view_sorteio = SorteioView(giveaway_id="temp", total_tickets=0, ativo=True)
    msg = await canal_destino.send(embed=embed_sorteio, view=view_sorteio)

    dados_g["id"] = str(msg.id)
    embed_sorteio = montar_embed_sorteio(interaction.guild, dados_g)
    view_final = SorteioView(giveaway_id=str(msg.id), total_tickets=0, ativo=True)
    await msg.edit(embed=embed_sorteio, view=view_final)

    dados_bot["giveaways"].setdefault(gid, {})[str(msg.id)] = dados_g
    salvar_json(ARQUIVO_DADOS, dados_bot)

    sorteio_tasks[str(msg.id)] = asyncio.create_task(
        agendar_encerramento_sorteio(interaction.guild.id, str(msg.id), fim_ts)
    )

    await interaction.response.send_message(
        f"🎉 Sorteio de **{premio_final}** iniciado em {canal_destino.mention}! (ID: `{msg.id}`)",
        ephemeral=True,
    )
@bot.tree.command(
    name="sorteio-template",
    description="Salva, lista ou remove templates de sorteio",
)
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(
    acao="Escolha salvar, listar ou remover",
    nome="Nome do template",
    premio="Prêmio padrão (ao salvar)",
    duracao="Duração padrão ex: 1h, 1d (ao salvar)",
    vencedores="Quantidade padrão de vencedores (ao salvar)",
    descricao="Descrição padrão (ao salvar)",
    cor="Cor HEX padrão ex: #00AAFF (ao salvar)",
    thumbnail="URL da thumbnail padrão (ao salvar)",
    imagem="URL da imagem padrão (ao salvar)",
    entradas_cargos="Ex: @VIP:3, @Booster:2 (ao salvar)",
    cargos_requisitos="Cargos obrigatórios (ao salvar)",
)
@app_commands.choices(
    acao=[
        app_commands.Choice(name="Salvar", value="salvar"),
        app_commands.Choice(name="Listar", value="listar"),
        app_commands.Choice(name="Remover", value="remover"),
    ]
)
async def slash_sorteio_template(
    interaction: discord.Interaction,
    acao: app_commands.Choice[str],
    nome: Optional[str] = None,
    premio: Optional[str] = None,
    duracao: Optional[str] = None,
    vencedores: Optional[app_commands.Range[int, 1, 20]] = 1,
    descricao: Optional[str] = None,
    cor: Optional[str] = None,
    thumbnail: Optional[str] = None,
    imagem: Optional[str] = None,
    entradas_cargos: Optional[str] = None,
    cargos_requisitos: Optional[str] = None,
):
    gid = str(interaction.guild.id)
    tpl_guild = dados_bot["giveaway_templates"].setdefault(gid, {})

    if acao.value == "listar":
        if not tpl_guild:
            await interaction.response.send_message(
                "ℹ️ Nenhum template salvo neste servidor.", ephemeral=True
            )
            return
        linhas = [
            f"• **`{k}`** — Prêmio: *{v.get('premio', 'N/A')}* | Duração: `{v.get('duracao', 'N/A')}` | Vencedores: `{v.get('vencedores', 1)}`"
            for k, v in tpl_guild.items()
        ]
        embed = discord.Embed(
            title="📋 Templates de Sorteio",
            description="\n".join(linhas[:20]),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return

    if not nome:
        await interaction.response.send_message(
            "❌ Informe o **nome** do template.", ephemeral=True
        )
        return

    chave = nome.strip().lower()
    if acao.value == "remover":
        if tpl_guild.pop(chave, None) is not None:
            salvar_json(ARQUIVO_DADOS, dados_bot)
            await interaction.response.send_message(
                f"🗑️ Template `{chave}` removido.", ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"❌ Template `{chave}` não encontrado.", ephemeral=True
            )
        return

    if not premio or not duracao:
        await interaction.response.send_message(
            "❌ Para salvar um template, informe **premio** e **duracao**.",
            ephemeral=True,
        )
        return

    tpl_guild[chave] = {
        "premio": premio.strip(),
        "duracao": duracao.strip(),
        "vencedores": int(vencedores or 1),
        "descricao": (descricao or "").strip(),
        "cor": (cor or "#FF00AA").strip(),
        "thumbnail": (thumbnail or "").strip(),
        "imagem": (imagem or "").strip(),
        "entradas_cargos": (entradas_cargos or "").strip(),
        "cargos_requisitos": (cargos_requisitos or "").strip(),
    }
    salvar_json(ARQUIVO_DADOS, dados_bot)
    await interaction.response.send_message(
        f"✅ Template **`{chave}`** salvo com sucesso!", ephemeral=True
    )
@bot.tree.command(
    name="sorteio-editar",
    description="Edita configurações de um sorteio ativo",
)
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(
    mensagem_id="ID da mensagem do sorteio",
    premio="Novo prêmio",
    vencedores="Nova quantidade de vencedores",
    adicionar_tempo="Tempo extra para adicionar (ex: 10m, 1h)",
    descricao="Nova descrição",
    cor="Nova cor HEX (ex: #00FF88)",
    thumbnail="Nova URL de thumbnail ('remover' para limpar)",
    imagem="Nova URL de imagem ('remover' para limpar)",
)
async def slash_sorteio_editar(
    interaction: discord.Interaction,
    mensagem_id: str,
    premio: Optional[str] = None,
    vencedores: Optional[app_commands.Range[int, 1, 20]] = None,
    adicionar_tempo: Optional[str] = None,
    descricao: Optional[str] = None,
    cor: Optional[str] = None,
    thumbnail: Optional[str] = None,
    imagem: Optional[str] = None,
):
    gid = str(interaction.guild.id)
    mid = mensagem_id.strip()
    dados_g = dados_bot["giveaways"].get(gid, {}).get(mid)
    if not dados_g:
        await interaction.response.send_message(
            "❌ Sorteio não encontrado com esse ID de mensagem.", ephemeral=True
        )
        return

    if not dados_g.get("ativo", False):
        await interaction.response.send_message(
            "❌ Não é possível editar um sorteio já encerrado.", ephemeral=True
        )
        return

    if premio:
        dados_g["premio"] = premio.strip()
    if vencedores:
        dados_g["vencedores"] = int(vencedores)
    if descricao is not None:
        dados_g["descricao"] = descricao.strip()
    if cor:
        dados_g["cor"] = cor.strip()
    if thumbnail is not None:
        dados_g["thumbnail_url"] = (
            "" if thumbnail.strip().lower() == "remover" else thumbnail.strip()
        )
    if imagem is not None:
        dados_g["imagem_url"] = (
            "" if imagem.strip().lower() == "remover" else imagem.strip()
        )

    if adicionar_tempo:
        delta = parse_duracao(adicionar_tempo)
        if not delta:
            await interaction.response.send_message(
                "❌ Tempo adicional inválido. Use ex: `10m`, `1h`, `1d`.",
                ephemeral=True,
            )
            return
        base_fim = max(
            int(dados_g.get("fim_ts", 0)),
            int(datetime.datetime.now(datetime.timezone.utc).timestamp()),
        )
        novo_fim = int(base_fim + delta.total_seconds())
        dados_g["fim_ts"] = novo_fim
        task_antiga = sorteio_tasks.pop(mid, None)
        if task_antiga and not task_antiga.done():
            task_antiga.cancel()
        sorteio_tasks[mid] = asyncio.create_task(
            agendar_encerramento_sorteio(interaction.guild.id, mid, novo_fim)
        )

    salvar_json(ARQUIVO_DADOS, dados_bot)

    canal = interaction.guild.get_channel(int(dados_g.get("canal_id", 0)))
    if isinstance(canal, discord.TextChannel):
        try:
            msg = await canal.fetch_message(int(mid))
            tot_tk = total_tickets_sorteio(dados_g.get("participantes", {}))
            await msg.edit(
                embed=montar_embed_sorteio(interaction.guild, dados_g),
                view=SorteioView(giveaway_id=mid, total_tickets=tot_tk, ativo=True),
            )
        except discord.HTTPException:
            pass

    await interaction.response.send_message(
        f"✅ Sorteio `{mid}` atualizado com sucesso!", ephemeral=True
    )
@bot.tree.command(
    name="sorteio-encerrar",
    description="Encerra um sorteio ativo agora e sorteia os vencedores",
)
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(mensagem_id="ID da mensagem do sorteio")
async def slash_sorteio_encerrar(interaction: discord.Interaction, mensagem_id: str):
    mid = mensagem_id.strip()
    dados_g = (
        dados_bot["giveaways"].get(str(interaction.guild.id), {}).get(mid)
    )
    if not dados_g:
        await interaction.response.send_message(
            "❌ Sorteio não encontrado.", ephemeral=True
        )
        return
    if not dados_g.get("ativo", False):
        await interaction.response.send_message(
            "ℹ️ Esse sorteio já foi encerrado.", ephemeral=True
        )
        return

    await encerrar_sorteio_por_id(interaction.guild, mid, anunciar_no_canal=True)
    await interaction.response.send_message(
        f"🏁 Sorteio `{mid}` encerrado!", ephemeral=True
    )
@bot.tree.command(
    name="sorteio-reroll",
    description="Sorteia novos vencedores para um sorteio encerrado",
)
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(
    mensagem_id="ID da mensagem do sorteio encerrado",
    vencedores="Quantidade de novos vencedores (padrão: mesma do sorteio)",
)
async def slash_sorteio_reroll(
    interaction: discord.Interaction,
    mensagem_id: str,
    vencedores: Optional[app_commands.Range[int, 1, 20]] = None,
):
    gid = str(interaction.guild.id)
    mid = mensagem_id.strip()
    dados_g = dados_bot["giveaways"].get(gid, {}).get(mid)
    if not dados_g:
        await interaction.response.send_message(
            "❌ Sorteio não encontrado.", ephemeral=True
        )
        return

    participantes_map = dados_g.get("participantes", {})
    qtd = int(vencedores or dados_g.get("vencedores", 1))
    novos_ganhadores = sortear_vencedores_ponderado(participantes_map, qtd)
    if not novos_ganhadores:
        await interaction.response.send_message(
            "❌ Não há participantes válidos nesse sorteio para fazer reroll.",
            ephemeral=True,
        )
        return

    dados_g["ativo"] = False
    dados_g["vencedores_ids"] = novos_ganhadores
    for uid_vencedor in novos_ganhadores:
        stats_conq = dados_bot.setdefault("conquistas_stats", {}).setdefault(str(uid_vencedor), {})
        stats_conq["sorteio_vitorias"] = int(stats_conq.get("sorteio_vitorias", 0) or 0) + 1
        bot.dispatch("conquista_verificar", int(uid_vencedor))
    salvar_json(ARQUIVO_DADOS, dados_bot)

    canal = interaction.guild.get_channel(int(dados_g.get("canal_id", 0)))
    if isinstance(canal, discord.TextChannel):
        try:
            msg = await canal.fetch_message(int(mid))
            tot_tk = total_tickets_sorteio(participantes_map)
            await msg.edit(
                embed=montar_embed_sorteio(interaction.guild, dados_g),
                view=SorteioView(giveaway_id=mid, total_tickets=tot_tk, ativo=False),
            )
        except discord.HTTPException:
            pass
        mencoes = ", ".join(f"<@{uid}>" for uid in novos_ganhadores)
        await canal.send(
            f"🔁 **Reroll!** Novo(s) vencedor(es) de **{dados_g.get('premio', 'Prêmio')}** (`{mid}`): {mencoes}!"
        )

    await interaction.response.send_message(
        f"✅ Reroll realizado para `{mid}`!", ephemeral=True
    )
