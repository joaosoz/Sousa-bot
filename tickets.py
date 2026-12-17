"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})

@bot.tree.command(
    name="ticket-setup",
    description="Abre o menu completo de configuração e publicação do sistema de tickets",
)
@app_commands.checks.has_permissions(administrator=True)
async def slash_ticket_setup(interaction: discord.Interaction):
    cfg = _garantir_cfg_ticket(interaction.guild.id)
    cat_id = cfg.get("categoria_id")
    cargo_id = cfg.get("cargo_id")
    canal_id = cfg.get("canal_painel_id")
    logs_id = cfg.get("canal_logs_id")
    opcoes = cfg.get("opcoes", [])
    opcoes_txt = (
        ", ".join(f"{o.get('emoji') or '🎫'} {o.get('label')}" for o in opcoes)
        if opcoes
        else "Nenhuma"
    )
    embed = discord.Embed(
        title="⚙️ Configuração Completa de Tickets",
        description=(
            "Ajuste os seletores abaixo, edite o visual ou as opções e clique em **Publicar**:\n\n"
            f"• **Categoria:** {f'<#{cat_id}>' if cat_id else '`Não definida`'}\n"
            f"• **Cargo Staff:** {f'<@&{cargo_id}>' if cargo_id else '`Não definido`'}\n"
            f"• **Canal do Painel:** {f'<#{canal_id}>' if canal_id else '`Não definido`'}\n"
            f"• **Canal de Logs:** {f'<#{logs_id}>' if logs_id else '`Não definido`'}\n"
            f"• **Título atual:** {cfg.get('titulo', '🎫 Central de Atendimento')}\n"
            f"• **Cor:** `{cfg.get('cor', '#5865F2')}`\n"
            f"• **Opções ({len(opcoes)}):** {opcoes_txt}"
        ),
        color=parse_cor_discord(cfg.get("cor") or "#5865F2"),
    )
    await interaction.response.send_message(
        embed=embed, view=MenuTicketCompletoView(interaction.guild), ephemeral=True
    )
