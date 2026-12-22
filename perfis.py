"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@bot.tree.command(
    name="tema",
    description="[DONO] Abre o menu de criação e edição de temas do perfil/rank",
)
async def slash_tema(interaction: discord.Interaction):
    if not _tem_acesso_comando(interaction.user.id, "tema"): 
        await interaction.response.send_message(
            "❌ Apenas o dono do bot pode criar ou editar temas por este menu.",
            ephemeral=True,
        )
        return

    catalogo = obter_catalogo_temas()
    linhas = []
    for chave, info in catalogo.items():
        if not isinstance(info, dict):
            continue
        rar_info = obter_info_raridade(info.get("raridade", "raro"))
        linhas.append(
            f"• {rar_info['icone']} **`{chave}`** ({info.get('nome', chave)}) — Cor: `{info.get('cor_hex', '#7C3AED')}` | Raridade: **{rar_info['nome']}**"
        )

    emb = discord.Embed(
        title="🎨 Menu de Temas (Dono)",
        description=(
            "Use os botões abaixo para **Criar Tema** ou **Editar Tema**.\n\n"
            "**Temas cadastrados:**\n"
            + ("\n".join(linhas[:20]) if linhas else "*Nenhum tema cadastrado.*")
        ),
        color=discord.Color.purple(),
    )
    await interaction.response.send_message(
        embed=emb, view=MenuTemaView(autor_id=interaction.user.id), ephemeral=True
    )
@bot.tree.command(
    name="dar-item",
    description="[DONO] Distribui Título, Tema ou Background",
)
@app_commands.describe(
    membro="Membro que receberá o item",
    tipo="Tipo de item que será entregue",
    item_id="Nome ou chave do item",
)
@app_commands.choices(
    tipo=[
        app_commands.Choice(name="Título", value="titulo"),
        app_commands.Choice(name="Tema", value="tema"),
        app_commands.Choice(name="Background", value="background"),
        app_commands.Choice(name="Layout", value="layout"),
    ]
)
async def slash_dar_item(
    interaction: discord.Interaction,
    membro: discord.Member,
    tipo: app_commands.Choice[str],
    item_id: str,
):
    # Verificação de proprietário
    if not _tem_acesso_comando(interaction.user.id, "dar-item"): 
        await interaction.response.send_message(
            "❌ Apenas o dono do bot pode distribuir itens.",
            ephemeral=True,
        )
        return

    inv = get_inv_user(membro.id)

    # ==================================
    # ENTREGA DE TÍTULO
    # ==================================
    if tipo.value == "titulo":

        info_tit = obter_titulo_catalogo(item_id)

        if not info_tit:
            await interaction.response.send_message(
                f"❌ Título `{item_id}` não encontrado no catálogo.",
                ephemeral=True,
            )
            return

        chave_tit = info_tit["nome"].strip().lower()

        if chave_tit in [str(x).lower() for x in inv["titulos"]]:
            await interaction.response.send_message(
                f"ℹ️ {membro.mention} já possui esse título.",
                ephemeral=True,
            )
            return

        inv["titulos"].append(chave_tit)
        salvar_json(ARQUIVO_DADOS, dados_bot)

        exib = formatar_titulo_com_icone(
            info_tit["nome"],
            info_tit.get("icone", ""),
        )

        await interaction.response.send_message(
            f"🎁 Título **{exib}** entregue para {membro.mention}!",
            ephemeral=True,
        )
        return

    # ==================================
    # ENTREGA DE TEMA
    # ==================================
    elif tipo.value == "tema":

        chave_tema = resolver_chave_tema(item_id)

        if not chave_tema:
            await interaction.response.send_message(
                f"❌ Tema `{item_id}` não encontrado no catálogo.",
                ephemeral=True,
            )
            return

        info_tema = obter_tema_info(chave_tema)

        if any(
            resolver_chave_tema(x) == chave_tema
            for x in inv["temas"]
        ):
            await interaction.response.send_message(
                f"ℹ️ {membro.mention} já possui esse tema.",
                ephemeral=True,
            )
            return

        inv["temas"].append(chave_tema)
        salvar_json(ARQUIVO_DADOS, dados_bot)

        await interaction.response.send_message(
            f"🎨 Tema **{info_tema.get('nome', chave_tema)}** "
            f"entregue para {membro.mention}!\n"
            "O membro já pode equipá-lo no `/perfil-editar`.",
            ephemeral=True,
        )
        return

    # ==================================
    # ENTREGA DE BACKGROUND
    # ==================================
    elif tipo.value == "background":

        raiz_bg = _normalizar_nome_background(item_id)

        if not resolver_background_por_nome(raiz_bg):
            await interaction.response.send_message(
                f"❌ Background `{raiz_bg}.png` não encontrado "
                "na pasta `Background`.",
                ephemeral=True,
            )
            return

        ja_possui = any(
            _normalizar_nome_background(str(x)).lower()
            == raiz_bg.lower()
            for x in inv["backgrounds"]
        )

        if ja_possui:
            await interaction.response.send_message(
                f"ℹ️ {membro.mention} já possui esse background.",
                ephemeral=True,
            )
            return

        inv["backgrounds"].append(raiz_bg)
        salvar_json(ARQUIVO_DADOS, dados_bot)

        await interaction.response.send_message(
            f"🖼️ Background **{raiz_bg}.png** "
            f"entregue para {membro.mention}!",
            ephemeral=True,
        )
        return

    # ==================================
    # ENTREGA DE LAYOUT
    # ==================================
    elif tipo.value == "layout":

        chave_layout = _chave_layout(item_id)
        layouts_disp = listar_layouts()

        if not chave_layout or chave_layout not in layouts_disp:
            await interaction.response.send_message(
                f"❌ Layout `{item_id}` não encontrado na pasta `{PASTA_MODELOS}`.",
                ephemeral=True,
            )
            return

        if chave_layout in [str(x).lower() for x in inv["layouts"]]:
            await interaction.response.send_message(
                f"ℹ️ {membro.mention} já possui esse layout.",
                ephemeral=True,
            )
            return

        inv["layouts"].append(chave_layout)
        salvar_json(ARQUIVO_DADOS, dados_bot)

        await interaction.response.send_message(
            f"📐 Layout **{layouts_disp[chave_layout].get('nome', chave_layout)}** "
            f"entregue para {membro.mention}!"
            "O membro já pode equipá-lo no `/perfil-editar`.",
            ephemeral=True,
        )
        return
