"""Sistema global de eventos sazonais, calendário recorrente e conquistas.
Os eventos são compartilhados entre todos os servidores do bot.
"""
import os, json, datetime, asyncio
from zoneinfo import ZoneInfo
import discord
from discord import app_commands
import bot.sistemas.core as _core
globals().update({k:v for k,v in vars(_core).items() if not k.startswith('__')})

TZ = ZoneInfo("America/Sao_Paulo")
ARQ = "eventos_data.json"
MESES = {1:"Janeiro",2:"Fevereiro",3:"Março",4:"Abril",5:"Maio",6:"Junho",7:"Julho",8:"Agosto",9:"Setembro",10:"Outubro",11:"Novembro",12:"Dezembro"}
# Datas recorrentes: inicio/fim inclusivos; fim anterior ao início significa atravessa o ano.
CALENDARIO = [
 {"id":"natal","nome":"Natal","descricao":"Celebração natalina global.","inicio":"12-01","fim":"01-01","moeda":"Estrela Natalina","icone":"🎄","recompensa":25,"missoes":3,"loja":[("Background Aura_Natalina","background",500),("Título Espírito Natalino","titulo",350),("Tema Pinheiro","tema",450)]},
 {"id":"ano_novo","nome":"Ano Novo","descricao":"Uma nova jornada começa.","inicio":"01-01","fim":"01-10","moeda":"Ficha da Virada","icone":"🎆","recompensa":20,"missoes":3,"loja":[("Título Nova Jornada","titulo",300),("Tema Réveillon","tema",400)]},
 {"id":"carnaval","nome":"Carnaval","descricao":"Folia e desafios especiais.","inicio":"02-13","fim":"02-20","moeda":"Confete","icone":"🎭","recompensa":20,"missoes":3,"loja":[("Título Rei da Folia","titulo",350),("Background Carnaval","background",500)]},
 {"id":"pascoa","nome":"Páscoa","descricao":"Procure os tesouros de Páscoa.","inicio":"04-01","fim":"04-07","moeda":"Ovo Dourado","icone":"🐰","recompensa":20,"missoes":3,"loja":[("Título Guardião dos Ovos","titulo",350),("Tema Primavera","tema",400)]},
 {"id":"dia_dos_namorados","nome":"Dia dos Namorados","descricao":"Evento de amizade e carinho.","inicio":"06-10","fim":"06-14","moeda":"Coração","icone":"💝","recompensa":15,"missoes":2,"loja":[("Título Colecionador de Afeto","titulo",300)]},
 {"id":"festa_junina","nome":"Festa Junina","descricao":"Arraiá, prendas e desafios.","inicio":"06-15","fim":"06-30","moeda":"Prenda","icone":"🌽","recompensa":25,"missoes":3,"loja":[("Título Lenda do Arraiá","titulo",350),("Background Arraiá","background",500)]},
 {"id":"independencia","nome":"Independência do Brasil","descricao":"Celebração da cultura brasileira.","inicio":"09-01","fim":"09-07","moeda":"Selo Nacional","icone":"🇧🇷","recompensa":20,"missoes":2,"loja":[("Título Orgulho Nacional","titulo",300)]},
 {"id":"halloween","nome":"Halloween","descricao":"Doces, mistérios e desafios assustadores.","inicio":"10-25","fim":"10-31","moeda":"Doce Assombrado","icone":"🎃","recompensa":25,"missoes":3,"loja":[("Background Noite Assombrada","background",500),("Título Mestre das Travessuras","titulo",350)]},
 {"id":"black_friday","nome":"Black Friday","descricao":"Ofertas especiais por tempo limitado.","inicio":"11-27","fim":"11-30","moeda":"Cupom","icone":"🛍️","recompensa":10,"missoes":1,"loja":[("Título Caçador de Ofertas","titulo",250)]},
]

def _load():
 try:
  with open(ARQ,encoding='utf8') as f: d=json.load(f)
 except (OSError,json.JSONDecodeError): d={}
 d.setdefault('eventos',{}); d.setdefault('usuarios',{}); d.setdefault('historico',[]); d.setdefault('custom',{})
 for e in CALENDARIO:
  d['eventos'].setdefault(e['id'],{**e,'programado':True,'criado_em':'sistema'})
 return d

def _save(d):
 with open(ARQ,'w',encoding='utf8') as f: json.dump(d,f,ensure_ascii=False,indent=2)

