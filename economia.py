"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import datetime
from discord.ext import tasks
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@bot.tree.command(
    name="saldo", description="Consulta seu saldo ou o de outro membro em Aura Coin"
)
@app_commands.describe(membro="Membro para consultar o saldo")
async def slash_saldo(
    interaction: discord.Interaction, membro: Optional[discord.Member] = None
):
    alvo = membro or interaction.user
    econ = get_econ_user(interaction.guild.id, alvo.id)
    embed = discord.Embed(
        title=f"✨ Carteira de {alvo.display_name}",
        description=f"Saldo atual: **{econ['aura']:,} Aura Coin**".replace(",", "."),
        color=discord.Color.gold(),
    )
    embed.set_thumbnail(url=alvo.display_avatar.url)
    await interaction.response.send_message(embed=embed)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@bot.tree.command(name="daily", description="Resgate sua recompensa diária de Aura Coin")
async def slash_daily(interaction: discord.Interaction):
    econ = get_econ_user(interaction.guild_id, interaction.user.id)
    hoje = datetime.date.today().isoformat()

    if econ.get("last_daily") == hoje:
        await interaction.response.send_message(
            "⏳ Você já resgatou seu **Aura Coin** diário hoje! Volte amanhã.",
            ephemeral=True,
        )
        return

    valor = random.randint(500, 8000)
    econ["aura"] += valor
    registrar_transacao(interaction.user.id, "daily_trabalho", valor, "entrada", "Recebeu a recompensa diária", interaction.guild_id)
    econ["last_daily"] = hoje
    econ["daily_aviso_8"] = ""
    econ["daily_ultima_taxa"] = ""
    salvar_json(ARQUIVO_DADOS, dados_bot)

    await interaction.response.send_message(
        f"🎁 Você resgatou **+{valor} Aura Coin**! Novo saldo: **{econ['aura']:,} Aura Coin**.".replace(
            ",", "."
        )
    )
@bot.tree.command(name="trabalhar", description="Trabalhe para ganhar Aura Coin")
async def slash_trabalhar(interaction: discord.Interaction):
    econ = get_econ_user(interaction.guild.id, interaction.user.id)
    agora_ts = datetime.datetime.now(datetime.timezone.utc).timestamp()
    ultimo_ts = float(econ.get("last_work") or 0.0)
    cooldown = 30 * 60

    if agora_ts - ultimo_ts < cooldown:
        restante = int(cooldown - (agora_ts - ultimo_ts))
        mins, segs = divmod(restante, 60)
        await interaction.response.send_message(
            f"😴 Você precisa descansar por **{mins}m {segs}s** antes de trabalhar novamente.",
            ephemeral=True,
        )
        return

    trabalhos = [
        ("forjou um cristal de aura", random.randint(70, 1400)),
        ("organizou o inventário da guilda", random.randint(60, 1200)),
        ("ajudou novos aventureiros no servidor", random.randint(80, 150)),
        ("coletou fragmentos raros", random.randint(75, 1350)),
    ]
    acao, ganho = random.choice(trabalhos)
    econ["aura"] += ganho
    registrar_transacao(interaction.user.id, "daily_trabalho", ganho, "entrada", f"Recebeu por trabalhar: {acao}", interaction.guild.id)
    econ["last_work"] = str(agora_ts)
    salvar_json(ARQUIVO_DADOS, dados_bot)

    await interaction.response.send_message(
        f"💼 Você {acao} e recebeu **+{ganho} Aura Coin**!"
    )
@bot.tree.command(name="pagar", description="Transfira Aura Coin para outro membro")
@app_commands.describe(membro="Membro que receberá", valor="Quantidade de Aura Coin")
async def slash_pagar(
    interaction: discord.Interaction,
    membro: discord.Member,
    valor: app_commands.Range[int, 1, 1_000_000],
):
    if membro.id == interaction.user.id or membro.bot:
        await interaction.response.send_message(
            "❌ Escolha um membro humano válido diferente de você.", ephemeral=True
        )
        return

    remetente = get_econ_user(interaction.guild.id, interaction.user.id)
    if remetente["aura"] < valor:
        await interaction.response.send_message(
            "❌ Você não tem **Aura Coin** suficiente para essa transferência.",
            ephemeral=True,
        )
        return

    destinatario = get_econ_user(interaction.guild.id, membro.id)
    remetente["aura"] -= valor
    destinatario["aura"] += valor
    registrar_transacao(interaction.user.id, "pagamentos", valor, "saida", f"Enviou Aura Coin para {membro.display_name}", interaction.guild.id, membro.id)
    registrar_transacao(membro.id, "pagamentos", valor, "entrada", f"Recebeu Aura Coin de {interaction.user.display_name}", interaction.guild.id, interaction.user.id)
    salvar_json(ARQUIVO_DADOS, dados_bot)

    await interaction.response.send_message(
        f"💸 {interaction.user.mention} transferiu **{valor:,} Aura Coin** para {membro.mention}!".replace(
            ",", "."
        )
    )
