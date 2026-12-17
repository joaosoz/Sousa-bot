"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import ast
import datetime
import math
import discord
from discord import app_commands
from discord.ext import commands
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@bot.tree.command(
    name="reactionrole",
    description="Cria uma mensagem com botões para membros pegarem/removerem cargos",
)
@app_commands.checks.has_permissions(manage_roles=True)
@app_commands.describe(
    titulo="Título do painel de cargos",
    descricao="Descrição exibida no painel",
    cargo_1="Primeiro cargo",
    rotulo_1="Texto do botão 1",
    emoji_1="Emoji opcional do botão 1",
    cargo_2="Segundo cargo (opcional)",
    rotulo_2="Texto do botão 2 (opcional)",
    emoji_2="Emoji opcional do botão 2",
    cargo_3="Terceiro cargo (opcional)",
    rotulo_3="Texto do botão 3 (opcional)",
    emoji_3="Emoji opcional do botão 3",
)
async def slash_reactionrole(
    interaction: discord.Interaction,
    titulo: str,
    descricao: str,
    cargo_1: discord.Role,
    rotulo_1: str,
    emoji_1: Optional[str] = None,
    cargo_2: Optional[discord.Role] = None,
    rotulo_2: Optional[str] = None,
    emoji_2: Optional[str] = None,
    cargo_3: Optional[discord.Role] = None,
    rotulo_3: Optional[str] = None,
    emoji_3: Optional[str] = None,
):
    pares = [
        (cargo_1, rotulo_1, emoji_1),
        (cargo_2, rotulo_2, emoji_2),
        (cargo_3, rotulo_3, emoji_3),
    ]
    opcoes: list[dict] = []
    for cargo, rotulo, emoji in pares:
        if cargo and rotulo:
            opcoes.append(
                {
                    "role_id": cargo.id,
                    "label": rotulo[:80],
                    "emoji": emoji.strip() if emoji else "",
                }
            )

    if not opcoes:
        await interaction.response.send_message(
            "❌ Informe pelo menos um cargo e um rótulo.", ephemeral=True
        )
        return

    embed = discord.Embed(
        title=titulo,
        description=descricao,
        color=discord.Color.blurple(),
    )
    view = ReactionRoleView(opcoes)
    msg = await interaction.channel.send(embed=embed, view=view)

    dados_bot["reaction_roles"][str(msg.id)] = opcoes
    salvar_json(ARQUIVO_DADOS, dados_bot)

    await interaction.response.send_message(
        "✅ Painel de Reaction Role criado com sucesso!", ephemeral=True
    )
@bot.tree.command(name="ping", description="Verifica a latência do bot")
async def slash_ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"Pong! 🏓 Latência: {round(bot.latency * 1000)}ms"
    )
@bot.tree.command(name="lista", description="Lista os membros humanos do servidor")
async def slash_lista(interaction: discord.Interaction):
    humanos = [m.display_name for m in interaction.guild.members if not m.bot]
    lista_texto = "\n".join(f"• {nome}" for nome in humanos[:30])
    total = len(humanos)

    embed = discord.Embed(
        title=f"Membros do Servidor ({total})",
        description=lista_texto or "Nenhum membro encontrado.",
        color=discord.Color.blue(),
    )
    if total > 30:
        embed.set_footer(text=f"Mostrando 30 de {total} membros.")
    await interaction.response.send_message(embed=embed)
@bot.tree.command(
    name="userinfo", description="Exibe informações de um membro do servidor"
)
@app_commands.describe(membro="Escolha o membro (deixe vazio para ver o seu)")
async def slash_userinfo(
    interaction: discord.Interaction, membro: Optional[discord.Member] = None
):
    membro = membro or interaction.user
    cargos = [cargo.mention for cargo in membro.roles if cargo.name != "@everyone"]
    cargos_texto = ", ".join(cargos) if cargos else "Nenhum cargo"

    embed = discord.Embed(
        title=f"Informações de {membro.display_name}",
        color=(
            membro.color
            if membro.color != discord.Color.default()
            else discord.Color.blue()
        ),
    )
    embed.set_thumbnail(url=membro.display_avatar.url)
    embed.add_field(name="Nome de usuário", value=membro.name, inline=True)
    embed.add_field(name="ID", value=str(membro.id), inline=True)
    embed.add_field(
        name="Conta criada em",
        value=membro.created_at.strftime("%d/%m/%Y às %H:%M"),
        inline=False,
    )
    if membro.joined_at:
        embed.add_field(
            name="Entrou no servidor em",
            value=membro.joined_at.strftime("%d/%m/%Y às %H:%M"),
            inline=False,
        )
    embed.add_field(name=f"Cargos ({len(cargos)})", value=cargos_texto, inline=False)

    await interaction.response.send_message(embed=embed)
