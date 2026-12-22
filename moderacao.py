"""Comandos Discord deste módulo. Os comandos são registrados ao importar o arquivo."""
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})


# ============================================================
# PAINEL DE CONFIGURAÇÃO DO SERVIDOR
# ============================================================

class _ModalMensagemServidor(discord.ui.Modal):
    def __init__(self, guild_id: int, tipo: str):
        self.guild_id = guild_id
        self.tipo = tipo
        titulo_modal = "Personalizar boas-vindas" if tipo == "welcome" else "Personalizar mensagem de saída"
        super().__init__(title=titulo_modal)
        cfg = get_server_cfg(guild_id)
        chave = "welcome_message" if tipo == "welcome" else "goodbye_message"
        atual = cfg.get(chave, {})
        self.titulo = discord.ui.TextInput(label="Título do embed", required=False, max_length=256, default=str(atual.get("title", "") or ""))
        self.mensagem = discord.ui.TextInput(label="Mensagem", style=discord.TextStyle.paragraph, required=False, max_length=1800, default=str(atual.get("description", "") or ""), placeholder="Use {user}, {username}, {server}, {member_count}")
        self.rodape = discord.ui.TextInput(label="Rodapé", required=False, max_length=200, default=str(atual.get("footer", "") or ""))
        self.thumbnail = discord.ui.TextInput(label="URL da thumbnail", required=False, max_length=500, default=str(atual.get("thumbnail", "") or ""))
        self.imagem = discord.ui.TextInput(label="URL da imagem", required=False, max_length=500, default=str(atual.get("image", "") or ""))
        for item in (self.titulo, self.mensagem, self.rodape, self.thumbnail, self.imagem):
            self.add_item(item)

    async def on_submit(self, interaction: discord.Interaction):
        cfg = get_server_cfg(self.guild_id)
        chave = "welcome_message" if self.tipo == "welcome" else "goodbye_message"
        cfg[chave] = {"title": str(self.titulo.value), "description": str(self.mensagem.value), "footer": str(self.rodape.value), "thumbnail": str(self.thumbnail.value), "image": str(self.imagem.value)}
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message("✅ Mensagem salva com sucesso.", ephemeral=True)


class _MenuMensagemServidor(discord.ui.View):
    def __init__(self, guild_id: int, tipo: str):
        super().__init__(timeout=300)
        self.guild_id, self.tipo = guild_id, tipo
        self.chave = "welcome_enabled" if tipo == "welcome" else "goodbye_enabled"
        self.canal_chave = "boasvindas_id" if tipo == "welcome" else "goodbye_id"
        self.titulo = "Boas-vindas" if tipo == "welcome" else "Mensagem de saída"
        self._montar()

    def _cfg(self): return get_server_cfg(self.guild_id)

    def _montar(self):
        cfg = self._cfg(); ativo = cfg.get(self.chave, True)
        toggle = discord.ui.Button(label=f"{'🟢 Ativar' if not ativo else '🔴 Desativar'} {self.titulo}", style=discord.ButtonStyle.success if not ativo else discord.ButtonStyle.danger, row=0)
        async def toggle_cb(interaction):
            c=self._cfg(); c[self.chave]=not c.get(self.chave, True); salvar_json(ARQUIVO_DADOS,dados_bot)
            toggle.label=f"{'🟢 Ativar' if not c[self.chave] else '🔴 Desativar'} {self.titulo}"
            toggle.style=discord.ButtonStyle.success if not c[self.chave] else discord.ButtonStyle.danger
            await interaction.response.edit_message(embed=self.embed(interaction.guild),view=self)
        toggle.callback=toggle_cb; self.add_item(toggle)
        editar=discord.ui.Button(label="✏️ Personalizar mensagem",style=discord.ButtonStyle.primary,row=0)
        async def editar_cb(interaction): await interaction.response.send_modal(_ModalMensagemServidor(self.guild_id,self.tipo))
        editar.callback=editar_cb; self.add_item(editar)
        preview=discord.ui.Button(label="👁️ Pré-visualizar",style=discord.ButtonStyle.secondary,row=1)
        async def preview_cb(interaction):
            cfg=self._cfg(); chave="welcome_message" if self.tipo=="welcome" else "goodbye_message"; dados=cfg.get(chave,{})
            texto=dados.get("description") or ("Olá {user}, seja bem-vindo(a) ao **{server}**!" if self.tipo=="welcome" else "{user} saiu do servidor **{server}**.")
            texto=_formatar_mensagem_servidor(texto,interaction)
            if cfg.get("welcome_embed" if self.tipo=="welcome" else "goodbye_embed",True):
                emb=discord.Embed(title=dados.get("title") or None,description=texto or None,color=discord.Color.green())
                if dados.get("footer"): emb.set_footer(text=dados["footer"])
                if dados.get("thumbnail"): emb.set_thumbnail(url=dados["thumbnail"])
                if dados.get("image"): emb.set_image(url=dados["image"])
                await interaction.response.send_message(embed=emb,ephemeral=True)
            else: await interaction.response.send_message(texto or "(mensagem vazia)",ephemeral=True)
        preview.callback=preview_cb; self.add_item(preview)
        voltar=discord.ui.Button(label="⬅️ Voltar",style=discord.ButtonStyle.secondary,row=1)
        async def voltar_cb(interaction):
            view=ConfigServidorView(self.guild_id)
            await interaction.response.edit_message(embed=view.embed(interaction.guild),view=view)
        voltar.callback=voltar_cb; self.add_item(voltar)

    def embed(self,guild):
        cfg=self._cfg(); cid=cfg.get(self.canal_chave); canal=f"<#{cid}>" if cid else "Não definido"
        return discord.Embed(title=f"⚙️ {self.titulo}",description=f"**Estado:** {'Ativado' if cfg.get(self.chave,True) else 'Desativado'}\n**Canal:** {canal}\n\nPersonalize a mensagem e escolha o canal onde ela será enviada.",color=discord.Color.blurple())

    async def interaction_check(self,interaction):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Apenas administradores podem alterar estas configurações.",ephemeral=True); return False
        return True

    @discord.ui.select(cls=discord.ui.ChannelSelect,channel_types=[discord.ChannelType.text],placeholder="Escolher canal de envio",row=2)
    async def selecionar_canal(self,interaction,select):
        self._cfg()[self.canal_chave]=select.values[0].id; salvar_json(ARQUIVO_DADOS,dados_bot)
        await interaction.response.edit_message(embed=self.embed(interaction.guild),view=self)


def _formatar_mensagem_servidor(texto: str, interaction: discord.Interaction) -> str:
    user=interaction.user; guild=interaction.guild
    return (str(texto).replace("{user}",user.mention).replace("{username}",user.name).replace("{server}",guild.name if guild else "servidor").replace("{member_count}",str(guild.member_count or 0) if guild else "0"))


class _ConfirmarAutoroleView(discord.ui.View):
    def __init__(self,guild_id:int,role_id:int):
        super().__init__(timeout=120); self.guild_id=guild_id; self.role_id=role_id
    @discord.ui.button(label="✅ Confirmar cargo",style=discord.ButtonStyle.success)
    async def confirmar(self,interaction,button):
        role=interaction.guild.get_role(self.role_id)
        if not role: return await interaction.response.edit_message(content="❌ Esse cargo não existe mais.",embed=None,view=None)
        if role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ O cargo do bot precisa estar acima do cargo escolhido.",ephemeral=True)
        cfg=get_server_cfg(self.guild_id); cfg["autorole_id"]=role.id; salvar_json(ARQUIVO_DADOS,dados_bot)
        await interaction.response.edit_message(content=f"✅ Cargo automático definido: {role.mention}",embed=None,view=None)
    @discord.ui.button(label="❌ Cancelar",style=discord.ButtonStyle.danger)
    async def cancelar(self,interaction,button): await interaction.response.edit_message(content="Seleção cancelada. Nenhuma alteração foi salva.",embed=None,view=None)


