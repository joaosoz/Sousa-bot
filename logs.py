"""Logs por servidor do Sousa Bot. Eventos são registrados por categoria."""
import io
import datetime
import discord
from PIL import Image
import bot.sistemas.core as _core
globals().update({k:v for k,v in vars(_core).items() if not k.startswith("__")})

CATEGORIAS = ("mensagens", "moderacao", "usuarios", "canais", "cargos", "voz")

async def _enviar(guild: discord.Guild, categoria: str, embed: discord.Embed, file=None):
    cfg=get_server_cfg(guild.id)
    if not cfg.get("logs_enabled",cfg.get("modlog_enabled",True)): return
    cats=cfg.get("logs_categories",{})
    if not cats.get(categoria,True): return
    cid=cfg.get("logs_channel_id",cfg.get("modlog_id"))
    canal=guild.get_channel(int(cid)) if cid else None
    if not isinstance(canal,discord.TextChannel): return
    try:
        await canal.send(embed=embed,file=file) if file else await canal.send(embed=embed)
    except (discord.Forbidden,discord.HTTPException): pass

def _embed(titulo,descricao,cor=discord.Color.blurple()):
    e=discord.Embed(title=titulo,description=(descricao or "—")[:4000],color=cor,timestamp=datetime.datetime.now(datetime.timezone.utc))
    return e

async def _imagem_avatares(antes, depois):
    try:
        a=await antes.read(); b=await depois.read()
        ia=Image.open(io.BytesIO(a)).convert("RGB").resize((256,256)); ib=Image.open(io.BytesIO(b)).convert("RGB").resize((256,256))
        tela=Image.new("RGB",(512,288),(24,24,27)); tela.paste(ia,(0,32)); tela.paste(ib,(256,32))
        from PIL import ImageDraw
        d=ImageDraw.Draw(tela); d.text((8,8),"AVATAR ANTIGO",fill="white"); d.text((264,8),"AVATAR NOVO",fill="white")
        out=io.BytesIO(); tela.save(out,format="PNG"); out.seek(0)
        return discord.File(out,filename="avatares_comparacao.png")
    except Exception: return None

@bot.listen("on_member_join")
async def registrar_entrada_e_boas_vindas(member: discord.Member):
    cfg=get_server_cfg(member.guild.id)
    if cfg.get("autorole_enabled",True) and cfg.get("autorole_id"):
        role=member.guild.get_role(int(cfg["autorole_id"]))
        me=member.guild.me
        if role and me and role < me.top_role:
            try: await member.add_roles(role,reason="Cargo automático configurado no Sousa Bot")
            except (discord.Forbidden,discord.HTTPException): pass
    if cfg.get("welcome_enabled",True):
        cid=cfg.get("boasvindas_id"); canal=member.guild.get_channel(int(cid)) if cid else None
        if isinstance(canal,discord.TextChannel):
            w=cfg.get("welcome_message",{}); texto=w.get("description") or "Olá {user}, seja bem-vindo(a) ao **{server}**! Agora somos **{member_count}** membros."
            texto=texto.replace("{user}",member.mention).replace("{username}",member.name).replace("{server}",member.guild.name).replace("{member_count}",str(member.guild.member_count or 0))
            try:
                if cfg.get("welcome_embed",True):
                    e=discord.Embed(title=w.get("title") or "👋 Bem-vindo(a)!",description=texto,color=discord.Color.green())
                    if w.get("footer"): e.set_footer(text=w["footer"])
                    if cfg.get("welcome_show_avatar",True): e.set_thumbnail(url=member.display_avatar.url)
                    elif w.get("thumbnail"): e.set_thumbnail(url=w["thumbnail"])
                    if w.get("image"): e.set_image(url=w["image"])
                    await canal.send(embed=e)
                else: await canal.send(texto)
            except discord.HTTPException: pass
    await _enviar(member.guild,"usuarios",_embed("📥 Membro entrou",f"{member.mention} (`{member.id}`) entrou no servidor.",discord.Color.green()))

