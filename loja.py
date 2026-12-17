"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@bot.tree.command(
    name="loja",
    description="Abre a loja de Títulos e Backgrounds compráveis com Aura Coin",
)
@app_commands.describe(categoria="Filtrar por Títulos, Backgrounds, Eventos ou Todos")
@app_commands.choices(
    categoria=[
        app_commands.Choice(name="Todos", value="todos"),
        app_commands.Choice(name="Títulos", value="titulos"),
        app_commands.Choice(name="Temas", value="temas"),
        app_commands.Choice(name="Backgrounds", value="backgrounds"),
        app_commands.Choice(name="Layouts", value="layouts"),
        app_commands.Choice(name="Eventos", value="eventos"),
    ]
)
async def slash_loja(
    interaction: discord.Interaction,
    categoria: Optional[app_commands.Choice[str]] = None,
):
    cat_val = categoria.value if categoria else "todos"
    avatar_bytes = await obter_avatar_bytes(interaction.user, 512)
    view = LojaView(
        autor_id=interaction.user.id,
        guild_id=interaction.guild.id,
        categoria=cat_val,
        indice=0,
        membro=interaction.user,
        avatar_bytes=avatar_bytes,
    )
    embed, arq = view._montar_embed_e_arquivo()
    if arq:
        await interaction.response.send_message(embed=embed, file=arq, view=view)
    else:
        await interaction.response.send_message(embed=embed, view=view)
@bot.tree.command(
    name="loja-config",
    description="[DONO] Define o preço em Aura Coin de Título, Tema ou Background",
)
@app_commands.describe(
    tipo="Escolha entre Título, Tema, Background ou Layout",
    item="Chave/nome do item cadastrado",
    preco="Preço em Aura Coin (0 ou mais)",
)
@app_commands.choices(
    tipo=[
        app_commands.Choice(name="Título", value="titulo"),
        app_commands.Choice(name="Tema", value="tema"),
        app_commands.Choice(name="Background", value="background"),
        app_commands.Choice(name="Layout", value="layout"),
    ]
)
async def slash_loja_config(
    interaction: discord.Interaction,
    tipo: app_commands.Choice[str],
    item: str,
    preco: app_commands.Range[int, 0, 100_000_000],
):
    if not _tem_acesso_comando(interaction.user.id, "loja-config"): 
        await interaction.response.send_message(
            "❌ Apenas o dono do bot pode configurar preços da loja.", ephemeral=True
        )
        return

    chave = definir_preco_loja(tipo.value, item, int(preco))
    preco_fmt = f"{int(preco):,}".replace(",", ".")
    await interaction.response.send_message(
        f"✅ Preço da loja atualizado: **{tipo.name}** `{chave}` → **{preco_fmt} Aura Coin**.",
        ephemeral=True,
    )
@bot.tree.command(
    name="inventario",
    description="Exibe seus Títulos, Temas e Backgrounds comprados na loja",
)
async def slash_inventario(interaction: discord.Interaction):
    inv = get_inv_user(interaction.user.id)
    titulos_possuidos = inv.get("titulos", [])
    bgs_possuidos = inv.get("backgrounds", [])
    layouts_possuidos = inv.get("layouts", [])

    linhas_tit = []
    for t_id in titulos_possuidos:
        info = obter_titulo_catalogo(str(t_id))
        if info:
            rar_info = obter_info_raridade(info.get("raridade", "comum"))
            linhas_tit.append(
                f"• {rar_info['icone']} {formatar_titulo_com_icone(info.get('nome', ''), info.get('icone', ''))} (*{rar_info['nome']}*)"
            )
        else:
            linhas_tit.append(f"• {t_id}")

    linhas_temas = []
    catalogo_temas = obter_catalogo_temas()
    for tema_id in inv.get("temas", []):
        info_tema = catalogo_temas.get(str(tema_id).lower(), {})
        linhas_temas.append(f"• 🎨 {info_tema.get('nome', tema_id)}")

    linhas_bg = []
    for b in bgs_possuidos:
        raiz = _normalizar_nome_background(str(b))
        rar_info = obter_info_raridade(obter_raridade_background(raiz))
        linhas_bg.append(f"• {rar_info['icone']} `{raiz}.png` (*{rar_info['nome']}*)")

    linhas_layouts = [f"• 📐 {listar_layouts().get(str(k).lower(), {}).get('nome', k)}" for k in layouts_possuidos]

    emb = discord.Embed(
        title=f"🎒 Inventário de {interaction.user.display_name}",
        description=(
            "**🏷️ Títulos no inventário:**\n"
            + ("\n".join(linhas_tit) if linhas_tit else "*Nenhum título ainda.*")
            + "\n\n**🎨 Temas no inventário:**\n"
            + ("\n".join(linhas_temas) if linhas_temas else "*Nenhum tema ainda.*")
            + "\n\n**🖼️ Backgrounds no inventário:**\n"
            + ("\n".join(linhas_bg) if linhas_bg else "*Nenhum background ainda.*")
            + "\n\n**📐 Layouts no inventário:**\n"
            + ("\n".join(linhas_layouts) if linhas_layouts else "*Nenhum layout ainda.*")
        ),
        color=discord.Color.blurple(),
    )
    await interaction.response.send_message(embed=emb, ephemeral=True)
