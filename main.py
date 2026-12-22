"""Ponto de entrada do bot. Compatível com execução pelo Pydroid 3."""
import os
import sys
import asyncio
import threading
import importlib
import traceback

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from bot.sistemas.core import bot as discord_bot

# Importar os módulos registra automaticamente os comandos slash.
import bot.comandos.backgrounds
import bot.comandos.perfis
import bot.comandos.loja
import bot.comandos.economia
import bot.comandos.financeiro
import bot.jogos.mines
import bot.comandos.rankings
import bot.comandos.sorteios
import bot.comandos.tickets
import bot.comandos.moderacao
import bot.comandos.utilidades
import bot.comandos.equipe
import bot.comandos.conquistas
import bot.sistemas.eventos
import bot.sistemas.eventos_globais
import bot.sistemas.logs
import bot.sistemas.xp

# Controle centralizado de acesso aos comandos internos do Sousa Bot.
# equipe.py/equipe.json continuam exclusivos da equipe de desenvolvimento.
from bot.sistemas.core import (
    DONO_BOT_ID, _is_dono_bot, _tem_acesso_comando,
    _tem_acesso_equipe_ate,
)

COMANDOS_EXCLUSIVOS_DONO = {
    "equipe-adicionar", "equipe-editar", "equipe-remover", "equipe-listar",
    "ger-conquistas", "ger-eventos-categorias", "conquista-desbloquear",
    "ger-categoria-conquista", "chat-loja", "novos-itens",
}

# Nível 1 é o mais alto; 7 é o mais baixo. Os níveis pertencem
# exclusivamente à equipe de desenvolvimento cadastrada em equipe.json.
COMANDOS_EQUIPE = {
    "servidores-bot": 7,
    "servidores-taxa": 7,
    "criar-background": 2,
    "tema": 2,
    "criar-layout": 2,
    "dar-item": 3,
    "loja-config": 3,
    "editar-aura-coin": 3,
    "drop": 4,
    "taxar": 3,
    "reservas": 3,
    "ger-cupom": 4,
    "resgatar-reserva": 4,
}

async def _controle_acesso_global(interaction):
    """Impede execução de comandos internos mesmo se forem invocados diretamente."""
    comando = getattr(interaction, "command", None)
    nome = getattr(comando, "name", "") if comando else ""
    uid = interaction.user.id

    if _is_dono_bot(uid):
        return True

    if nome in COMANDOS_EXCLUSIVOS_DONO:
        return False

    nivel = COMANDOS_EQUIPE.get(nome)
    if nivel is not None:
        return _tem_acesso_equipe_ate(uid, nivel)

    return True

discord_bot.tree.interaction_check = _controle_acesso_global

# Módulos recarregáveis. O core não é recarregado para preservar a conexão ativa.
MODULOS_RECARREGAVEIS = [
    "bot.comandos.backgrounds", "bot.comandos.perfis", "bot.comandos.loja",
    "bot.comandos.economia", "bot.comandos.financeiro", "bot.jogos.mines",
    "bot.comandos.rankings", "bot.comandos.sorteios", "bot.comandos.tickets",
    "bot.comandos.moderacao", "bot.comandos.utilidades", "bot.comandos.equipe",
    "bot.comandos.conquistas", "bot.sistemas.eventos",
    "bot.sistemas.eventos_globais", "bot.sistemas.logs", "bot.sistemas.xp",
]

def _modulo_callback(item):
    """Retorna o módulo de origem de um comando ou callback."""
    callback = getattr(item, "callback", item)
    return getattr(callback, "__module__", None)


def _comando_pertence_aos_modulos(comando, nomes):
    """Verifica também os callbacks internos de grupos slash."""
    if _modulo_callback(comando) in nomes:
        return True

    walk = getattr(comando, "walk_commands", None)
    if callable(walk):
        try:
            if any(_modulo_callback(filho) in nomes for filho in walk()):
                return True
        except Exception:
            pass

    filhos = getattr(comando, "commands", ())
    return any(_comando_pertence_aos_modulos(filho, nomes) for filho in filhos)