def _intervalo(ev, agora):
 ano=agora.year
 ini_m,ini_d=map(int,ev['inicio'].split('-')); fim_m,fim_d=map(int,ev['fim'].split('-'))
 ini=datetime.datetime(ano,ini_m,ini_d,0,0,tzinfo=TZ); fim=datetime.datetime(ano,fim_m,fim_d,23,59,59,tzinfo=TZ)
 if fim < ini:
  # Evento atravessa o ano: no início de janeiro pertence ao ciclo iniciado no ano anterior.
  if agora.month <= fim_m: ini=ini.replace(year=ano-1)
  else: fim=fim.replace(year=ano+1)
 return ini,fim

def _estado(ev, agora=None):
 agora=agora or datetime.datetime.now(TZ); ini,fim=_intervalo(ev,agora)
 return 'ativo' if ini <= agora <= fim else ('programado' if agora < ini else 'encerrado')

def _usuario(d,uid):
 return d['usuarios'].setdefault(str(uid),{})

def _conq(uid, chave, nome, raridade='lendario', descricao='Conquista de evento sazonal.'):
 p='conquistas_data.json'
 try:
  with open(p,encoding='utf8') as f: c=json.load(f)
 except (OSError,json.JSONDecodeError): c={}
 c.setdefault('conquistas',{}); c.setdefault('usuarios',{}); c.setdefault('categorias',['cotidiana','economia','interatividade','colecionador','limitado','eventos'])
 c['conquistas'].setdefault(chave,{'nome':nome,'raridade':raridade,'sub_raridade':'','requisito':'Participar do evento correspondente.','categoria':'eventos','descricao':descricao,'evento':chave.split('_')[0]})
 u=c['usuarios'].setdefault(str(uid),{'desbloqueadas':[],'equipadas':[]}); u.setdefault('desbloqueadas',[])
 if chave not in u['desbloqueadas']: u['desbloqueadas'].append(chave)
 with open(p,'w',encoding='utf8') as f: json.dump(c,f,ensure_ascii=False,indent=2)

async def _reconciliar():
 d=_load(); agora=datetime.datetime.now(TZ); alterou=False
 for eid,ev in d['eventos'].items():
  estado=_estado(ev,agora); anterior=ev.get('estado')
  if anterior != estado:
   ev['estado']=estado; alterou=True
   if estado=='encerrado' and anterior=='ativo':
    d['historico'].append({'id':eid,'nome':ev['nome'],'encerrado_em':agora.isoformat()})
 if alterou: _save(d)

@tasks.loop(minutes=1)
async def verificar_eventos_globais():
 try: await _reconciliar()
 except Exception as e: print(f'[EVENTOS] Falha no calendário: {e}')

@verificar_eventos_globais.before_loop
async def _antes_eventos(): await bot.wait_until_ready()

@bot.listen('on_ready')
async def iniciar_agenda_eventos():
 if not verificar_eventos_globais.is_running():
  verificar_eventos_globais.start()

@bot.listen('on_message')
async def progresso_eventos_mensagem(message):
 if not message.guild or message.author.bot: return
 d=_load(); agora=datetime.datetime.now(TZ); mudou=False
 for eid,ev in d['eventos'].items():
  if _estado(ev,agora)!='ativo': continue
  u=_usuario(d,message.author.id); reg=u.setdefault(eid,{'pontos':0,'mensagens':0,'missoes':[],'compras':[],'participou':False})
  reg['mensagens']=int(reg.get('mensagens',0))+1; reg['pontos']=int(reg.get('pontos',0))+int(ev.get('recompensa',10)); reg['participou']=True; mudou=True
 if mudou:
  _save(d)
  try:
   bot.dispatch("conquista_verificar", int(message.author.id))
  except Exception:
   pass

@bot.tree.command(name='eventos',description='Veja os eventos sazonais globais e suas datas')
async def slash_eventos(i:discord.Interaction):
 d=_load(); agora=datetime.datetime.now(TZ); linhas=[]
 for ev in d['eventos'].values():
  ini,fim=_intervalo(ev,agora); st=_estado(ev,agora); emoji={'ativo':'🟢','programado':'🗓️','encerrado':'⚫'}[st]
  linhas.append(f"{emoji} **{ev['nome']}** — {st.title()}\n{ini:%d/%m/%Y} até {fim:%d/%m/%Y}")
 await i.response.send_message(embed=discord.Embed(title='🌎 Calendário Global de Eventos',description='\n\n'.join(linhas[:20]),color=discord.Color.gold()),ephemeral=True)