@bot.tree.command(
    name="editar-aura-coin",
    description="[DONO] Adiciona ou remove Aura Coin de um membro",
)
@app_commands.describe(
    acao="Escolha adicionar (add) ou remover (remove)",
    membro="Membro alvo",
    quantidade="Quantidade de Aura Coin",
)
@app_commands.choices(
    acao=[
        app_commands.Choice(name="Adicionar (add)", value="add"),
        app_commands.Choice(name="Remover (remove)", value="remove"),
    ]
)
async def slash_editar_aura_coin(
    interaction: discord.Interaction,
    acao: app_commands.Choice[str],
    membro: discord.Member,
    quantidade: app_commands.Range[int, 1, 100_000_000],
):
    if not _tem_acesso_comando(interaction.user.id, "editar-aura-coin"): 
        await interaction.response.send_message(
            "❌ Apenas o dono do bot pode usar este comando.", ephemeral=True
        )
        return

    econ = get_econ_user(interaction.guild.id, membro.id)
    saldo_atual = int(econ.get("aura", 0))
    qtd = int(quantidade)

    if acao.value == "add":
        econ["aura"] = saldo_atual + qtd
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(
            f"✨ Adicionados **+{qtd:,} Aura Coin** para {membro.mention}. "
            f"Novo saldo: **{econ['aura']:,} Aura Coin**.".replace(",", ".")
        )
    else:
        econ["aura"] = max(0, saldo_atual - qtd)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(
            f"➖ Removidos **-{qtd:,} Aura Coin** de {membro.mention}. "
            f"Novo saldo: **{econ['aura']:,} Aura Coin**.".replace(",", ".")
        )


# ---------------------------------------------------------------------------
# Divulgação automática da loja e de itens recém-cadastrados
# ---------------------------------------------------------------------------

def _ids_catalogo_completo() -> set[str]:
    itens = listar_itens_loja("todos", aplicar_rotacao=False)
    itens += listar_itens_loja("eventos", aplicar_rotacao=False)
    return {f"{item.get('tipo')}:{item.get('id')}" for item in itens}


def _formatar_embed_divulgacao(item: dict, novidade: bool = False):
    raridade = str(item.get("raridade_nome") or "Sem raridade")
    icone_raridade = str(item.get("raridade_icone") or "✨")
    nome = str(item.get("exibicao") or item.get("nome") or item.get("id") or "Item")
    titulo = ("🆕 NOVO ITEM • " if novidade else "🛍️ LOJA • ") + nome
    embed = discord.Embed(
        title=titulo[:256],
        description=str(item.get("descricao") or "Item disponível na loja.")[:4000],
        color=discord.Color.orange() if novidade else discord.Color.blurple(),
    )
    embed.add_field(name="Raridade", value=f"{icone_raridade} {raridade}", inline=True)
    preco = int(item.get("preco") or 0)
    preco_texto = f"{preco:,}".replace(",", ".") + " Aura Coin" if item.get("compravel", True) else "Não comprável"
    embed.add_field(name="Preço", value=preco_texto, inline=True)
    embed.add_field(name="Categoria", value=str(item.get("tipo", "item")).capitalize(), inline=True)
    embed.set_footer(text="Sousa Bot • Atualização da loja")
    arquivo = None
    caminho = item.get("caminho_bg")
    if caminho and os.path.isfile(caminho):
        try:
            arquivo = discord.File(caminho, filename=os.path.basename(caminho))
            embed.set_image(url=f"attachment://{os.path.basename(caminho)}")
        except (OSError, discord.HTTPException):
            arquivo = None
    return embed, arquivo