class _MenuAutoroleView(discord.ui.View):
    def __init__(self,guild_id:int): super().__init__(timeout=300); self.guild_id=guild_id; self._montar()
    def _montar(self):
        cfg=get_server_cfg(self.guild_id); ativo=cfg.get("autorole_enabled",True)
        b=discord.ui.Button(label=f"{'🔴 Desativar' if ativo else '🟢 Ativar'} autorole",style=discord.ButtonStyle.danger if ativo else discord.ButtonStyle.success,row=0)
        async def cb(interaction):
            c=get_server_cfg(self.guild_id); c["autorole_enabled"]=not c.get("autorole_enabled",True); salvar_json(ARQUIVO_DADOS,dados_bot)
            b.label=f"{'🔴 Desativar' if c['autorole_enabled'] else '🟢 Ativar'} autorole"
            b.style=discord.ButtonStyle.danger if c['autorole_enabled'] else discord.ButtonStyle.success
            await interaction.response.edit_message(embed=self.embed(interaction.guild),view=self)
        b.callback=cb; self.add_item(b)
        back=discord.ui.Button(label="⬅️ Voltar",style=discord.ButtonStyle.secondary,row=1)
        async def back_cb(interaction):
            v=ConfigServidorView(self.guild_id); await interaction.response.edit_message(embed=v.embed(interaction.guild),view=v)
        back.callback=back_cb; self.add_item(back)
    def embed(self,guild):
        cfg=get_server_cfg(self.guild_id); rid=cfg.get("autorole_id"); role=guild.get_role(int(rid)) if rid else None
        return discord.Embed(title="🎭 Autorole",description=f"**Estado:** {'Ativado' if cfg.get('autorole_enabled',True) else 'Desativado'}\n**Cargo atual:** {role.mention if role else 'Não definido'}\n\nSelecione um cargo. Uma confirmação será exibida antes de salvar.",color=discord.Color.blurple())
    async def interaction_check(self,interaction):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Apenas administradores podem alterar estas configurações.",ephemeral=True); return False
        return True
    @discord.ui.select(cls=discord.ui.RoleSelect,placeholder="Selecionar cargo para autorole",row=2)
    async def selecionar(self,interaction,select):
        role=select.values[0]
        if role >= interaction.guild.me.top_role:
            return await interaction.response.send_message("❌ O cargo do bot precisa estar acima do cargo selecionado.",ephemeral=True)
        view=_ConfirmarAutoroleView(self.guild_id,role.id)
        await interaction.response.send_message(f"Confirma que o cargo {role.mention} será atribuído automaticamente aos novos membros?",view=view,ephemeral=True)


class _MenuLogsView(discord.ui.View):
    CATEGORIAS={"mensagens":"💬 Mensagens","moderacao":"🔨 Punições","usuarios":"👤 Atualizações de usuários","canais":"🗂️ Canais","cargos":"🏷️ Cargos","voz":"🎙️ Entrada e saída de call"}
    def __init__(self,guild_id:int): super().__init__(timeout=300); self.guild_id=guild_id; self._montar()
    def _cfg(self):
        cfg=get_server_cfg(self.guild_id); cfg.setdefault("logs_enabled",cfg.get("modlog_enabled",True)); cfg.setdefault("logs_categories",{k:True for k in self.CATEGORIAS}); return cfg
    def _montar(self):
        cfg=self._cfg(); ativo=cfg.get("logs_enabled",True)
        b=discord.ui.Button(label=f"{'🔴 Desativar todos os logs' if ativo else '🟢 Ativar todos os logs'}",style=discord.ButtonStyle.danger if ativo else discord.ButtonStyle.success,row=0)
        async def cb(interaction):
            c=self._cfg(); c["logs_enabled"]=not c.get("logs_enabled",True); c["modlog_enabled"]=c["logs_enabled"]; salvar_json(ARQUIVO_DADOS,dados_bot)
            b.label=f"{'🔴 Desativar todos os logs' if c['logs_enabled'] else '🟢 Ativar todos os logs'}"
            b.style=discord.ButtonStyle.danger if c['logs_enabled'] else discord.ButtonStyle.success
            await interaction.response.edit_message(embed=self.embed(interaction.guild),view=self)
        b.callback=cb; self.add_item(b)
        for idx,(key,nome) in enumerate(self.CATEGORIAS.items()):
            row=1+(idx//3); ligado=self._cfg()["logs_categories"].get(key,True)
            bt=discord.ui.Button(label=f"{'🟢' if ligado else '⚫'} {nome}",style=discord.ButtonStyle.success if ligado else discord.ButtonStyle.secondary,row=row)
            async def cat_cb(interaction,k=key):
                c=self._cfg(); c["logs_categories"][k]=not c["logs_categories"].get(k,True); salvar_json(ARQUIVO_DADOS,dados_bot)
                ligado=c["logs_categories"][k]
                bt.label=f"{'🟢' if ligado else '⚫'} {nome}"
                bt.style=discord.ButtonStyle.success if ligado else discord.ButtonStyle.secondary
                await interaction.response.edit_message(embed=self.embed(interaction.guild),view=self)
            bt.callback=cat_cb; self.add_item(bt)
        back=discord.ui.Button(label="⬅️ Voltar",style=discord.ButtonStyle.secondary,row=4)
        async def back_cb(interaction):
            v=ConfigServidorView(self.guild_id); await interaction.response.edit_message(embed=v.embed(interaction.guild),view=v)
        back.callback=back_cb; self.add_item(back)
    def embed(self,guild):
        cfg=self._cfg(); cid=cfg.get("logs_channel_id",cfg.get("modlog_id")); canal=f"<#{cid}>" if cid else "Não definido"
        linhas=[f"{'🟢' if cfg['logs_categories'].get(k,True) else '⚫'} {v}" for k,v in self.CATEGORIAS.items()]
        return discord.Embed(title="📋 Sistema de logs",description=f"**Logs gerais:** {'Ativados' if cfg.get('logs_enabled',True) else 'Desativados'}\n**Canal:** {canal}\n\n"+"\n".join(linhas)+"\n\nToque em uma categoria para ativar ou desativar somente aquele tipo de registro.",color=discord.Color.blurple())
    async def interaction_check(self,interaction):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Apenas administradores podem alterar estas configurações.",ephemeral=True); return False
        return True
    @discord.ui.select(cls=discord.ui.ChannelSelect,channel_types=[discord.ChannelType.text],placeholder="Selecionar canal de logs",row=3)
    async def selecionar_canal(self,interaction,select):
        cfg=self._cfg(); cfg["logs_channel_id"]=select.values[0].id; cfg["modlog_id"]=select.values[0].id; salvar_json(ARQUIVO_DADOS,dados_bot)
        await interaction.response.edit_message(embed=self.embed(interaction.guild),view=self)


class ConfigServidorView(discord.ui.View):
    def __init__(self,guild_id:int): super().__init__(timeout=300); self.guild_id=guild_id
    def embed(self,guild):
        cfg=get_server_cfg(self.guild_id); role=guild.get_role(int(cfg.get("autorole_id",0))) if cfg.get("autorole_id") else None
        return discord.Embed(title="⚙️ Configurações do servidor",description=("Escolha um sistema para abrir seu menu de configuração.\n\n"
            f"👋 **Boas-vindas:** {'Ativado' if cfg.get('welcome_enabled',True) else 'Desativado'}\n"
            f"🚪 **Saída:** {'Ativada' if cfg.get('goodbye_enabled',True) else 'Desativada'}\n"
            f"📋 **Logs:** {'Ativados' if cfg.get('logs_enabled',cfg.get('modlog_enabled',True)) else 'Desativados'}\n"
            f"🎭 **Autorole:** {'Ativado' if cfg.get('autorole_enabled',True) else 'Desativado'}\n"
            f"**Cargo automático:** {role.mention if role else 'Não definido'}"),color=discord.Color.blurple())
    async def interaction_check(self,interaction):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Apenas administradores podem alterar estas configurações.",ephemeral=True); return False
        return True
    @discord.ui.button(label="👋 Boas-vindas",style=discord.ButtonStyle.primary,row=0)
    async def welcome(self,interaction,button):
        v=_MenuMensagemServidor(self.guild_id,"welcome"); await interaction.response.edit_message(embed=v.embed(interaction.guild),view=v)
    @discord.ui.button(label="🚪 Saída",style=discord.ButtonStyle.primary,row=0)
    async def goodbye(self,interaction,button):
        v=_MenuMensagemServidor(self.guild_id,"goodbye"); await interaction.response.edit_message(embed=v.embed(interaction.guild),view=v)
    @discord.ui.button(label="📋 Logs",style=discord.ButtonStyle.primary,row=1)
    async def logs(self,interaction,button):
        v=_MenuLogsView(self.guild_id); await interaction.response.edit_message(embed=v.embed(interaction.guild),view=v)
    @discord.ui.button(label="🎭 Autorole",style=discord.ButtonStyle.primary,row=1)
    async def autorole(self,interaction,button):
        v=_MenuAutoroleView(self.guild_id); await interaction.response.edit_message(embed=v.embed(interaction.guild),view=v)


@bot.tree.command(name="config-servidor",description="Abre o painel de configuração do servidor")
@app_commands.checks.has_permissions(administrator=True)
async def slash_config_servidor(interaction:discord.Interaction):
    if not interaction.guild: return await interaction.response.send_message("Este comando só pode ser usado em servidores.",ephemeral=True)
    view=ConfigServidorView(interaction.guild.id)
    await interaction.response.send_message(embed=view.embed(interaction.guild),view=view,ephemeral=True)



@bot.tree.command(name="clear", description="Apaga uma quantidade de mensagens")
@app_commands.checks.has_permissions(manage_messages=True)
@app_commands.checks.bot_has_permissions(manage_messages=True, read_message_history=True)
@app_commands.describe(quantidade="Número de mensagens para apagar (1 a 100)")
async def slash_clear(
    interaction: discord.Interaction,
    quantidade: app_commands.Range[int, 1, 100],
):
    await interaction.response.defer(ephemeral=True)
    apagadas = await interaction.channel.purge(limit=quantidade)
    await interaction.followup.send(
        f"🧹 **{len(apagadas)}** mensagens apagadas com sucesso.", ephemeral=True
    )
@bot.tree.command(name="slowmode", description="Define o modo lento do canal")
@app_commands.checks.has_permissions(manage_channels=True)
@app_commands.checks.bot_has_permissions(manage_channels=True)
@app_commands.describe(segundos="Segundos de intervalo (0 para desativar, máx 21600)")
async def slash_slowmode(
    interaction: discord.Interaction,
    segundos: app_commands.Range[int, 0, 21600],
):
    await interaction.channel.edit(slowmode_delay=segundos)
    if segundos == 0:
        await interaction.response.send_message("⏱️ Modo lento desativado.")
    else:
        await interaction.response.send_message(
            f"⏱️ Modo lento definido para **{segundos}s**."
        )


def _verificar_hierarquia_punicao(interaction: discord.Interaction, membro: discord.Member):
    """Retorna aviso se o autor ou o bot não puder agir pela hierarquia."""
    guild = interaction.guild
    if guild is None:
        return "❌ Este comando só pode ser usado em um servidor."
    if membro == guild.owner:
        return "❌ Não é possível punir o dono do servidor."

    autor = interaction.user
    if autor != guild.owner and membro.top_role >= autor.top_role:
        return "❌ Você não pode punir alguém com cargo igual ou superior ao seu."

    bot_membro = guild.me
    if bot_membro is None or membro.top_role >= bot_membro.top_role:
        return "❌ Não consigo executar esta punição: o cargo do membro está igual ou acima do meu cargo mais alto."

    return None




# ============================================================
# CONFIRMAÇÃO DE AÇÕES DE MODERAÇÃO
# ============================================================
class _ConfirmacaoPunicaoView(discord.ui.View):
    def __init__(self, autor_id: int, acao):
        super().__init__(timeout=60)
        self.autor_id = autor_id
        self.acao = acao
        self.processando = False

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "❌ Apenas o moderador que iniciou esta ação pode confirmar ou cancelar.",
                 ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(label="Confirmar", style=discord.ButtonStyle.danger, emoji="✅")
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.processando:
            return await interaction.response.send_message("Esta confirmação já está sendo processada.")
        self.processando = True
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content="⏳ Executando ação de moderação...", view=self)
        try:
            await self.acao()
            await interaction.edit_original_response(content="✅ Ação confirmada e processada.", view=None)
        except Exception as exc:
            await interaction.edit_original_response(content=f"❌ Não foi possível concluir a ação: {exc}", view=None)
        self.stop()

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content="🚫 Ação cancelada. Nenhuma alteração foi realizada.", view=None)
        self.stop()

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        # A mensagem expira sem executar a ação; não é necessário editar mensagens antigas.