@bot.tree.command(name='evento',description='Veja os detalhes de um evento global')
@app_commands.describe(nome='Identificador do evento (ex.: natal, halloween, pascoa)')
async def slash_evento(i:discord.Interaction,nome:str):
 d=_load(); ev=d['eventos'].get(nome.lower().replace(' ','_'))
 if not ev: return await i.response.send_message('Evento não encontrado. Use /eventos.',ephemeral=True)
 ini,fim=_intervalo(ev,datetime.datetime.now(TZ)); st=_estado(ev)
 em=discord.Embed(title=f"{ev.get('icone','🎉')} {ev['nome']}",description=ev['descricao'],color=discord.Color.gold())
 em.add_field(name='Estado',value=st.title()); em.add_field(name='Período',value=f'{ini:%d/%m/%Y} — {fim:%d/%m/%Y}')
 em.add_field(name='Moeda',value=ev.get('moeda','Pontos')); em.add_field(name='Missões',value=f"{ev.get('missoes',1)} desafios de atividade")
 await i.response.send_message(embed=em,ephemeral=True)

@bot.tree.command(name='evento-missoes',description='Veja suas missões do evento sazonal ativo')
async def slash_evento_missoes(i:discord.Interaction):
 d=_load(); agora=datetime.datetime.now(TZ); ativos=[e for e in d['eventos'].values() if _estado(e,agora)=='ativo']
 if not ativos: return await i.response.send_message('Não há evento ativo neste momento. Veja /eventos para consultar o calendário.',ephemeral=True)
 linhas=[]
 for ev in ativos:
  reg=_usuario(d,i.user.id).get(ev['id'],{}); n=int(reg.get('mensagens',0)); meta=10
  linhas.append(f"**{ev['nome']}**\n- Participar: {'✅' if reg.get('participou') else '⬜'}\n- Enviar 10 mensagens: {'✅' if n>=meta else f'⬜ {n}/{meta}'}\n- Pontos: **{reg.get('pontos',0)} {ev.get('moeda','pontos')}**")
 await i.response.send_message('\n\n'.join(linhas),ephemeral=True)

@bot.tree.command(name='evento-loja',description='Veja os itens da loja do evento ativo')
async def slash_evento_loja(i:discord.Interaction):
    itens = listar_itens_loja("eventos")
    if not itens:
        return await i.response.send_message(
            "🎟️ Não há cosméticos disponíveis de eventos ativos no momento. "
            "Os itens de eventos encerrados ficam indisponíveis.",
            ephemeral=True,
        )
    view = LojaView(
        autor_id=i.user.id,
        guild_id=i.guild_id or 0,
        categoria="eventos",
        indice=0,
    )
    embed, arquivo = view._montar_embed_e_arquivo()
    if arquivo:
        await i.response.send_message(embed=embed, file=arquivo, view=view, ephemeral=True)
    else:
        await i.response.send_message(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name='evento-ranking',description='Ranking global de pontos do evento ativo')
async def slash_evento_ranking(i:discord.Interaction):
 d=_load(); ativos=[e for e in d['eventos'].values() if _estado(e)=='ativo']
 if not ativos: return await i.response.send_message('Não há evento ativo no momento.',ephemeral=True)
 ev=ativos[0]; regs=[]
 for uid,u in d['usuarios'].items():
  r=u.get(ev['id'],{}); regs.append((int(r.get('pontos',0)),uid))
 regs.sort(reverse=True); linhas=[f'**{n}.** <@{uid}> — {pts} {ev.get("moeda","pontos")}' for n,(pts,uid) in enumerate(regs[:10],1) if pts>0]
 await i.response.send_message(embed=discord.Embed(title=f"🏆 Ranking global — {ev['nome']}",description='\n'.join(linhas) or 'Ainda sem participantes.',color=discord.Color.gold()))

@bot.tree.command(name='evento-inventario',description='Veja seus pontos e recompensas dos eventos')
async def slash_evento_inventario(i:discord.Interaction):
 d=_load(); u=_usuario(d,i.user.id); linhas=[]
 for eid,r in u.items():
  ev=d['eventos'].get(eid,{})
  linhas.append(f"**{ev.get('nome',eid)}:** {r.get('pontos',0)} {ev.get('moeda','pontos')}")
 await i.response.send_message('🎒 **Seu inventário de eventos**\n'+('\n'.join(linhas) if linhas else 'Você ainda não participou de eventos.'),ephemeral=True)