async def _enviar_itens_canal(canal, itens: list[dict], novidade: bool = False):
    enviados = 0
    for item in itens:
        embed, arquivo = _formatar_embed_divulgacao(item, novidade=novidade)
        try:
            if item.get("tipo") == "layout":
                guild = getattr(canal, "guild", None)
                membro_bot = getattr(guild, "me", None) if guild else None
                if membro_bot is not None:
                    try:
                        nivel = get_level_user(guild.id, membro_bot.id)
                        economia = get_econ_user(guild.id, membro_bot.id)
                        ranking = sorted(
                            dados_bot.get("levels", {}).get(str(guild.id), {}).items(),
                            key=lambda entry: (entry[1].get("level", 1), entry[1].get("xp", 0)),
                            reverse=True,
                        )
                        rank = next((i + 1 for i, (uid, _) in enumerate(ranking) if uid == str(membro_bot.id)), 1)
                        perfil_bot = dict(get_profile_user(membro_bot.id))
                        perfil_bot["layout"] = item.get("id")
                        avatar_bot = await obter_avatar_bytes(membro_bot, 512)
                        imagem = gerar_imagem_perfil_hd(
                            membro_bot, rank, int(nivel.get("level", 1)),
                            int(nivel.get("xp", 0)),
                            xp_para_proximo_nivel(int(nivel.get("level", 1))),
                            int(economia.get("aura", 0)), perfil_bot, avatar_bot,
                        )
                        if arquivo:
                            arquivo.close()
                        nome_preview = f"layout_bot_{item.get('id', 'preview')}.png"
                        arquivo = discord.File(imagem, filename=nome_preview)
                        embed.set_image(url=f"attachment://{nome_preview}")
                        embed.add_field(name="Demonstração", value="Prévia do layout aplicado ao perfil do Sousa Bot.", inline=False)
                    except Exception as erro_preview:
                        print(f"[LOJA-DIVULGACAO] Falha na prévia do perfil do bot: {erro_preview!r}")
            if arquivo:
                await canal.send(embed=embed, file=arquivo)
            else:
                await canal.send(embed=embed)
            enviados += 1
        except (discord.Forbidden, discord.HTTPException) as erro:
            print(f"[LOJA-DIVULGACAO] Não foi possível enviar item: {erro}")
        finally:
            if arquivo:
                try:
                    arquivo.close()
                except Exception:
                    pass
    return enviados


def _config_divulgacao_guild(guild_id: int) -> dict:
    configs = dados_bot.setdefault("shop_announcement_channels", {})
    return configs.setdefault(str(guild_id), {})


async def _configurar_canal_loja(guild_id: int, canal):
    cfg = _config_divulgacao_guild(guild_id)
    cfg["loja_channel"] = canal.id
    ciclo = int(datetime.datetime.now(datetime.timezone.utc).timestamp()) // LOJA_INTERVALO_SEGUNDOS
    cfg["loja_cycle"] = ciclo
    salvar_json(ARQUIVO_DADOS, dados_bot)
    itens = listar_itens_loja("todos") + listar_itens_loja("eventos")
    unicos = {}
    for item in itens:
        unicos[f"{item.get('tipo')}:{item.get('id')}"] = item
    await _enviar_itens_canal(canal, list(unicos.values()))


async def _configurar_canal_novidades(guild_id: int, canal):
    cfg = _config_divulgacao_guild(guild_id)
    cfg["novos_channel"] = canal.id
    dados_bot["shop_known_catalog_ids"] = sorted(_ids_catalogo_completo())
    salvar_json(ARQUIVO_DADOS, dados_bot)