async def _confirmar_punicao_slash(interaction: discord.Interaction, descricao: str, acao, motivo: str = "Não informado"):
    view = _ConfirmacaoPunicaoView(interaction.user.id, acao)
    await interaction.response.send_message(
        f"⚠️ **Confirmar ação de moderação?**\n**Ação:** {descricao}\n**Motivo:** {motivo}\n**Responsável:** {interaction.user.mention}\n\nA ação só será executada após clicar em **Confirmar**. Esta confirmação expira em 60 segundos.",
        view=view,
    )


async def _confirmar_punicao_prefixo(ctx, descricao: str, acao, motivo: str = "Não informado"):
    view = _ConfirmacaoPunicaoView(ctx.author.id, acao)
    await ctx.send(
        f"⚠️ **Confirmar ação de moderação?**\n**Ação:** {descricao}\n**Motivo:** {motivo}\n**Responsável:** {ctx.author.mention}\n\nA ação só será executada após clicar em **Confirmar**. Esta confirmação expira em 60 segundos.",
        view=view,
    )


@bot.tree.command(name="kick", description="Expulsa um membro do servidor")
@app_commands.checks.has_permissions(kick_members=True)
@app_commands.checks.bot_has_permissions(kick_members=True)
@app_commands.describe(membro="Membro a ser expulso", motivo="Motivo da expulsão")
async def slash_kick(
    interaction: discord.Interaction,
    membro: discord.Member,
    motivo: str = "Não informado",
):
    async def _acao_confirmada():
        aviso_hierarquia = _verificar_hierarquia_punicao(interaction, membro)
        if aviso_hierarquia:
            return await interaction.followup.send(aviso_hierarquia)

        await membro.kick(reason=f"{motivo} | Staff: {interaction.user}")
        await interaction.followup.send(
            f"👢 **{membro}** foi expulso. Motivo: *{motivo}*"
        )

        log_emb = discord.Embed(
            title="👢 Membro Expulso",
            color=discord.Color.orange(),
            timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        log_emb.add_field(name="Membro", value=f"{membro} ({membro.id})", inline=True)
        log_emb.add_field(name="Staff", value=interaction.user.mention, inline=True)
        log_emb.add_field(name="Motivo", value=motivo, inline=False)
        await enviar_modlog(interaction.guild, log_emb)
    await _confirmar_punicao_slash(interaction, "Expulsar membro", _acao_confirmada, motivo)
@bot.tree.command(name="ban", description="Bane um membro do servidor")
@app_commands.checks.has_permissions(ban_members=True)
@app_commands.checks.bot_has_permissions(ban_members=True)
@app_commands.describe(usuario="Usuário a ser banido", motivo="Motivo do banimento")
async def slash_ban(
    interaction: discord.Interaction,
    usuario: discord.User,
    motivo: str = "Não informado",
):
    async def _acao_confirmada():
        membro = interaction.guild.get_member(usuario.id)
        if membro:
            aviso_hierarquia = _verificar_hierarquia_punicao(interaction, membro)
            if aviso_hierarquia:
                return await interaction.followup.send(aviso_hierarquia)

        await interaction.guild.ban(usuario, reason=f"{motivo} | Staff: {interaction.user}")
        await interaction.followup.send(
            f"🔨 **{usuario}** foi banido. Motivo: *{motivo}*"
        )

        log_emb = discord.Embed(
            title="🔨 Usuário Banido",
            color=discord.Color.red(),
            timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        log_emb.add_field(name="Usuário", value=f"{usuario} ({usuario.id})", inline=True)
        log_emb.add_field(name="Staff", value=interaction.user.mention, inline=True)
        log_emb.add_field(name="Motivo", value=motivo, inline=False)
        await enviar_modlog(interaction.guild, log_emb)
    await _confirmar_punicao_slash(interaction, "Banir usuário", _acao_confirmada, motivo)
@bot.tree.command(name="mute", description="Aplica mute usando o Timeout nativo do Discord")
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.checks.bot_has_permissions(moderate_members=True)
@app_commands.describe(
    membro="Membro a colocar de castigo",
    duracao="Ex: 10m, 2h ou 1d (máximo 28 dias)",
    motivo="Motivo do castigo",
)
async def slash_mute(
    interaction: discord.Interaction,
    membro: discord.Member,
    duracao: str,
    motivo: str = "Não informado",
):
    async def _acao_confirmada():
        delta = parse_duracao(duracao)
        if not delta or delta > datetime.timedelta(days=28):
            await interaction.followup.send(
                "❌ Duração inválida. Use algo como `10m`, `2h` ou `1d` (máximo 28 dias).",
                
            )
            return

        aviso_hierarquia = _verificar_hierarquia_punicao(interaction, membro)
        if aviso_hierarquia:
            return await interaction.followup.send(aviso_hierarquia)

        ate = discord.utils.utcnow() + delta
        await membro.timeout(ate, reason=f"{motivo} | Staff: {interaction.user}")
        await interaction.followup.send(
            f"🔇 **{membro.display_name}** recebeu castigo por **{duracao}**. Motivo: *{motivo}*"
        )

        log_emb = discord.Embed(
            title="🔇 Castigo Aplicado",
            color=discord.Color.yellow(),
            timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        log_emb.add_field(name="Membro", value=f"{membro} ({membro.id})", inline=True)
        log_emb.add_field(name="Duração", value=duracao, inline=True)
        log_emb.add_field(name="Staff", value=interaction.user.mention, inline=True)
        log_emb.add_field(name="Motivo", value=motivo, inline=False)
        await enviar_modlog(interaction.guild, log_emb)
    await _confirmar_punicao_slash(interaction, "Aplicar mute", _acao_confirmada, motivo)
@bot.tree.command(name="warn", description="Aplica uma advertência a um membro")
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.describe(membro="Membro advertido", motivo="Motivo da advertência")
async def slash_warn(
    interaction: discord.Interaction,
    membro: discord.Member,
    motivo: str = "Não informado",
):
    async def _acao_confirmada():
        aviso_hierarquia = _verificar_hierarquia_punicao(interaction, membro)
        if aviso_hierarquia:
            return await interaction.followup.send(aviso_hierarquia)

        guild_id = str(interaction.guild.id)
        user_id = str(membro.id)
        dados_bot["warnings"].setdefault(guild_id, {}).setdefault(user_id, []).append(
            {
                "motivo": motivo,
                "staff": str(interaction.user),
                "data": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
            }
        )
        salvar_json(ARQUIVO_DADOS, dados_bot)

        total_warns = len(dados_bot["warnings"][guild_id][user_id])
        await interaction.followup.send(
            f"⚠️ **{membro.display_name}** recebeu uma advertência (*{motivo}*). Total: **{total_warns}**."
        )
    await _confirmar_punicao_slash(interaction, "Aplicar advertência", _acao_confirmada, motivo)
@bot.tree.command(name="warnings", description="Lista as advertências de um membro")
@app_commands.describe(membro="Membro para consultar advertências")
async def slash_warnings(
    interaction: discord.Interaction, membro: Optional[discord.Member] = None
):
    membro = membro or interaction.user
    lista = (
        dados_bot["warnings"]
        .get(str(interaction.guild.id), {})
        .get(str(membro.id), [])
    )

    if not lista:
        await interaction.response.send_message(
            f"✅ **{membro.display_name}** não possui advertências."
        )
        return

    linhas = [
        f"**{i + 1}.** {w['motivo']} — *por {w['staff']} em {w['data']}*"
        for i, w in enumerate(lista)
    ]
    embed = discord.Embed(
        title=f"⚠️ Advertências de {membro.display_name} ({len(lista)})",
        description="\n".join(linhas[:15]),
        color=discord.Color.gold(),
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="unmute", description="Remove o mute nativo (Timeout) de um membro")
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.checks.bot_has_permissions(moderate_members=True)
@app_commands.describe(membro="Membro que terá o mute removido", motivo="Motivo da remoção")
async def slash_unmute(interaction: discord.Interaction, membro: discord.Member, motivo: str = "Não informado"):
    async def _acao_confirmada():
        if membro.timed_out_until is None:
            return await interaction.followup.send("ℹ️ Esse membro não está mutado.")
        aviso_hierarquia = _verificar_hierarquia_punicao(interaction, membro)
        if aviso_hierarquia:
            return await interaction.followup.send(aviso_hierarquia)
        await membro.timeout(None, reason=f"{motivo} | Staff: {interaction.user}")
        await interaction.followup.send(f"🔊 Mute removido de **{membro.display_name}**.")
        emb = discord.Embed(title="🔊 Mute removido", color=discord.Color.green(), timestamp=datetime.datetime.now(datetime.timezone.utc))
        emb.add_field(name="Membro", value=f"{membro} ({membro.id})")
        emb.add_field(name="Staff", value=interaction.user.mention)
        emb.add_field(name="Motivo", value=motivo, inline=False)
        await enviar_modlog(interaction.guild, emb)
    await _confirmar_punicao_slash(interaction, "Remover mute", _acao_confirmada, motivo)

@bot.tree.command(name="unban", description="Remove o banimento de um usuário")
@app_commands.checks.has_permissions(ban_members=True)
@app_commands.checks.bot_has_permissions(ban_members=True)
@app_commands.describe(usuario_id="ID do usuário banido", motivo="Motivo da remoção")
async def slash_unban(interaction: discord.Interaction, usuario_id: str, motivo: str = "Não informado"):
    async def _acao_confirmada():
        try:
            uid = int(usuario_id)
            usuario = await bot.fetch_user(uid)
            await interaction.guild.unban(usuario, reason=f"{motivo} | Staff: {interaction.user}")
        except (ValueError, discord.NotFound):
            return await interaction.followup.send("❌ Usuário não encontrado na lista de banidos.")
        await interaction.followup.send(f"✅ Banimento removido de **{usuario}**.")
    await _confirmar_punicao_slash(interaction, "Remover banimento", _acao_confirmada, motivo)

@bot.tree.command(name="unslowmode", description="Desativa o modo lento do canal")
@app_commands.checks.has_permissions(manage_channels=True)
@app_commands.checks.bot_has_permissions(manage_channels=True)
async def slash_unslowmode(interaction: discord.Interaction):
    await interaction.channel.edit(slowmode_delay=0)
    await interaction.response.send_message("⏱️ Modo lento desativado.")

@bot.tree.command(name="unwarn", description="Remove uma advertência de um membro")
@app_commands.checks.has_permissions(moderate_members=True)
@app_commands.describe(membro="Membro", numero="Número da advertência exibido em /warnings")
async def slash_unwarn(interaction: discord.Interaction, membro: discord.Member, numero: app_commands.Range[int, 1, 100]):
    async def _acao_confirmada():
        guild_id, user_id = str(interaction.guild.id), str(membro.id)
        lista = dados_bot.setdefault("warnings", {}).setdefault(guild_id, {}).setdefault(user_id, [])
        if numero > len(lista):
            return await interaction.followup.send("❌ Essa advertência não existe.")
        removida = lista.pop(numero - 1)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.followup.send(f"✅ Advertência removida de **{membro.display_name}**: *{removida.get('motivo', 'Sem motivo')}*.")
    await _confirmar_punicao_slash(interaction, "Remover advertência", _acao_confirmada)


@bot.tree.command(
    name="criar-canal",
    description="Cria um canal no servidor."
)
@app_commands.describe(
    tipo="Tipo do canal",
    nome="Nome do canal",
    categoria="Categoria onde será criado",
    privado="Define se o canal será privado"
)
@app_commands.choices(tipo=[
    app_commands.Choice(name="Texto", value="texto"),
    app_commands.Choice(name="Voz", value="voz"),
    app_commands.Choice(name="Anúncios", value="anuncios"),
    app_commands.Choice(name="Fórum", value="forum"),
    app_commands.Choice(name="Palco", value="palco")
])
@app_commands.checks.has_permissions(manage_channels=True)
@app_commands.checks.bot_has_permissions(manage_channels=True)
async def criar_canal(
    interaction: discord.Interaction,
    tipo: app_commands.Choice[str],
    nome: str,
    categoria: Optional[discord.CategoryChannel] = None,
    privado: bool = False
):
    guild = interaction.guild

    if guild is None:
        return await interaction.response.send_message(
            "Este comando só funciona em servidores.",
            ephemeral=True
        )

    await interaction.response.defer(ephemeral=True)

    overwrites = None

    if privado:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=False
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                manage_channels=True
            ),
            interaction.user: discord.PermissionOverwrite(
                view_channel=True,
                manage_channels=True
            )
        }

    try:
        opcoes = {
            "category": categoria,
            "overwrites": overwrites,
            "reason": f"Canal criado por {interaction.user}"
        }

        if tipo.value == "texto":
            canal = await guild.create_text_channel(nome, **opcoes)

        elif tipo.value == "voz":
            canal = await guild.create_voice_channel(nome, **opcoes)

        elif tipo.value == "anuncios":
            canal = await guild.create_text_channel(
                nome, news=True, **opcoes
            )

        elif tipo.value == "forum":
            canal = await guild.create_forum(nome, **opcoes)

        elif tipo.value == "palco":
            canal = await guild.create_stage_channel(nome, **opcoes)

        else:
            return await interaction.followup.send(
                "Tipo de canal inválido.",
                ephemeral=True
            )

        embed = discord.Embed(
            title="Canal criado com sucesso!",
            color=discord.Color.green()
        )

        embed.add_field(name="Canal", value=canal.mention)
        embed.add_field(name="Tipo", value=tipo.name)
        embed.add_field(
            name="Categoria",
            value=categoria.name if categoria else "Nenhuma"
        )
        embed.add_field(
            name="Privado",
            value="Sim" if privado else "Não"
        )

        await interaction.followup.send(
            embed=embed,
            ephemeral=True
        )

    except discord.Forbidden:
        await interaction.followup.send(
            "Não tenho permissão para criar esse canal.",
            ephemeral=True
        )

    except discord.HTTPException as erro:
        await interaction.followup.send(
            f"Erro ao criar canal: {erro}",
            ephemeral=True
        )


@criar_canal.error
async def criar_canal_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.MissingPermissions):
        mensagem = "Você precisa da permissão Gerenciar Canais."
    elif isinstance(error, app_commands.BotMissingPermissions):
        mensagem = "O bot precisa da permissão Gerenciar Canais."
    else:
        mensagem = "Ocorreu um erro ao executar o comando."

    if interaction.response.is_done():
        await interaction.followup.send(mensagem, ephemeral=True)
    else:
        await interaction.response.send_message(
            mensagem,
            ephemeral=True
        )