async def _editar_mensagem_drop(mensagem, **kwargs):
    """Edita a mensagem do drop sem derrubar a task se ela foi apagada."""
    if mensagem is None:
        return False
    try:
        await mensagem.edit(**kwargs)
        return True
    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
        # A mensagem pode ter sido apagada, ou o bot pode ter perdido acesso.
        return False

def _embed_resultado_drop(titulo: str, vencedores: list[int], valor_por_pessoa: int, observacao: str = ""):
    """Monta o resumo final do drop com vencedores e total distribuído."""
    total = len(vencedores) * valor_por_pessoa
    mencoes = ", ".join(f"<@{uid}>" for uid in vencedores) if vencedores else "Ninguém ganhou desta vez."
    descricao = f"**Vencedores:** {mencoes}\n"
    descricao += f"**Aura Coin por vencedor:** {valor_por_pessoa:,}\n".replace(",", ".")
    descricao += f"**Total distribuído:** {total:,} Aura Coin".replace(",", ".")
    if observacao:
        descricao += f"\n\n{observacao}"
    embed = discord.Embed(title=f"🏆 {titulo}", description=descricao, color=discord.Color.gold())
    embed.set_footer(text="Drop encerrado automaticamente")
    return embed


async def _publicar_resultado_drop(mensagem, embed):
    """Publica o resultado em uma NOVA mensagem, separada da mensagem do drop."""
    if mensagem is None:
        return False
    try:
        await mensagem.channel.send(embed=embed)
        return True
    except (discord.NotFound, discord.Forbidden, discord.HTTPException):
        return False


def _timestamp_relativo(segundos: int = 60) -> int:
    return int(datetime.datetime.now(datetime.timezone.utc).timestamp()) + segundos


