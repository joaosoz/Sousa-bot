"""Minigame Mines com Discord Components V2.

Comandos:
    /minas quantidade_de_minas aposta
    !minas <quantidade_de_minas> <aposta>

A aposta informada e usada como base de calculo do premio demonstrativo.
Este modulo NAO debita nem credita saldo de Aura Coin ou outra carteira.

Importe este modulo depois que bot.sistemas.core criar a instancia `bot`.
"""
from __future__ import annotations

import random
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

import bot.sistemas.core as core

bot = core.bot
get_econ_user = core.get_econ_user
registrar_transacao = core.registrar_transacao
salvar_json = core.salvar_json
dados_bot = core.dados_bot
ARQUIVO_DADOS = core.ARQUIVO_DADOS

TAMANHO = 4
TOTAL_CASAS = TAMANHO * TAMANHO
MIN_MINAS = 1
MAX_MINAS = 15
MAX_APOSTA = 1_000_000
MAX_PONTUACAO = MAX_APOSTA
FATOR_CASA = 0.97  # margem demonstrativa: reproduz 1,29x e 1,41x para 1 mina


def formatar_numero(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


class MinesView(discord.ui.LayoutView):
    """Tabuleiro Mines usando Discord Components V2."""

    def __init__(self, jogador_id: int, guild_id: int, quantidade_minas: int, aposta: int):
        super().__init__(timeout=180)
        self.jogador_id = jogador_id
        self.guild_id = guild_id
        self.quantidade_minas = quantidade_minas
        self.aposta = aposta
        self.minas = set(random.sample(range(TOTAL_CASAS), quantidade_minas))
        self.reveladas: set[int] = set()
        self.encerrado = False
        self.resultado_final = ""
        self.mensagem: Optional[discord.Message] = None
        self._montar_layout()

    def multiplicador(self, pedras: Optional[int] = None) -> float:
        """Multiplicador justo com fator demonstrativo de 97%."""
        n = len(self.reveladas) if pedras is None else pedras
        if n <= 0:
            return 1.0
        probabilidade = 1.0
        for i in range(n):
            probabilidade *= (TOTAL_CASAS - self.quantidade_minas - i) / (TOTAL_CASAS - i)
        if probabilidade <= 0:
            return 0.0
        return FATOR_CASA / probabilidade

    def premio_atual(self) -> int:
        return int(self.aposta * self.multiplicador())

    def premio_proximo(self) -> int:
        proximas = len(self.reveladas) + 1
        if proximas > TOTAL_CASAS - self.quantidade_minas:
            return self.premio_atual()
        return int(self.aposta * self.multiplicador(proximas))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.jogador_id:
            await interaction.response.send_message(
                "⛔ Esta partida pertence a outra pessoa.", ephemeral=True
            )
            return False
        return True

    def _texto_painel(self) -> str:
        pedras = len(self.reveladas)
        proximo_mult = self.multiplicador(pedras + 1)
        linhas = [
            "# 💣 Mines",
            f"🪙 **Pontos apostados:** {formatar_numero(self.aposta)} Aura Coin",
            f"💣 **Minas:** {self.quantidade_minas} ({pedras}/{TOTAL_CASAS - self.quantidade_minas})",
            f"🔥 **Multiplicador:** {self.multiplicador():.2f}x",
        ]
        if not self.encerrado and pedras < TOTAL_CASAS - self.quantidade_minas:
            linhas.append(
                f"📈 **Próximo multiplicador:** {proximo_mult:.2f}x "
                f"(🪙 {formatar_numero(int(self.aposta * proximo_mult))} Aura Coin)"
            )
        elif self.encerrado and self.resultado_final:
            linhas.append("")
            linhas.append(self.resultado_final)
        linhas += [
            "",
            "Quanto mais pedras preciosas você encontrar, mais Aura Coin poderá sacar!",
            "Mas cuidado: se encontrar uma mina, perderá os Aura Coin desta rodada.",
            f"-# Partida #{random_id_partida(self)}",
        ]
        return "\n".join(linhas)

    def _criar_botao_casa(self, casa: int) -> discord.ui.Button:
        revelada = casa in self.reveladas
        e_mina = casa in self.minas

        if e_mina and self.encerrado:
            emoji, estilo, rotulo = "💣", discord.ButtonStyle.danger, "\u200b"
        elif revelada and not e_mina:
            emoji, estilo, rotulo = "💎", discord.ButtonStyle.success, "\u200b"
        else:
            emoji, estilo, rotulo = "💎", discord.ButtonStyle.secondary, "\u200b"

        botao = discord.ui.Button(
            label=rotulo,
            emoji=emoji,
            style=estilo,
            disabled=revelada or self.encerrado,
            custom_id=f"mines:{self.jogador_id}:casa:{casa}",
        )

        async def callback(interaction: discord.Interaction, posicao: int = casa):
            await self._revelar(interaction, posicao)

        botao.callback = callback
        return botao

    def _botao(self, label: str, emoji: str, style: discord.ButtonStyle, custom_id: str, callback, disabled: bool = False):
        button = discord.ui.Button(
            label=label, emoji=emoji, style=style, custom_id=custom_id, disabled=disabled
        )
        button.callback = callback
        return button

    def _montar_layout(self) -> None:
        self.clear_items()
        container = discord.ui.Container()
        container.add_item(discord.ui.TextDisplay(self._texto_painel()))
        container.add_item(discord.ui.Separator())

        # Tabuleiro 4x4, com as minas reveladas quando a rodada termina.
        for linha in range(TAMANHO):
            row = discord.ui.ActionRow()
            for coluna in range(TAMANHO):
                row.add_item(self._criar_botao_casa(linha * TAMANHO + coluna))
            container.add_item(row)

        if not self.encerrado:
            controles = discord.ui.ActionRow()
            controles.add_item(self._botao(
                "Aleatório", "🎲", discord.ButtonStyle.primary,
                f"mines:{self.jogador_id}:aleatorio", self._aleatorio
            ))
            controles.add_item(self._botao(
                "Atualizar", None, discord.ButtonStyle.secondary,
                f"mines:{self.jogador_id}:atualizar", self._atualizar
            ))
            container.add_item(controles)

            if self.reveladas:
                sacar = discord.ui.ActionRow()
                valor = self.premio_atual()
                sacar.add_item(self._botao(
                    f"Sacar ({formatar_numero(valor)} Aura Coin)", "🪙",
                    discord.ButtonStyle.primary, f"mines:{self.jogador_id}:sacar",
                    self._sacar
                ))
                container.add_item(sacar)

        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay("-# Minigame demonstrativo • os Aura Coin não movimentam saldo real"))
        self.add_item(container)

    async def _atualizar(self, interaction: discord.Interaction) -> None:
        self._montar_layout()
        await interaction.response.edit_message(view=self)

    async def _revelar(self, interaction: discord.Interaction, casa: int) -> None:
        if self.encerrado:
            await interaction.response.send_message("Esta rodada já terminou.", ephemeral=True)
            return
        if casa in self.reveladas:
            await interaction.response.send_message("Essa casa já foi revelada.", ephemeral=True)
            return

        if casa in self.minas:
            self.encerrado = True
            self.resultado_final = f"💥 **Você encontrou uma mina e perdeu {formatar_numero(self.aposta)} Aura Coin!**"
            registrar_transacao(self.jogador_id, "mines", self.aposta, "saida", f"Perdeu no Mines com {self.quantidade_minas} mina(s)", self.guild_id)
            salvar_json(ARQUIVO_DADOS, dados_bot)
            self._montar_layout()
            await interaction.response.edit_message(view=self)
            return

        self.reveladas.add(casa)
        total_pedras = TOTAL_CASAS - self.quantidade_minas
        if len(self.reveladas) >= total_pedras:
            premio = self.premio_atual()
            self.encerrado = True
            self.resultado_final = (
                f"🏆 **Você encontrou todas as pedras e ganhou {formatar_numero(premio)} Aura Coin!**"
            )
            carteira = get_econ_user(self.guild_id, self.jogador_id)
            carteira["aura"] = int(carteira.get("aura", 0)) + premio
            registrar_transacao(self.jogador_id, "mines", premio, "entrada", f"Ganhou no Mines ({self.multiplicador():.2f}x)", self.guild_id)
            salvar_json(ARQUIVO_DADOS, dados_bot)
            self._montar_layout()
            self.stop()
        else:
            self._montar_layout()
        await interaction.response.edit_message(view=self)

    async def _aleatorio(self, interaction: discord.Interaction) -> None:
        if self.encerrado:
            await interaction.response.send_message("Esta rodada já terminou.", ephemeral=True)
            return
        disponiveis = [c for c in range(TOTAL_CASAS) if c not in self.reveladas]
        if not disponiveis:
            await interaction.response.send_message("Não há casas restantes.", ephemeral=True)
            return
        await self._revelar(interaction, random.choice(disponiveis))

    async def _sacar(self, interaction: discord.Interaction) -> None:
        if self.encerrado or not self.reveladas:
            await interaction.response.send_message("Encontre pelo menos uma pedra antes de sacar.", ephemeral=True)
            return
        premio = self.premio_atual()
        self.encerrado = True
        self.resultado_final = (
            f"💰 **Você sacou {formatar_numero(premio)} Aura Coin "
            f"({self.multiplicador():.2f}x)!**"
        )
        carteira = get_econ_user(self.guild_id, self.jogador_id)
        carteira["aura"] = int(carteira.get("aura", 0)) + premio
        registrar_transacao(self.jogador_id, "mines", premio, "entrada", f"Ganhou no Mines sacando em {self.multiplicador():.2f}x", self.guild_id)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        self._montar_layout()
        await interaction.response.edit_message(view=self)

    async def _nova_partida(self, interaction: discord.Interaction) -> None:
        # Confirma o clique imediatamente para evitar "não respondeu a tempo".
        await interaction.response.defer()

        carteira = get_econ_user(self.guild_id, self.jogador_id)
        saldo = int(carteira.get("aura", 0))
        if saldo < self.aposta:
            await interaction.followup.send(
                f"Saldo insuficiente para outra partida. Você tem {formatar_numero(saldo)} Aura Coin.",
                ephemeral=True,
            )
            return

        carteira["aura"] = saldo - self.aposta
        salvar_json(ARQUIVO_DADOS, dados_bot)
        nova = MinesView(self.jogador_id, self.guild_id, self.quantidade_minas, self.aposta)

        try:
            # Envia uma NOVA mensagem respondendo à partida encerrada.
            # A mensagem antiga permanece intacta.
            if interaction.channel is None:
                raise RuntimeError("Não foi possível identificar o canal desta partida.")
            nova.mensagem = await interaction.channel.send(
                reference=interaction.message,
                view=nova,
                mention_author=False,
            )
        except Exception:
            # Se não conseguir enviar o novo tabuleiro, devolve a aposta.
            carteira["aura"] = int(carteira.get("aura", 0)) + self.aposta
            salvar_json(ARQUIVO_DADOS, dados_bot)
            await interaction.followup.send(
                "Não consegui criar a nova partida. Sua aposta foi devolvida.",
                ephemeral=True,
            )
            raise

        self.stop()

    async def on_timeout(self) -> None:
        if self.encerrado:
            return
        self.encerrado = True
        self.resultado_final = f"⌛ **O tempo acabou. Você perdeu {formatar_numero(self.aposta)} Aura Coin.**"
        registrar_transacao(
            self.jogador_id, "mines", self.aposta, "saida",
            f"Perdeu no Mines por tempo esgotado ({self.quantidade_minas} mina(s))",
            self.guild_id,
        )
        salvar_json(ARQUIVO_DADOS, dados_bot)
        self._montar_layout()
        if self.mensagem:
            try:
                await self.mensagem.edit(view=self)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                pass


