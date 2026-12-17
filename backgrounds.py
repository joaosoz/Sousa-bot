"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@bot.tree.command(
    name="criar-background",
    description="[DONO] Gerencia backgrounds: criar, editar e remover",
)
async def slash_criar_background(interaction: discord.Interaction):
    if not _tem_acesso_comando(interaction.user.id, "criar-background"):
        await interaction.response.send_message(
            "❌ Apenas o dono do bot pode gerenciar backgrounds.",
            ephemeral=True,
        )
        return

    backgrounds = _obter_backgrounds_admin()

    embed = discord.Embed(
        title="🖼️ Gerenciador de Backgrounds",
        description=(
            "Escolha uma operação abaixo:\n\n"
            "➕ **Criar:** cadastrar um novo background.\n"
            "✏️ **Editar:** alterar imagem, raridade ou preço.\n"
            "🗑️ **Remover:** excluir um background e retirá-lo "
            "dos inventários.\n\n"
            f"**Backgrounds cadastrados:** {len(backgrounds)}"
        ),
        color=discord.Color.blurple(),
    )

    embed.set_footer(
        text="Pré-visualize e confirme antes de salvar."
    )

    await interaction.response.send_message(
        embed=embed,
        view=MenuBackgroundAdmin(interaction.user.id),
        ephemeral=True,
    )
@bot.tree.command(
    name="backgrounds",
    description="Visualiza os backgrounds PNG disponíveis na pasta Background e permite escolher um",
)
async def slash_backgrounds(interaction: discord.Interaction):
    inventario = get_inv_user(interaction.user.id)
    possuidos = {_normalizar_nome_background(str(x)).lower() for x in inventario.get("backgrounds", [])}
    caminhos = [
        caminho for caminho in listar_arquivos_background_disponiveis()
        if os.path.splitext(os.path.basename(caminho))[0].lower() in possuidos
    ]
    if not caminhos:
        await interaction.response.send_message(
            "🖼️ Você ainda não possui backgrounds. Compre um na `/loja` para ele aparecer aqui.",
            ephemeral=True,
        )
        return

    await interaction.response.defer()
    perfil = get_profile_user(interaction.user.id)
    bg_atual = _normalizar_nome_background(perfil.get("background")).lower()
    indice_inicial = 0
    if bg_atual:
        for idx, cam in enumerate(caminhos):
            raiz = os.path.splitext(os.path.basename(cam))[0].lower()
            if raiz == bg_atual:
                indice_inicial = idx
                break

    view = VisualizadorBackgroundView(
        autor_id=interaction.user.id,
        caminhos=caminhos,
        indice=indice_inicial,
    )
    embed, arquivo = view._montar_embed_e_arquivo()
    await interaction.followup.send(embed=embed, file=arquivo, view=view)