@bot.tree.command(name="serverinfo", description="Exibe informações do servidor")
async def slash_serverinfo(interaction: discord.Interaction):
    guild = interaction.guild
    humanos = sum(1 for m in guild.members if not m.bot)
    bots = sum(1 for m in guild.members if m.bot)

    embed = discord.Embed(
        title=f"📊 {guild.name}",
        color=discord.Color.blurple(),
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    embed.add_field(name="ID", value=str(guild.id), inline=True)
    embed.add_field(
        name="Dono",
        value=guild.owner.mention if guild.owner else "Desconhecido",
        inline=True,
    )
    embed.add_field(
        name="Criado em",
        value=guild.created_at.strftime("%d/%m/%Y"),
        inline=True,
    )
    embed.add_field(
        name="Membros",
        value=f"Total: **{guild.member_count}**\nHumanos: **{humanos}** | Bots: **{bots}**",
        inline=True,
    )
    embed.add_field(
        name="Canais",
        value=f"Texto: **{len(guild.text_channels)}** | Voz: **{len(guild.voice_channels)}**",
        inline=True,
    )
    embed.add_field(name="Cargos", value=str(len(guild.roles)), inline=True)

    await interaction.response.send_message(embed=embed)
@bot.tree.command(name="avatar", description="Exibe o avatar de um usuário")
@app_commands.describe(usuario="Usuário para ver o avatar (padrão: você)")
async def slash_avatar(
    interaction: discord.Interaction, usuario: Optional[discord.User] = None
):
    usuario = usuario or interaction.user
    embed = discord.Embed(
        title=f"Avatar de {usuario.display_name}",
        color=discord.Color.purple(),
    )
    embed.set_image(url=usuario.display_avatar.url)
    await interaction.response.send_message(embed=embed)
@bot.tree.command(name="say", description="Envia uma mensagem pelo bot")
@app_commands.checks.has_permissions(manage_messages=True)
@app_commands.describe(
    mensagem="Texto da mensagem",
    canal="Canal de destino (padrão: canal atual)",
    embed="Enviar como embed? (padrão: não)",
)
async def slash_say(
    interaction: discord.Interaction,
    mensagem: str,
    canal: Optional[discord.TextChannel] = None,
    embed: bool = False,
):
    destino = canal or interaction.channel
    if embed:
        emb = discord.Embed(description=mensagem, color=discord.Color.blurple())
        await destino.send(embed=emb)
    else:
        await destino.send(mensagem)
    await interaction.response.send_message(
        f"✅ Mensagem enviada em {destino.mention}!", ephemeral=True
    )
class ConfigBoasVindasModal(discord.ui.Modal, title="Personalizar boas-vindas"):
    titulo = discord.ui.TextInput(label="Título do embed (vazio = sem título)", required=False, max_length=256)
    mensagem = discord.ui.TextInput(
        label="Mensagem", style=discord.TextStyle.paragraph, required=False,
        max_length=1800, placeholder="Use {user}, {username}, {server}, {member_count}"
    )
    rodape = discord.ui.TextInput(label="Rodapé", required=False, max_length=2048)
    thumbnail = discord.ui.TextInput(label="URL da thumbnail (opcional)", required=False, max_length=500)
    imagem = discord.ui.TextInput(label="URL da imagem grande (opcional)", required=False, max_length=500)

    def __init__(self, guild_id: int):
        super().__init__()
        self.guild_id = guild_id
        cfg = get_server_cfg(guild_id)
        w = cfg.get("welcome_message", {})
        self.titulo.default = w.get("title", "👋 Bem-vindo(a)!")
        self.mensagem.default = w.get("description", "Olá {user}, seja bem-vindo(a) ao **{server}**! Agora somos **{member_count}** membros.")
        self.rodape.default = w.get("footer", "")
        self.thumbnail.default = w.get("thumbnail", "")
        self.imagem.default = w.get("image", "")

    async def on_submit(self, interaction: discord.Interaction):
        cfg = get_server_cfg(self.guild_id)
        w = cfg.setdefault("welcome_message", {})
        w.update({"title": str(self.titulo.value), "description": str(self.mensagem.value),
                  "footer": str(self.rodape.value), "thumbnail": str(self.thumbnail.value),
                  "image": str(self.imagem.value)})
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message("✅ Mensagem de boas-vindas salva! Use **Pré-visualizar** no painel para conferir.", ephemeral=True)


class ConfigServidorView(discord.ui.View):
    def __init__(self, guild_id: int):
        super().__init__(timeout=300)
        self.guild_id = guild_id
        self.atualizar_botoes()

    def cfg(self):
        return get_server_cfg(self.guild_id)

    def atualizar_botoes(self):
        cfg = self.cfg()
        estados = [
            ("welcome_enabled", "Boas-vindas", "👋"),
            ("goodbye_enabled", "Mensagem de saída", "🚪"),
            ("autorole_enabled", "Auto-role", "🎭"),
            ("modlog_enabled", "Logs", "📋"),
        ]
        for key, nome, emoji in estados:
            botao = discord.ui.Button(label=f"{emoji} {nome}: {'ON' if cfg.get(key, True) else 'OFF'}",
                                      style=discord.ButtonStyle.success if cfg.get(key, True) else discord.ButtonStyle.secondary,
                                      row=0)
            async def callback(interaction: discord.Interaction, k=key):
                c = self.cfg()
                c[k] = not c.get(k, True)
                salvar_json(ARQUIVO_DADOS, dados_bot)
                self.atualizar_botoes()
                await interaction.response.edit_message(embed=self.embed(interaction.guild), view=self)
            botao.callback = callback
            self.add_item(botao)

    def embed(self, guild):
        cfg = self.cfg()
        def canal(k):
            cid = cfg.get(k)
            return f"<#\u200b{cid}>" if cid else "Não definido"
        cargo_id = cfg.get("autorole_id")
        cargo_texto = f"<@&{cargo_id}>" if cargo_id else "Não definido"
        return discord.Embed(
            title="⚙️ Configurações do servidor",
            description=(
                "Use os botões para ativar/desativar cada sistema. Os seletores abaixo alteram os canais e o cargo.\n\n"
                f"**Canal de boas-vindas:** {canal('boasvindas_id')}\n"
                f"**Canal de logs:** {canal('modlog_id')}\n"
                f"**Cargo automático:** {cargo_texto}\n\n"
                "**Personalização:** Configure título, mensagem, rodapé, thumbnail e imagem."
            ), color=discord.Color.blurple()
        )

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Apenas administradores podem alterar estas configurações.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="✏️ Editar boas-vindas", style=discord.ButtonStyle.primary, row=1)
    async def editar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ConfigBoasVindasModal(self.guild_id))

    @discord.ui.button(label="🖼️ Alternar Embed/Texto", style=discord.ButtonStyle.secondary, row=1)
    async def formato(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = self.cfg()
        cfg["welcome_embed"] = not cfg.get("welcome_embed", True)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(f"Formato de boas-vindas: **{'Embed' if cfg['welcome_embed'] else 'Texto normal'}**.", ephemeral=True)

    @discord.ui.button(label="👤 Mostrar/Ocultar avatar", style=discord.ButtonStyle.secondary, row=1)
    async def avatar(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = self.cfg()
        cfg["welcome_show_avatar"] = not cfg.get("welcome_show_avatar", True)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(f"Avatar na mensagem: **{'visível' if cfg['welcome_show_avatar'] else 'oculto'}**.", ephemeral=True)

    @discord.ui.button(label="👁️ Pré-visualizar", style=discord.ButtonStyle.success, row=1)
    async def preview(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = self.cfg(); w = cfg.get("welcome_message", {})
        texto = (w.get("description") or "Olá {user}, seja bem-vindo(a) ao **{server}**!")
        texto = texto.replace("{user}", interaction.user.mention).replace("{username}", interaction.user.name).replace("{server}", interaction.guild.name).replace("{member_count}", str(interaction.guild.member_count or 0))
        if cfg.get("welcome_embed", True):
            emb = discord.Embed(title=w.get("title") or None, description=texto or None, color=discord.Color.green())
            if w.get("footer"): emb.set_footer(text=w["footer"])
            if cfg.get("welcome_show_avatar", True): emb.set_thumbnail(url=interaction.user.display_avatar.url)
            elif w.get("thumbnail"): emb.set_thumbnail(url=w["thumbnail"])
            if w.get("image"): emb.set_image(url=w["image"])
            await interaction.response.send_message(embed=emb, ephemeral=True)
        else:
            await interaction.response.send_message(texto or "(mensagem vazia)", ephemeral=True)

    @discord.ui.select(
    cls=discord.ui.ChannelSelect,
    channel_types=[discord.ChannelType.text],
    placeholder="Selecionar canal de boas-vindas",
    row=2)
    async def canal_boasvindas(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        self.cfg()["boasvindas_id"] = select.values[0].id
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.edit_message(embed=self.embed(interaction.guild), view=self)

    @discord.ui.select(
    cls=discord.ui.ChannelSelect,channel_types=[discord.ChannelType.text], placeholder="Selecionar canal de logs", row=3)
    async def canal_logs(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        self.cfg()["modlog_id"] = select.values[0].id
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.edit_message(embed=self.embed(interaction.guild), view=self)

    @discord.ui.select(
    cls=discord.ui.RoleSelect,
    placeholder="Selecionar cargo automático",
    row=4
)
    async def cargo_auto(self, interaction: discord.Interaction, select: discord.ui.RoleSelect):
        self.cfg()["autorole_id"] = select.values[0].id
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.edit_message(embed=self.embed(interaction.guild), view=self)


@bot.tree.command(name="config-servidor", description="Abre o painel interativo de configuração do servidor")
@app_commands.checks.has_permissions(administrator=True)
async def slash_config_servidor(interaction: discord.Interaction):
    view = ConfigServidorView(interaction.guild.id)
    await interaction.response.send_message(embed=view.embed(interaction.guild), view=view, ephemeral=True)


@bot.tree.command(
    name="servidores-bot",
    description="Lista os servidores onde o bot está"
)
async def servidores_bot(interaction: discord.Interaction):
    if not _tem_acesso_comando(interaction.user.id, "servidores-bot"):
        return await interaction.response.send_message(
            "❌ Apenas o dono do bot pode usar este comando.",
            ephemeral=True
        )

    servidores = sorted(bot.guilds, key=lambda g: g.name.lower())

    if not servidores:
        return await interaction.response.send_message(
            "O bot não está em nenhum servidor.",
            ephemeral=True
        )

    paginas = []
    for inicio in range(0, len(servidores), 15):
        grupo = servidores[inicio:inicio + 15]
        texto = "\n".join(
            f"**{i + inicio + 1}.** {guild.name}\n"
            f"ID: `{guild.id}` | Membros: {guild.member_count or 0}"
            for i, guild in enumerate(grupo)
        )
        paginas.append(texto)

    pagina = 0

    embed = discord.Embed(
        title="🌐 Servidores do bot",
        description=paginas[pagina],
        color=discord.Color.blurple()
    )
    embed.set_footer(
        text=f"Página {pagina + 1}/{len(paginas)} • Total: {len(servidores)} servidores"
    )

    await interaction.response.send_message(embed=embed, ephemeral=True)
    
def _fmt(valor: int) -> str:
    return f"{int(valor):,}".replace(",", ".")


def _avaliar_expressao(expressao: str) -> float:
    """Calculadora segura: aceita apenas operações aritméticas."""
    arvore = ast.parse(expressao, mode="eval")
    operadores = {
        ast.Add: lambda a, b: a + b,
        ast.Sub: lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b,
        ast.FloorDiv: lambda a, b: a // b,
        ast.Mod: lambda a, b: a % b,
        ast.Pow: lambda a, b: a ** b,
    }
    unarios = {ast.UAdd: lambda a: +a, ast.USub: lambda a: -a}

    def visitar(no):
        if isinstance(no, ast.Expression):
            return visitar(no.body)
        if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)) and not isinstance(no.value, bool):
            return no.value
        if isinstance(no, ast.BinOp) and type(no.op) in operadores:
            a, b = visitar(no.left), visitar(no.right)
            if isinstance(no.op, ast.Pow) and abs(b) > 100:
                raise ValueError("Expoente muito grande.")
            resultado = operadores[type(no.op)](a, b)
            if not math.isfinite(float(resultado)) or abs(resultado) > 10**100:
                raise ValueError("Resultado fora do limite.")
            return resultado
        if isinstance(no, ast.UnaryOp) and type(no.op) in unarios:
            return unarios[type(no.op)](visitar(no.operand))
        raise ValueError("Expressão contém operação não permitida.")

    resultado = visitar(arvore)
    if not math.isfinite(float(resultado)):
        raise ValueError("Resultado inválido.")
    return resultado


@bot.tree.command(name="calcular", description="Calcula uma expressão matemática")
@app_commands.describe(expressao="Ex.: (250 + 50) * 2 / 3")
async def slash_calcular(interaction: discord.Interaction, expressao: str):
    try:
        resultado = _avaliar_expressao(expressao)
        await interaction.response.send_message(f"🧮 `{expressao}` = **{resultado:,.10g}**".replace(",", "X").replace(".", ",").replace("X", "."))
    except Exception as erro:
        await interaction.response.send_message(f"❌ Não consegui calcular: {erro}", ephemeral=True)


@bot.command(name="calc",aliases=["matematica","calcular","matemática","math",])
async def prefix_calcular(ctx: commands.Context, *, expressao: str):
    try:
        resultado = _avaliar_expressao(expressao)
        await ctx.reply(f"🧮 `{expressao}` = **{resultado:,.10g}**".replace(",", "X").replace(".", ",").replace("X", "."))
    except Exception as erro:
        await ctx.reply(f"❌ Não consegui calcular: {erro}")


@bot.tree.command(name="prefixo", description="Define o prefixo de comandos deste servidor")
@app_commands.describe(novo_prefixo="Novo prefixo (1 a 5 caracteres)")
async def slash_prefixo(interaction: discord.Interaction, novo_prefixo: str):
    if not interaction.guild or not interaction.user.guild_permissions.administrator:
        return await interaction.response.send_message("❌ Apenas administradores do servidor podem alterar o prefixo.", ephemeral=True)
    if not 1 <= len(novo_prefixo) <= 5 or any(ch.isspace() for ch in novo_prefixo):
        return await interaction.response.send_message("❌ O prefixo não pode conter espaços.", ephemeral=True)
    dados_bot.setdefault("prefixos_servidores", {})[str(interaction.guild.id)] = novo_prefixo
    salvar_json(ARQUIVO_DADOS, dados_bot)
    await interaction.response.send_message(f"✅ Prefixo deste servidor atualizado para `{novo_prefixo}`.", ephemeral=True)

@bot.command(name="ping")
async def prefix_ping(ctx: commands.Context):
    await ctx.reply(
        f"Pong! 🏓 Latência: {round(bot.latency * 1000)}ms"
    )


@bot.command(name="lista",aliases=["membros",])
async def prefix_lista(ctx: commands.Context):
    humanos = [m.display_name for m in ctx.guild.members if not m.bot]
    lista_texto = "\n".join(f"• {nome}" for nome in humanos[:30])
    total = len(humanos)

    embed = discord.Embed(
        title=f"Membros do Servidor ({total})",
        description=lista_texto or "Nenhum membro encontrado.",
        color=discord.Color.blue()
    )

    if total > 30:
        embed.set_footer(text=f"Mostrando 30 de {total} membros.")

    await ctx.reply(embed=embed)


@bot.command(name="avatar")
async def prefix_avatar(ctx: commands.Context, usuario: Optional[discord.User] = None):
    usuario = usuario or ctx.author

    embed = discord.Embed(
        title=f"Avatar de {usuario.display_name}",
        color=discord.Color.purple()
    )
    embed.set_image(url=usuario.display_avatar.url)

    await ctx.reply(embed=embed)


@bot.command(name="serverinfo", aliases=["servidor info","info servidor"])
async def prefix_serverinfo(ctx: commands.Context):
    guild = ctx.guild

    humanos = sum(1 for m in guild.members if not m.bot)
    bots = sum(1 for m in guild.members if m.bot)

    embed = discord.Embed(
        title=f"📊 {guild.name}",
        color=discord.Color.blurple(),
        timestamp=datetime.datetime.now(datetime.timezone.utc)
    )

    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)

    embed.add_field(name="ID", value=str(guild.id), inline=True)
    embed.add_field(
        name="Dono",
        value=guild.owner.mention if guild.owner else "Desconhecido",
        inline=True
    )
    embed.add_field(
        name="Criado em",
        value=guild.created_at.strftime("%d/%m/%Y"),
        inline=True
    )
    embed.add_field(
        name="Membros",
        value=f"Total: **{guild.member_count}**\nHumanos: **{humanos}** | Bots: **{bots}**",
        inline=True
    )
    embed.add_field(
        name="Canais",
        value=f"Texto: **{len(guild.text_channels)}** | Voz: **{len(guild.voice_channels)}**",
        inline=True
    )
    embed.add_field(name="Cargos", value=str(len(guild.roles)), inline=True)

    await ctx.reply(embed=embed)