@bot.tree.command(name="criar-layout", description="[DONO] Gerencia modelos de organização do perfil")
@app_commands.guild_only()
async def slash_criar_layout(interaction: discord.Interaction):
    if not _tem_acesso_comando(interaction.user.id, "criar-layout"): 
        await interaction.response.send_message("❌ Apenas o dono do bot pode gerenciar layouts.", ephemeral=True); return
    await interaction.response.send_message(
        "📐 **Gerenciador de layouts**\n"
        "Envie código-fonte Python usando a API segura `ctx` para desenhar o cartão inteiro. "
        "O código é salvo em `modelos` como `.py`; imports, variáveis, loops e acesso ao sistema são bloqueados. "
        "Temas e backgrounds continuam independentes.",
        view=MenuCriarLayout(interaction.user.id),
        ephemeral=True,
    )
@bot.tree.command(
    name="titulo",
    description="Abre o menu de títulos (equipar, e para o dono: criar, editar e remover)",
)
async def slash_titulo(interaction: discord.Interaction):
    embed = montar_embed_menu_titulo(interaction.user.id)
    view = MenuTituloView(autor_id=interaction.user.id)
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
@bot.tree.command(
    name="perfil", description="Exibe seu perfil personalizado em alta resolução"
)
@app_commands.describe(membro="Membro para ver o perfil (padrão: você)")
async def slash_perfil(
    interaction: discord.Interaction, membro: Optional[discord.Member] = None
):
    await montar_e_enviar_cartao(interaction, membro or interaction.user)
@bot.tree.command(
    name="perfil-editar",
    description="Abre o menu visual de personalização do seu perfil",
)
@app_commands.guild_only()
async def slash_perfil_editar(interaction: discord.Interaction):
    # Gerar o cartão pode demorar mais que os 3 segundos do Discord.
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        view = PerfilEditorView(interaction.user.id)
        embed, arquivo = await view.gerar_preview_imagem(interaction.guild)
        mensagem = await interaction.followup.send(
            embed=embed,
            file=arquivo,
            view=view,
            ephemeral=True,
            wait=True,
        )
        view.message = mensagem
    except Exception as erro:
        print(f"[PERFIL-EDITOR] Erro ao abrir /perfil-editar: {erro!r}")
        await interaction.followup.send(
            "Não consegui abrir o editor do perfil. Tente novamente. "
            "O erro detalhado foi registrado no console do bot.",
            ephemeral=True,
        )
