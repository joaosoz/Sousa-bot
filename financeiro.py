"""Taxas por servidor, reservas, prefixos, calculadora e cupons da loja."""
import ast
import datetime
import math
import discord
from discord import app_commands
from discord.ext import commands
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})


def _fmt(valor: int) -> str:
    """Formata valores de Aura Coins com ponto como separador de milhar."""
    return f"{int(valor):,}".replace(",", ".")


def _admin_ou_equipe(interaction: discord.Interaction, nivel: int = 3) -> bool:
    return bool(
        interaction.guild
        and (
            interaction.user.guild_permissions.administrator
            or _tem_acesso_equipe_ate(interaction.user.id, nivel)
        )
    )


def _somente_equipe(interaction: discord.Interaction, nivel: int) -> bool:
    return _tem_acesso_equipe_ate(interaction.user.id, nivel)





@bot.tree.command(name="taxar", description="Ativa ou desativa a taxa nas compras da loja deste servidor")
@app_commands.describe(acao="Ativar ou desativar a taxa", percentual="Percentual entre 0,5% e 15% (ao ativar)")
@app_commands.choices(acao=[
    app_commands.Choice(name="Ativar", value="ativar"),
    app_commands.Choice(name="Desativar", value="desativar"),
])
async def slash_taxar(
    interaction: discord.Interaction,
    acao: app_commands.Choice[str],
    percentual: Optional[app_commands.Range[float, 0.5, 15.0]] = None,
):
    if not interaction.guild:
        return await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)
    if not _admin_ou_equipe(interaction, 3):
        return await interaction.response.send_message("❌ Apenas administradores ou equipe nível 3 ou superior podem configurar a taxa.", ephemeral=True)
    cfg = obter_config_taxa(interaction.guild.id)
    if acao.value == "desativar":
        cfg["ativo"] = False
        cfg["percentual"] = 0.0
        salvar_json(ARQUIVO_DADOS, dados_bot)
        return await interaction.response.send_message("✅ Taxa da loja desativada. O percentual agora é 0%.")
    if percentual is None:
        return await interaction.response.send_message("Informe o percentual ao ativar (de 0,5% a 15%).", ephemeral=True)
    cfg["ativo"] = True
    cfg["percentual"] = float(percentual)
    salvar_json(ARQUIVO_DADOS, dados_bot)
    await interaction.response.send_message(f"✅ Taxa ativada em **{percentual:g}%** para este servidor.")


@bot.tree.command(name="reservas", description="Consulta o saldo e a arrecadação da reserva do servidor")
async def slash_reservas(interaction: discord.Interaction):
    if not interaction.guild:
        return await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)
    if not _admin_ou_equipe(interaction, 3):
        return await interaction.response.send_message("❌ Apenas administradores ou equipe nível 3 ou superior podem consultar as reservas.", ephemeral=True)
    reserva = obter_reserva_guild(interaction.guild.id)
    taxa = obter_config_taxa(interaction.guild.id)
    await interaction.response.send_message(
        f"🏦 **Reserva de {interaction.guild.name}**\n"
        f"**Saldo disponível:** {_fmt(reserva['saldo'])} Aura Coins\n"
        f"**Total arrecadado:** {_fmt(reserva['total_arrecadado'])} Aura Coins\n"
        f"**Taxa configurada:** {float(taxa.get('percentual', 0) or 0):g}% ({'ativa' if taxa.get('ativo') else 'desativada'})\n"
        f"**Compras que contribuíram:** {int(reserva.get('compras', 0))}",
        ephemeral=True,
    )