class ModalCriarDrop(discord.ui.Modal, title="Configurar drop"):
    titulo = discord.ui.TextInput(label="Título / pergunta (opcional)", required=False, max_length=180)
    valor = discord.ui.TextInput(label="Aura Coin por vencedor", placeholder="Ex.: 500", required=True, max_length=12)
    quantidade = discord.ui.TextInput(label="Quantidade de alternativas/vencedores (opcional)", placeholder="Padrão: 1 vencedor ou 2 alternativas", required=False, max_length=2)
    alternativas = discord.ui.TextInput(label="Alternativas (uma por linha, sem letras)", style=discord.TextStyle.paragraph, required=False, max_length=4000)

    def __init__(self, tipo: str, criador_id: int):
        super().__init__()
        self.tipo = tipo
        self.criador_id = criador_id
        if tipo in ("normal", "sorteio"):
            self.quantidade.label = "Quantidade de vencedores (1 a 25)"
            self.quantidade.placeholder = "Ex.: 3"
            self.alternativas.label = "Alternativas não necessárias"

    async def on_submit(self, interaction: discord.Interaction):
        try:
            valor = int(str(self.valor.value).strip())
            qtd = int(str(self.quantidade.value).strip() or "1")
        except ValueError:
            await interaction.response.send_message("Informe números válidos para a recompensa e quantidade.", ephemeral=True)
            return
        if not 1 <= valor <= 100_000_000:
            await interaction.response.send_message("A recompensa deve estar entre 1 e 100.000.000 Aura Coin.", ephemeral=True)
            return
        nomes = {"normal": "Drop normal", "mais": "Drop de mais votado", "menos": "Drop de menos votado", "escolha": "Drop de escolha", "sorteio": "Drop de sorteio"}
        titulo = str(self.titulo.value).strip() or nomes[self.tipo]
        if self.tipo in ("normal", "sorteio"):
            if not 1 <= qtd <= 25:
                await interaction.response.send_message("A quantidade de vencedores deve ficar entre 1 e 25.", ephemeral=True)
                return
            view = ViewDropNormal(valor, qtd, self.criador_id, interaction.guild_id, sorteio=(self.tipo == "sorteio"), titulo=titulo)
            descricao = f"**Recompensa:** {valor:,} Aura Coin por pessoa\n**Vencedores:** {qtd}\n**Tempo:** <t:{_timestamp_relativo()}:R>\n\n" + ("Clique em Participar. O sorteio será realizado automaticamente." if self.tipo == "sorteio" else "Clique em Resgatar antes do prazo.")
        else:
            linhas = [x.strip() for x in str(self.alternativas.value).splitlines() if x.strip()]
            if not 2 <= qtd <= 25:
                await interaction.response.send_message("A quantidade de alternativas deve ficar entre 2 e 25.", ephemeral=True)
                return
            if len(linhas) != qtd:
                await interaction.response.send_message(f"Você definiu {qtd} alternativas, mas escreveu {len(linhas)}. Escreva exatamente uma por linha.", ephemeral=True)
                return
            if len(set(x.casefold() for x in linhas)) != len(linhas):
                await interaction.response.send_message("Não repita alternativas.", ephemeral=True)
                return
            view = ViewDropVotacao(valor, linhas, self.criador_id, self.tipo, interaction.guild_id, titulo=titulo)
            descricao = f"**Recompensa:** {valor:,} Aura Coin para cada vencedor\n**Tempo para votar:** <t:{_timestamp_relativo()}:R>\n\nEscolha uma alternativa nos botões abaixo. Cada pessoa pode votar uma vez."
        embed = discord.Embed(title=f"🎁 {titulo}", description=descricao.replace(",", "."), color=discord.Color.gold())
        embed.set_footer(text=f"Drop criado por {interaction.user.display_name} • duração: 1 minuto")
        await interaction.response.send_message("Drop publicado!", ephemeral=True)
        view.mensagem = await interaction.channel.send(embed=embed, view=view)


class ViewMenuDrop(discord.ui.View):
    def __init__(self, criador_id: int):
        super().__init__(timeout=180)
        self.criador_id = criador_id
        tipos = [
            ("Drop normal", "normal", discord.ButtonStyle.success, "🎁"),
            ("Mais votado", "mais", discord.ButtonStyle.primary, "📈"),
            ("Menos votado", "menos", discord.ButtonStyle.primary, "📉"),
            ("Drop de escolha", "escolha", discord.ButtonStyle.primary, "🎯"),
            ("Drop de sorteio", "sorteio", discord.ButtonStyle.secondary, "🎲"),
        ]
        for label, tipo, estilo, emoji in tipos:
            botao = discord.ui.Button(label=label, style=estilo, emoji=emoji)
            async def callback(interaction: discord.Interaction, tipo_drop=tipo):
                if interaction.user.id != self.criador_id:
                    await interaction.response.send_message("Somente quem abriu este menu pode criar o drop.", ephemeral=True)
                    return
                await interaction.response.send_modal(ModalCriarDrop(tipo_drop, self.criador_id))
            botao.callback = callback
            self.add_item(botao)