async def _verificar_divulgacoes_loja():
    atuais = _ids_catalogo_completo()
    conhecidos = set(str(x) for x in dados_bot.get("shop_known_catalog_ids", []))
    if "shop_known_catalog_ids" not in dados_bot:
        dados_bot["shop_known_catalog_ids"] = sorted(atuais)
        salvar_json(ARQUIVO_DADOS, dados_bot)
    else:
        novos_ids = atuais - conhecidos
        if novos_ids:
            mapa = {}
            todos = listar_itens_loja("todos", aplicar_rotacao=False) + listar_itens_loja("eventos", aplicar_rotacao=False)
            for item in todos:
                mapa[f"{item.get('tipo')}:{item.get('id')}"] = item
            configs = dados_bot.setdefault("shop_announcement_channels", {})
            itens_novos = [mapa[chave] for chave in sorted(novos_ids) if chave in mapa]
            for cfg in list(configs.values()):
                canal = bot.get_channel(int(cfg.get("novos_channel") or 0))
                if canal and itens_novos:
                    await _enviar_itens_canal(canal, itens_novos, novidade=True)
            dados_bot["shop_known_catalog_ids"] = sorted(atuais)
            salvar_json(ARQUIVO_DADOS, dados_bot)

    ciclo_atual = int(datetime.datetime.now(datetime.timezone.utc).timestamp()) // LOJA_INTERVALO_SEGUNDOS
    configs = dados_bot.setdefault("shop_announcement_channels", {})
    for cfg in list(configs.values()):
        canal_id = int(cfg.get("loja_channel") or 0)
        if not canal_id or cfg.get("loja_cycle") == ciclo_atual:
            continue
        canal = bot.get_channel(canal_id)
        if not canal:
            continue
        itens = listar_itens_loja("todos") + listar_itens_loja("eventos")
        unicos = {}
        for item in itens:
            unicos[f"{item.get('tipo')}:{item.get('id')}"] = item
        await _enviar_itens_canal(canal, list(unicos.values()))
        cfg["loja_cycle"] = ciclo_atual
        salvar_json(ARQUIVO_DADOS, dados_bot)


@tasks.loop(seconds=60)
async def _loop_divulgacao_loja():
    await _verificar_divulgacoes_loja()


@_loop_divulgacao_loja.before_loop
async def _aguardar_bot_pronto_divulgacao():
    await bot.wait_until_ready()


@bot.listen("on_ready")
async def _iniciar_loop_divulgacao_loja():
    if not _loop_divulgacao_loja.is_running():
        _loop_divulgacao_loja.start()


def _somente_dono_divulgacao(user_id: int) -> bool:
    return int(user_id) == DONO_BOT_ID


@bot.tree.command(name="chat-loja", description="[DONO] Define o canal que recebe os itens da loja a cada reset")
@app_commands.describe(canal="Canal onde cada item da loja será enviado em uma mensagem separada")
async def slash_chat_loja(interaction: discord.Interaction, canal: discord.TextChannel):
    if not _somente_dono_divulgacao(interaction.user.id):
        await interaction.response.send_message("❌ Apenas o dono do bot pode usar este comando.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    await _configurar_canal_loja(interaction.guild_id, canal)
    await interaction.followup.send(f"✅ Canal da loja definido para {canal.mention}. Os itens atuais foram publicados individualmente.", ephemeral=True)


@bot.tree.command(name="novos-itens", description="[DONO] Define o canal que recebe anúncios de itens adicionados ao catálogo")
@app_commands.describe(canal="Canal onde os novos itens serão anunciados individualmente")
async def slash_novos_itens(interaction: discord.Interaction, canal: discord.TextChannel):
    if not _somente_dono_divulgacao(interaction.user.id):
        await interaction.response.send_message("❌ Apenas o dono do bot pode usar este comando.", ephemeral=True)
        return
    await _configurar_canal_novidades(interaction.guild_id, canal)
    await interaction.response.send_message(
        f"✅ Canal de novidades definido para {canal.mention}. A partir de agora, itens cadastrados pela primeira vez serão anunciados.",
        ephemeral=True,
    )


@bot.command(name="chat-loja")
async def prefix_chat_loja(ctx, canal: discord.TextChannel):
    if not _somente_dono_divulgacao(ctx.author.id):
        await ctx.reply("❌ Apenas o dono do bot pode usar este comando.")
        return
    await _configurar_canal_loja(ctx.guild.id, canal)
    await ctx.reply(f"✅ Canal da loja definido para {canal.mention}. Os itens atuais foram publicados individualmente.")


@bot.command(name="novos-itens")
async def prefix_novos_itens(ctx, canal: discord.TextChannel):
    if not _somente_dono_divulgacao(ctx.author.id):
        await ctx.reply("❌ Apenas o dono do bot pode usar este comando.")
        return
    await _configurar_canal_novidades(ctx.guild.id, canal)
    await ctx.reply(f"✅ Canal de novidades definido para {canal.mention}. Itens cadastrados daqui em diante serão anunciados.")