class PaginadorServidoresTaxa(discord.ui.View):
    def __init__(self, autor_id: int, pagina: int = 0):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.pagina = pagina
        self.por_pagina = 8
        self._atualizar_botoes()

    def _dados(self):
        itens = []
        for guild in bot.guilds:
            taxa = obter_config_taxa(guild.id)
            reserva = obter_reserva_guild(guild.id)
            itens.append({
                "nome": guild.name,
                "id": guild.id,
                "percentual": float(taxa.get("percentual", 0) or 0),
                "ativo": bool(taxa.get("ativo")),
                "saldo": int(reserva.get("saldo", 0) or 0),
                "arrecadado": int(reserva.get("total_arrecadado", 0) or 0),
            })
        return sorted(itens, key=lambda item: item["nome"].casefold())

    def _total_paginas(self, itens):
        return max(1, (len(itens) + self.por_pagina - 1) // self.por_pagina)

    def _atualizar_botoes(self):
        self.anterior.disabled = self.pagina <= 0
        self.proxima.disabled = self.pagina >= self._total_paginas(self._dados()) - 1

    def criar_embed(self):
        itens = self._dados()
        total_paginas = self._total_paginas(itens)
        self.pagina = max(0, min(self.pagina, total_paginas - 1))
        inicio = self.pagina * self.por_pagina
        selecionados = itens[inicio:inicio + self.por_pagina]

        embed = discord.Embed(
            title="🏦 Taxas e reservas dos servidores",
            description="Visão geral financeira dos servidores em que o Sousa Bot está presente.",
            color=discord.Color.gold()
        )
        if not selecionados:
            embed.add_field(name="Nenhum servidor", value="O bot ainda não está em nenhum servidor.", inline=False)
        else:
            for item in selecionados:
                estado = "🟢 Ativa" if item["ativo"] and item["percentual"] > 0 else "⚪ Desativada"
                embed.add_field(
                    name=discord.utils.escape_markdown(item["nome"])[:256],
                    value=(
                        f"**ID:** `{item['id']}`\n"
                        f"**Taxa:** {item['percentual']:g}%   ({estado})\n"
                        f"**Reserva:** {_fmt(item['saldo'])} Aura Coins\n"
                        f"**Total arrecadado:** {_fmt(item['arrecadado'])} Aura Coins"
                    ),
                    inline=False
                )
        embed.set_footer(text=f"Página {self.pagina + 1}/{total_paginas} • {len(itens)} servidor(es)")
        self._atualizar_botoes()
        return embed

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Somente quem abriu esta lista pode utilizar os botões.", ephemeral=True)
            return False
        if not _somente_equipe(interaction, 7):
            await interaction.response.send_message("Seu acesso não permite consultar esta lista.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Anterior", emoji="⬅️", style=discord.ButtonStyle.secondary)
    async def anterior(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina -= 1
        await interaction.response.edit_message(embed=self.criar_embed(), view=self)

    @discord.ui.button(label="Próxima", emoji="➡️", style=discord.ButtonStyle.primary)
    async def proxima(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina += 1
        await interaction.response.edit_message(embed=self.criar_embed(), view=self)

    @discord.ui.button(label="Atualizar", emoji="🔄", style=discord.ButtonStyle.success)
    async def atualizar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=self.criar_embed(), view=self)


@bot.tree.command(name="servidores-taxa", description="[EQUIPE NÍVEL 7] Consulta taxas e reservas de todos os servidores")
async def slash_servidores_taxa(interaction: discord.Interaction):
    if not _somente_equipe(interaction, 7):
        return await interaction.response.send_message("❌ Comando exclusivo do dono e da equipe até o nível 7.", ephemeral=True)
    view = PaginadorServidoresTaxa(interaction.user.id)
    await interaction.response.send_message(embed=view.criar_embed(), view=view, ephemeral=True)


@bot.tree.command(name="resgatar-reserva", description="Resgata Aura Coins da reserva deste servidor")
@app_commands.describe(quantidade="Quantidade de Aura Coins que deseja resgatar")
async def slash_resgatar_reserva(interaction: discord.Interaction, quantidade: app_commands.Range[int, 1, 100_000_000]):
    if not interaction.guild:
        return await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)
    reserva = obter_reserva_guild(interaction.guild.id)
    quantidade = int(quantidade)
    saldo_reserva = int(reserva.get("saldo", 0))
    if quantidade > saldo_reserva:
        return await interaction.response.send_message(f"❌ A reserva possui apenas **{_fmt(saldo_reserva)} Aura Coins**.", ephemeral=True)
    carteira = get_econ_user(interaction.guild.id, interaction.user.id)
    taxa_pessoal = 0
    # Ao retirar mais de 20% da reserva disponível, cobra-se 20% do saldo pessoal.
    if saldo_reserva > 0 and quantidade > saldo_reserva * 0.20:
        saldo_pessoal = int(carteira.get("aura", 0))
        taxa_pessoal = int(saldo_pessoal * 0.10)
        if taxa_pessoal > saldo_pessoal:
            taxa_pessoal = saldo_pessoal
        carteira["aura"] = saldo_pessoal - taxa_pessoal
        if taxa_pessoal:
            bot_uid = int(bot.user.id) if bot.user else int(DONO_BOT_ID)
            carteira_bot = get_econ_user(interaction.guild.id, bot_uid)
            carteira_bot["aura"] = int(carteira_bot.get("aura", 0)) + taxa_pessoal
            registrar_transacao(interaction.user.id, "reservas", taxa_pessoal, "saida", "Taxa de 10% sobre o saldo pessoal ao resgatar mais de 20% da reserva", interaction.guild.id, bot_uid)
            registrar_transacao(bot_uid, "reservas", taxa_pessoal, "entrada", f"Taxa recebida de {interaction.user}", interaction.guild.id, interaction.user.id)
    reserva["saldo"] = saldo_reserva - quantidade
    carteira["aura"] = int(carteira.get("aura", 0)) + quantidade
    registrar_transacao(interaction.user.id, "reservas", quantidade, "entrada", f"Resgatou Aura Coins da reserva de {interaction.guild.name}", interaction.guild.id)
    salvar_json(ARQUIVO_DADOS, dados_bot)
    aviso = f"\n⚠️ Foi aplicada uma taxa de 10% sobre seu saldo pessoal: **{_fmt(taxa_pessoal)} Aura Coins**, enviada ao bot." if taxa_pessoal else ""
    await interaction.response.send_message(
        f"✅ Você resgatou **{_fmt(quantidade)} Aura Coins** da reserva.\n"
        f"**Novo saldo:** {_fmt(carteira['aura'])} Aura Coins."
        + aviso
    )
    if taxa_pessoal:
        try:
            await interaction.user.send(
                f"⚠️ Você resgatou mais de 20% da reserva de **{interaction.guild.name}**. "
                f"Foi aplicada uma taxa de 10% do seu saldo pessoal: **{_fmt(taxa_pessoal)} Aura Coins**, enviada ao Sousa Bot."
            )
        except (discord.Forbidden, discord.HTTPException):
            pass


# ----------------------------- Cupons ---------------------------------------
def _cupons_db() -> dict:
    return dados_bot.setdefault("cupons_loja", {})


def _cupom_validade(cupom: dict) -> bool:
    # expira_em é mantido para compatibilidade com cupons já cadastrados.
    fim = cupom.get("expira_global_em", cupom.get("expira_em"))
    return not fim or int(fim) > int(datetime.datetime.now(datetime.timezone.utc).timestamp())


def _duracao_segundos(texto: str):
    duracao = parse_duracao(texto)
    return int(duracao.total_seconds()) if duracao else None


def _duracao_legivel(segundos: int) -> str:
    segundos = int(segundos)
    for unidade, nome in ((86400, "d"), (3600, "h"), (60, "m"), (1, "s")):
        if segundos % unidade == 0:
            return f"{segundos // unidade}{nome}"
    return f"{segundos}s"


def _listar_cupons_embed() -> discord.Embed:
    linhas = []
    for chave, cupom in _cupons_db().items():
        fim = int(cupom.get("expira_global_em", cupom.get("expira_em")) or 0)
        tempo = f"<t:{fim}:R>" if fim else "Ilimitado"
        tempo_user = cupom.get("tempo_usuario_segundos")
        tempo_user_txt = _duracao_legivel(tempo_user) if tempo_user else "Não configurado (cupom antigo)"
        limite = cupom.get("quantidade")
        qtd = str(limite) if limite is not None else "Infinito"
        usados = len(cupom.get("resgatados", []))
        estado = "Ativo" if cupom.get("ativo", True) and _cupom_validade(cupom) else "Desativado/expirado"
        criado = int(cupom.get("criado_em", 0) or 0)
        criado_txt = f"<t:{criado}:d>" if criado else "Data desconhecida"
        linhas.append(f"**{cupom.get('nome', chave)}** — {cupom.get('desconto', 0)}%\nTempo global: {tempo} • Tempo por usuário: {tempo_user_txt}\nQuantidade: {qtd} • Resgates: {usados}\nEstado: {estado} • Criação: {criado_txt}")
    emb = discord.Embed(title="🎟️ Cupons cadastrados", description="\n\n".join(linhas) if linhas else "Nenhum cupom cadastrado.", color=discord.Color.gold())
    return emb


class ModalAdicionarCupom(discord.ui.Modal, title="Adicionar cupom"):
    nome = discord.ui.TextInput(label="Nome do cupom", placeholder="Ex.: BEMVINDO", max_length=40)
    desconto = discord.ui.TextInput(label="Desconto (%)", placeholder="Ex.: 10", max_length=5)
    tempo_global = discord.ui.TextInput(label="Tempo global (ex.: 30d ou ilimitado)", required=False, max_length=12)
    tempo_usuario = discord.ui.TextInput(label="Tempo por usuário (ex.: 2h, 1d)", required=True, max_length=12)
    quantidade = discord.ui.TextInput(label="Quantidade global (opcional)", required=False, max_length=8)

    async def on_submit(self, interaction: discord.Interaction):
        chave = str(self.nome.value).strip().upper()
        try:
            pct = float(str(self.desconto.value).replace(",", "."))
            qtd = int(str(self.quantidade.value).strip()) if str(self.quantidade.value).strip() else None
        except ValueError:
            return await interaction.response.send_message("❌ Desconto ou quantidade inválidos.", ephemeral=True)
        if not 0 < pct <= 100 or (qtd is not None and qtd < 1):
            return await interaction.response.send_message("❌ Desconto deve ser maior que 0 e até 100%; quantidade deve ser positiva.", ephemeral=True)
        if chave in _cupons_db():
            return await interaction.response.send_message("❌ Já existe um cupom com esse nome.", ephemeral=True)
        tempo_global_txt = str(self.tempo_global.value).strip().lower()
        tempo_user_txt = str(self.tempo_usuario.value).strip()
        tempo_user = _duracao_segundos(tempo_user_txt)
        if tempo_user is None:
            return await interaction.response.send_message("❌ Tempo por usuário inválido. Use, por exemplo, 30m, 2h ou 1d.", ephemeral=True)
        expira_global = None
        if tempo_global_txt and tempo_global_txt != "ilimitado":
            duracao_global = parse_duracao(tempo_global_txt)
            if not duracao_global:
                return await interaction.response.send_message("❌ Tempo global inválido. Use 10m, 2h, 1d ou ilimitado.", ephemeral=True)
            expira_global = int(datetime.datetime.now(datetime.timezone.utc).timestamp() + duracao_global.total_seconds())
        _cupons_db()[chave] = {
            "nome": chave, "desconto": pct, "ativo": True,
            "expira_em": expira_global, "expira_global_em": expira_global,
            "tempo_usuario_segundos": tempo_user, "quantidade": qtd, "resgatados": [],
            "utilizados": [], "criado_em": int(datetime.datetime.now(datetime.timezone.utc).timestamp())
        }
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(f"✅ Cupom **{chave}** criado com desconto de **{pct:g}%**.", ephemeral=True)


class ModalEditarCupom(discord.ui.Modal, title="Editar cupom"):
    nome = discord.ui.TextInput(label="Nome do cupom", max_length=40)
    desconto = discord.ui.TextInput(label="Novo desconto (%) — opcional", required=False, max_length=5)
    tempo_global = discord.ui.TextInput(label="Novo tempo global (ex.: 1d/ilimitado)", required=False, max_length=12)
    tempo_usuario = discord.ui.TextInput(label="Novo tempo por usuário (ex.: 2h, 1d)", required=True, max_length=12)
    estado = discord.ui.TextInput(label="Estado: ativo ou desativado", required=False, max_length=12)

    async def on_submit(self, interaction: discord.Interaction):
        chave = str(self.nome.value).strip().upper()
        cupom = _cupons_db().get(chave)
        if not cupom:
            return await interaction.response.send_message("❌ Cupom não encontrado.", ephemeral=True)
        if str(self.desconto.value).strip():
            try:
                pct = float(str(self.desconto.value).replace(",", "."))
            except ValueError:
                return await interaction.response.send_message("❌ Desconto inválido.", ephemeral=True)
            if not 0 < pct <= 100:
                return await interaction.response.send_message("❌ O desconto deve ficar entre 0 e 100%.", ephemeral=True)
            cupom["desconto"] = pct
        tempo_global_txt = str(self.tempo_global.value).strip().lower()
        if tempo_global_txt:
            if tempo_global_txt == "ilimitado":
                cupom["expira_em"] = None
                cupom["expira_global_em"] = None
            else:
                duracao_global = parse_duracao(tempo_global_txt)
                if not duracao_global:
                    return await interaction.response.send_message("❌ Tempo global inválido.", ephemeral=True)
                fim_global = int(datetime.datetime.now(datetime.timezone.utc).timestamp() + duracao_global.total_seconds())
                cupom["expira_em"] = fim_global
                cupom["expira_global_em"] = fim_global
        tempo_user = _duracao_segundos(str(self.tempo_usuario.value).strip())
        if tempo_user is None:
            return await interaction.response.send_message("❌ Tempo por usuário inválido. Use 30m, 2h ou 1d.", ephemeral=True)
        cupom["tempo_usuario_segundos"] = tempo_user
        estado = str(self.estado.value).strip().lower()
        if estado in ("ativo", "ativado"):
            cupom["ativo"] = True
        elif estado in ("desativado", "inativo"):
            cupom["ativo"] = False
        elif estado:
            return await interaction.response.send_message("❌ Estado deve ser ativo ou desativado.", ephemeral=True)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(f"✅ Cupom **{chave}** atualizado.", ephemeral=True)


class ModalRemoverCupom(discord.ui.Modal, title="Remover cupom"):
    nome = discord.ui.TextInput(label="Nome do cupom", max_length=40)

    async def on_submit(self, interaction: discord.Interaction):
        chave = str(self.nome.value).strip().upper()
        if not _cupons_db().pop(chave, None):
            return await interaction.response.send_message("❌ Cupom não encontrado.", ephemeral=True)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(f"🗑️ Cupom **{chave}** removido.", ephemeral=True)


class MenuGerenciarCupons(discord.ui.View):
    def __init__(self, autor_id: int):
        super().__init__(timeout=180)
        self.autor_id = autor_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Somente quem abriu o menu pode utilizá-lo.", ephemeral=True)
            return False
        if not _tem_acesso_equipe_ate(interaction.user.id, 4):
            await interaction.response.send_message("Seu acesso à equipe não permite gerenciar cupons.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Adicionar", style=discord.ButtonStyle.success, emoji="➕")
    async def adicionar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalAdicionarCupom())

    @discord.ui.button(label="Editar", style=discord.ButtonStyle.primary, emoji="✏️")
    async def editar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalEditarCupom())

    @discord.ui.button(label="Remover", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def remover(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalRemoverCupom())

    @discord.ui.button(label="Disponíveis", style=discord.ButtonStyle.secondary, emoji="🎟️")
    async def disponiveis(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(embed=_listar_cupons_embed(), ephemeral=True)


@bot.tree.command(name="ger-cupom", description="[EQUIPE NÍVEL 4] Abre o gerenciador de cupons")
async def slash_ger_cupom(interaction: discord.Interaction):
    if not _somente_equipe(interaction, 4):
        return await interaction.response.send_message("❌ Comando exclusivo do dono e da equipe até o nível 4.", ephemeral=True)
    await interaction.response.send_message("🎟️ **Gerenciamento de cupons**\nEscolha uma ação:", view=MenuGerenciarCupons(interaction.user.id), ephemeral=True)


@bot.tree.command(name="cupom", description="Resgata um cupom para aplicar automaticamente na próxima compra")
@app_commands.describe(nome="Nome do cupom")
async def slash_cupom(interaction: discord.Interaction, nome: str):
    chave = str(nome).strip().upper()
    cupom = _cupons_db().get(chave)
    if not cupom or not cupom.get("ativo", True) or not _cupom_validade(cupom):
        return await interaction.response.send_message("❌ Cupom inexistente, desativado ou expirado.", ephemeral=True)
    uid = str(interaction.user.id)
    resgatados = cupom.setdefault("resgatados", [])
    if uid in [str(x) for x in resgatados]:
        return await interaction.response.send_message("❌ Você já resgatou esse cupom. Cada cupom só pode ser resgatado uma vez por usuário.", ephemeral=True)
    limite = cupom.get("quantidade")
    if limite is not None and len(resgatados) >= int(limite):
        return await interaction.response.send_message("❌ Esse cupom já atingiu o limite de resgates.", ephemeral=True)
    if obter_cupom_pendente(interaction.user.id):
        return await interaction.response.send_message("❌ Você já tem um cupom aguardando uso. Faça uma compra antes de resgatar outro.", ephemeral=True)
    agora = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    tempo_usuario = int(cupom.get("tempo_usuario_segundos") or 0)
    if tempo_usuario <= 0:
        return await interaction.response.send_message("❌ Este cupom está sem tempo de uso por usuário configurado. Peça à equipe para editá-lo.", ephemeral=True)
    resgatados.append(uid)
    dados_bot.setdefault("cupons_usuarios", {})[uid] = {
        "nome": chave, "desconto": float(cupom.get("desconto", 0)),
        "resgatado_em": agora, "expira_em": agora + tempo_usuario,
        "tempo_usuario_segundos": tempo_usuario
    }
    salvar_json(ARQUIVO_DADOS, dados_bot)
    await interaction.response.send_message(
        f"✅ Cupom **{chave}** resgatado! O desconto de **{float(cupom.get('desconto', 0)):g}%** será aplicado automaticamente na próxima compra. Você tem até <t:{agora + tempo_usuario}:R> para utilizá-lo.",
        ephemeral=True,
    )


@bot.tree.command(name="cupom-usando", description="Mostra os cupons que você resgatou e utilizou")
async def slash_cupom_usando(interaction: discord.Interaction):
    uid = str(interaction.user.id)
    pendente = obter_cupom_pendente(interaction.user.id)
    linhas = []
    for nome, cupom in _cupons_db().items():
        if uid in [str(x) for x in cupom.get("resgatados", [])]:
            usado = uid in [str(x) for x in cupom.get("utilizados", [])]
            linhas.append(f"**{nome}** — {float(cupom.get('desconto', 0)):g}% — {'Utilizado' if usado else 'Resgatado'}")
    descricao = "\n".join(linhas) if linhas else "Você ainda não resgatou cupons."
    if pendente:
        descricao += f"\n\n⏳ **Cupom aguardando compra:** {pendente.get('nome')} ({pendente.get('desconto')}%)."
    embed = discord.Embed(title=f"🎟️ Cupons de {interaction.user.display_name}", description=descricao, color=discord.Color.gold())
    await interaction.response.send_message(embed=embed, ephemeral=True)


# Marcar automaticamente o cupom como utilizado depois de uma compra concluída.
def registrar_uso_cupom(user_id: int, cupom_nome: str):
    cupom = _cupons_db().get(str(cupom_nome).upper())
    if cupom is not None:
        utilizados = cupom.setdefault("utilizados", [])
        if str(user_id) not in [str(x) for x in utilizados]:
            utilizados.append(str(user_id))
        salvar_json(ARQUIVO_DADOS, dados_bot)