class ViewDropNormal(discord.ui.View):
    def __init__(self, valor: int, vencedores: int, criador_id: int, guild_id: int, sorteio: bool = False, titulo: str = "Drop"):
        super().__init__(timeout=60)
        self.valor, self.vencedores, self.criador_id = valor, vencedores, criador_id
        self.guild_id, self.sorteio, self.titulo = guild_id, sorteio, titulo
        self.participantes = set()
        self.mensagem = None
        self.encerrado = False
        self.add_item(self.BotaoParticipar())

    async def on_timeout(self):
        if self.encerrado:
            return
        self.encerrado = True
        ganhadores = []
        if self.sorteio:
            ganhadores = random.sample(list(self.participantes), min(self.vencedores, len(self.participantes)))
            for uid in ganhadores:
                carteira = get_econ_user(self.guild_id, uid)
                carteira["aura"] = int(carteira.get("aura", 0)) + self.valor
                registrar_transacao(uid, "drops", self.valor, "entrada", f"Recebeu recompensa do drop: {self.titulo}", self.guild_id)
            salvar_json(ARQUIVO_DADOS, dados_bot)
        else:
            # No drop normal, a recompensa já foi entregue no momento do resgate.
            ganhadores = list(self.participantes)
        for uid_vencedor in ganhadores:
            registrar_estatistica_conquista(uid_vencedor, "drop_vitorias")
            if len(self.participantes) <= 1:
                registrar_estatistica_conquista(uid_vencedor, "drop_vitorias_com_uma_entrada")
        for item in self.children:
            item.disabled = True
        obs = "Sorteio realizado." if self.sorteio else "Drop de resgate encerrado."
        embed = _embed_resultado_drop(self.titulo, ganhadores, self.valor, obs)
        await _editar_mensagem_drop(self.mensagem, view=self)
        await _publicar_resultado_drop(self.mensagem, embed)

    class BotaoParticipar(discord.ui.Button):
        def __init__(self):
            super().__init__(label="Participar" if False else "Resgatar / Participar", style=discord.ButtonStyle.success, emoji="🎁")
        async def callback(self, interaction: discord.Interaction):
            view = self.view
            if view.encerrado:
                await interaction.response.send_message("Este drop já foi encerrado.", ephemeral=True)
                return
            if interaction.user.bot:
                await interaction.response.send_message("Bots não podem participar.", ephemeral=True)
                return
            if interaction.user.id in view.participantes:
                await interaction.response.send_message("Você já participou deste drop.", ephemeral=True)
                return
            if not view.sorteio and len(view.participantes) >= view.vencedores:
                await interaction.response.send_message("Este drop já foi totalmente resgatado.", ephemeral=True)
                return
            view.participantes.add(interaction.user.id)
            registrar_estatistica_conquista(interaction.user.id, "drop_participacoes")
            if not view.sorteio:
                carteira = get_econ_user(view.guild_id, interaction.user.id)
                carteira["aura"] = int(carteira.get("aura", 0)) + view.valor
                registrar_transacao(interaction.user.id, "drops", view.valor, "entrada", f"Resgatou recompensa do drop: {view.titulo}", view.guild_id)
                salvar_json(ARQUIVO_DADOS, dados_bot)
                await interaction.response.send_message(f"Você recebeu **+{view.valor:,} Aura Coin**! Saldo: **{carteira['aura']:,} AC**.".replace(",", "."), ephemeral=True)
                if len(view.participantes) >= view.vencedores:
                    # Bloqueia novos resgates, mas mantém o temporizador ativo para
                    # publicar o resultado em uma mensagem separada ao completar 1 minuto.
                    for item in view.children:
                        item.disabled = True
                    await interaction.message.edit(view=view)
            else:
                await interaction.response.send_message("Você está participando do sorteio! O resultado sai automaticamente ao fim de 1 minuto.", ephemeral=True)


