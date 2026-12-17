"""Gerenciamento da equipe do bot. Somente o dono pode administrar membros."""
import hashlib, json, secrets, os
import bot.sistemas.core as _core
globals().update({k: v for k, v in vars(_core).items() if not k.startswith("__")})
ARQ_EQUIPE = "equipe.json"
def _ler_equipe():
    try:
        with open(ARQ_EQUIPE, "r", encoding="utf-8") as f: data=json.load(f)
    except (OSError, json.JSONDecodeError): data={}
    data.setdefault("membros", {}); data.setdefault("pendentes", {})
    return data
def _salvar_equipe(data):
    with open(ARQ_EQUIPE, "w", encoding="utf-8") as f: json.dump(data,f,indent=2,ensure_ascii=False)
def _dono(inter):
    return _is_dono_bot(inter.user.id)

@bot.tree.command(name="equipe-adicionar", description="[DONO] Gera uma chave de ativação para um membro da equipe")
@app_commands.describe(membro="Pessoa que poderá ativar a chave", nivel="Nível de acesso de 1 (maior) a 7 (menor)")
async def equipe_adicionar(interaction: discord.Interaction, membro: discord.User, nivel: app_commands.Range[int,1,7]):
    if not _dono(interaction): return await interaction.response.send_message("Apenas o dono pode gerenciar a equipe.",ephemeral=True)
    chave=secrets.token_urlsafe(18); data=_ler_equipe(); digest=hashlib.sha256(chave.encode()).hexdigest()
    data["pendentes"][digest]={"nivel":int(nivel),"user_id":int(membro.id)}; _salvar_equipe(data)
    await interaction.response.send_message(f"🔑 Chave de ativação para {membro.mention} (mostrada uma única vez): `{chave}`\nNível: **{nivel}**. Envie-a em privado ao membro.",ephemeral=True)

@bot.tree.command(name="equipe-ativar", description="Ativa seu acesso à equipe usando a chave recebida")
@app_commands.describe(chave="Chave de ativação fornecida pelo dono")
async def equipe_ativar(interaction: discord.Interaction, chave: str):
    data=_ler_equipe(); digest=hashlib.sha256(chave.encode()).hexdigest(); pend=data["pendentes"].pop(digest,None)
    if not pend: return await interaction.response.send_message("❌ Chave inválida ou já utilizada.",ephemeral=True)
    if int(pend.get("user_id", 0)) != interaction.user.id:
        data["pendentes"][digest] = pend; _salvar_equipe(data)
        return await interaction.response.send_message("❌ Essa chave foi emitida para outro membro.",ephemeral=True)
    uid=str(interaction.user.id)
    if uid==str(DONO_BOT_ID): return await interaction.response.send_message("O dono não precisa ativar uma chave.",ephemeral=True)
    data["membros"][uid]={"nivel":int(pend["nivel"]),"ativo":True,"nome":str(interaction.user)}; _salvar_equipe(data)
    await interaction.response.send_message(f"✅ Acesso à equipe ativado! Seu nível é **{pend['nivel']}**.",ephemeral=True)

@bot.tree.command(name="equipe-editar", description="[DONO] Altera o nível de um membro da equipe")
async def equipe_editar(interaction: discord.Interaction, membro: discord.User, nivel: app_commands.Range[int,1,7]):
    if not _dono(interaction): return await interaction.response.send_message("Apenas o dono pode gerenciar a equipe.",ephemeral=True)
    data=_ler_equipe(); reg=data["membros"].get(str(membro.id))
    if not reg: return await interaction.response.send_message("Esse usuário não está na equipe.",ephemeral=True)
    reg["nivel"]=int(nivel); _salvar_equipe(data)
    await interaction.response.send_message(f"✅ Nível de {membro.mention} alterado para **{nivel}**.",ephemeral=True)

@bot.tree.command(name="equipe-remover", description="[DONO] Remove um membro da equipe")
async def equipe_remover(interaction: discord.Interaction, membro: discord.User):
    if not _dono(interaction): return await interaction.response.send_message("Apenas o dono pode gerenciar a equipe.",ephemeral=True)
    data=_ler_equipe()
    if not data["membros"].pop(str(membro.id),None): return await interaction.response.send_message("Esse usuário não está na equipe.",ephemeral=True)
    _salvar_equipe(data); await interaction.response.send_message(f"✅ {membro.mention} removido da equipe.",ephemeral=True)

@bot.tree.command(name="equipe-listar", description="[DONO] Lista os membros da equipe")
async def equipe_listar(interaction: discord.Interaction):
    if not _dono(interaction): return await interaction.response.send_message("Apenas o dono pode consultar a equipe.",ephemeral=True)
    data=_ler_equipe(); linhas=[f"<@{uid}> — nível **{m.get('nivel')}**" for uid,m in data["membros"].items() if m.get("ativo")]
    await interaction.response.send_message("👥 **Equipe do bot**\n"+("\n".join(linhas) if linhas else "Nenhum membro ativo."),ephemeral=True)
