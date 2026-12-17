"""Conquistas e categorias de eventos com armazenamento independente."""
import json, os, re
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})
ARQ_CONQ="conquistas_data.json"
def _dados():
    try:
        with open(ARQ_CONQ,"r",encoding="utf-8") as f: d=json.load(f)
    except (OSError,json.JSONDecodeError): d={}
    d.setdefault("conquistas",{}); d.setdefault("categorias",["cotidiana","economia","interatividade","colecionador","limitado"]); d.setdefault("eventos",{}); d.setdefault("usuarios",{}); return d
def _salvar(d):
    with open(ARQ_CONQ,"w",encoding="utf-8") as f: json.dump(d,f,indent=2,ensure_ascii=False)
def _slug(s):
    s=(s or "").lower().strip(); s=re.sub(r"[^a-z0-9_-]+","-",s); return s.strip("-")[:48]
def _is_owner(i): return _is_dono_bot(i.user.id)

class CriarConquistaModal(discord.ui.Modal, title="Criar conquista"):
    nome=discord.ui.TextInput(label="Nome",max_length=70,required=True)
    raridade=discord.ui.TextInput(label="Raridade",placeholder="comum, raro, epico, lendario...",max_length=24,required=True)
    requisito=discord.ui.TextInput(label="Código-fonte do requisito (Python)",style=discord.TextStyle.paragraph,max_length=4000,required=True,placeholder="def verificar(usuario, dados):\\n    return dados.get('mensagens', 0) >= 10")
    sub=discord.ui.TextInput(label="Sub-raridade (opcional)",placeholder="Tempo Limitado",max_length=40,required=False)
    descricao=discord.ui.TextInput(label="Descrição (opcional)",style=discord.TextStyle.paragraph,max_length=250,required=False)
    def __init__(self, autor): super().__init__(); self.autor=autor
    async def on_submit(self, interaction):
        if interaction.user.id!=self.autor: return await interaction.response.send_message("Menu de outra pessoa.",ephemeral=True)
        d=_dados(); slug=_slug(str(self.nome.value));
        try: validar_codigo_requisito(str(self.requisito.value))
        except ValueError as erro: return await interaction.response.send_message(f"❌ Código de requisito inválido: {erro}",ephemeral=True)
        if not slug: return await interaction.response.send_message("Nome inválido.",ephemeral=True)
        d["conquistas"][slug]={"nome":str(self.nome.value),"raridade":str(self.raridade.value).lower(),"sub_raridade":str(self.sub.value or "").strip(),"requisito":"Requisito definido por código-fonte Python.","requisito_codigo":str(self.requisito.value),"categoria":"cotidiana","descricao":str(self.descricao.value or ""),"evento":""}; _salvar(d)
        await interaction.response.send_message(f"✅ Conquista **{self.nome.value}** criada. Escolha a categoria:",view=CategoriaConquistaView(self.autor,slug),ephemeral=True)
class CategoriaConquistaView(discord.ui.View):
    def __init__(self, autor, chave):
        super().__init__(timeout=120); self.autor=autor; self.chave=chave
        d=_dados(); cats=d.get("categorias",["cotidiana"])
        sel=discord.ui.Select(placeholder="Categoria da conquista",options=[discord.SelectOption(label=str(x).title()[:100],value=x) for x in cats[:25]])
        async def cb(i):
            if i.user.id!=self.autor: return await i.response.send_message("Menu de outra pessoa.",ephemeral=True)
            fresh=_dados(); cat=sel.values[0]; fresh['conquistas'][self.chave]['categoria']=cat
            if cat!="limitado": fresh['conquistas'][self.chave]['evento']=''
            _salvar(fresh)
            if cat=="limitado":
                eventos=fresh.get('eventos',{})
                if not eventos: return await i.response.send_message("Categoria salva. Cadastre um evento em `/ger-eventos` e depois associe-o em `/conquista-editar`.",ephemeral=True)
                ev=discord.ui.Select(placeholder="Evento de tempo limitado",options=[discord.SelectOption(label=str(v.get('nome',k))[:100],value=k) for k,v in list(eventos.items())[:25]])
                vw=discord.ui.View(timeout=120)
                async def evcb(j):
                    if j.user.id!=self.autor: return await j.response.send_message("Menu de outra pessoa.",ephemeral=True)
                    d2=_dados(); d2['conquistas'][self.chave]['evento']=ev.values[0]; d2['conquistas'][self.chave]['sub_raridade']='tempo_limitado'; _salvar(d2)
                    await j.response.send_message("🎟️ Evento associado à conquista.",ephemeral=True)
                ev.callback=evcb; vw.add_item(ev)
                return await i.response.send_message("Escolha o evento:",view=vw,ephemeral=True)
            await i.response.send_message(f"✅ Categoria definida: **{cat}**.",ephemeral=True)
        sel.callback=cb; self.add_item(sel)

class EditarConquistaModal(discord.ui.Modal, title="Editar conquista"):
    nome=discord.ui.TextInput(label="Nome",max_length=70,required=True)
    raridade=discord.ui.TextInput(label="Raridade",max_length=24,required=True)
    requisito=discord.ui.TextInput(label="Código-fonte do requisito (Python)",style=discord.TextStyle.paragraph,max_length=4000,required=True,placeholder="def verificar(usuario, dados):\n    return dados.get('mensagens', 0) >= 10")
    sub=discord.ui.TextInput(label="Sub-raridade (opcional)",max_length=40,required=False)
    descricao=discord.ui.TextInput(label="Descrição (opcional)",style=discord.TextStyle.paragraph,max_length=250,required=False)
    def __init__(self, autor, chave):
        super().__init__(); self.autor=autor; self.chave=chave; c=_dados()['conquistas'][chave]
        self.nome.default=str(c.get('nome',''))[:70]; self.raridade.default=str(c.get('raridade','comum'))[:24]
        self.requisito.default=str(c.get('requisito_codigo',''))[:4000]; self.sub.default=str(c.get('sub_raridade',''))[:40]; self.descricao.default=str(c.get('descricao',''))[:250]
    async def on_submit(self,i):
        if i.user.id!=self.autor: return await i.response.send_message("Menu de outra pessoa.",ephemeral=True)
        d=_dados(); c=d['conquistas'].get(self.chave)
        try: validar_codigo_requisito(str(self.requisito.value))
        except ValueError as erro: return await i.response.send_message(f"❌ Código de requisito inválido: {erro}",ephemeral=True)
        if not c: return await i.response.send_message("Conquista não encontrada.",ephemeral=True)
        c.update(nome=str(self.nome.value),raridade=str(self.raridade.value).lower(),requisito="Requisito definido por código-fonte Python.",requisito_codigo=str(self.requisito.value),sub_raridade=str(self.sub.value or ''),descricao=str(self.descricao.value or ''))
        _salvar(d); await i.response.send_message("Escolha a categoria da conquista:",view=CategoriaConquistaView(self.autor,self.chave),ephemeral=True)