@bot.listen("on_member_remove")
async def registrar_saida(member: discord.Member):
    cfg=get_server_cfg(member.guild.id)
    if cfg.get("goodbye_enabled",True):
        cid=cfg.get("goodbye_id"); canal=member.guild.get_channel(int(cid)) if cid else None
        if isinstance(canal,discord.TextChannel):
            w=cfg.get("goodbye_message",{}); texto=w.get("description") or "{user} saiu do servidor **{server}**."
            texto=texto.replace("{user}",member.mention).replace("{username}",member.name).replace("{server}",member.guild.name).replace("{member_count}",str(member.guild.member_count or 0))
            try:
                if cfg.get("goodbye_embed",True):
                    e=discord.Embed(title=w.get("title") or "👋 Membro saiu",description=texto,color=discord.Color.orange())
                    if w.get("footer"): e.set_footer(text=w["footer"])
                    if w.get("thumbnail"): e.set_thumbnail(url=w["thumbnail"])
                    if w.get("image"): e.set_image(url=w["image"])
                    await canal.send(embed=e)
                else: await canal.send(texto)
            except discord.HTTPException: pass
    # Detecta kick pelo audit log quando o bot possui a permissão.
    try:
        async for entry in member.guild.audit_logs(limit=5,action=discord.AuditLogAction.kick):
            if entry.target and entry.target.id==member.id and (discord.utils.utcnow()-entry.created_at).total_seconds()<15:
                e=_embed("👢 Membro expulso",f"**Membro:** {member} (`{member.id}`)\n**Responsável:** {entry.user}\n**Motivo:** {entry.reason or 'Não informado'}",discord.Color.orange())
                await _enviar(member.guild,"moderacao",e); break
    except (discord.Forbidden,discord.HTTPException): pass
    await _enviar(member.guild,"usuarios",_embed("📤 Membro saiu",f"{member} (`{member.id}`) saiu do servidor.",discord.Color.orange()))

@bot.listen("on_message_delete")
async def log_mensagem_apagada(message: discord.Message):
    if not message.guild or message.author.bot: return
    texto=message.content or "(sem conteúdo textual; pode conter anexos ou embed)"
    e=_embed("🗑️ Mensagem apagada",f"**Autor:** {message.author.mention} (`{message.author.id}`)\n**Canal:** {message.channel.mention}\n**Conteúdo:**\n{texto[:2500]}",discord.Color.red())
    if message.attachments: e.add_field(name="Anexos",value="\n".join(a.url for a in message.attachments)[:1000],inline=False)
    await _enviar(message.guild,"mensagens",e)

@bot.listen("on_bulk_message_delete")
async def log_mensagens_apagadas_em_lote(messages):
    mensagens=list(messages)
    if not mensagens: return
    guild=mensagens[0].guild
    if not guild: return
    canal=mensagens[0].channel
    resumo="\n".join(f"• {m.author}: {(m.content or '(sem texto)')[:160]}" for m in mensagens[:15])
    e=_embed("🗑️ Mensagens apagadas em lote",f"**Canal:** {canal.mention}\n**Quantidade:** {len(mensagens)}\n\n{resumo}",discord.Color.red())
    await _enviar(guild,"mensagens",e)

@bot.listen("on_message_edit")
async def log_mensagem_editada(before: discord.Message, after: discord.Message):
    if not after.guild or after.author.bot or before.content==after.content: return
    e=_embed("✏️ Mensagem editada",f"**Autor:** {after.author.mention} (`{after.author.id}`)\n**Canal:** {after.channel.mention}\n**Antes:**\n{(before.content or '(vazia)')[:1400]}\n\n**Depois:**\n{(after.content or '(vazia)')[:1400]}",discord.Color.gold())
    e.add_field(name="Abrir mensagem",value=f"[Ir para a mensagem]({after.jump_url})",inline=False)
    await _enviar(after.guild,"mensagens",e)