def random_id_partida(view: MinesView) -> str:
    # Identificador visual estável durante a partida.
    if not hasattr(view, "_id_partida"):
        view._id_partida = random.randint(1_000_000, 9_999_999)
    return formatar_numero(view._id_partida)


async def iniciar_mines(origem, quantidade_de_minas: int, aposta: int) -> None:
    if not MIN_MINAS <= quantidade_de_minas <= MAX_MINAS:
        mensagem = "Escolha entre **1 e 15 minas**."
        if isinstance(origem, discord.Interaction):
            await origem.response.send_message(mensagem, ephemeral=True)
        else:
            await origem.reply(mensagem, mention_author=False)
        return

    if not 1 <= aposta <= MAX_PONTUACAO:
        mensagem = f"A aposta deve ficar entre 1 e {formatar_numero(MAX_PONTUACAO)} Aura Coin."
        if isinstance(origem, discord.Interaction):
            await origem.response.send_message(mensagem, ephemeral=True)
        else:
            await origem.reply(mensagem, mention_author=False)
        return

    carteira = get_econ_user(origem.guild.id, origem.user.id)
    saldo = int(carteira.get("aura", 0))
    if aposta <= 0:
        mensagem = "A aposta precisa ser de pelo menos 1 Aura Coin."
        if isinstance(origem, discord.Interaction):
            await origem.response.send_message(mensagem, ephemeral=True)
        else:
            await origem.reply(mensagem, mention_author=False)
        return
    if saldo < aposta:
        mensagem = f"Saldo insuficiente! Você tem {formatar_numero(saldo)} Aura Coin."
        if isinstance(origem, discord.Interaction):
            await origem.response.send_message(mensagem, ephemeral=True)
        else:
            await origem.reply(mensagem, mention_author=False)
        return
    carteira["aura"] = saldo - aposta
    salvar_json(ARQUIVO_DADOS, dados_bot)
    view = MinesView(origem.user.id, origem.guild.id, quantidade_de_minas, aposta)
    if isinstance(origem, discord.Interaction):
        await origem.response.send_message(view=view)
        view.mensagem = await origem.original_response()
    else:
        view.mensagem = await origem.reply(view=view, mention_author=False)


@bot.tree.command(name="minas", description="Jogue Mines apostando Aura Coin")
@app_commands.describe(
    quantidade_de_minas="Quantidade de minas no tabuleiro (1 a 15)",
    aposta="Quantidade de Aura Coin a apostar",
)
async def slash_minas(
    interaction: discord.Interaction,
    quantidade_de_minas: app_commands.Range[int, 1, 15],
    aposta: app_commands.Range[int, 1, MAX_PONTUACAO],
):
    await iniciar_mines(interaction, quantidade_de_minas, aposta)


@bot.command(name="minas")
async def prefix_minas(
    ctx: commands.Context,
    quantidade_de_minas: int,
    aposta: int,
):
    """Uso: !minas 1 100."""
    await iniciar_mines(ctx, quantidade_de_minas, aposta)