# ==========================================
# SISTEMA COMPLETO DE GERENCIAMENTO DE CARGOS
# Comando: /cargo
# ==========================================

import discord
from discord import app_commands


# ------------------------------------------
# VERIFICAÇÕES
# ------------------------------------------

def cargo_tem_permissao(interaction):
    if not interaction.guild:
        return False

    if not interaction.user.guild_permissions.manage_roles:
        return False

    if not interaction.guild.me.guild_permissions.manage_roles:
        return False

    return True


def cargo_pode_editar(interaction, cargo):
    if cargo is None:
        return False

    if cargo.is_default() or cargo.managed:
        return False

    membro_bot = interaction.guild.me

    if cargo >= membro_bot.top_role:
        return False

    if cargo >= interaction.user.top_role:
        return False

    return True


async def cargo_verificar(interaction):
    if not interaction.guild:
        await interaction.response.send_message(
            "Este comando só pode ser usado em um servidor.",
            ephemeral=True
        )
        return False

    if not interaction.user.guild_permissions.manage_roles:
        await interaction.response.send_message(
            "Você precisa da permissão **Gerenciar Cargos**.",
            ephemeral=True
        )
        return False

    if not interaction.guild.me.guild_permissions.manage_roles:
        await interaction.response.send_message(
            "Eu preciso da permissão **Gerenciar Cargos**.",
            ephemeral=True
        )
        return False

    return True