@bot.listen("on_member_update")
async def log_atualizacao_membro(before: discord.Member, after: discord.Member):
    if before.timed_out_until != after.timed_out_until:
        if after.timed_out_until:
            ate=discord.utils.format_dt(after.timed_out_until, style="F")
            texto=f"**Membro:** {after.mention}\n**Estado:** timeout aplicado\n**Até:** {ate}"
            titulo="🔇 Membro silenciado (timeout)"
        else:
            texto=f"**Membro:** {after.mention}\n**Estado:** timeout removido"
            titulo="🔊 Silenciamento removido"
        await _enviar(after.guild,"moderacao",_embed(titulo,texto,discord.Color.orange()))
    if before.nick!=after.nick:
        await _enviar(after.guild,"usuarios",_embed("📝 Apelido alterado",f"**Membro:** {after.mention}\n**Antigo:** {before.nick or before.name}\n**Novo:** {after.nick or after.name}",discord.Color.blurple()))
    b={r.id:r for r in before.roles}; a={r.id:r for r in after.roles}
    adicionados=[r.mention for i,r in a.items() if i not in b and r.name!="@everyone"]
    removidos=[r.mention for i,r in b.items() if i not in a and r.name!="@everyone"]
    if adicionados or removidos:
        await _enviar(after.guild,"usuarios",_embed("🏷️ Cargos atualizados",f"**Membro:** {after.mention}\n**Adicionados:** {', '.join(adicionados) or 'Nenhum'}\n**Removidos:** {', '.join(removidos) or 'Nenhum'}"))
    if before.display_avatar.key != after.display_avatar.key:
        file=await _imagem_avatares(before.display_avatar,after.display_avatar)
        e=_embed("🖼️ Avatar alterado",f"**Membro:** {after.mention} (`{after.id}`)")
        if file: e.set_image(url="attachment://avatares_comparacao.png")
        else: e.add_field(name="Avatar antigo",value=before.display_avatar.url,inline=True); e.add_field(name="Avatar novo",value=after.display_avatar.url,inline=True)
        await _enviar(after.guild,"usuarios",e,file)

@bot.listen("on_guild_channel_create")
async def log_canal_criado(channel):
    await _enviar(channel.guild,"canais",_embed("➕ Canal criado",f"**Canal:** {channel.mention if hasattr(channel,'mention') else channel.name}\n**ID:** `{channel.id}`"))
@bot.listen("on_guild_channel_delete")
async def log_canal_removido(channel):
    await _enviar(channel.guild,"canais",_embed("➖ Canal removido",f"**Nome:** {channel.name}\n**ID:** `{channel.id}`",discord.Color.red()))
@bot.listen("on_guild_role_create")
async def log_cargo_criado(role): await _enviar(role.guild,"cargos",_embed("➕ Cargo criado",f"{role.mention} (`{role.id}`)"))
@bot.listen("on_guild_role_delete")
async def log_cargo_removido(role): await _enviar(role.guild,"cargos",_embed("➖ Cargo removido",f"**Nome:** {role.name}\n**ID:** `{role.id}`",discord.Color.red()))
@bot.listen("on_guild_role_update")
async def log_cargo_editado(before, after):
    if (
        before.name == after.name
        and before.color == after.color
        and before.permissions == after.permissions
    ):
        return

    permissoes_antes = before.permissions
    permissoes_depois = after.permissions
    adicionadas = [
        nome.replace("_", " ").title()
        for nome, valor in permissoes_depois
        if valor and not getattr(permissoes_antes, nome)
    ]
    removidas = [
        nome.replace("_", " ").title()
        for nome, valor in permissoes_antes
        if valor and not getattr(permissoes_depois, nome)
    ]

    embed = _embed(
        "✏️ Cargo editado",
        f"**Antes:** {before.name}\n"
        f"**Depois:** {after.name}\n"
        f"**Cor:** `{before.color}` → `{after.color}`",
    )
    embed.add_field(
        name="Permissões adicionadas",
        value=" | ".join(f"• {p}" for p in adicionadas) or "\u200b",
        inline=False,
    )
    embed.add_field(
        name="Permissões removidas",
        value=" | ".join(f"• {p}" for p in removidas) or "\u200b",
        inline=False,
    )
    await _enviar(after.guild, "cargos", embed)

@bot.listen("on_voice_state_update")
async def log_movimento_voz(member,before,after):
    if before.channel==after.channel: return
    if before.channel is None: texto=f"{member.mention} entrou em {after.channel.mention}."
    elif after.channel is None: texto=f"{member.mention} saiu de {before.channel.mention}."
    else: texto=f"{member.mention} mudou de {before.channel.mention} para {after.channel.mention}."
    await _enviar(member.guild,"voz",_embed("🎙️ Atividade em call",texto))

@bot.listen("on_member_ban")
async def log_ban(guild,user):
    await _enviar(guild,"moderacao",_embed("🔨 Usuário banido",f"**Usuário:** {user} (`{user.id}`)",discord.Color.red()))
@bot.listen("on_member_unban")
async def log_unban(guild,user):
    await _enviar(guild,"moderacao",_embed("♻️ Banimento removido",f"**Usuário:** {user} (`{user.id}`)",discord.Color.green()))