def _limpar_registros_antigos():
    nomes = set(MODULOS_RECARREGAVEIS)

    comandos_prefixo = set(discord_bot.all_commands.values())
    for comando in comandos_prefixo:
        if _comando_pertence_aos_modulos(comando, nomes):
            discord_bot.remove_command(comando.name)

    # Remove o grupo superior completo (por exemplo, /xp), não apenas
    # callbacks individuais que podem não expor __module__ no próprio grupo.
    for comando in list(discord_bot.tree.get_commands()):
        if _comando_pertence_aos_modulos(comando, nomes):
            discord_bot.tree.remove_command(comando.name)

    for evento, callbacks in list(discord_bot.extra_events.items()):
        discord_bot.extra_events[evento] = [
            cb for cb in callbacks
            if getattr(cb, "__module__", None) not in nomes
        ]
        if not discord_bot.extra_events[evento]:
            discord_bot.extra_events.pop(evento, None)

_reload_em_andamento = False

async def recarregar_tudo():
    global _reload_em_andamento
    if _reload_em_andamento:
        print("[AVISO] Já existe um recarregamento em andamento.")
        return
    _reload_em_andamento = True
    print("\n[RELOAD] Recarregamento completo iniciado...")
    _limpar_registros_antigos()
    importlib.invalidate_caches()
    sucessos, falhas = [], []
    for nome in MODULOS_RECARREGAVEIS:
        try:
            modulo = sys.modules.get(nome)
            importlib.reload(modulo) if modulo is not None else importlib.import_module(nome)
            sucessos.append(nome)
            print(f"[OK] {nome}")
        except Exception as erro:
            falhas.append((nome, erro))
            print(f"[ERRO] {nome}: {erro}")
            traceback.print_exc()
    try:
        if discord_bot.is_ready():
            await discord_bot.tree.sync()
            print("[OK] Comandos slash sincronizados.")
        else:
            print("[AVISO] Bot ainda não está pronto; sincronização adiada.")
    except Exception as erro:
        falhas.append(("sincronização slash", erro))
        print(f"[ERRO] Sincronização slash: {erro}")
        traceback.print_exc()
    print(f"\n[RELOAD] Concluído: {len(sucessos)}/{len(MODULOS_RECARREGAVEIS)} módulos; {len(falhas)} falha(s).\n")
    _reload_em_andamento = False

def iniciar_console_terminal():
    loop = asyncio.get_running_loop()
    def leitor():
        print("\n[CONSOLE] Digite 'reload' para recarregar os sistemas.")
        while True:
            try:
                entrada = input("Sousa Bot > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                break
            if entrada in ("reload", "recarregar"):
                futuro = asyncio.run_coroutine_threadsafe(recarregar_tudo(), loop)
                try:
                    futuro.result()
                except Exception as erro:
                    print(f"[ERRO] Reload: {erro}")
            elif entrada:
                print("Comando desconhecido. Digite 'reload'.")
    threading.Thread(target=leitor, daemon=True).start()

_console_iniciado = False

@discord_bot.event
async def on_ready():
    global _console_iniciado
    print(f"Conectado como {discord_bot.user}.")
    if not _console_iniciado:
        _console_iniciado = True
        iniciar_console_terminal()

def ler_token():
    caminho = os.path.join(BASE_DIR, "token.txt")
    if not os.path.isfile(caminho):
        raise RuntimeError("Crie o arquivo token.txt e coloque nele o token NOVO do bot.")
    with open(caminho, "r", encoding="utf-8") as arquivo:
        token = arquivo.read().strip()
    if not token:
        raise RuntimeError("O arquivo token.txt está vazio.")
    return token


if __name__ == "__main__":
    discord_bot.run(ler_token())