# ------------------------------------------
# VIEW BASE
# ------------------------------------------

class CargoView(discord.ui.View):

    def __init__(self, usuario_id):
        super().__init__(timeout=180)
        self.usuario_id = usuario_id

    async def verificar_usuario(self, interaction):
        if interaction.user.id != self.usuario_id:
            await interaction.response.send_message(
                "Este menu não pertence a você.",
                ephemeral=True
            )
            return False

        return True


# ------------------------------------------
# MODAL DE CRIAÇÃO
# ------------------------------------------

class CargoCriarModal(discord.ui.Modal, title="Criar cargo"):

    nome = discord.ui.TextInput(
        label="Nome do cargo",
        placeholder="Digite o nome do cargo",
        max_length=100,
        required=True
    )

    def __init__(self):
        super().__init__()

    async def on_submit(self, interaction):

        if not await cargo_verificar(interaction):
            return

        try:
            cargo = await interaction.guild.create_role(
                name=self.nome.value,
                reason=f"Cargo criado por {interaction.user}"
            )

            await interaction.response.send_message(
                f"Cargo {cargo.mention} criado!\n\n"
                "Agora você pode configurar as opções abaixo.",
                ephemeral=True,
                view=CargoEditarView(interaction.user.id, cargo)
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "Não tenho permissão para criar cargos.",
                ephemeral=True
            )

        except discord.HTTPException as erro:
            await interaction.response.send_message(
                f"Erro ao criar cargo: {erro}",
                ephemeral=True
            )


# ------------------------------------------
# MODAL DE NOME
# ------------------------------------------