class SelecaoConquistaAdminView(discord.ui.View):
    """Menu paginado para editar ou remover conquistas: 10 opções por página."""
    def __init__(self, autor: int, acao: str):
        super().__init__(timeout=180)
        self.autor = autor
        self.acao = acao
        self.pagina = 0
        self.por_pagina = 10
        self.selecao = discord.ui.Select(placeholder="Selecione uma conquista", min_values=1, max_values=1, options=[])
        self.selecao.callback = self.selecionar
        self.add_item(self.selecao)
        self.atualizar_menu()

    @property
    def conquistas(self):
        return list(_dados().get("conquistas", {}).items())

    @property
    def total_paginas(self):
        return max(1, (len(self.conquistas) + self.por_pagina - 1) // self.por_pagina)

    def atualizar_menu(self):
        lista = self.conquistas
        inicio = self.pagina * self.por_pagina
        itens = lista[inicio:inicio + self.por_pagina]
        self.selecao.options = [discord.SelectOption(label=str(info.get("nome", chave))[:100], value=chave) for chave, info in itens]
        self.anterior.disabled = self.pagina <= 0
        self.proxima.disabled = self.pagina >= self.total_paginas - 1

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.autor:
            await interaction.response.send_message("Menu de outra pessoa.", ephemeral=True)
            return False
        if not _is_owner(interaction):
            await interaction.response.send_message("Apenas o dono pode administrar conquistas.", ephemeral=True)
            return False
        return True

    async def selecionar(self, interaction: discord.Interaction):
        chave = self.selecao.values[0]
        if self.acao == "editar":
            await interaction.response.send_modal(EditarConquistaModal(self.autor, chave))
            return
        dados = _dados()
        registro = dados["conquistas"].pop(chave, None)
        if not registro:
            return await interaction.response.send_message("Conquista não encontrada.", ephemeral=True)
        for usuario in dados.get("usuarios", {}).values():
            usuario["desbloqueadas"] = [item for item in usuario.get("desbloqueadas", []) if item != chave]
            usuario["equipadas"] = [item for item in usuario.get("equipadas", []) if item != chave]
        _salvar(dados)
        await interaction.response.send_message(f"🗑️ Conquista **{registro.get('nome')}** removida.", ephemeral=True)

    @discord.ui.button(label="Anterior", style=discord.ButtonStyle.secondary, emoji="⬅️", row=1)
    async def anterior(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina = max(0, self.pagina - 1)
        self.atualizar_menu()
        await interaction.response.edit_message(view=self)

    @discord.ui.button(label="Próxima", style=discord.ButtonStyle.primary, emoji="➡️", row=1)
    async def proxima(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina = min(self.total_paginas - 1, self.pagina + 1)
        self.atualizar_menu()
        await interaction.response.edit_message(view=self)


class MenuConquistas(discord.ui.View):
    def __init__(self, autor):
        super().__init__(timeout=180)
        self.autor = autor

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.autor:
            await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True)
            return False
        if not _is_owner(interaction):
            await interaction.response.send_message("Apenas o dono pode administrar conquistas.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Criar", style=discord.ButtonStyle.success, emoji="➕")
    async def criar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(CriarConquistaModal(self.autor))

    @discord.ui.button(label="Editar", style=discord.ButtonStyle.primary, emoji="✏️")
    async def editar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not _dados().get("conquistas"):
            return await interaction.response.send_message("Nenhuma conquista cadastrada.", ephemeral=True)
        view = SelecaoConquistaAdminView(self.autor, "editar")
        await interaction.response.send_message("Escolha a conquista que deseja editar (10 por página):", view=view, ephemeral=True)

    @discord.ui.button(label="Remover", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def remover(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not _dados().get("conquistas"):
            return await interaction.response.send_message("Nenhuma conquista cadastrada.", ephemeral=True)
        view = SelecaoConquistaAdminView(self.autor, "remover")
        await interaction.response.send_message("Escolha a conquista que deseja remover (10 por página):", view=view, ephemeral=True)

@bot.tree.command(name="ger-conquistas",description="[DONO] Abre o menu de criação, edição e remoção de conquistas")
async def ger_conquistas(i:discord.Interaction):
    if not _is_owner(i): return await i.response.send_message("Apenas o dono pode gerenciar conquistas.",ephemeral=True)
    d=_dados(); e=discord.Embed(title="🏆 Gerenciador de Conquistas",description=f"Conquistas cadastradas: **{len(d['conquistas'])}**\nUse os botões para criar, editar e remover.",color=discord.Color.gold())
    await i.response.send_message(embed=e,view=MenuConquistas(i.user.id),ephemeral=True)

@bot.tree.command(name="conquista-editar",description="[DONO] Edita categoria, raridade ou evento de uma conquista")
@app_commands.describe(chave="Chave da conquista",categoria="Categoria",evento="Evento (para Tempo Limitado)")
async def conquista_editar(i:discord.Interaction,chave:str,categoria:str,evento:Optional[str]=None,raridade:Optional[str]=None,sub_raridade:Optional[str]=None,descricao:Optional[str]=None):
    if not _is_owner(i): return await i.response.send_message("Apenas o dono pode editar conquistas.",ephemeral=True)
    d=_dados(); c=d['conquistas'].get(_slug(chave))
    if not c: return await i.response.send_message("Conquista não encontrada.",ephemeral=True)
    if categoria.lower() not in d['categorias']: return await i.response.send_message("Categoria não cadastrada.",ephemeral=True)
    if categoria.lower()=="limitado" and (not evento or evento not in d['eventos']): return await i.response.send_message("Escolha um evento cadastrado para a sub-raridade Tempo Limitado.",ephemeral=True)
    c['categoria']=categoria.lower(); c['evento']=evento or ""
    if raridade: c['raridade']=raridade.lower()
    if sub_raridade is not None: c['sub_raridade']=sub_raridade
    if descricao is not None: c['descricao']=descricao
    _salvar(d); await i.response.send_message("✅ Conquista atualizada.",ephemeral=True)

@bot.tree.command(name="conquista-remover",description="[DONO] Remove uma conquista do catálogo")
async def conquista_remover(i:discord.Interaction,chave:str):
    if not _is_owner(i): return await i.response.send_message("Apenas o dono pode remover conquistas.",ephemeral=True)
    d=_dados(); c=d['conquistas'].pop(_slug(chave),None)
    if not c: return await i.response.send_message("Conquista não encontrada.",ephemeral=True)
    _salvar(d); await i.response.send_message(f"🗑️ Conquista **{c.get('nome')}** removida.",ephemeral=True)

@bot.tree.command(name="ger-eventos-categorias",description="[DONO] Gerencia categorias legadas de eventos")
@app_commands.choices(acao=[app_commands.Choice(name="Criar",value="criar"),app_commands.Choice(name="Editar",value="editar"),app_commands.Choice(name="Remover",value="remover")])
async def ger_eventos(i:discord.Interaction,acao:app_commands.Choice[str],nome:str,novo_nome:Optional[str]=None,descricao:Optional[str]=None):
    if not _is_owner(i): return await i.response.send_message("Apenas o dono pode gerenciar eventos.",ephemeral=True)
    d=_dados(); key=_slug(nome)
    if acao.value=="criar":
        if key in d['eventos']: return await i.response.send_message("Esse evento já existe.",ephemeral=True)
        d['eventos'][key]={"nome":nome,"descricao":descricao or ""}
    elif acao.value=="editar":
        if key not in d['eventos']: return await i.response.send_message("Evento não encontrado.",ephemeral=True)
        novo=novo_nome or nome; newkey=_slug(novo); info=d['eventos'].pop(key); info.update(nome=novo,descricao=descricao if descricao is not None else info.get('descricao','')); d['eventos'][newkey]=info
    else:
        if key not in d['eventos']: return await i.response.send_message("Evento não encontrado.",ephemeral=True)
        d['eventos'].pop(key)
        for c in d['conquistas'].values():
            if c.get('evento')==key: c['evento']=''; c['categoria']='cotidiana'
    _salvar(d); await i.response.send_message("✅ Categorias de eventos atualizadas.",ephemeral=True)

async def autocomplete_conquistas(i: discord.Interaction, atual: str):
    """Sugere conquistas cadastradas no campo chave do comando."""
    if not _is_owner(i):
        return []
    conquistas_cadastradas = _dados().get('conquistas', {})
    termo = (atual or '').casefold()
    opcoes = []
    for chave, conquista in conquistas_cadastradas.items():
        nome = str(conquista.get('nome', chave))
        if termo and termo not in nome.casefold() and termo not in str(chave).casefold():
            continue
        # O valor enviado pelo Discord continua sendo a chave interna da conquista.
        opcoes.append(app_commands.Choice(name=f"{nome} ({chave})"[:100], value=chave))
        if len(opcoes) >= 25:
            break
    return opcoes

@bot.tree.command(name="conquista-desbloquear",description="[DONO] Desbloqueia uma conquista para um usuário")
@app_commands.describe(membro="Usuário que receberá a conquista", chave="Escolha uma conquista cadastrada")
@app_commands.autocomplete(chave=autocomplete_conquistas)
async def conquista_desbloquear(i:discord.Interaction,membro:discord.User,chave:str):
    if not _is_owner(i): return await i.response.send_message("Apenas o dono pode entregar conquistas.",ephemeral=True)
    d=_dados(); key=_slug(chave)
    if key not in d['conquistas']: return await i.response.send_message("Conquista não encontrada. Selecione uma opção da lista.",ephemeral=True)
    u=d['usuarios'].setdefault(str(membro.id),{"desbloqueadas":[],"equipadas":[]})
    u.setdefault('desbloqueadas', []); u.setdefault('equipadas', [])
    if key in u['desbloqueadas']: return await i.response.send_message("Esse usuário já possui essa conquista.",ephemeral=True)
    u['desbloqueadas'].append(key); _salvar(d)
    await i.response.send_message(f"🏅 Conquista **{d['conquistas'][key]['nome']}** entregue para {membro.mention}.",ephemeral=True)
    await notificar_conquistas_dm(membro.id, [key], i.guild)


@bot.tree.command(name="ger-categoria-conquista",description="[DONO] Cria, edita ou remove categorias de conquistas")
@app_commands.choices(acao=[app_commands.Choice(name="Criar",value="criar"),app_commands.Choice(name="Editar",value="editar"),app_commands.Choice(name="Remover",value="remover")])
async def ger_categoria_conquista(i:discord.Interaction,acao:app_commands.Choice[str],nome:str,novo_nome:Optional[str]=None):
    if not _is_owner(i): return await i.response.send_message("Apenas o dono pode gerenciar categorias.",ephemeral=True)
    d=_dados(); key=_slug(nome)
    if acao.value=="criar":
        if key in d['categorias']: return await i.response.send_message("Essa categoria já existe.",ephemeral=True)
        d['categorias'].append(key)
    elif acao.value=="editar":
        if key not in d['categorias']: return await i.response.send_message("Categoria não encontrada.",ephemeral=True)
        novo=_slug(novo_nome or '')
        if not novo: return await i.response.send_message("Informe `novo_nome`.",ephemeral=True)
        if novo in d['categorias']: return await i.response.send_message("A nova categoria já existe.",ephemeral=True)
        d['categorias'][d['categorias'].index(key)]=novo
        for c in d['conquistas'].values():
            if c.get('categoria')==key: c['categoria']=novo
    else:
        if key in ('cotidiana','limitado'): return await i.response.send_message("As categorias padrão `cotidiana` e `limitado` não podem ser removidas.",ephemeral=True)
        if key not in d['categorias']: return await i.response.send_message("Categoria não encontrada.",ephemeral=True)
        d['categorias'].remove(key)
        for c in d['conquistas'].values():
            if c.get('categoria')==key: c['categoria']='cotidiana'
    _salvar(d); await i.response.send_message("✅ Categorias de conquistas atualizadas.",ephemeral=True)

class ConquistasPaginacaoView(discord.ui.View):
    """Paginação do catálogo público: 10 conquistas por página."""
    def __init__(self, autor_id: int, conquistas_lista: list, pagina: int = 0):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.conquistas_lista = conquistas_lista
        self.pagina = pagina
        self.por_pagina = 10
        self._atualizar_botoes()

    @property
    def total_paginas(self):
        return max(1, (len(self.conquistas_lista) + self.por_pagina - 1) // self.por_pagina)

    def _atualizar_botoes(self):
        self.anterior.disabled = self.pagina <= 0
        self.proxima.disabled = self.pagina >= self.total_paginas - 1

    def criar_embed(self):
        inicio = self.pagina * self.por_pagina
        itens = self.conquistas_lista[inicio:inicio + self.por_pagina]
        embed = discord.Embed(
            title="🏆 Catálogo de Conquistas",
            description=f"Mostrando **{len(itens)}** de **{len(self.conquistas_lista)}** conquistas.",
            color=discord.Color.gold()
        )
        for chave, conquista in itens:
            nome = str(conquista.get("nome", chave))
            raridade = str(conquista.get("raridade", "comum")).replace("_", " ").title()
            categoria = str(conquista.get("categoria", "cotidiana")).replace("_", " ").title()
            detalhe = str(conquista.get("descricao") or conquista.get("requisito") or "Requisito personalizado.")
            if len(detalhe) > 900:
                detalhe = detalhe[:897] + "..."
            embed.add_field(
                name=f"🏅 {nome} · {raridade}",
                value=f"Categoria: **{categoria}**\n{detalhe}",
                inline=False
            )
        embed.set_footer(text=f"Página {self.pagina + 1}/{self.total_paginas} • 10 conquistas por página")
        return embed

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "Somente quem abriu esta lista pode trocar de página.", ephemeral=True
            )
            return False
        return True

    @discord.ui.button(label="Anterior", style=discord.ButtonStyle.secondary, emoji="⬅️")
    async def anterior(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina = max(0, self.pagina - 1)
        self._atualizar_botoes()
        await interaction.response.edit_message(embed=self.criar_embed(), view=self)

    @discord.ui.button(label="Próxima", style=discord.ButtonStyle.primary, emoji="➡️")
    async def proxima(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina = min(self.total_paginas - 1, self.pagina + 1)
        self._atualizar_botoes()
        await interaction.response.edit_message(embed=self.criar_embed(), view=self)


@bot.tree.command(name="conquistas",description="Consulta o catálogo de conquistas (10 por página)")
async def conquistas(i:discord.Interaction):
    d = _dados()
    lista = list(d.get("conquistas", {}).items())
    if not lista:
        return await i.response.send_message(
            embed=discord.Embed(
                title="🏆 Catálogo de Conquistas",
                description="Nenhuma conquista cadastrada.",
                color=discord.Color.gold()
            ),
            ephemeral=True
        )
    view = ConquistasPaginacaoView(i.user.id, lista)
    await i.response.send_message(embed=view.criar_embed(), view=view, ephemeral=True)

class MinhasConquistasView(discord.ui.View):
    """Seleção paginada das conquistas do usuário: 10 opções por página."""
    def __init__(self, user_id, unlocked):
        super().__init__(timeout=180)
        self.user_id = user_id
        self.unlocked = list(unlocked)
        self.selected = None
        self.pagina = 0
        self.por_pagina = 10
        self.selecao = discord.ui.Select(placeholder="Selecione uma conquista", min_values=1, max_values=1, options=[])
        self.selecao.callback = self.selecionar
        self.add_item(self.selecao)
        self.atualizar_menu()

    @property
    def total_paginas(self):
        return max(1, (len(self.unlocked) + self.por_pagina - 1) // self.por_pagina)

    def atualizar_menu(self):
        catalogo = _dados().get("conquistas", {})
        inicio = self.pagina * self.por_pagina
        itens = self.unlocked[inicio:inicio + self.por_pagina]
        self.selecao.options = [discord.SelectOption(label=str(catalogo.get(chave, {}).get("nome", chave))[:100], value=chave) for chave in itens]
        self.anterior.disabled = self.pagina <= 0
        self.proxima.disabled = self.pagina >= self.total_paginas - 1

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True)
            return False
        return True

    async def selecionar(self, interaction: discord.Interaction):
        self.selected = self.selecao.values[0]
        await interaction.response.send_message("Conquista selecionada. Use Equipar ou Remover do perfil.", ephemeral=True)

    async def _alterar(self, interaction: discord.Interaction, remover: bool):
        if not self.selected:
            return await interaction.response.send_message("Selecione uma conquista primeiro.", ephemeral=True)
        dados = _dados()
        usuario = dados["usuarios"].setdefault(str(self.user_id), {"desbloqueadas": [], "equipadas": []})
        equipadas = usuario.setdefault("equipadas", [])
        if remover:
            if self.selected not in equipadas:
                return await interaction.response.send_message("Essa conquista não está equipada.", ephemeral=True)
            equipadas.remove(self.selected)
            mensagem = "Conquista removida do perfil."
        else:
            if self.selected in equipadas:
                return await interaction.response.send_message("Essa conquista já está equipada.", ephemeral=True)
            if len(equipadas) >= 5:
                return await interaction.response.send_message("Limite de 5 conquistas equipadas. Remova uma primeiro.", ephemeral=True)
            equipadas.append(self.selected)
            mensagem = "Conquista equipada no perfil!"
        _salvar(dados)
        await interaction.response.send_message("✅ " + mensagem, ephemeral=True)

    @discord.ui.button(label="Anterior", style=discord.ButtonStyle.secondary, emoji="⬅️", row=1)
    async def anterior(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina = max(0, self.pagina - 1)
        self.atualizar_menu()
        await interaction.response.edit_message(view=self)

    @discord.ui.button(label="Próxima", style=discord.ButtonStyle.primary, emoji="➡️", row=1)
    async def proxima(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.pagina = min(self.total_paginas - 1, self.pagina + 1)
        self.atualizar_menu()
        await interaction.response.edit_message(view=self)

    @discord.ui.button(label="Equipar", style=discord.ButtonStyle.success, emoji="⭐", row=2)
    async def equipar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._alterar(interaction, False)

    @discord.ui.button(label="Remover do perfil", style=discord.ButtonStyle.danger, emoji="➖", row=2)
    async def remover(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._alterar(interaction, True)

@bot.tree.command(name="minhas-conquistas",description="Visualiza, equipa e remove suas conquistas (10 por página)")
async def minhas_conquistas(i:discord.Interaction):
    d=_dados(); u=d['usuarios'].get(str(i.user.id),{}); desbloq=u.get('desbloqueadas',[]); equip=u.get('equipadas',[])
    linhas=[f"• {'⭐' if k in equip else '🏅'} {d['conquistas'].get(k,{}).get('nome',k)}" for k in desbloq]
    view=MinhasConquistasView(i.user.id,desbloq) if desbloq else None
    await i.response.send_message("🏆 **Suas conquistas**\n"+("\n".join(linhas) if linhas else "Você ainda não desbloqueou conquistas.")+f"\n\nEquipadas: **{len(equip)}/5**",view=view,ephemeral=True)

@bot.tree.command(name="conquistas-rank",description="Ranking de conquistas global ou local")
@app_commands.choices(escopo=[app_commands.Choice(name="Global",value="global"),app_commands.Choice(name="Local",value="local")])
async def conquistas_rank(i:discord.Interaction,escopo:app_commands.Choice[str]):
    d=_dados(); linhas=[]
    # Local/global usam os mesmos perfis de conquista; local filtra membros do servidor atual.
    membros={str(m.id) for m in i.guild.members} if escopo.value=="local" and i.guild else None
    regs=[(uid,u) for uid,u in d['usuarios'].items() if membros is None or uid in membros]
    regs.sort(key=lambda x:len(set(x[1].get('desbloqueadas',[]))),reverse=True)
    for pos,(uid,u) in enumerate(regs[:10],1): linhas.append(f"**{pos}.** <@{uid}> — {len(set(u.get('desbloqueadas',[])))} conquistas")
    await i.response.send_message(embed=discord.Embed(title=f"🏆 Ranking de Conquistas ({escopo.name})",description="\n".join(linhas) or "Ainda não há dados de conquistas.",color=discord.Color.gold()))


# ---------------------------------------------------------------------------
# Requisitos Python controlados e desbloqueio automático
# ---------------------------------------------------------------------------
import ast as _ast
import datetime as _datetime
from zoneinfo import ZoneInfo as _ZoneInfo

_TZ_CONQ = _ZoneInfo("America/Sao_Paulo")
_NOMES_SEGUROS = {"verificar", "usuario", "dados", "len", "int", "float", "str",
                  "bool", "min", "max", "sum", "any", "all", "abs", "round"}
_NOS_PERMITIDOS = (
    _ast.Module, _ast.FunctionDef, _ast.arguments, _ast.arg, _ast.Return,
    _ast.Expr, _ast.If, _ast.Assign, _ast.Name, _ast.Load, _ast.Store,
    _ast.Constant, _ast.Dict, _ast.List, _ast.Tuple, _ast.Set,
    _ast.Subscript, _ast.Slice, _ast.BoolOp, _ast.And, _ast.Or, _ast.UnaryOp,
    _ast.Not, _ast.USub, _ast.UAdd, _ast.BinOp, _ast.Add, _ast.Sub, _ast.Mult,
    _ast.Div, _ast.FloorDiv, _ast.Mod, _ast.Compare, _ast.Eq, _ast.NotEq,
    _ast.Lt, _ast.LtE, _ast.Gt, _ast.GtE, _ast.In, _ast.NotIn,
    _ast.Call, _ast.keyword, _ast.IfExp, _ast.Attribute
)

def validar_codigo_requisito(codigo: str):
    """Valida sintaxe e restringe o código a expressões e lógica sem imports/atributos."""
    if not isinstance(codigo, str) or not codigo.strip():
        raise ValueError("O código-fonte do requisito não pode ficar vazio.")
    if len(codigo) > 4000:
        raise ValueError("O código-fonte ultrapassa 4.000 caracteres.")
    try:
        arvore = _ast.parse(codigo, mode="exec")
    except SyntaxError as exc:
        raise ValueError(f"Erro de sintaxe na linha {exc.lineno}: {exc.msg}") from exc
    for no in _ast.walk(arvore):
        if not isinstance(no, _NOS_PERMITIDOS):
            raise ValueError(f"Operação não permitida no requisito: {type(no).__name__}.")
        if isinstance(no, _ast.Name) and no.id not in _NOMES_SEGUROS:
            raise ValueError(f"Nome não permitido no requisito: {no.id}.")
        if isinstance(no, _ast.FunctionDef):
            if no.name != "verificar" or no.decorator_list or no.args.vararg or no.args.kwarg:
                raise ValueError("O código deve definir somente def verificar(usuario, dados):")
            nomes = [a.arg for a in no.args.args]
            if nomes != ["usuario", "dados"] or no.args.defaults:
                raise ValueError("A função deve ter exatamente os parâmetros usuario e dados.")
        if isinstance(no, _ast.Attribute) and no.attr != "get":
            raise ValueError("Somente o método seguro .get() é permitido.")
        if isinstance(no, _ast.Call):
            if isinstance(no.func, _ast.Name):
                if no.func.id not in {
                    "len", "int", "float", "str", "bool", "min", "max",
                    "sum", "any", "all", "abs", "round"
                }:
                    raise ValueError("Somente funções básicas permitidas podem ser chamadas.")
            elif isinstance(no.func, _ast.Attribute) and no.func.attr == "get":
                if no.keywords:
                    raise ValueError(".get() aceita somente chave e valor padrão.")
            else:
                raise ValueError("Chamada de função não permitida no requisito.")
    funcoes = [n for n in arvore.body if isinstance(n, _ast.FunctionDef)]
    if len(funcoes) != 1 or len(arvore.body) != 1:
        raise ValueError("O código deve conter somente a função verificar(usuario, dados).")
    return compile(arvore, "<requisito_conquista>", "exec")

def avaliar_codigo_requisito(codigo: str, usuario: dict, dados: dict) -> bool:
    """Executa apenas o subconjunto validado, sem builtins gerais."""
    compilado = validar_codigo_requisito(codigo)
    ambiente = {
        "__builtins__": {},
        "len": len, "int": int, "float": float, "str": str, "bool": bool,
        "min": min, "max": max, "sum": sum, "any": any, "all": all,
        "abs": abs, "round": round,
    }
    local = {}
    exec(compilado, ambiente, local)
    return bool(local["verificar"](usuario, dados))

def _evento_ativo(evento_id: str) -> bool:
    """Consulta o calendário global; datas e fuso são os mesmos de eventos_globais.py."""
    try:
        with open("eventos_data.json", "r", encoding="utf-8") as arq:
            calendario = json.load(arq).get("eventos", {})
        ev = calendario.get(evento_id)
        if not ev or ev.get("programado", True) is False:
            return False
        agora = _datetime.datetime.now(_TZ_CONQ)
        ano = agora.year
        im, idia = map(int, ev["inicio"].split("-"))
        fm, fdia = map(int, ev["fim"].split("-"))
        inicio = _datetime.datetime(ano, im, idia, 0, 0, tzinfo=_TZ_CONQ)
        fim = _datetime.datetime(ano, fm, fdia, 23, 59, 59, tzinfo=_TZ_CONQ)
        if fim < inicio:
            if agora.month <= fm:
                inicio = inicio.replace(year=ano - 1)
            else:
                fim = fim.replace(year=ano + 1)
        return inicio <= agora <= fim
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return False

def _ler_json_requisito(caminho: str) -> dict:
    try:
        with open(caminho, "r", encoding="utf-8") as arq:
            valor = json.load(arq)
        return valor if isinstance(valor, dict) else {}
    except (OSError, json.JSONDecodeError, TypeError):
        return {}

def _posicao_ranking(uid: int, valores: dict) -> int:
    """Retorna a posição global (empates ordenados pelo ID para estabilidade)."""
    chave = str(uid)
    valores = dict(valores)
    valores.setdefault(chave, 0)
    ordenados = sorted(valores.items(), key=lambda par: (-int(par[1] or 0), int(par[0]) if str(par[0]).isdigit() else 0))
    for posicao, (id_usuario, _valor) in enumerate(ordenados, 1):
        if str(id_usuario) == chave:
            return posicao
    return len(ordenados) + 1

def _contexto_requisito(uid: int, evento_id: str = "") -> tuple[dict, dict]:
    """Monta as métricas reais do usuário para o código-fonte das conquistas."""
    d = _dados()
    uid_txt = str(int(uid))
    progresso = d.setdefault("progresso", {}).setdefault(uid_txt, {})
    usuario = {"id": int(uid)}
    dados = dict(progresso)

    # Carteira global Aura Coin (a estrutura real do core usa a chave 'aura').
    try:
        econ = get_econ_user(0, int(uid))
        saldo = int(econ.get("aura", 0) or 0) if isinstance(econ, dict) else 0
    except Exception:
        saldo = 0
    dados["aura_coins"] = saldo
    dados["saldo_aura"] = saldo

    # Inventário real: títulos, temas, backgrounds e layouts.
    try:
        inv = get_inv_user(int(uid))
        inventario = {
            "titulos": list(inv.get("titulos", [])),
            "temas": list(inv.get("temas", [])),
            "backgrounds": list(inv.get("backgrounds", [])),
            "layouts": list(inv.get("layouts", [])),
        }
    except Exception:
        inventario = {"titulos": [], "temas": [], "backgrounds": [], "layouts": []}
    dados["inventario"] = inventario
    dados["itens"] = inventario["titulos"] + inventario["temas"] + inventario["backgrounds"] + inventario["layouts"]
    dados["quantidade_itens"] = len(dados["itens"])
    dados["mensagens"] = int(progresso.get("mensagens", 0) or 0)
    dados["mensagens_total"] = dados["mensagens"]

    # XP total somado entre os servidores (métrica adicional para requisitos).
    dados.setdefault("xp", 0)
    dados.setdefault("nivel", 0)
    try:
        niveis_usuario = []
        for _guild_id, _usuarios_nivel in getattr(_core, "dados_bot", {}).get("levels", {}).items():
            _reg_nivel = _usuarios_nivel.get(uid_txt) if isinstance(_usuarios_nivel, dict) else None
            if isinstance(_reg_nivel, dict):
                _nivel = int(_reg_nivel.get("level", 1) or 1)
                _xp_atual = int(_reg_nivel.get("xp", 0) or 0)
                niveis_usuario.append((int(xp_total_acumulado(_nivel, _xp_atual)), _nivel))
        dados["xp"] = sum(x[0] for x in niveis_usuario)
        dados["nivel"] = max((x[1] for x in niveis_usuario), default=0)
    except Exception:
        pass

    # Histórico financeiro: entradas/saídas totais e maior movimentação individual.
    transacoes = getattr(_core, "dados_bot", {}).get("transacoes_aura", {}).get(uid_txt, [])
    if not isinstance(transacoes, list):
        transacoes = []
    entradas = [t for t in transacoes if isinstance(t, dict) and t.get("direcao") == "entrada"]
    saidas = [t for t in transacoes if isinstance(t, dict) and t.get("direcao") == "saida"]
    ganhos = [int(t.get("valor", 0) or 0) for t in entradas]
    gastos = [int(t.get("valor", 0) or 0) for t in saidas]
    compras = [int(t.get("valor", 0) or 0) for t in saidas if str(t.get("categoria", "")).lower() == "compras"]
    resumo_financeiro = getattr(_core, "dados_bot", {}).get("resumo_transacoes_aura", {}).get(uid_txt, {})
    dados["aura_ganho_total"] = max(sum(ganhos), int(resumo_financeiro.get("ganho_total", 0) or 0))
    dados["aura_gasto_total"] = max(sum(gastos), int(resumo_financeiro.get("gasto_total", 0) or 0))
    dados["aura_ganho_individual"] = max(max(ganhos, default=0), int(resumo_financeiro.get("ganho_individual", 0) or 0))
    dados["aura_gasto_individual"] = max(max(gastos, default=0), int(resumo_financeiro.get("gasto_individual", 0) or 0))
    dados["aura_gasto_compra_individual"] = max(max(compras, default=0), int(resumo_financeiro.get("gasto_compra_individual", 0) or 0))
    dados["aura_quantidade_ganhos"] = len(entradas)
    dados["aura_quantidade_gastos"] = len(saidas)

    # Eventos globais ativos e participação individual.
    calendario = _ler_json_requisito("eventos_data.json")
    eventos = calendario.get("eventos", {})
    ativos = [eid for eid in eventos if _evento_ativo(eid)]
    dados["eventos_ativos"] = ativos
    dados["quantidade_eventos_ativos"] = len(ativos)
    dados["evento_ativo"] = evento_id if evento_id and evento_id in ativos else ""
    dados["evento_ativo_bool"] = bool(dados["evento_ativo"])
    reg_evento = calendario.get("usuarios", {}).get(uid_txt, {}).get(evento_id, {}) if evento_id else {}
    dados["evento_mensagens"] = int(reg_evento.get("mensagens", 0) or 0)
    dados["evento_pontos"] = int(reg_evento.get("pontos", 0) or 0)
    dados["evento_participou"] = bool(reg_evento.get("participou", False))

    # Quantidade e posições nos rankings globais.
    registros_conq = d.get("usuarios", {})
    quant_conq = {str(k): len(set(v.get("desbloqueadas", []))) for k, v in registros_conq.items() if isinstance(v, dict)}
    dados["conquistas"] = quant_conq.get(uid_txt, 0)
    dados["rank_conquistas"] = _posicao_ranking(uid, quant_conq)

    economy_global = getattr(_core, "dados_bot", {}).get("economy_global", {})
    saldos = {str(k): int(v.get("aura", 0) or 0) for k, v in economy_global.items() if isinstance(v, dict)}
    dados["rank_aura"] = _posicao_ranking(uid, saldos)

    pontos_evento = {}
    if evento_id:
        for id_usuario, eventos_usuario in calendario.get("usuarios", {}).items():
            if isinstance(eventos_usuario, dict):
                pontos_evento[str(id_usuario)] = int(eventos_usuario.get(evento_id, {}).get("pontos", 0) or 0)
    dados["rank_evento"] = _posicao_ranking(uid, pontos_evento) if evento_id else 0
    dados["rank_eventos"] = {}
    for eid in ativos:
        ranking = {}
        for id_usuario, eventos_usuario in calendario.get("usuarios", {}).items():
            if isinstance(eventos_usuario, dict):
                ranking[str(id_usuario)] = int(eventos_usuario.get(eid, {}).get("pontos", 0) or 0)
        dados["rank_eventos"][eid] = _posicao_ranking(uid, ranking)

    # Estatísticas persistentes instrumentadas nos módulos de economia, loja e sorteios.
    stats = getattr(_core, "dados_bot", {}).get("conquistas_stats", {}).get(uid_txt, {})
    if not isinstance(stats, dict):
        stats = {}
    for campo in (
        "drop_participacoes", "drop_vitorias", "drop_escolhas_corretas",
        "drop_vitorias_com_uma_entrada", "sorteio_participacoes",
        "sorteio_vitorias", "compras_total", "aura_enviada_total",
        "primeiro_desbloqueio",
    ):
        dados[campo] = int(stats.get(campo, 0) or 0)

    # Dias distintos de atividade e mensagens por faixa horária.
    dias = progresso.get("dias_ativos", [])
    dados["dias_ativos_total"] = len(set(dias)) if isinstance(dias, list) else 0
    dados["mensagens_madrugada"] = int(progresso.get("mensagens_madrugada", 0) or 0)
    dados["mensagens_noturnas"] = int(progresso.get("mensagens_noturnas", 0) or 0)

    # Coleção completa: todos os cosméticos compráveis e permanentes do catálogo.
    try:
        catalogo = listar_itens_loja("todos", aplicar_rotacao=False)
        permanentes = [
            f"{item.get('tipo')}:{item.get('id')}"
            for item in catalogo
            if item.get("compravel") and not item.get("evento_id")
        ]
        possui = set()
        for tipo, itens_usuario in inventario.items():
            possui.update(f"{tipo[:-1] if tipo.endswith('s') else tipo}:{item}" for item in itens_usuario)
        dados["colecao_completa"] = bool(permanentes) and set(permanentes).issubset(possui)
    except Exception:
        dados["colecao_completa"] = False

    # Todas as conquistas gerais, excluindo as sazonais e limitadas.
    catalogo_conq = d.get("conquistas", {})
    gerais = {
        chave for chave, item in catalogo_conq.items()
        if chave != "lenda_absoluta"
        and str(item.get("categoria", "")).lower() not in ("eventos", "limitado")
        and not item.get("evento")
    }
    desbloqueadas_usuario = set(d.get("usuarios", {}).get(uid_txt, {}).get("desbloqueadas", []))
    dados["todas_conquistas_gerais"] = bool(gerais) and gerais.issubset(desbloqueadas_usuario)

    return usuario, dados

def verificar_conquistas_usuario(uid: int, evento_id: str = "") -> list[str]:
    """Verifica requisitos cadastrados e concede automaticamente as conquistas concluídas."""
    d = _dados()
    usuario_ctx, dados_ctx = _contexto_requisito(uid, evento_id)
    reg_usuario = d.setdefault("usuarios", {}).setdefault(str(uid), {"desbloqueadas": [], "equipadas": []})
    desbloqueadas = reg_usuario.setdefault("desbloqueadas", [])
    reg_usuario.setdefault("equipadas", [])
    novas = []
    total_desbloqueios_anteriores = sum(
        len(set(reg.get("desbloqueadas", [])))
        for reg in d.get("usuarios", {}).values() if isinstance(reg, dict)
    )
    for chave, conquista in d.get("conquistas", {}).items():
        if chave in desbloqueadas:
            continue
        ev = str(conquista.get("evento") or "")
        # Só exige calendário quando a conquista possui um evento associado.
        # Drops e sorteios também usam a categoria "limitado", mas não dependem de evento sazonal.
        if ev:
            if not _evento_ativo(ev):
                continue
            if evento_id and evento_id != ev:
                continue
        elif evento_id:
            continue
        codigo = conquista.get("requisito_codigo", "")
        if not codigo:
            continue
        try:
            if avaliar_codigo_requisito(codigo, usuario_ctx, dados_ctx):
                desbloqueadas.append(chave)
                novas.append(chave)
                if total_desbloqueios_anteriores == 0:
                    stats_primeiro = getattr(_core, "dados_bot", {}).setdefault("conquistas_stats", {}).setdefault(str(uid), {})
                    stats_primeiro["primeiro_desbloqueio"] = 1
                    dados_ctx["primeiro_desbloqueio"] = 1
        except Exception as erro:
            print(f"[CONQUISTAS] Requisito inválido em {chave}: {erro}")
    if novas:
        _salvar(d)
    return novas

async def notificar_conquistas_dm(uid: int, chaves: list[str], guild=None):
    """Envia uma única DM com todas as conquistas desbloqueadas nesta verificação."""
    if not chaves:
        return False
    try:
        usuario_discord = bot.get_user(int(uid))
        if usuario_discord is None:
            usuario_discord = await bot.fetch_user(int(uid))
        catalogo = _dados().get("conquistas", {})
        linhas = []
        for chave in chaves:
            info = catalogo.get(chave, {})
            nome = str(info.get("nome", chave))
            raridade = str(info.get("raridade", "comum")).replace("_", " ").title()
            descricao = str(info.get("descricao", "")).strip()
            linha = f"🏅 **{nome}** — {raridade}"
            if descricao:
                linha += f"\n{descricao[:180]}"
            linhas.append(linha)
        embed = discord.Embed(
            title="🎉 Nova conquista desbloqueada!" if len(chaves) == 1 else "🎉 Novas conquistas desbloqueadas!",
            description="\n\n".join(linhas)[:4000],
            color=discord.Color.gold(),
        )
        if guild:
            embed.set_footer(text=f"Servidor: {guild.name[:200]}")
        await usuario_discord.send(embed=embed)
        return True
    except (discord.Forbidden, discord.NotFound, discord.HTTPException) as erro:
        print(f"[CONQUISTAS] Não foi possível enviar DM para {uid}: {erro}")
        return False
    except Exception as erro:
        print(f"[CONQUISTAS] Erro ao notificar {uid}: {erro!r}")
        return False


async def _verificar_e_notificar(uid: int):
    novas = verificar_conquistas_usuario(int(uid))
    # Reavalia eventos sazonais ativos sem misturar progresso de eventos diferentes.
    try:
        calendario = _ler_json_requisito("eventos_data.json").get("eventos", {})
        for eid in calendario:
            if _evento_ativo(eid):
                novas.extend(verificar_conquistas_usuario(int(uid), eid))
    except Exception as erro:
        print(f"[CONQUISTAS] Falha ao verificar eventos de {uid}: {erro!r}")
    if novas:
        # Remove duplicatas preservando a ordem.
        novas = list(dict.fromkeys(novas))
        await notificar_conquistas_dm(int(uid), novas)


@bot.listen("on_conquista_verificar")
async def _evento_verificar_conquistas(uid: int):
    await _verificar_e_notificar(int(uid))


@bot.listen("on_message")
async def _contabilizar_e_verificar_conquistas(message):
    if not getattr(message, "guild", None) or getattr(message.author, "bot", False):
        return
    d = _dados()
    prog = d.setdefault("progresso", {}).setdefault(str(message.author.id), {})
    prog["mensagens"] = int(prog.get("mensagens", 0)) + 1
    agora = _datetime.datetime.now(_TZ_CONQ)
    prog["ultima_mensagem"] = agora.isoformat()
    dias = prog.setdefault("dias_ativos", [])
    hoje = agora.date().isoformat()
    if hoje not in dias:
        dias.append(hoje)
        # Retenção ampla, mantendo o histórico necessário às conquistas de presença.
        if len(dias) > 1000:
            del dias[:-1000]
    if 0 <= agora.hour <= 5:
        prog["mensagens_madrugada"] = int(prog.get("mensagens_madrugada", 0)) + 1
    if 22 <= agora.hour <= 23:
        prog["mensagens_noturnas"] = int(prog.get("mensagens_noturnas", 0)) + 1
    _salvar(d)
    try:
        bot.dispatch("conquista_verificar", int(message.author.id))
    except Exception:
        pass