@bot.tree.command(name='evento-historico',description='Consulte o histórico global de eventos encerrados')
async def slash_evento_historico(i:discord.Interaction):
 d=_load(); linhas=[f"• **{x.get('nome',x.get('id'))}** — encerrado em {x.get('encerrado_em','')[:10]}" for x in d['historico'][-15:]]
 await i.response.send_message('📚 **Histórico de eventos**\n'+('\n'.join(linhas) if linhas else 'Nenhum evento encerrado ainda.'),ephemeral=True)

@bot.tree.command(name='ger-eventos',description='[DONO] Atualiza e consulta o calendário global de eventos')
async def slash_ger_eventos(i:discord.Interaction):
 if not _is_dono_bot(i.user.id): return await i.response.send_message('Apenas o dono do bot pode usar este comando.',ephemeral=True)
 await _reconciliar(); d=_load(); agora=datetime.datetime.now(TZ)
 linhas=[f"• **{e['nome']}** — {_estado(e,agora)} ({e['inicio']} a {e['fim']})" for e in d['eventos'].values()]
 await i.response.send_message('⚙️ **Calendário global pré-programado**\n'+'\n'.join(linhas)+'\n\nAs datas são recorrentes todos os anos e o bot ativa/encerra os eventos automaticamente.',ephemeral=True)

# Semente das conquistas sazonais; desbloqueio de participação é automático pelo listener.
CONQUISTAS_EVENTO = {
 'natal':[('natal_espirito_natalino','Espírito Natalino','lendario'),('natal_ajudante_papai_noel','Ajudante do Papai Noel','epico'),('natal_cacador_presentes','Caçador de Presentes','raro'),('natal_noite_especial','Noite Especial','comum')],
 'halloween':[('halloween_mestre_travessuras','Mestre das Travessuras','lendario'),('halloween_cacador_doces','Caçador de Doces','epico'),('halloween_sobrevivente','Sobrevivente','raro'),('halloween_noite_bruxas','Noite das Bruxas','comum')],
 'pascoa':[('pascoa_guardiao_ovos','Guardião dos Ovos','lendario'),('pascoa_cacador_ovos','Caçador de Ovos','epico'),('pascoa_coelho_incansavel','Coelho Incansável','raro'),('pascoa_primavera_especial','Primavera Especial','comum')],
 'ano_novo':[('ano_novo_nova_jornada','Nova Jornada','lendario'),('ano_novo_virada_premiada','Virada Premiada','epico'),('ano_novo_colecao_virada','Coleção da Virada','raro'),('ano_novo_feliz_ano_novo','Feliz Ano Novo','comum')],
 'dia_dos_namorados':[('namorados_colecionador_afeto','Colecionador de Afeto','lendario'),('namorados_coracao_ouro','Coração de Ouro','epico'),('namorados_dia_especial','Dia Especial','comum')],
 'carnaval':[('carnaval_rei_folia','Rei da Folia','lendario'),('carnaval_mestre_desfile','Mestre do Desfile','epico'),('carnaval_foliao','Folião','comum')],
 'festa_junina':[('junina_lenda_arraia','Lenda do Arraiá','lendario'),('junina_rei_pescaria','Rei da Pescaria','epico'),('junina_noite_sao_joao','Noite de São João','comum')],
 'independencia':[('independencia_orgulho_nacional','Orgulho Nacional','lendario'),('independencia_historia_nacional','História Nacional','epico'),('independencia_dia_patria','Dia da Pátria','comum')],
}
for _eid,_items in CONQUISTAS_EVENTO.items():
 for _key,_name,_rar in _items:
  # corrigir slug sem espaços/acento
  _key=_key.replace('ar raia','arraia')
  _conq(0,_key,_name,_rar,f'Conquista sazonal de {_eid}.') if False else None

def inicializar_catalogo_conquistas():
 p='conquistas_data.json'
 try:
  with open(p,encoding='utf8') as f: c=json.load(f)
 except (OSError,json.JSONDecodeError): c={}
 c.setdefault('conquistas',{}); c.setdefault('usuarios',{}); c.setdefault('categorias',[])
 if 'eventos' not in c['categorias']: c['categorias'].append('eventos')
 for eid,items in CONQUISTAS_EVENTO.items():
  for key,nome,rar in items:
   key=key.replace('ar raia','arraia')
   c['conquistas'].setdefault(key,{'nome':nome,'raridade':rar,'sub_raridade':'sazonal','requisito':f'Participar e cumprir desafios de {eid}.','categoria':'eventos','descricao':f'Conquista exclusiva do evento {eid}.','evento':eid})
 with open(p,'w',encoding='utf8') as f: json.dump(c,f,ensure_ascii=False,indent=2)

inicializar_catalogo_conquistas()