class CargoNomeModal(discord.ui.Modal, title="Alterar nome"):

    nome = discord.ui.TextInput(
        label="Novo nome",
        max_length=100,
        required=True
    )

    def __init__(self, cargo):
        super().__init__()
        self.cargo = cargo
        self.nome.default = cargo.name

    async def on_submit(self, interaction):

        if not await cargo_verificar(interaction):
            return

        if not cargo_pode_editar(interaction, self.cargo):
            await interaction.response.send_message(
                "Não posso editar esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        try:
            await self.cargo.edit(name=self.nome.value)

            await interaction.response.send_message(
                "Nome do cargo atualizado!",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "Não tenho permissão para editar esse cargo.",
                ephemeral=True
            )


# ------------------------------------------
# MODAL DE COR
# ------------------------------------------

class CargoCorModal(discord.ui.Modal, title="Alterar cor"):

    cor = discord.ui.TextInput(
        label="Cor hexadecimal",
        placeholder="Exemplo: #FF0000",
        max_length=7,
        required=True
    )

    def __init__(self, cargo):
        super().__init__()
        self.cargo = cargo

    async def on_submit(self, interaction):

        if not await cargo_verificar(interaction):
            return

        if not cargo_pode_editar(interaction, self.cargo):
            await interaction.response.send_message(
                "Não posso editar esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        valor = self.cor.value.strip().replace("#", "")

        try:
            if len(valor) != 6:
                raise ValueError

            cor = discord.Color(int(valor, 16))

        except ValueError:
            await interaction.response.send_message(
                "Cor inválida. Use o formato `#FF0000`.",
                ephemeral=True
            )
            return

        try:
            await self.cargo.edit(color=cor)

            await interaction.response.send_message(
                "Cor do cargo atualizada!",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "Não tenho permissão para editar esse cargo.",
                ephemeral=True
            )


# ------------------------------------------
# MODAL DE POSIÇÃO
# ------------------------------------------

class CargoPosicaoModal(discord.ui.Modal, title="Alterar posição"):

    posicao = discord.ui.TextInput(
        label="Nova posição",
        placeholder="Digite um número",
        max_length=4,
        required=True
    )

    def __init__(self, cargo):
        super().__init__()
        self.cargo = cargo
        self.posicao.default = str(cargo.position)

    async def on_submit(self, interaction):

        if not await cargo_verificar(interaction):
            return

        if not cargo_pode_editar(interaction, self.cargo):
            await interaction.response.send_message(
                "Não posso editar esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        try:
            posicao = int(self.posicao.value)

            if posicao < 1:
                raise ValueError

            await self.cargo.edit(position=posicao)

            await interaction.response.send_message(
                "Posição do cargo atualizada!",
                ephemeral=True
            )

        except ValueError:
            await interaction.response.send_message(
                "Digite uma posição numérica válida.",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "Não tenho permissão para alterar a posição.",
                ephemeral=True
            )

        except discord.HTTPException:
            await interaction.response.send_message(
                "Não foi possível alterar essa posição. "
                "Verifique a hierarquia dos cargos.",
                ephemeral=True
            )


# ------------------------------------------
# PERMISSÕES DO CARGO
# ------------------------------------------

class CargoPermissoesView(CargoView):

    def __init__(self, usuario_id, cargo):
        super().__init__(usuario_id)

        self.cargo = cargo

        permissoes = discord.Permissions.VALID_FLAGS

        self.valores = {
            chave: getattr(cargo.permissions, chave)
            for chave in permissoes
        }

        lista = list(permissoes.items())

        # Cada menu possui no máximo 25 opções.
        self.grupos = [
            lista[i:i + 25]
            for i in range(0, len(lista), 25)
        ]

        for numero, grupo in enumerate(self.grupos, start=1):

            opcoes = []

            for chave, _ in grupo:

                opcoes.append(
                    discord.SelectOption(
                        label=chave.replace("_", " ").title()[:100],
                        value=chave,
                        default=self.valores.get(chave, False)
                    )
                )

            select = discord.ui.Select(
                placeholder=f"Permissões - Página {numero}",
                min_values=0,
                max_values=len(opcoes),
                options=opcoes
            )

            async def callback(interaction, grupo=grupo, select=select):

                if not await self.verificar_usuario(interaction):
                    return

                selecionadas = set(select.values)

                for chave, _ in grupo:
                    self.valores[chave] = chave in selecionadas

                await interaction.response.defer()

            select.callback = callback
            self.add_item(select)

    @discord.ui.button(
        label="Salvar permissões",
        emoji="💾",
        style=discord.ButtonStyle.success
    )
    async def salvar(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        if not cargo_pode_editar(interaction, self.cargo):
            await interaction.response.send_message(
                "Não posso editar esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        permissoes = discord.Permissions.none()

        for chave, valor in self.valores.items():
            setattr(permissoes, chave, valor)

        try:
            await self.cargo.edit(permissions=permissoes)

            await interaction.response.send_message(
                "Permissões do cargo atualizadas!",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "Não tenho permissão para alterar as permissões.",
                ephemeral=True
            )


# ------------------------------------------
# PAINEL DE EDIÇÃO
# ------------------------------------------

class CargoEditarView(CargoView):

    def __init__(self, usuario_id, cargo):
        super().__init__(usuario_id)
        self.cargo = cargo

    @discord.ui.button(
        label="Nome",
        emoji="📝",
        style=discord.ButtonStyle.primary
    )
    async def nome(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        await interaction.response.send_modal(
            CargoNomeModal(self.cargo)
        )

    @discord.ui.button(
        label="Cor",
        emoji="🎨",
        style=discord.ButtonStyle.primary
    )
    async def cor(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        await interaction.response.send_modal(
            CargoCorModal(self.cargo)
        )

    @discord.ui.button(
        label="Permissões",
        emoji="🔐",
        style=discord.ButtonStyle.primary
    )
    async def permissoes(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        if not cargo_pode_editar(interaction, self.cargo):
            await interaction.response.send_message(
                "Não posso editar esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            "Selecione as permissões desejadas.\n"
            "Você pode usar os menus de cada página e depois salvar.",
            ephemeral=True,
            view=CargoPermissoesView(
                interaction.user.id,
                self.cargo
            )
        )

    @discord.ui.button(
        label="Posição",
        emoji="↕️",
        style=discord.ButtonStyle.primary
    )
    async def posicao(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        await interaction.response.send_modal(
            CargoPosicaoModal(self.cargo)
        )

    @discord.ui.button(
        label="Mostrar separadamente",
        emoji="👥",
        style=discord.ButtonStyle.secondary
    )
    async def separar(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        if not cargo_pode_editar(interaction, self.cargo):
            await interaction.response.send_message(
                "Não posso editar esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        try:
            novo_estado = not self.cargo.hoist

            await self.cargo.edit(hoist=novo_estado)

            estado = "ativada" if novo_estado else "desativada"

            await interaction.response.send_message(
                f"Exibição separada {estado}!",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "Não tenho permissão para editar esse cargo.",
                ephemeral=True
            )


# ------------------------------------------
# SELEÇÃO DE CARGO
# ------------------------------------------

class CargoSelecionarView(CargoView):

    def __init__(self, usuario_id, cargos, acao, pagina=0):
        super().__init__(usuario_id)
        self.acao = acao
        self.cargos = list(cargos)
        total_paginas = max(1, (len(self.cargos) + 9) // 10)
        self.pagina = max(0, min(int(pagina), total_paginas - 1))
        inicio = self.pagina * 10
        opcoes = [
            discord.SelectOption(label=cargo.name[:100], value=str(cargo.id))
            for cargo in self.cargos[inicio:inicio + 10]
        ]
        if opcoes:
            select = discord.ui.Select(
                placeholder="Selecione um cargo",
                min_values=1,
                max_values=1,
                options=opcoes,
                row=0,
            )
            select.callback = self.selecionar
            self.add_item(select)

        anterior = discord.ui.Button(label="Anterior", style=discord.ButtonStyle.secondary,
                                     row=1, disabled=self.pagina <= 0)
        proximo = discord.ui.Button(label="Próxima", style=discord.ButtonStyle.secondary,
                                    row=1, disabled=self.pagina >= total_paginas - 1)

        async def mudar_pagina(interaction, delta):
            if not await self.verificar_usuario(interaction):
                return
            nova = CargoSelecionarView(self.usuario_id, self.cargos, self.acao, self.pagina + delta)
            await interaction.response.edit_message(view=nova)

        anterior.callback = lambda i: mudar_pagina(i, -1)
        proximo.callback = lambda i: mudar_pagina(i, 1)
        self.add_item(anterior)
        self.add_item(proximo)

    async def selecionar(self, interaction):

        if not await self.verificar_usuario(interaction):
            return

        cargo_id = int(interaction.data["values"][0])
        cargo = interaction.guild.get_role(cargo_id)

        if not cargo:
            await interaction.response.send_message(
                "Esse cargo não existe mais.",
                ephemeral=True
            )
            return

        if not cargo_pode_editar(interaction, cargo):
            await interaction.response.send_message(
                "Você não pode gerenciar esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        if self.acao == "editar":

            await interaction.response.send_message(
                f"Editando o cargo {cargo.mention}.",
                ephemeral=True,
                view=CargoEditarView(
                    interaction.user.id,
                    cargo
                )
            )

        elif self.acao == "excluir":

            await interaction.response.send_message(
                f"Tem certeza que deseja excluir {cargo.mention}?",
                ephemeral=True,
                view=CargoExcluirView(
                    interaction.user.id,
                    cargo
                )
            )


# ------------------------------------------
# CONFIRMAÇÃO DE EXCLUSÃO
# ------------------------------------------

class CargoExcluirView(CargoView):

    def __init__(self, usuario_id, cargo):
        super().__init__(usuario_id)
        self.cargo = cargo

    @discord.ui.button(
        label="Confirmar exclusão",
        emoji="🗑️",
        style=discord.ButtonStyle.danger
    )
    async def confirmar(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        if not await cargo_verificar(interaction):
            return

        if not cargo_pode_editar(interaction, self.cargo):
            await interaction.response.send_message(
                "Não posso excluir esse cargo por causa da hierarquia.",
                ephemeral=True
            )
            return

        try:
            nome = self.cargo.name

            await self.cargo.delete(
                reason=f"Excluído por {interaction.user}"
            )

            await interaction.response.send_message(
                f"Cargo **{nome}** excluído!",
                ephemeral=True
            )

        except discord.Forbidden:
            await interaction.response.send_message(
                "Não tenho permissão para excluir esse cargo.",
                ephemeral=True
            )

    @discord.ui.button(
        label="Cancelar",
        emoji="❌",
        style=discord.ButtonStyle.secondary
    )
    async def cancelar(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        await interaction.response.send_message(
            "Exclusão cancelada.",
            ephemeral=True
        )


# ------------------------------------------
# MENU PRINCIPAL
# ------------------------------------------

class CargoMenuView(CargoView):

    @discord.ui.button(
        label="Criar",
        emoji="➕",
        style=discord.ButtonStyle.success
    )
    async def criar(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        if not await cargo_verificar(interaction):
            return

        await interaction.response.send_modal(
            CargoCriarModal()
        )

    @discord.ui.button(
        label="Editar",
        emoji="✏️",
        style=discord.ButtonStyle.primary
    )
    async def editar(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        if not await cargo_verificar(interaction):
            return

        cargos = [
            cargo for cargo in interaction.guild.roles
            if not cargo.is_default()
            and not cargo.managed
            and cargo < interaction.guild.me.top_role
            and cargo < interaction.user.top_role
        ]

        if not cargos:
            await interaction.response.send_message(
                "Não existem cargos que você possa editar.",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            "Selecione o cargo que deseja editar.",
            ephemeral=True,
            view=CargoSelecionarView(
                interaction.user.id,
                cargos,
                "editar"
            )
        )

    @discord.ui.button(
        label="Excluir",
        emoji="🗑️",
        style=discord.ButtonStyle.danger
    )
    async def excluir(self, interaction, button):

        if not await self.verificar_usuario(interaction):
            return

        if not await cargo_verificar(interaction):
            return

        cargos = [
            cargo for cargo in interaction.guild.roles
            if not cargo.is_default()
            and not cargo.managed
            and cargo < interaction.guild.me.top_role
            and cargo < interaction.user.top_role
        ]

        if not cargos:
            await interaction.response.send_message(
                "Não existem cargos que você possa excluir.",
                ephemeral=True
            )
            return

        await interaction.response.send_message(
            "Selecione o cargo que deseja excluir.",
            ephemeral=True,
            view=CargoSelecionarView(
                interaction.user.id,
                cargos,
                "excluir"
            )
        )


# ------------------------------------------
# COMANDO /CARGO
# ------------------------------------------

@bot.tree.command(
    name="cargo",
    description="Gerenciar cargos do servidor"
)
@app_commands.guild_only()
async def cargo(interaction: discord.Interaction):

    if not await cargo_verificar(interaction):
        return

    embed = discord.Embed(
        title="👑 Gerenciamento de Cargos",
        description=(
            "Gerencie os cargos do servidor pelo menu abaixo.\n\n"
            "➕ **Criar:** cria um novo cargo.\n"
            "✏️ **Editar:** altera um cargo existente.\n"
            "🗑️ **Excluir:** remove um cargo do servidor.\n\n"
            "As opções de configuração incluem nome, cor, "
            "permissões, posição e exibição separada."
        ),
        color=discord.Color.blurple()
    )

    await interaction.response.send_message(
        embed=embed,
        view=CargoMenuView(interaction.user.id),
        ephemeral=True
    )


# ==========================================
# COMANDOS DE PREFIXO - MODERAÇÃO
# Prefixo dinâmico por servidor
# ==========================================

import discord
import datetime
from typing import Optional
from discord.ext import commands


# ------------------------------------------
# VERIFICAÇÃO DE HIERARQUIA
# ------------------------------------------

def prefixo_verificar_hierarquia(ctx, membro):
    """Verifica se o moderador e o bot podem agir sobre o membro."""

    if membro == ctx.guild.owner:
        return False

    if ctx.author != ctx.guild.owner:
        if membro.top_role >= ctx.author.top_role:
            return False

    bot_membro = ctx.guild.me

    if bot_membro is None:
        return False

    if membro.top_role >= bot_membro.top_role:
        return False

    return True


# ------------------------------------------
# CLEAR
# ------------------------------------------


@commands.command(name="clear", aliases=["limpar",])
@commands.guild_only()
@commands.has_permissions(manage_messages=True)
@commands.bot_has_permissions(
    manage_messages=True,
    read_message_history=True
)
async def prefix_clear(ctx, quantidade: int):

    if quantidade < 1 or quantidade > 100:
        return await ctx.send(
            "❌ Informe uma quantidade entre 1 e 100."
        )

    apagadas = await ctx.channel.purge(
        limit=quantidade + 1
    )

    total = max(0, len(apagadas) - 1)

    embed = discord.Embed(
        title="🧹 Limpeza de mensagens",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )

    embed.add_field(
        name="Mensagens apagadas",
        value=f"**{total}**",
        inline=True
    )

    embed.add_field(
        name="Responsável",
        value=ctx.author.mention,
        inline=True
    )

    embed.add_field(
        name="Canal",
        value=ctx.channel.mention,
        inline=True
    )

    await ctx.send(embed=embed, delete_after=10)



# ------------------------------------------
# SLOWMODE
# ------------------------------------------

@commands.command(name="slowmode")
@commands.guild_only()
@commands.has_permissions(manage_channels=True)
@commands.bot_has_permissions(manage_channels=True)
async def prefix_slowmode(ctx, segundos: int):

    if segundos < 0 or segundos > 21600:
        return await ctx.send(
            "❌ Informe um intervalo entre 0 e 21600 segundos."
        )

    await ctx.channel.edit(slowmode_delay=segundos)

    if segundos == 0:
        await ctx.send("⏱️ Modo lento desativado.")
    else:
        await ctx.send(
            f"⏱️ Modo lento definido para **{segundos}s**."
        )


# ------------------------------------------
# KICK
# ------------------------------------------

@commands.command(name="kick")
@commands.guild_only()
@commands.has_permissions(kick_members=True)
@commands.bot_has_permissions(kick_members=True)
async def prefix_kick(
    ctx,
    membro: discord.Member,
    *,
    motivo="Não informado"
):

    async def _acao_confirmada():
        if not prefixo_verificar_hierarquia(ctx, membro):
            return await ctx.send(
                "❌ Você ou o bot não podem expulsar esse membro por causa da hierarquia."
            )

        await membro.kick(
            reason=f"{motivo} | Staff: {ctx.author}"
        )

        await ctx.send(
            f"👢 **{membro}** foi expulso. Motivo: *{motivo}*"
        )

        log_emb = discord.Embed(
            title="👢 Membro Expulso",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )

        log_emb.add_field(
            name="Membro",
            value=f"{membro} ({membro.id})",
            inline=True
        )

        log_emb.add_field(
            name="Staff",
            value=ctx.author.mention,
            inline=True
        )

        log_emb.add_field(
            name="Motivo",
            value=motivo,
            inline=False
        )

        await enviar_modlog(ctx.guild, log_emb)
    await _confirmar_punicao_prefixo(ctx, "Expulsar membro", _acao_confirmada, motivo)


# ------------------------------------------
# BAN
# ------------------------------------------

@commands.command(name="ban")
@commands.guild_only()
@commands.has_permissions(ban_members=True)
@commands.bot_has_permissions(ban_members=True)
async def prefix_ban(
    ctx,
    usuario: discord.User,
    *,
    motivo="Não informado"
):

    async def _acao_confirmada():
        membro = ctx.guild.get_member(usuario.id)

        if membro and not prefixo_verificar_hierarquia(ctx, membro):
            return await ctx.send(
                "❌ Você ou o bot não podem banir esse membro por causa da hierarquia."
            )

        await ctx.guild.ban(
            usuario,
            reason=f"{motivo} | Staff: {ctx.author}"
        )

        await ctx.send(
            f"🔨 **{usuario}** foi banido. Motivo: *{motivo}*"
        )

        log_emb = discord.Embed(
            title="🔨 Usuário Banido",
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow()
        )

        log_emb.add_field(
            name="Usuário",
            value=f"{usuario} ({usuario.id})",
            inline=True
        )

        log_emb.add_field(
            name="Staff",
            value=ctx.author.mention,
            inline=True
        )

        log_emb.add_field(
            name="Motivo",
            value=motivo,
            inline=False
        )

        await enviar_modlog(ctx.guild, log_emb)
    await _confirmar_punicao_prefixo(ctx, "Banir usuário", _acao_confirmada, motivo)


# ------------------------------------------
# MUTE
# ------------------------------------------

@commands.command(name="mute")
@commands.guild_only()
@commands.has_permissions(moderate_members=True)
@commands.bot_has_permissions(moderate_members=True)
async def prefix_mute(
    ctx,
    membro: discord.Member,
    duracao: str,
    *,
    motivo="Não informado"
):

    async def _acao_confirmada():
        if not prefixo_verificar_hierarquia(ctx, membro):
            return await ctx.send(
                "❌ Você ou o bot não podem aplicar castigo nesse membro por causa da hierarquia."
            )

        delta = parse_duracao(duracao)

        if not delta or delta > datetime.timedelta(days=28):
            return await ctx.send(
                "❌ Duração inválida. Use `10m`, `2h` ou `1d` (máximo 28 dias)."
            )

        ate = discord.utils.utcnow() + delta

        await membro.timeout(
            ate,
            reason=f"{motivo} | Staff: {ctx.author}"
        )

        await ctx.send(
            f"🔇 **{membro.display_name}** recebeu castigo por **{duracao}**. "
            f"Motivo: *{motivo}*"
        )

        log_emb = discord.Embed(
            title="🔇 Castigo Aplicado",
            color=discord.Color.yellow(),
            timestamp=discord.utils.utcnow()
        )

        log_emb.add_field(
            name="Membro",
            value=f"{membro} ({membro.id})",
            inline=True
        )

        log_emb.add_field(
            name="Duração",
            value=duracao,
            inline=True
        )

        log_emb.add_field(
            name="Staff",
            value=ctx.author.mention,
            inline=True
        )

        log_emb.add_field(
            name="Motivo",
            value=motivo,
            inline=False
        )

        await enviar_modlog(ctx.guild, log_emb)
    await _confirmar_punicao_prefixo(ctx, "Aplicar mute", _acao_confirmada, motivo)


# ------------------------------------------
# WARN
# ------------------------------------------

@commands.command(name="warn")
@commands.guild_only()
@commands.has_permissions(moderate_members=True)
async def prefix_warn(
    ctx,
    membro: discord.Member,
    *,
    motivo="Não informado"
):

    async def _acao_confirmada():
        if not prefixo_verificar_hierarquia(ctx, membro):
            return await ctx.send(
                "❌ Você não pode advertir esse membro por causa da hierarquia."
            )

        guild_id = str(ctx.guild.id)
        user_id = str(membro.id)

        dados_bot["warnings"].setdefault(
            guild_id, {}
        ).setdefault(user_id, []).append({
            "motivo": motivo,
            "staff": str(ctx.author),
            "data": datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
        })

        salvar_json(ARQUIVO_DADOS, dados_bot)

        total_warns = len(
            dados_bot["warnings"][guild_id][user_id]
        )

        await ctx.send(
            f"⚠️ **{membro.display_name}** recebeu uma advertência "
            f"(*{motivo}*). Total: **{total_warns}**."
        )
    await _confirmar_punicao_prefixo(ctx, "Aplicar advertência", _acao_confirmada, motivo)


# ------------------------------------------
# WARNINGS
# ------------------------------------------

@commands.command(name="warnings", aliases=["warn list","warns",])
@commands.guild_only()
async def prefix_warnings(
    ctx,
    membro: Optional[discord.Member] = None
):

    membro = membro or ctx.author

    lista = (
        dados_bot["warnings"]
        .get(str(ctx.guild.id), {})
        .get(str(membro.id), [])
    )

    if not lista:
        return await ctx.send(
            f"✅ **{membro.display_name}** não possui advertências."
        )

    linhas = [
        f"**{i + 1}.** {w['motivo']} — "
        f"*por {w['staff']} em {w['data']}*"
        for i, w in enumerate(lista)
    ]

    embed = discord.Embed(
        title=f"⚠️ Advertências de {membro.display_name} ({len(lista)})",
        description="\n".join(linhas[:15]),
        color=discord.Color.gold()
    )

    await ctx.send(embed=embed)


# ------------------------------------------
# UNMUTE
# ------------------------------------------

@commands.command(name="unmute")
@commands.guild_only()
@commands.has_permissions(moderate_members=True)
@commands.bot_has_permissions(moderate_members=True)
async def prefix_unmute(
    ctx,
    membro: discord.Member,
    *,
    motivo="Não informado"
):

    async def _acao_confirmada():
        if not prefixo_verificar_hierarquia(ctx, membro):
            return await ctx.send(
                "❌ Você ou o bot não podem remover o castigo desse membro por causa da hierarquia."
            )

        if membro.timed_out_until is None:
            return await ctx.send(
                "ℹ️ Esse membro não está mutado."
            )

        await membro.timeout(
            None,
            reason=f"{motivo} | Staff: {ctx.author}"
        )

        await ctx.send(
            f"🔊 Mute removido de **{membro.display_name}**."
        )

        emb = discord.Embed(
            title="🔊 Mute removido",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )

        emb.add_field(
            name="Membro",
            value=f"{membro} ({membro.id})"
        )

        emb.add_field(
            name="Staff",
            value=ctx.author.mention
        )

        emb.add_field(
            name="Motivo",
            value=motivo,
            inline=False
        )

        await enviar_modlog(ctx.guild, emb)
    await _confirmar_punicao_prefixo(ctx, "Remover mute", _acao_confirmada, motivo)


# ------------------------------------------
# UNBAN
# ------------------------------------------

@commands.command(name="unban")
@commands.guild_only()
@commands.has_permissions(ban_members=True)
@commands.bot_has_permissions(ban_members=True)
async def prefix_unban(
    ctx,
    usuario_id: int,
    *,
    motivo="Não informado"
):

    async def _acao_confirmada():
        try:
            usuario = await bot.fetch_user(usuario_id)

            await ctx.guild.unban(
                usuario,
                reason=f"{motivo} | Staff: {ctx.author}"
            )

        except discord.NotFound:
            return await ctx.send(
                "❌ Usuário não encontrado na lista de banidos."
            )

        await ctx.send(
            f"✅ Banimento removido de **{usuario}**."
        )
    await _confirmar_punicao_prefixo(ctx, "Remover banimento", _acao_confirmada, motivo)


# ------------------------------------------
# UNSLOWMODE
# ------------------------------------------

@commands.command(name="unslowmode")
@commands.guild_only()
@commands.has_permissions(manage_channels=True)
@commands.bot_has_permissions(manage_channels=True)
async def prefix_unslowmode(ctx):

    await ctx.channel.edit(slowmode_delay=0)

    await ctx.send(
        "⏱️ Modo lento desativado."
    )


# ------------------------------------------
# UNWARN
# ------------------------------------------

@commands.command(name="unwarn")
@commands.guild_only()
@commands.has_permissions(moderate_members=True)
async def prefix_unwarn(
    ctx,
    membro: discord.Member,
    numero: int
):

    async def _acao_confirmada():
        if numero < 1:
            return await ctx.send(
                "❌ Informe um número de advertência válido."
            )

        guild_id = str(ctx.guild.id)
        user_id = str(membro.id)

        lista = (
            dados_bot.setdefault("warnings", {})
            .setdefault(guild_id, {})
            .setdefault(user_id, [])
        )

        if numero > len(lista):
            return await ctx.send(
                "❌ Essa advertência não existe."
            )

        removida = lista.pop(numero - 1)

        salvar_json(ARQUIVO_DADOS, dados_bot)

        await ctx.send(
            f"✅ Advertência removida de **{membro.display_name}**: "
            f"*{removida.get('motivo', 'Sem motivo')}*."
        )
    await _confirmar_punicao_prefixo(ctx, "Remover advertência", _acao_confirmada)


# ------------------------------------------
# REGISTRO DOS COMANDOS
# ------------------------------------------

bot.add_command(prefix_clear)
bot.add_command(prefix_slowmode)
bot.add_command(prefix_kick)
bot.add_command(prefix_ban)
bot.add_command(prefix_mute)
bot.add_command(prefix_warn)
bot.add_command(prefix_warnings)
bot.add_command(prefix_unmute)
bot.add_command(prefix_unban)
bot.add_command(prefix_unslowmode)
bot.add_command(prefix_unwarn)

# ============================================================
# AVISOS DE PERMISSÃO (SLASH E PREFIXO)
# ============================================================

_PERMISSOES_PT = {
    "administrator": "Administrador",
    "manage_guild": "Gerenciar servidor",
    "manage_channels": "Gerenciar canais",
    "manage_messages": "Gerenciar mensagens",
    "read_message_history": "Ler histórico de mensagens",
    "kick_members": "Expulsar membros",
    "ban_members": "Banir membros",
    "moderate_members": "Moderar membros",
    "manage_roles": "Gerenciar cargos",
    "manage_nicknames": "Gerenciar apelidos",
    "view_channel": "Ver canal",
    "send_messages": "Enviar mensagens",
    "embed_links": "Inserir links",
    "attach_files": "Anexar arquivos",
}

def _nomes_permissoes(permissoes):
    return ", ".join(_PERMISSOES_PT.get(p, p.replace("_", " ").capitalize()) for p in permissoes)

async def _avisar_permissao_slash(interaction, mensagem):
    try:
        if interaction.response.is_done():
            await interaction.followup.send(mensagem, ephemeral=True)
        else:
            await interaction.response.send_message(mensagem, ephemeral=True)
    except discord.HTTPException:
        pass

async def _moderacao_app_command_error(interaction, error):
    erro = getattr(error, "original", error)
    if isinstance(erro, app_commands.MissingPermissions):
        faltam = _nomes_permissoes(erro.missing_permissions)
        mensagem = f"❌ Você não tem a permissão necessária: **{faltam}**."
    elif isinstance(erro, app_commands.BotMissingPermissions):
        faltam = _nomes_permissoes(erro.missing_permissions)
        mensagem = f"🤖 Não consigo executar esta ação. Está faltando no bot: **{faltam}**."
    elif isinstance(erro, discord.Forbidden):
        mensagem = "🤖 O Discord impediu esta ação. Verifique as permissões do bot e a posição dos cargos."
    else:
        # Erros inesperados não devem ser mascarados como falta de permissão.
        print(f"[MODERAÇÃO] Erro em comando slash: {type(erro).__name__}: {erro}")
        mensagem = "❌ Ocorreu um erro ao executar o comando. Tente novamente."
    await _avisar_permissao_slash(interaction, mensagem)

async def _moderacao_prefix_command_error(ctx, error):
    erro = getattr(error, "original", error)
    if isinstance(erro, commands.MissingPermissions):
        faltam = _nomes_permissoes(erro.missing_perms)
        mensagem = f"❌ Você não tem a permissão necessária: **{faltam}**."
    elif isinstance(erro, commands.BotMissingPermissions):
        faltam = _nomes_permissoes(erro.missing_perms)
        mensagem = f"🤖 Não consigo executar esta ação. Está faltando no bot: **{faltam}**."
    elif isinstance(erro, discord.Forbidden):
        mensagem = "🤖 O Discord impediu esta ação. Verifique as permissões do bot e a posição dos cargos."
    elif isinstance(erro, commands.CommandNotFound):
        return
    else:
        print(f"[MODERAÇÃO] Erro em comando de prefixo: {type(erro).__name__}: {erro}")
        mensagem = "❌ Ocorreu um erro ao executar o comando. Tente novamente."
    try:
        await ctx.send(mensagem, delete_after=12)
    except discord.HTTPException:
        pass

# O CommandTree usa on_error como ponto global para falhas de app commands.
bot.tree.on_error = _moderacao_app_command_error
bot.add_listener(_moderacao_prefix_command_error, "on_command_error")