class ViewDropVotacao(discord.ui.View):
    def __init__(self, valor: int, alternativas: list[str], criador_id: int, tipo: str, guild_id: int, titulo: str = "Drop"):
        super().__init__(timeout=60)
        self.valor, self.alternativas, self.criador_id, self.tipo, self.titulo = valor, alternativas, criador_id, tipo, titulo
        self.guild_id = guild_id
        self.votos = {}
        self.encerrado = False
        self.mensagem = None
        for i, alternativa in enumerate(alternativas):
            botao = discord.ui.Button(label=alternativa[:80], style=discord.ButtonStyle.primary, row=i // 5)
            async def votar(interaction: discord.Interaction, indice=i):
                if self.encerrado:
                    await interaction.response.send_message("A votação já foi encerrada.", ephemeral=True)
                    return
                if interaction.user.bot:
                    await interaction.response.send_message("Bots não podem votar.", ephemeral=True)
                    return
                if interaction.user.id in self.votos:
                    await interaction.response.send_message("Você já votou neste drop.", ephemeral=True)
                    return
                self.votos[interaction.user.id] = indice
                registrar_estatistica_conquista(interaction.user.id, "drop_participacoes")
                await interaction.response.send_message(f"Voto registrado em **{self.alternativas[indice]}**!", ephemeral=True)
            botao.callback = votar
            self.add_item(botao)

    async def on_timeout(self):
        if self.encerrado:
            return
        self.encerrado = True
        if self.tipo == "escolha":
            for item in self.children:
                item.disabled = True
            view_corretas = ViewEscolherCorreta(self)
            view_corretas.mensagem = self.mensagem
            await _editar_mensagem_drop(
                self.mensagem,
                content=f"⏰ Tempo de votação encerrado! O criador tem até <t:{_timestamp_relativo()}:R> para escolher a alternativa correta nos botões abaixo.",
                view=view_corretas,
            )
            return
        if not self.votos:
            for item in self.children:
                item.disabled = True
            embed = _embed_resultado_drop(self.titulo, [], self.valor, "A votação terminou sem participantes.")
            await _editar_mensagem_drop(self.mensagem, view=self)
            await _publicar_resultado_drop(self.mensagem, embed)
            return
        contagem = {i: list(self.votos.values()).count(i) for i in range(len(self.alternativas))}
        alvo = max(contagem.values()) if self.tipo == "mais" else min(contagem.values())
        await self.premiar({i for i, total in contagem.items() if total == alvo})

    async def premiar(self, vencedoras: set[int]):
        premiados = [uid for uid, voto in self.votos.items() if voto in vencedoras]
        for uid in premiados:
            carteira = get_econ_user(self.guild_id, uid)
            carteira["aura"] = int(carteira.get("aura", 0)) + self.valor
            registrar_transacao(uid, "drops", self.valor, "entrada", f"Recebeu recompensa do drop: {self.titulo}", self.guild_id)
            registrar_estatistica_conquista(uid, "drop_vitorias")
            if self.tipo == "escolha":
                registrar_estatistica_conquista(uid, "drop_escolhas_corretas")
            if len(self.votos) <= 1:
                registrar_estatistica_conquista(uid, "drop_vitorias_com_uma_entrada")
        salvar_json(ARQUIVO_DADOS, dados_bot)
        for item in self.children:
            item.disabled = True
        self.encerrado = True
        nomes = ", ".join(self.alternativas[i] for i in sorted(vencedoras))
        embed = _embed_resultado_drop(self.titulo, premiados, self.valor, f"Alternativa(s) vencedora(s): **{nomes}**")
        await _editar_mensagem_drop(self.mensagem, view=self)
        await _publicar_resultado_drop(self.mensagem, embed)


class ViewEscolherCorreta(discord.ui.View):
    def __init__(self, drop: ViewDropVotacao):
        super().__init__(timeout=60)
        self.drop = drop
        self.mensagem = None
        for i, alternativa in enumerate(drop.alternativas):
            botao = discord.ui.Button(label=alternativa[:80], style=discord.ButtonStyle.success, row=i // 5)
            async def callback(interaction: discord.Interaction, indice=i):
                if interaction.user.id != drop.criador_id:
                    await interaction.response.send_message("Somente o criador pode definir a resposta correta.", ephemeral=True)
                    return
                premiados = [uid for uid, voto in drop.votos.items() if voto == indice]
                for uid in premiados:
                    carteira = get_econ_user(drop.guild_id, uid)
                    carteira["aura"] = int(carteira.get("aura", 0)) + drop.valor
                    registrar_transacao(uid, "drops", drop.valor, "entrada", f"Recebeu recompensa do drop: {drop.titulo}", drop.guild_id)
                    registrar_estatistica_conquista(uid, "drop_vitorias")
                    registrar_estatistica_conquista(uid, "drop_escolhas_corretas")
                    if len(drop.votos) <= 1:
                        registrar_estatistica_conquista(uid, "drop_vitorias_com_uma_entrada")
                salvar_json(ARQUIVO_DADOS, dados_bot)
                for item in self.children:
                    item.disabled = True
                embed = _embed_resultado_drop(drop.titulo, premiados, drop.valor, f"Resposta correta: **{drop.alternativas[indice]}**")
                await interaction.response.edit_message(content="✅ Resposta correta definida. O resultado foi publicado em uma mensagem separada.", view=self)
                await _publicar_resultado_drop(drop.mensagem, embed)
                self.stop()
            botao.callback = callback
            self.add_item(botao)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        embed = _embed_resultado_drop(
            self.drop.titulo, [], self.drop.valor,
            "O criador não definiu a alternativa correta dentro do prazo. Nenhuma recompensa foi distribuída."
        )
        await _editar_mensagem_drop(self.mensagem, view=self)
        await _publicar_resultado_drop(self.mensagem, embed)


@bot.tree.command(name="drop", description="Abre o menu interativo para criar drops de Aura Coin")
async def slash_drop(interaction: discord.Interaction):
    if not _tem_acesso_comando(interaction.user.id, "drop"):
        await interaction.response.send_message("Apenas o dono do bot pode criar drops de Aura Coin.", ephemeral=True)
        return
    embed = discord.Embed(title="🎁 Criador de Drops", description="Escolha o tipo de drop que deseja criar.", color=discord.Color.gold())
    await interaction.response.send_message(embed=embed, view=ViewMenuDrop(interaction.user.id), ephemeral=True)


# ---------------------------------------------------------------------------
# Histórico de transações de Aura Coin
# ---------------------------------------------------------------------------
CATEGORIAS_TRANSACOES = {
    "todas": ("Todas", None),
    "drops": ("Drops", "drops"),
    "daily_trabalho": ("Daily e trabalho", "daily_trabalho"),
    "compras": ("Compras na loja", "compras"),
    "reservas": ("Reservas e taxas", "reservas"),
    "pagamentos": ("Pagamentos", "pagamentos"),
    "mines": ("Mines", "mines"),
}

def _formatar_transacao(registro: dict) -> str:
    ts = int(registro.get("timestamp", 0) or 0)
    data = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)
    data_txt = data.strftime("%d/%m/%Y %H:%M")
    relativo = f"<t:{ts}:R>" if ts else "data desconhecida"
    valor = int(registro.get("valor", 0) or 0)
    entrada = registro.get("direcao") == "entrada"
    simbolo = "💵" if entrada else "💸"
    verbo = "Recebeu" if entrada else "Enviou/Pagou"
    desc = str(registro.get("descricao", "Movimentação de Aura Coin"))
    return f"`[{data_txt}]` | {relativo} {simbolo} **{verbo} {valor:,} Aura Coin** — {desc}".replace(",", ".")

class TransacoesView(discord.ui.View):
    def __init__(self, autor_id: int, alvo_id: int, nome_alvo: str):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.alvo_id = alvo_id
        self.nome_alvo = nome_alvo
        self.filtro = "todas"
        self.pagina = 0
        opcoes = [discord.SelectOption(label=nome, value=chave, default=(chave == "todas")) for chave, (nome, _) in CATEGORIAS_TRANSACOES.items()]
        self.select = discord.ui.Select(placeholder="Filtrar transações", min_values=1, max_values=1, options=opcoes, row=1)
        self.select.callback = self._selecionar
        self.add_item(self.select)

    def _registros(self):
        registros = dados_bot.get("transacoes_aura", {}).get(str(self.alvo_id), [])
        categoria = CATEGORIAS_TRANSACOES[self.filtro][1]
        filtrados = [r for r in registros if isinstance(r, dict) and (categoria is None or r.get("categoria") == categoria)]
        return sorted(filtrados, key=lambda r: int(r.get("timestamp", 0) or 0), reverse=True)

    def montar_embed(self):
        registros = self._registros()
        total = len(registros)
        paginas = max(1, (total + 9) // 10)
        self.pagina = max(0, min(self.pagina, paginas - 1))
        inicio = self.pagina * 10
        linhas = [_formatar_transacao(r) for r in registros[inicio:inicio + 10]]
        descricao = "\n".join(linhas) if linhas else "Nenhuma transação encontrada nesta categoria."
        nome_categoria = CATEGORIAS_TRANSACOES[self.filtro][0]
        titulo = "Suas Transações" if self.alvo_id == self.autor_id else f"Transações de {self.nome_alvo}"
        embed = discord.Embed(title=f"{titulo} — Página {self.pagina + 1}", description=descricao[:4096], color=discord.Color.blurple())
        embed.set_footer(text=f"Categoria: {nome_categoria} • Quantidade de Transações: {total}")
        for item in self.children:
            if isinstance(item, discord.ui.Button) and item.custom_id == "transacoes_anterior":
                item.disabled = self.pagina <= 0
            elif isinstance(item, discord.ui.Button) and item.custom_id == "transacoes_proxima":
                item.disabled = self.pagina >= paginas - 1
        return embed

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Somente quem abriu este histórico pode navegar nele.", ephemeral=True)
            return False
        return True

    async def _selecionar(self, interaction: discord.Interaction):
        self.filtro = self.select.values[0]
        self.pagina = 0
        for opcao in self.select.options:
            opcao.default = opcao.value == self.filtro
        await interaction.response.edit_message(embed=self.montar_embed(), view=self)

    @discord.ui.button(label="", emoji="◀️", style=discord.ButtonStyle.secondary, custom_id="transacoes_anterior", row=0)
    async def anterior(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina -= 1
        await interaction.response.edit_message(embed=self.montar_embed(), view=self)

    @discord.ui.button(label="", emoji="▶️", style=discord.ButtonStyle.primary, custom_id="transacoes_proxima", row=0)
    async def proxima(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina += 1
        await interaction.response.edit_message(embed=self.montar_embed(), view=self)

@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@bot.tree.command(name="transações", description="Consulte o histórico de transações de Aura Coin")
@app_commands.describe(user="Membro cujo histórico deseja consultar (opcional)")
async def slash_transacoes(interaction: discord.Interaction, user: Optional[discord.Member] = None):
    alvo = user or interaction.user
    view = TransacoesView(interaction.user.id, alvo.id, alvo.display_name)
    await interaction.response.send_message(embed=view.montar_embed(), view=view)


async def _processar_taxas_daily():
    """Taxa global de inatividade: aviso no dia 8; primeira cobrança no 10; depois a cada 4 dias com aviso no próprio dia."""
    hoje = datetime.date.today()
    processados = set()
    for guild in list(bot.guilds):
        for membro in list(guild.members):
            if membro.bot or membro.id in processados:
                continue
            processados.add(membro.id)
            econ = get_econ_user(guild.id, membro.id)
            ultimo = econ.get("last_daily")
            if not ultimo:
                continue
            try:
                dias = (hoje - datetime.date.fromisoformat(str(ultimo))).days
            except (ValueError, TypeError):
                continue
            if 8 <= dias < 10 and econ.get("daily_aviso_8") != str(ultimo):
                try:
                    await membro.send("⏳ **Aviso do Daily:** você está há 8 dias sem resgatar. Daqui a 2 dias será aplicada uma taxa de 2% sobre seu saldo de Aura Coins.")
                    econ["daily_aviso_8"] = str(ultimo)
                    salvar_json(ARQUIVO_DADOS, dados_bot)
                except discord.Forbidden:
                    pass
            if dias < 10:
                continue
            ultima_taxa = econ.get("daily_ultima_taxa")
            if ultima_taxa:
                try:
                    dias_desde_taxa = (hoje - datetime.date.fromisoformat(ultima_taxa)).days
                except (ValueError, TypeError):
                    dias_desde_taxa = 4
                if dias_desde_taxa < 4:
                    continue
            elif dias < 10:
                continue
            saldo = max(0, int(econ.get("aura", 0)))
            taxa = int(saldo * 0.02)
            # Aviso e cobrança acontecem juntos a partir da primeira taxação.
            mensagem = f"⚠️ **Taxa de inatividade do Daily aplicada.** Você está há {dias} dias sem resgatar. Taxa: **{taxa:,} Aura Coins (2%)** sobre seu saldo atual.".replace(",", ".")
            econ["aura"] = max(0, saldo - taxa)
            econ["daily_ultima_taxa"] = hoje.isoformat()
            salvar_json(ARQUIVO_DADOS, dados_bot)
            registrar_transacao(membro.id, "taxa_inatividade_daily", taxa, "saida", "Taxa de 2% por inatividade no Daily", guild.id)
            try:
                await membro.send(mensagem)
            except discord.Forbidden:
                pass


@tasks.loop(hours=6)
async def verificar_taxas_daily():
    await _processar_taxas_daily()


@verificar_taxas_daily.before_loop
async def _antes_verificar_taxas_daily():
    await bot.wait_until_ready()


@bot.listen("on_ready")
async def _iniciar_verificacao_taxas_daily():
    if not verificar_taxas_daily.is_running():
        verificar_taxas_daily.start()
