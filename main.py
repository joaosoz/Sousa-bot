"""Ponto de entrada do bot. Compatível com execução pelo Pydroid 3."""
import os
import sys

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
import bot.comandos.rankings
import bot.comandos.sorteios
import bot.comandos.tickets
import bot.comandos.moderacao
import bot.comandos.utilidades
import bot.sistemas.eventos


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
