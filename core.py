import asyncio
import ast
import datetime
import io
import json
import os
import random
import re
import urllib.request
from zoneinfo import ZoneInfo
from typing import Optional
import discord
from discord import app_commands
from discord.ext import commands, tasks
from PIL import Image, ImageDraw, ImageFont
ARQUIVO_CONFIG = "ticket_config.json"
ARQUIVO_DADOS = "bot_data.json"
PASTA_BACKGROUND = "Background"
PASTA_MODELOS = "modelos"
os.makedirs(PASTA_MODELOS, exist_ok=True)
EXTENSOES_IMAGEM = (".png",)
MAX_POSICAO_RANKING = 100
TAMANHO_PAGINA_RANKING = 5
MAX_PAGINAS_RANKING = MAX_POSICAO_RANKING // TAMANHO_PAGINA_RANKING
DONO_BOT_ID = 1319474291376656437
RARIDADES_INFO: dict[str, dict] = {
    "comum": {
        "nome": "Comum",
        "cor_hex": "#94A3B8",
        "cor_rgb": (148, 163, 184),
        "preco": 250,
        "compravel": True,
        "icone": "⬜",
    },
    "incomum": {
        "nome": "Incomum",
        "cor_hex": "#22C55E",
        "cor_rgb": (34, 197, 94),
        "preco": 400,
        "compravel": True,
        "icone": "🟩",
    },
    "raro": {
        "nome": "Raro",
        "cor_hex": "#3B82F6",
        "cor_rgb": (59, 130, 246),
        "preco": 600,
        "compravel": True,
        "icone": "🟦",
    },
    "epico": {
        "nome": "Épico",
        "cor_hex": "#A855F7",
        "cor_rgb": (168, 85, 247),
        "preco": 1200,
        "compravel": True,
        "icone": "🟪",
    },
    "lendario": {
        "nome": "Lendário",
        "cor_hex": "#F59E0B",
        "cor_rgb": (245, 158, 11),
        "preco": 2500,
        "compravel": True,
        "icone": "🟨",
    },
    "mistico": {
        "nome": "Místico",
        "cor_hex": "#EF4444",
        "cor_rgb": (239, 68, 68),
        "preco": 5000,
        "compravel": True,
        "icone": "🟥",
    },
    "secreto": {
        "nome": "Secreto",
        "cor_hex": "#00F5D4",
        "cor_rgb": (0, 245, 212),
        "preco": 0,
        "compravel": False,
        "icone": "🌑",
    },
    "especial": {
        "nome": "Especial",
        "cor_hex": "#F97316",
        "cor_rgb": (249, 115, 22),
        "preco": 0,
        "compravel": True,
        "icone": "🎟️",
    },
}
TEMAS_PADRAO: dict[str, dict] = {
    "aurora": {
        "nome": "Aurora",
        "cor_hex": "#7C3AED",
        "base_esq": (22, 30, 52),
        "base_dir": (16, 20, 30),
        "raridade": "raro",
    },
    "noite": {
        "nome": "Noite",
        "cor_hex": "#64748B",
        "base_esq": (18, 20, 32),
        "base_dir": (12, 14, 20),
        "raridade": "comum",
    },
    "esmeralda": {
        "nome": "Esmeralda",
        "cor_hex": "#10B981",
        "base_esq": (16, 44, 36),
        "base_dir": (14, 22, 24),
        "raridade": "epico",
    },
    "rubi": {
        "nome": "Rubi",
        "cor_hex": "#EF4444",
        "base_esq": (46, 18, 28),
        "base_dir": (20, 14, 20),
        "raridade": "mistico",
    },
    "eclipse": {
        "nome": "Eclipse",
        "cor_hex": "#F59E0B",
        "base_esq": (36, 24, 10),
        "base_dir": (14, 12, 18),
        "raridade": "lendario",
    },
    "abismo": {
        "nome": "Abismo",
        "cor_hex": "#00F5D4",
        "base_esq": (6, 18, 24),
        "base_dir": (4, 8, 12),
        "raridade": "secreto",
    },
}
def normalizar_raridade(valor: Optional[str], padrao: str = "comum") -> str:
    if not valor:
        return padrao
    limpo = (
        valor.strip()
        .lower()
        .replace("é", "e")
        .replace("í", "i")
        .replace("á", "a")
        .replace("ó", "o")
    )
    if limpo in RARIDADES_INFO:
        return limpo
    for chave, info in RARIDADES_INFO.items():
        nome_norm = (
            info["nome"]
            .lower()
            .replace("é", "e")
            .replace("í", "i")
        )
        if limpo == nome_norm:
            return chave
    return padrao
def obter_info_raridade(raridade: Optional[str]) -> dict:
    chave = normalizar_raridade(raridade, "comum")
    return RARIDADES_INFO[chave]
def preco_padrao_raridade(raridade: Optional[str]) -> int:
    return int(obter_info_raridade(raridade)["preco"])
def _obter_pasta_base() -> str:
    return (
        os.path.dirname(os.path.abspath(__file__))
        if "__file__" in globals()
        else os.getcwd()
    )
def _garantir_pasta_background() -> str:
    pasta = os.path.join(_obter_pasta_base(), PASTA_BACKGROUND)
    os.makedirs(pasta, exist_ok=True)
    return pasta
def _pastas_background_candidatas() -> list[str]:
    base_script = _obter_pasta_base()
    candidatas = [
        os.path.join(base_script, PASTA_BACKGROUND),
        os.path.join(os.path.dirname(base_script), PASTA_BACKGROUND),
        os.path.join(os.getcwd(), PASTA_BACKGROUND),
    ]
    unicas: list[str] = []
    for p in candidatas:
        if p and p not in unicas:
            unicas.append(p)
    return unicas
def converter_para_png_bytes(img_bytes: bytes) -> Optional[bytes]:
    """Valida e converte qualquer imagem recebida para formato PNG."""
    if not img_bytes:
        return None
    try:
        with Image.open(io.BytesIO(img_bytes)) as im:
            im.verify()
        with Image.open(io.BytesIO(img_bytes)) as im2:
            im2.load()
            rgba = im2.convert("RGBA")
            out = io.BytesIO()
            rgba.save(out, format="PNG", optimize=False)
            out.seek(0)
            return out.getvalue()
    except Exception as e:
        print(f"[BG] Falha ao converter imagem para PNG: {e}")
        return None
def converter_arquivo_para_png(caminho_origem: str) -> Optional[str]:
    """Converte um arquivo de imagem existente para .png na mesma pasta, retornando o caminho .png."""
    if not caminho_origem or not os.path.isfile(caminho_origem):
        return None
    raiz, ext = os.path.splitext(caminho_origem)
    caminho_png = f"{raiz}.png"
    try:
        with Image.open(caminho_origem) as im:
            im.load()
            rgba = im.convert("RGBA")
            rgba.save(caminho_png, format="PNG", optimize=False)
        if ext.lower() != ".png" and os.path.exists(caminho_origem):
            try:
                os.remove(caminho_origem)
            except OSError:
                pass
        return caminho_png
    except Exception as e:
        print(f"[BG] Erro ao converter '{caminho_origem}' para PNG: {e}")
        return caminho_png if os.path.isfile(caminho_png) else None
def _baixar_imagem_bytes(url: str, timeout: int = 10) -> Optional[bytes]:
    url_limpa = (url or "").strip()
    if not url_limpa.startswith(("http://", "https://")):
        return None
    try:
        req = urllib.request.Request(
            url_limpa,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
                ),
                "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            dados = resp.read()
        if not dados:
            print(f"[BG] Resposta vazia ao baixar: {url_limpa}")
            return None
        return converter_para_png_bytes(dados)
    except Exception as e:
        print(f"[BG] Falha ao baixar imagem '{url_limpa}': {e}")
        return None
def _normalizar_nome_background(nome_bg: Optional[str]) -> str:
    if not nome_bg:
        return ""
    limpo = os.path.basename(nome_bg.strip())
    if not limpo:
        return ""
    raiz, ext = os.path.splitext(limpo)
    if ext.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        return raiz
    return limpo
def salvar_background_usuario_de_bytes(
    user_id: int, img_bytes: bytes, ext: str = ".png", nome_base: Optional[str] = None
) -> Optional[str]:
    """Salva ou atualiza o background do usuário convertido em PNG na pasta Background/<nome_base>.png."""
    png_bytes = converter_para_png_bytes(img_bytes)
    if not png_bytes:
        return None
    try:
        pasta = _garantir_pasta_background()
        base_limpo = (
            _normalizar_nome_background(nome_base) if nome_base else str(user_id)
        )
        if not base_limpo:
            base_limpo = str(user_id)

        caminho_final = os.path.join(pasta, f"{base_limpo}.png")
        with Image.open(io.BytesIO(png_bytes)) as im:
            im.load()
            im.convert("RGBA").save(caminho_final, format="PNG", optimize=False)
        print(f"[BG] Background PNG salvo para {user_id}: {caminho_final}")
        return caminho_final
    except Exception as e:
        print(f"[BG] Erro ao salvar background PNG do usuário {user_id}: {e}")
        return None
def resolver_background_por_nome(nome_bg: Optional[str]) -> Optional[str]:
    """Procura um background PNG pelo nome na pasta Background (e converte se necessário)."""
    if not nome_bg or not nome_bg.strip():
        return None

    bruto = os.path.basename(nome_bg.strip())
    raiz, ext_informada = os.path.splitext(bruto)
    if ext_informada and ext_informada.lower() != ".png":
        return None

    nome_png = f"{raiz}.png"

    for pasta in _pastas_background_candidatas():
        if not os.path.isdir(pasta):
            continue

        caminho_png = os.path.join(pasta, nome_png)
        if os.path.exists(caminho_png) and os.path.isfile(caminho_png):
            return caminho_png

        try:
            arquivos = sorted(os.listdir(pasta))
        except OSError:
            continue

        for arq in arquivos:
            arq_raiz, arq_ext = os.path.splitext(arq)
            if arq_ext.lower() == ".png" and arq_raiz.lower() == raiz.lower():
                caminho = os.path.join(pasta, arq)
                if os.path.isfile(caminho):
                    return caminho

    return None
def obter_nome_background_usuario(user_id: int) -> Optional[str]:
    """Obtém o nome do background configurado para o ID do membro."""
    uid = str(user_id)
    perfil = dados_bot.get("profiles", {}).get(uid, {})
    if not isinstance(perfil, dict):
        return None
    for chave in ("background", "bg", "background_nome", "fundo"):
        val = perfil.get(chave)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None
def remover_background_usuario(user_id: int) -> bool:
    """Remove o vínculo de background do perfil e apaga ficheiros PNG exclusivos do ID se existirem."""
    removido = False
    uid = str(user_id)
    perfil = dados_bot.get("profiles", {}).get(uid)
    if isinstance(perfil, dict):
        for chave in ("background", "bg", "background_nome", "fundo", "background_url"):
            if chave in perfil:
                perfil.pop(chave, None)
                removido = True

    for pasta in _pastas_background_candidatas():
        if not os.path.isdir(pasta):
            continue
        for nome in (
            uid,
            f"user_{uid}",
            f"usuario_{uid}",
            f"perfil_{uid}",
            f"bg_{uid}",
        ):
            caminho = os.path.join(pasta, f"{nome}.png")
            if os.path.exists(caminho) and os.path.isfile(caminho):
                try:
                    os.remove(caminho)
                    removido = True
                except OSError as e:
                    print(f"[BG] Não foi possível remover '{caminho}': {e}")
    return removido
def resolver_background_usuario(user_id: int) -> Optional[str]:
    """Busca o background PNG pelo nome definido no ID do membro."""
    uid = str(user_id)
    nome_bg = obter_nome_background_usuario(user_id)
    if nome_bg:
        encontrado = resolver_background_por_nome(nome_bg)
        if encontrado:
            return encontrado

    perfil = dados_bot.get("profiles", {}).get(uid, {})
    bg_url = (
        (perfil.get("background_url") or "").strip() if isinstance(perfil, dict) else ""
    )
    if bg_url.startswith(("http://", "https://")):
        baixado = _baixar_imagem_bytes(bg_url)
        if baixado:
            salvo = salvar_background_usuario_de_bytes(user_id, baixado, nome_base=uid)
            if salvo:
                return salvo

    return None
def carregar_json(caminho: str) -> dict:
    if os.path.exists(caminho):
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"[JSON] Erro ao ler '{caminho}': {e}")
            return {}
    return {}
def salvar_json(caminho: str, dados: dict) -> None:
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, indent=4, ensure_ascii=False)
    except OSError as e:
        print(f"[JSON] Erro ao salvar '{caminho}': {e}")
def parse_duracao(texto: str) -> Optional[datetime.timedelta]:
    """Converte durações como '10m', '2h', '1d', '30s' em timedelta."""
    match = re.fullmatch(r"(\d+)\s*([smhdSMHD])", texto.strip())
    if not match:
        return None
    valor = int(match.group(1))
    unidade = match.group(2).lower()
    if valor <= 0:
        return None
    if unidade == "s":
        return datetime.timedelta(seconds=valor)
    if unidade == "m":
        return datetime.timedelta(minutes=valor)
    if unidade == "h":
        return datetime.timedelta(hours=valor)
    if unidade == "d":
        return datetime.timedelta(days=valor)
    return None
def xp_para_proximo_nivel(nivel: int) -> int:
    return 100 + (nivel * 50)
def xp_total_acumulado(nivel: int, xp_atual: int) -> int:
    total = xp_atual
    for n in range(1, max(1, nivel)):
        total += xp_para_proximo_nivel(n)
    return total
def aplicar_xp_total(lvl_data: dict, novo_xp_total: int) -> bool:
    """Define o XP acumulado total e recalcula nível + XP dentro do nível atual."""
    xp_restante = max(0, int(novo_xp_total))
    nivel_antigo = int(lvl_data.get("level", 1))
    nivel = 1
    while xp_restante >= xp_para_proximo_nivel(nivel):
        xp_restante -= xp_para_proximo_nivel(nivel)
        nivel += 1
    lvl_data["level"] = nivel
    lvl_data["xp"] = xp_restante
    return nivel > nivel_antigo
def parse_hex_color(
    hex_str: str, fallback: tuple[int, int, int] = (124, 58, 237)
) -> tuple[int, int, int]:
    limpo = (hex_str or "").strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{6}", limpo):
        return tuple(int(limpo[i : i + 2], 16) for i in (0, 2, 4))
    return fallback
config_tickets = carregar_json(ARQUIVO_CONFIG)
dados_bot = carregar_json(ARQUIVO_DADOS)
dados_bot.setdefault("warnings", {})
dados_bot.setdefault("servers", {})
dados_bot.setdefault("economy", {})
dados_bot.setdefault("economy_global", {})
dados_bot.setdefault("levels", {})
dados_bot.setdefault("profiles", {})
dados_bot.setdefault("reaction_roles", {})
dados_bot.setdefault("giveaways", {})
dados_bot.setdefault("giveaway_templates", {})
dados_bot.setdefault("titulos_catalogo", {})
dados_bot.setdefault("backgrounds_raridades", {})
dados_bot.setdefault("temas_catalogo", {})
dados_bot.setdefault("shop_prices", {"titulos": {}, "backgrounds": {}})
dados_bot.setdefault("inventories", {})
dados_bot.setdefault("shop_prices", {}).setdefault("layouts", {})
for t_chave, t_info in TEMAS_PADRAO.items():
    if t_chave not in dados_bot["temas_catalogo"]:
        dados_bot["temas_catalogo"][t_chave] = {
            "nome": t_info["nome"],
            "cor_hex": t_info["cor_hex"],
            "base_esq": list(t_info["base_esq"]),
            "base_dir": list(t_info["base_dir"]),
            "raridade": t_info["raridade"],
        }
xp_cooldowns: dict[tuple[int, int], float] = {}
sorteio_tasks: dict[str, asyncio.Task] = {}
def _is_dono_bot(user_id: int) -> bool:
    return int(user_id) == DONO_BOT_ID

# Permissões da equipe: nível 1 é o mais alto (abaixo do dono).
# O dono mantém acesso irrestrito; equipe nunca gerencia a própria equipe.
NIVEIS_COMANDOS_EQUIPE = {
    "servidores-bot": 7,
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
    "servidores-taxa": 7,
    "resgatar-reserva": 4,
}
def _tem_acesso_comando(user_id: int, comando: str) -> bool:
    if _is_dono_bot(user_id):
        return True
    nivel_minimo = NIVEIS_COMANDOS_EQUIPE.get(str(comando).lower())
    if nivel_minimo is None:
        return False
    try:
        with open("equipe.json", "r", encoding="utf-8") as arq:
            equipe = json.load(arq)
        membro = equipe.get("membros", {}).get(str(int(user_id)), {})
        nivel = int(membro.get("nivel", 99))
        return bool(membro.get("ativo")) and nivel <= nivel_minimo
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return False
def obter_catalogo_temas() -> dict[str, dict]:
    catalogo = dados_bot.setdefault("temas_catalogo", {})
    for t_chave, t_info in TEMAS_PADRAO.items():
        if t_chave not in catalogo:
            catalogo[t_chave] = {
                "nome": t_info["nome"],
                "cor_hex": t_info["cor_hex"],
                "base_esq": list(t_info["base_esq"]),
                "base_dir": list(t_info["base_dir"]),
                "raridade": t_info["raridade"],
            }
    return catalogo
def resolver_chave_tema(chave_ou_nome: Optional[str]) -> Optional[str]:
    busca = " ".join(str(chave_ou_nome or "").strip().casefold().split())

    if not busca:
        return None

    catalogo = obter_catalogo_temas()

    for chave, info in catalogo.items():
        if str(chave).casefold() == busca:
            return chave

        if isinstance(info, dict):
            nome = " ".join(
                str(info.get("nome", "")).strip().casefold().split()
            )

            if nome == busca:
                return chave

    return None
def obter_tema_info(chave_ou_nome: Optional[str]) -> dict:
    catalogo = obter_catalogo_temas()

    chave = resolver_chave_tema(chave_ou_nome or "aurora")

    if chave:
        return catalogo[chave]

    return catalogo.get("aurora") or next(iter(catalogo.values()))
def salvar_tema_catalogo(
    nome: str,
    cor_hex: str,
    raridade: str = "raro",
    cor_secundaria_hex: Optional[str] = None,
) -> tuple[str, dict]:
    catalogo = obter_catalogo_temas()
    nome_limpo = nome.strip()[:32]
    chave = nome_limpo.lower()
    rar_chave = normalizar_raridade(raridade, "raro")

    hex_prim = (
        cor_hex.strip().upper()
        if cor_hex.strip().startswith("#")
        else f"#{cor_hex.strip().upper()}"
    )
    rgb_prim = parse_hex_color(hex_prim, (124, 58, 237))

    if cor_secundaria_hex and cor_secundaria_hex.strip():
        hex_sec = (
            cor_secundaria_hex.strip().upper()
            if cor_secundaria_hex.strip().startswith("#")
            else f"#{cor_secundaria_hex.strip().upper()}"
        )
        rgb_sec = parse_hex_color(hex_sec, (18, 22, 34))
    else:
        rgb_sec = (
            max(4, rgb_prim[0] // 5),
            max(4, rgb_prim[1] // 5),
            max(6, rgb_prim[2] // 4),
        )

    base_esq = (
        max(8, min(90, int(rgb_prim[0] * 0.28 + 12))),
        max(8, min(90, int(rgb_prim[1] * 0.28 + 14))),
        max(10, min(95, int(rgb_prim[2] * 0.28 + 18))),
    )
    base_dir = (
        max(4, min(60, rgb_sec[0])),
        max(4, min(60, rgb_sec[1])),
        max(6, min(70, rgb_sec[2])),
    )

    info_tema = {
        "nome": nome_limpo,
        "cor_hex": hex_prim,
        "base_esq": list(base_esq),
        "base_dir": list(base_dir),
        "raridade": rar_chave,
    }
    catalogo[chave] = info_tema
    salvar_json(ARQUIVO_DADOS, dados_bot)
    return chave, info_tema
def listar_arquivos_background_disponiveis() -> list[str]:
    """Retorna caminhos únicos de todas as imagens .png encontradas nas pastas Background."""
    encontrados: list[str] = []
    nomes_vistos: set[str] = set()

    for pasta in _pastas_background_candidatas():
        if not os.path.isdir(pasta):
            continue
        try:
            arquivos = sorted(os.listdir(pasta))
        except OSError:
            continue

        for arq in arquivos:
            _raiz, ext = os.path.splitext(arq)
            if ext.lower() not in EXTENSOES_IMAGEM:
                continue
            caminho = os.path.join(pasta, arq)
            if not os.path.isfile(caminho):
                continue
            chave_nome = arq.lower()
            if chave_nome not in nomes_vistos:
                nomes_vistos.add(chave_nome)
                encontrados.append(caminho)

    return encontrados
def obter_raridade_background(nome_bg: str) -> str:
    chave = _normalizar_nome_background(nome_bg).lower()
    mapa = dados_bot.setdefault("backgrounds_raridades", {})
    return normalizar_raridade(mapa.get(chave), "comum")
def definir_raridade_background(nome_bg: str, raridade: str) -> str:
    chave = _normalizar_nome_background(nome_bg).lower()
    rar_chave = normalizar_raridade(raridade, "comum")
    dados_bot.setdefault("backgrounds_raridades", {})[chave] = rar_chave
    dados_bot.setdefault("shop_prices", {}).setdefault("backgrounds", {})[
        chave
    ] = preco_padrao_raridade(rar_chave)
    salvar_json(ARQUIVO_DADOS, dados_bot)
    return chave
def formatar_titulo_com_icone(titulo_texto: str, icone: str = "") -> str:
    ic = (icone or "").strip()
    tit = (titulo_texto or "").strip()
    return f"{ic} {tit}".strip() if ic else tit
def obter_titulo_catalogo(chave_ou_nome: str) -> Optional[dict]:
    catalogo = dados_bot.get("titulos_catalogo", {})
    if not isinstance(catalogo, dict):
        return None
    busca = (chave_ou_nome or "").strip().lower()
    if busca in catalogo:
        return catalogo[busca]
    for info in catalogo.values():
        if (
            isinstance(info, dict)
            and (info.get("nome") or "").strip().lower() == busca
        ):
            return info
    return None
def get_server_cfg(guild_id: int) -> dict:
    return dados_bot["servers"].setdefault(str(guild_id), {})


def obter_config_taxa(guild_id: int) -> dict:
    cfg = get_server_cfg(guild_id)
    taxa = cfg.setdefault("taxa_loja", {"ativo": False, "percentual": 0.0})
    taxa.setdefault("ativo", False)
    taxa.setdefault("percentual", 0.0)
    return taxa

def obter_reserva_guild(guild_id: int) -> dict:
    cfg = get_server_cfg(guild_id)
    reserva = cfg.setdefault("reserva_loja", {"saldo": 0, "total_arrecadado": 0, "compras": 0})
    reserva.setdefault("saldo", 0)
    reserva.setdefault("total_arrecadado", 0)
    reserva.setdefault("compras", 0)
    return reserva

def obter_cupom_pendente(user_id: int) -> Optional[dict]:
    pendentes = dados_bot.setdefault("cupons_usuarios", {})
    registro = pendentes.get(str(user_id))
    if not isinstance(registro, dict):
        return None
    expira_em = registro.get("expira_em")
    if expira_em and int(expira_em) <= int(datetime.datetime.now(datetime.timezone.utc).timestamp()):
        pendentes.pop(str(user_id), None)
        salvar_json(ARQUIVO_DADOS, dados_bot)
        return None
    return registro

def aplicar_cupom_pendente(user_id: int, subtotal: int) -> tuple[int, int, Optional[str]]:
    registro = obter_cupom_pendente(user_id)
    if not isinstance(registro, dict):
        return int(subtotal), 0, None
    desconto = max(0, min(100, float(registro.get("desconto", 0))))
    abatimento = int(int(subtotal) * desconto / 100)
    nome = str(registro.get("nome", "Cupom"))
    return max(0, int(subtotal) - abatimento), abatimento, nome

def consumir_cupom_pendente(user_id: int) -> Optional[dict]:
    return dados_bot.setdefault("cupons_usuarios", {}).pop(str(user_id), None)

def _nivel_equipe(user_id: int) -> Optional[int]:
    if _is_dono_bot(user_id):
        return 0
    try:
        with open("equipe.json", "r", encoding="utf-8") as arq:
            equipe = json.load(arq)
        membro = equipe.get("membros", {}).get(str(int(user_id)), {})
        if membro.get("ativo"):
            return int(membro.get("nivel", 99))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        pass
    return None

def _tem_acesso_equipe_ate(user_id: int, nivel_maximo: int) -> bool:
    nivel = _nivel_equipe(user_id)
    return nivel is not None and nivel <= int(nivel_maximo)
def get_econ_user(guild_id: int, user_id: int) -> dict:
    """Carteira global: o saldo pertence ao usuário, não a uma guilda."""
    return dados_bot.setdefault("economy_global", {}).setdefault(
        str(user_id), {"aura": 0, "last_daily": "", "last_work": ""}
    )

def registrar_estatistica_conquista(user_id: int, campo: str, quantidade: int = 1) -> None:
    """Acumula estatísticas persistentes usadas pelos requisitos de conquistas."""
    if int(quantidade) <= 0:
        return
    stats = dados_bot.setdefault("conquistas_stats", {}).setdefault(
        str(int(user_id)), {}
    )
    stats[campo] = int(stats.get(campo, 0) or 0) + int(quantidade)
    salvar_json(ARQUIVO_DADOS, dados_bot)
    try:
        bot.dispatch("conquista_verificar", int(user_id))
    except Exception:
        pass


def registrar_transacao(
    user_id: int,
    categoria: str,
    valor: int,
    direcao: str,
    descricao: str,
    guild_id: Optional[int] = None,
    outro_user_id: Optional[int] = None,
) -> None:
    """Registra uma movimentação de Aura Coin no histórico global do usuário."""
    if int(valor) <= 0:
        return
    registro = {
        "timestamp": int(datetime.datetime.now(datetime.timezone.utc).timestamp()),
        "categoria": str(categoria),
        "valor": int(valor),
        "direcao": "entrada" if direcao == "entrada" else "saida",
        "descricao": str(descricao)[:350],
        "guild_id": int(guild_id) if guild_id else None,
        "outro_user_id": int(outro_user_id) if outro_user_id else None,
    }
    historico = dados_bot.setdefault("transacoes_aura", {}).setdefault(str(user_id), [])
    historico.append(registro)

    # Resumo permanente: os totais não se perdem quando o histórico detalhado
    # atinge o limite de retenção de 5.000 movimentações.
    resumo = dados_bot.setdefault("resumo_transacoes_aura", {}).setdefault(
        str(user_id),
        {"ganho_total": 0, "gasto_total": 0, "ganho_individual": 0,
         "gasto_individual": 0, "gasto_compra_individual": 0},
    )
    if registro["direcao"] == "entrada":
        resumo["ganho_total"] = int(resumo.get("ganho_total", 0)) + int(valor)
        resumo["ganho_individual"] = max(int(resumo.get("ganho_individual", 0)), int(valor))
    else:
        resumo["gasto_total"] = int(resumo.get("gasto_total", 0)) + int(valor)
        resumo["gasto_individual"] = max(int(resumo.get("gasto_individual", 0)), int(valor))
        if str(categoria).lower() == "compras":
            resumo["gasto_compra_individual"] = max(
                int(resumo.get("gasto_compra_individual", 0)), int(valor)
            )

    # Métricas adicionais de conquistas, acumuladas independentemente do histórico limitado.
    stats = dados_bot.setdefault("conquistas_stats", {}).setdefault(str(user_id), {})
    if str(categoria).lower() == "compras" and registro["direcao"] == "saida":
        stats["compras_total"] = int(stats.get("compras_total", 0) or 0) + 1
    if str(categoria).lower() == "pagamentos" and registro["direcao"] == "saida":
        stats["aura_enviada_total"] = int(stats.get("aura_enviada_total", 0) or 0) + int(valor)

    # Limite defensivo para impedir crescimento ilimitado do JSON.
    if len(historico) > 5000:
        del historico[:-5000]
    try:
        bot.dispatch("conquista_verificar", int(user_id))
    except Exception:
        pass
if not dados_bot.get("economy_global") and dados_bot.get("economy"):
    for _guild_id, _users in dados_bot.get("economy", {}).items():
        if not isinstance(_users, dict):
            continue
        for _uid, _old in _users.items():
            if not isinstance(_old, dict):
                continue
            _dest = dados_bot["economy_global"].setdefault(
                str(_uid), {"aura": 0, "last_daily": "", "last_work": ""}
            )
            _dest["aura"] = int(_dest.get("aura", 0)) + int(_old.get("aura", 0))
            for _cooldown in ("last_daily", "last_work"):
                if str(_old.get(_cooldown, "")) > str(_dest.get(_cooldown, "")):
                    _dest[_cooldown] = _old.get(_cooldown, "")
    salvar_json(ARQUIVO_DADOS, dados_bot)
def get_level_user(guild_id: int, user_id: int) -> dict:
    return (
        dados_bot["levels"]
        .setdefault(str(guild_id), {})
        .setdefault(str(user_id), {"xp": 0, "level": 1})
    )
LAYOUT_PADRAO_CHAVE = "padrao"
# Novo layout padrão inspirado na referência visual enviada.
# As coordenadas são para o cartão HD de 1840x640.
LAYOUT_PADRAO = {
    "avatar": {"x": 78, "y": 112, "diametro": 336},
    "nome": {"x": 472, "y": 104},
    "titulo": {"x": 472, "y": 190},
    "bio": {"x": 472, "y": 246},
    "xp": {"x": 472, "y": 312, "largura": 960, "altura": 48},
    "rank": {"x": 1540, "y": 120},
    "aura": {"x": 1504, "y": 290},
    "rodape": {"x": 472, "y": 560},
}
def _chave_layout(nome: str) -> str:
    chave = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(nome or "").strip().lower()).strip("_")
    return chave[:40]
def _resolver_caminho_layout_png(chave: Optional[str]) -> Optional[str]:
    if not chave or str(chave).strip().lower() == LAYOUT_PADRAO_CHAVE:
        return None
    limpa = _chave_layout(chave)
    if not limpa:
        return None
    os.makedirs(PASTA_MODELOS, exist_ok=True)
    caminho_exato = os.path.join(PASTA_MODELOS, f"{limpa}.png")
    if os.path.isfile(caminho_exato):
        return caminho_exato
    try:
        for arq in sorted(os.listdir(PASTA_MODELOS)):
            raiz, ext = os.path.splitext(arq)
            if ext.lower() == ".png" and raiz.lower() == limpa.lower():
                full = os.path.join(PASTA_MODELOS, arq)
                if os.path.isfile(full):
                    return full
    except OSError:
        pass
    return None
def _metadados_layouts_json() -> dict[str, dict]:
    return dados_bot.setdefault("layouts_catalogo", {})


class _CanvasLayoutSeguro:
    """API limitada para layouts: não expõe filesystem, módulos ou objetos internos."""
    def __init__(self, draw, membro, perfil, posicao, nivel, xp_atual, xp_meta, aura, avatar_bytes, cor):
        self._draw = draw
        self._membro = membro
        self._avatar_bytes = avatar_bytes
        self._cor = tuple(cor)
        # Cor do tema equipado, disponível para os códigos-fonte dos layouts.
        self.cor = tuple(cor)
        self.cor_hex = "#{:02X}{:02X}{:02X}".format(*self._cor)
        self.nome = str(getattr(membro, "display_name", getattr(membro, "name", "Usuário")))[:36]
        self.titulo = str(perfil.get("titulo", "Explorador do Servidor"))[:48]
        self.bio = str(perfil.get("bio", ""))[:100]
        self._xp_atual = max(0, int(xp_atual))
        self._xp_meta = max(1, int(xp_meta))
        self.xp = f"Nível {nivel} | XP {self._xp_atual}/{self._xp_meta}"
        self.rank = f"RANK #{posicao}"
        self.aura = f"{int(aura):,} AC".replace(",", ".")
        self.rodape = "Sousa Bot • Perfil"

    @staticmethod
    def _xy(box):
        if not isinstance(box, (tuple, list)) or len(box) != 4:
            raise ValueError("A caixa deve ter 4 números: (x1, y1, x2, y2).")
        vals = tuple(max(-100, min(1940, int(v))) for v in box)
        return vals

    def rectangle(self, box, fill="#00000000", outline=None, width=1):
        self._draw.rectangle(self._xy(box), fill=fill, outline=outline, width=max(1, min(30, int(width))))

    def rounded_rectangle(self, box, radius=20, fill="#00000000", outline=None, width=1):
        self._draw.rounded_rectangle(self._xy(box), radius=max(0, min(300, int(radius))), fill=fill, outline=outline, width=max(1, min(30, int(width))))

    def ellipse(self, box, fill="#00000000", outline=None, width=1):
        self._draw.ellipse(self._xy(box), fill=fill, outline=outline, width=max(1, min(30, int(width))))

    def xp_barra(self, box, radius=14, fill="#D9AD52", outline="#D9AD52", width=2):
        """Desenha o preenchimento proporcional ao XP atual e contorna a barra."""
        x1, y1, x2, y2 = self._xy(box)
        largura = max(0, x2 - x1)
        altura = max(0, y2 - y1)
        if largura <= 0 or altura <= 0:
            return
        progresso = max(0.0, min(1.0, self._xp_atual / self._xp_meta))
        if progresso > 0:
            fim = x1 + max(1, int(largura * progresso))
            self._draw.rounded_rectangle(
                (x1, y1, min(x2, fim), y2),
                radius=max(0, min(300, int(radius))),
                fill=fill,
            )
        if outline:
            self._draw.rounded_rectangle(
                (x1, y1, x2, y2),
                radius=max(0, min(300, int(radius))),
                outline=outline,
                width=max(1, min(30, int(width))),
            )

    def line(self, points, fill="#FFFFFF", width=3):
        if not isinstance(points, (tuple, list)) or len(points) < 2 or len(points) > 100:
            raise ValueError("Informe uma lista de pelo menos 2 pontos.")
        pts = [(max(-100, min(1940, int(x))), max(-100, min(740, int(y)))) for x, y in points]
        self._draw.line(pts, fill=fill, width=max(1, min(30, int(width))))

    def text(self, xy, texto, size=36, fill="#FFFFFF"):
        x, y = int(xy[0]), int(xy[1])
        x, y = max(-100, min(1940, x)), max(-100, min(740, y))
        fonte = carregar_fonte_regular(max(10, min(120, int(size))))
        self._draw.text((x, y), str(texto)[:300], font=fonte, fill=fill)

    def avatar(self, xy, diametro=300):
        if not self._avatar_bytes:
            return
        d = max(40, min(500, int(diametro)))
        try:
            with Image.open(io.BytesIO(self._avatar_bytes)) as original:
                foto = original.convert("RGBA").resize((d, d), Image.Resampling.LANCZOS)
            mascara = Image.new("L", (d, d), 0)
            ImageDraw.Draw(mascara).ellipse((0, 0, d - 1, d - 1), fill=255)
            foto.putalpha(mascara)
            self._draw._image.paste(foto, (int(xy[0]), int(xy[1])), foto)
        except Exception as exc:
            raise ValueError(f"Não foi possível desenhar o avatar: {exc}") from exc


def validar_codigo_layout(codigo: str) -> str:
    """Aceita apenas chamadas ctx.<primitiva>(...) e valores literais/contextuais."""
    codigo = str(codigo or "").strip()
    if not codigo or len(codigo) > 4000:
        raise ValueError("O código deve ter entre 1 e 4000 caracteres.")
    try:
        arvore = ast.parse(codigo, mode="exec")
    except SyntaxError as exc:
        raise ValueError(f"Erro de sintaxe na linha {exc.lineno}: {exc.msg}") from exc
    permitidos = {"rectangle", "rounded_rectangle", "ellipse", "line", "text", "avatar", "xp_barra"}
    if not arvore.body or len(arvore.body) > 80:
        raise ValueError("Use de 1 a 80 chamadas de desenho.")
    def validar_expr(no):
        if isinstance(no, ast.Constant):
            if isinstance(no.value, (str, int, float, bool, type(None))):
                return
        elif isinstance(no, (ast.Tuple, ast.List)):
            for el in no.elts: validar_expr(el)
            return
        elif isinstance(no, ast.Attribute) and isinstance(no.value, ast.Name) and no.value.id == "ctx":
            if no.attr not in {"nome", "titulo", "bio", "xp", "rank", "aura", "rodape", "cor", "cor_hex"}:
                raise ValueError("Acesso contextual não permitido.")
            return
        raise ValueError("Use apenas textos, números, listas/tuplas e campos ctx.nome, ctx.titulo, ctx.bio, ctx.xp, ctx.rank, ctx.aura, ctx.rodape, ctx.cor ou ctx.cor_hex.")
    for stmt in arvore.body:
        if not isinstance(stmt, ast.Expr) or not isinstance(stmt.value, ast.Call):
            raise ValueError("O código aceita somente chamadas diretas de desenho, sem imports, variáveis, loops ou funções.")
        call = stmt.value
        if not isinstance(call.func, ast.Attribute) or not isinstance(call.func.value, ast.Name) or call.func.value.id != "ctx" or call.func.attr not in permitidos:
            raise ValueError("Use somente ctx.rectangle, ctx.rounded_rectangle, ctx.ellipse, ctx.line, ctx.text, ctx.avatar e ctx.xp_barra.")
        for arg in call.args: validar_expr(arg)
        for kw in call.keywords:
            if kw.arg is None: raise ValueError("Argumentos expandidos não são permitidos.")
            validar_expr(kw.value)
    return codigo


def executar_codigo_layout(codigo, draw, **dados):
    codigo = validar_codigo_layout(codigo)
    arvore = ast.parse(codigo, mode="exec")
    ctx = _CanvasLayoutSeguro(draw, **dados)
    def valor(no):
        if isinstance(no, ast.Constant): return no.value
        if isinstance(no, ast.Tuple): return tuple(valor(x) for x in no.elts)
        if isinstance(no, ast.List): return [valor(x) for x in no.elts]
        if isinstance(no, ast.Attribute): return getattr(ctx, no.attr)
        raise ValueError("Expressão não permitida.")
    for stmt in arvore.body:
        call = stmt.value
        metodo = getattr(ctx, call.func.attr)
        args = [valor(x) for x in call.args]
        kwargs = {kw.arg: valor(kw.value) for kw in call.keywords}
        metodo(*args, **kwargs)
    return ctx


def salvar_layout_modelo(nome: str, descricao: str, codigo_fonte: str, raridade: str = "raro") -> str:
    chave = _chave_layout(nome)
    if not chave or chave == LAYOUT_PADRAO_CHAVE:
        raise ValueError("Escolha um nome válido diferente de 'padrao'.")
    codigo = validar_codigo_layout(codigo_fonte)
    os.makedirs(PASTA_MODELOS, exist_ok=True)
    caminho = os.path.join(PASTA_MODELOS, f"{chave}.py")
    dados = {
        "nome": str(nome).strip()[:60] or chave,
        "descricao": str(descricao or "Layout personalizado em Python").strip()[:180],
        "raridade": normalizar_raridade(raridade, "raro"),
        "codigo_fonte": codigo,
    }
    with open(caminho, "w", encoding="utf-8") as arquivo:
        arquivo.write(codigo)
    meta = _metadados_layouts_json()
    meta[chave] = {"nome": dados["nome"], "descricao": dados["descricao"], "raridade": dados["raridade"]}
    salvar_json(ARQUIVO_DADOS, dados_bot)
    return chave
def listar_layouts() -> dict[str, dict]:
    os.makedirs(PASTA_MODELOS, exist_ok=True)
    meta = _metadados_layouts_json()
    resultado: dict[str, dict] = {}
    try:
        arquivos = sorted(os.listdir(PASTA_MODELOS))
    except OSError:
        arquivos = []
    for arq in arquivos:
        raiz, ext = os.path.splitext(arq)
        ext_low = ext.lower()
        if ext_low not in (".json", ".png", ".py"):
            continue
        caminho = os.path.join(PASTA_MODELOS, arq)
        if not os.path.isfile(caminho):
            continue
        chave = _chave_layout(raiz)
        if not chave or chave == LAYOUT_PADRAO_CHAVE:
            continue
        info_salva = meta.get(chave, {}) if isinstance(meta.get(chave), dict) else {}
        if ext_low == ".py":
            try:
                with open(caminho, "r", encoding="utf-8") as arquivo:
                    codigo_fonte = validar_codigo_layout(arquivo.read())
            except Exception:
                continue
            resultado[chave] = {
                "id": chave,
                "nome": str(info_salva.get("nome") or raiz).strip()[:60],
                "descricao": str(info_salva.get("descricao") or "Layout personalizado em Python").strip()[:180],
                "raridade": normalizar_raridade(info_salva.get("raridade", "raro"), "raro"),
                "evento_id": str(info_salva.get("evento_id", "")),
                "codigo_fonte": codigo_fonte,
                "posicoes": dict(LAYOUT_PADRAO),
                "arquivo": caminho,
            }
        elif ext_low == ".json":
            dados_arq = carregar_json(caminho, {})
            if not isinstance(dados_arq, dict):
                dados_arq = {}
            posicoes = dados_arq.get("posicoes") if isinstance(dados_arq.get("posicoes"), dict) else LAYOUT_PADRAO
            resultado[chave] = {
                "id": chave,
                "nome": str(dados_arq.get("nome") or info_salva.get("nome") or raiz).strip()[:60],
                "descricao": str(dados_arq.get("descricao") or info_salva.get("descricao") or "Modelo de organização do perfil").strip()[:180],
                "raridade": normalizar_raridade(dados_arq.get("raridade") or info_salva.get("raridade", "raro"), "raro"),
                "evento_id": str(dados_arq.get("evento_id") or info_salva.get("evento_id", "")),
                "posicoes": posicoes,
                "arquivo": caminho,
            }
        elif ext_low == ".png" and chave not in resultado:
            resultado[chave] = {
                "id": chave,
                "nome": str(info_salva.get("nome") or raiz).strip()[:60],
                "descricao": str(info_salva.get("descricao") or "Layout em imagem PNG").strip()[:180],
                "raridade": normalizar_raridade(info_salva.get("raridade", "raro"), "raro"),
                "evento_id": str(info_salva.get("evento_id", "")),
                "posicoes": dict(LAYOUT_PADRAO),
                "arquivo": caminho,
            }
    return resultado
def obter_layout(chave: Optional[str]) -> dict:
    if not chave or str(chave).strip().lower() == LAYOUT_PADRAO_CHAVE:
        return {
            "id": LAYOUT_PADRAO_CHAVE,
            "nome": "Padrão",
            "descricao": "Estrutura padrão do perfil",
            "raridade": "comum",
            "posicoes": dict(LAYOUT_PADRAO),
            "arquivo": None,
        }
    chave_limpa = _chave_layout(chave)
    return listar_layouts().get(
        chave_limpa,
        {
            "id": LAYOUT_PADRAO_CHAVE,
            "nome": "Padrão",
            "descricao": "Estrutura padrão do perfil",
            "raridade": "comum",
            "posicoes": dict(LAYOUT_PADRAO),
            "arquivo": None,
        },
    )
def salvar_layout_png_bytes(
    nome: str,
    img_bytes: bytes,
    descricao: str = "Layout em imagem PNG",
    raridade: str = "raro",
    editar_chave_antiga: Optional[str] = None,
) -> tuple[str, str]:
    png_bytes = converter_para_png_bytes(img_bytes)
    if not png_bytes:
        raise ValueError("A imagem enviada não é válida ou não pôde ser convertida para PNG.")
    chave_nova = _chave_layout(nome)
    if not chave_nova or chave_nova == LAYOUT_PADRAO_CHAVE:
        raise ValueError("Escolha um nome válido diferente de 'padrao'.")
    os.makedirs(PASTA_MODELOS, exist_ok=True)
    meta = _metadados_layouts_json()
    if editar_chave_antiga:
        antiga_limpa = _chave_layout(editar_chave_antiga)
        if antiga_limpa and antiga_limpa != chave_nova:
            caminho_antigo = os.path.join(PASTA_MODELOS, f"{antiga_limpa}.png")
            if os.path.isfile(caminho_antigo):
                try:
                    os.remove(caminho_antigo)
                except OSError:
                    pass
            meta.pop(antiga_limpa, None)
            precos_layout = dados_bot.setdefault("shop_prices", {}).setdefault("layouts", {})
            if antiga_limpa in precos_layout and chave_nova not in precos_layout:
                precos_layout[chave_nova] = precos_layout.pop(antiga_limpa)
    caminho_final = os.path.join(PASTA_MODELOS, f"{chave_nova}.png")
    with Image.open(io.BytesIO(png_bytes)) as im:
        im.load()
        im.convert("RGBA").save(caminho_final, format="PNG", optimize=False)
    meta[chave_nova] = {
        "nome": str(nome).strip()[:60] or chave_nova,
        "descricao": str(descricao or "Layout em imagem PNG").strip()[:180],
        "raridade": normalizar_raridade(raridade, "raro"),
    }
    salvar_json(ARQUIVO_DADOS, dados_bot)
    return chave_nova, caminho_final
def obter_preco_layout_loja(chave: str) -> int:
    precos = dados_bot.setdefault("shop_prices", {}).setdefault("layouts", {})
    chave_limpa = _chave_layout(chave)
    if chave_limpa in precos:
        return max(0, int(precos[chave_limpa]))
    info = listar_layouts().get(chave_limpa, {})
    return preco_padrao_raridade(info.get("raridade", "raro"))
def get_profile_user(user_id: int) -> dict:
    return dados_bot["profiles"].setdefault(
        str(user_id),
        {
            "cor": "#7C3AED",
            "tema": "aurora",
            "titulo": "Explorador do Servidor",
            "titulo_icone": "",
            "bio": "Sem bio definida ainda. Use /perfil-editar para personalizar!",
            "layout": "padrao",
        },
    )
def get_inv_user(user_id: int) -> dict:
    inv = dados_bot.setdefault("inventories", {}).setdefault(
        str(user_id), {"titulos": [], "backgrounds": [], "temas": []}
    )
    inv.setdefault("titulos", [])
    inv.setdefault("backgrounds", [])
    inv.setdefault("temas", [])
    inv.setdefault("layouts", [])
    return inv
def obter_preco_titulo_loja(chave_titulo: str) -> int:
    precos = dados_bot.setdefault("shop_prices", {}).setdefault("titulos", {})
    chave = (chave_titulo or "").strip().lower()
    if chave in precos:
        return max(0, int(precos[chave]))
    info = obter_titulo_catalogo(chave) or {}
    return preco_padrao_raridade(info.get("raridade", "comum"))
def obter_preco_background_loja(nome_bg: str) -> int:
    precos = dados_bot.setdefault("shop_prices", {}).setdefault("backgrounds", {})
    chave = _normalizar_nome_background(nome_bg).lower()
    if chave in precos:
        return max(0, int(precos[chave]))
    return preco_padrao_raridade(obter_raridade_background(chave))
def clampar_preco_raridade(preco: int) -> int:
    return max(0, int(preco))
def obter_preco_tema_loja(chave_tema: str) -> int:
    precos = dados_bot.setdefault("shop_prices", {}).setdefault("temas", {})
    chave = (chave_tema or "").strip().lower()
    if chave in precos:
        return clampar_preco_raridade(int(precos[chave]))
    info = obter_tema_info(chave)
    return preco_padrao_raridade(info.get("raridade", "raro"))
def definir_preco_loja(tipo: str, item_id: str, preco: int) -> str:
    shop = dados_bot.setdefault("shop_prices", {"titulos": {}, "temas": {}, "backgrounds": {}, "layouts": {}})
    if tipo == "titulo":
        chave = (item_id or "").strip().lower()
        shop.setdefault("titulos", {})[chave] = max(0, int(preco))
    elif tipo == "tema":
        chave = (item_id or "").strip().lower()
        if chave not in obter_catalogo_temas():
            raise ValueError("Tema não encontrado no catálogo.")
        shop.setdefault("temas", {})[chave] = max(0, int(preco))
    elif tipo == "layout":
        chave = _chave_layout(item_id)
        if chave not in listar_layouts():
            raise ValueError("Layout não encontrado na pasta modelos.")
        shop.setdefault("layouts", {})[chave] = max(0, int(preco))
    else:
        chave = _normalizar_nome_background(item_id).lower()
        shop.setdefault("backgrounds", {})[chave] = max(0, int(preco))
    salvar_json(ARQUIVO_DADOS, dados_bot)
    return chave

# ---------------------------------------------------------------------------
# Eventos associados a cosméticos e rotação de lojas (6 horas)
# ---------------------------------------------------------------------------
LOJA_INTERVALO_SEGUNDOS = 6 * 60 * 60
LOJA_CHANCES_RARIDADE = {
    "comum": 40, "incomum": 25, "raro": 15,
    "epico": 10, "lendario": 8, "mistico": 3,
}
LOJA_QUANTIDADE_ITENS = 8

def obter_eventos_registrados() -> dict:
    """Une eventos globais programados e categorias/eventos cadastrados pelo dono."""
    eventos = {}
    for arquivo, chave_raiz in (("eventos_data.json", "eventos"),
                                ("conquistas_data.json", "eventos")):
        try:
            with open(arquivo, "r", encoding="utf-8") as f:
                dados = json.load(f)
            bloco = dados.get(chave_raiz, {})
            if isinstance(bloco, dict):
                for chave, info in bloco.items():
                    if isinstance(info, dict):
                        chave_norm = str(chave).lower()
                        # Metadados do calendário (datas/estado) prevalecem;
                        # categorias do catálogo apenas complementam o registro.
                        eventos[chave_norm] = {**info, **eventos.get(chave_norm, {})}
        except (OSError, json.JSONDecodeError, AttributeError):
            continue
    return eventos

def evento_esta_ativo(evento_id: str, agora=None) -> bool:
    if not evento_id:
        return False
    ev = obter_eventos_registrados().get(str(evento_id).lower())
    if not ev:
        return False
    estado = str(ev.get("estado", "")).lower()
    if estado in ("inativo", "desativado", "cancelado"):
        return False
    # Eventos com datas MM-DD são recorrentes; as datas prevalecem sobre
    # o estado persistido de uma edição anterior do calendário.
    inicio, fim = str(ev.get("inicio", "")), str(ev.get("fim", ""))
    if re.fullmatch(r"\d{2}-\d{2}", inicio) and re.fullmatch(r"\d{2}-\d{2}", fim):
        hoje = (agora or datetime.datetime.now(ZoneInfo("America/Sao_Paulo"))).strftime("%m-%d")
        return (inicio <= hoje <= fim) if inicio <= fim else (hoje >= inicio or hoje <= fim)
    # Categorias manuais sem datas são consideradas ativas até serem encerradas.
    return estado not in ("programado", "agendado", "encerrado", "finalizado")

def tempo_ate_reset_loja() -> str:
    agora = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    restante = LOJA_INTERVALO_SEGUNDOS - (agora % LOJA_INTERVALO_SEGUNDOS)
    horas, resto = divmod(restante, 3600)
    minutos = resto // 60
    return f"{horas:02d}h{minutos:02d}min"

def _evento_item(item: dict) -> str:
    eid = str(item.get("evento_id") or "").strip().lower()
    if not eid and item.get("tipo") == "background":
        eid = str(dados_bot.get("backgrounds_eventos", {}).get(item.get("id", ""), "")).strip().lower()
    return eid

def _obter_rotacao_loja(categoria: str, itens: list[dict]) -> list[dict]:
    """Gera uma rotação persistente por categoria, trocada em blocos de seis horas."""
    agora = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    ciclo = agora // LOJA_INTERVALO_SEGUNDOS
    rotacoes = dados_bot.setdefault("shop_rotation", {})
    chave_rot = "eventos" if categoria == "eventos" else "normal"
    salvo = rotacoes.get(chave_rot, {})
    if salvo.get("ciclo") == ciclo:
        ids = set(str(x) for x in salvo.get("itens", []))
        atuais = [x for x in itens if f"{x['tipo']}:{x['id']}" in ids]
        if atuais:
            return atuais
    if not itens:
        rotacoes[chave_rot] = {"ciclo": ciclo, "itens": []}
        salvar_json(ARQUIVO_DADOS, dados_bot)
        return []
    candidatos = list(itens)
    escolhidos = []
    # Primeiro sorteia a raridade pela porcentagem definida; depois escolhe
    # um item aleatório daquela raridade. A quantidade de itens cadastrados
    # em cada raridade não altera a chance-base da raridade aparecer.
    while candidatos and len(escolhidos) < min(LOJA_QUANTIDADE_ITENS, len(itens)):
        grupos = {}
        for item in candidatos:
            raridade = normalizar_raridade(item.get("raridade"))
            grupos.setdefault(raridade, []).append(item)
        raridades_disponiveis = list(grupos)
        pesos = [
            (1 if categoria == "eventos" and rar == "especial"
             else LOJA_CHANCES_RARIDADE.get(rar, 0))
            for rar in raridades_disponiveis
        ]
        if not any(pesos):
            raridade_escolhida = random.choice(raridades_disponiveis)
        else:
            raridade_escolhida = random.choices(raridades_disponiveis, weights=pesos, k=1)[0]
        escolhido = random.choice(grupos[raridade_escolhida])
        escolhidos.append(escolhido)
        candidatos.remove(escolhido)
    random.shuffle(escolhidos)
    rotacoes[chave_rot] = {
        "ciclo": ciclo,
        "itens": [f"{x['tipo']}:{x['id']}" for x in escolhidos],
        "atualizado_em": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    salvar_json(ARQUIVO_DADOS, dados_bot)
    return escolhidos

def listar_itens_loja(categoria: str = "todos", aplicar_rotacao: bool = True) -> list[dict]:
    """Retorna itens da loja para 'titulos', 'temas', 'backgrounds' ou 'todos'."""
    itens: list[dict] = []
    cat_norm = (categoria or "todos").lower()

    if cat_norm in ("todos", "eventos", "evento", "titulos", "titulo"):
        catalogo = dados_bot.get("titulos_catalogo", {})
        if isinstance(catalogo, dict):
            for chave, info in catalogo.items():
                if not isinstance(info, dict):
                    continue
                nome_tit = (info.get("nome") or chave).strip()
                icone_tit = (info.get("icone") or "").strip()
                desc_tit = (info.get("descricao") or "").strip()
                rar_chave = normalizar_raridade(info.get("raridade"), "comum")
                rar_info = obter_info_raridade(rar_chave)
                itens.append(
                    {
                        "tipo": "titulo",
                        "id": chave,
                        "evento_id": str(info.get("evento_id", "")),
                        "nome": nome_tit,
                        "exibicao": formatar_titulo_com_icone(nome_tit, icone_tit)
                        or nome_tit,
                        "icone": icone_tit,
                        "raridade": rar_chave,
                        "raridade_nome": rar_info["nome"],
                        "raridade_icone": rar_info["icone"],
                        "compravel": bool(rar_info["compravel"]),
                        "descricao": desc_tit or "Título para equipar no seu perfil",
                        "preco": obter_preco_titulo_loja(chave),
                        "caminho_bg": None,
                    }
                )

    if cat_norm in ("todos", "eventos", "evento", "temas", "tema"):
        for chave, info in obter_catalogo_temas().items():
            if not isinstance(info, dict):
                continue
            nome_tema = (info.get("nome") or chave).strip()
            cor_tema = info.get("cor_hex", "#7C3AED")
            rar_chave = normalizar_raridade(info.get("raridade"), "raro")
            rar_info = obter_info_raridade(rar_chave)
            itens.append(
                {
                    "tipo": "tema",
                    "id": chave,
                    "evento_id": str(info.get("evento_id", "")),
                    "nome": nome_tema,
                    "exibicao": f"{nome_tema} ({cor_tema})",
                    "icone": "🎨",
                    "raridade": rar_chave,
                    "raridade_nome": rar_info["nome"],
                    "raridade_icone": rar_info["icone"],
                    "compravel": bool(rar_info["compravel"]),
                    "descricao": f"Tema de perfil e rank • Cor principal: {cor_tema}",
                    "preco": obter_preco_tema_loja(chave),
                    "caminho_bg": None,
                }
            )

    if cat_norm in ("todos", "eventos", "evento", "layouts", "layout"):
        for chave, info in listar_layouts().items():
            rar_chave = normalizar_raridade(info.get("raridade", "raro"), "raro")
            rar_info = obter_info_raridade(rar_chave)
            itens.append({
                "tipo": "layout", "id": chave, "evento_id": str(info.get("evento_id", "")), "nome": info.get("nome", chave),
                "exibicao": info.get("nome", chave), "icone": "📐",
                "raridade": rar_chave, "raridade_nome": rar_info["nome"],
                "raridade_icone": rar_info["icone"], "compravel": bool(rar_info["compravel"]),
                "descricao": info.get("descricao", "Modelo de organização do perfil"),
                "preco": obter_preco_layout_loja(chave), "caminho_bg": None,
            })

    if cat_norm in ("todos", "eventos", "evento", "backgrounds", "background"):
        for caminho in listar_arquivos_background_disponiveis():
            raiz = os.path.splitext(os.path.basename(caminho))[0]
            chave_bg = raiz.lower()
            rar_chave = obter_raridade_background(raiz)
            rar_info = obter_info_raridade(rar_chave)
            itens.append(
                {
                    "tipo": "background",
                    "id": chave_bg,
                    "evento_id": str(dados_bot.get("backgrounds_eventos", {}).get(chave_bg, "")),
                    "nome": raiz,
                    "exibicao": f"{raiz}.png",
                    "icone": "🖼️",
                    "raridade": rar_chave,
                    "raridade_nome": rar_info["nome"],
                    "raridade_icone": rar_info["icone"],
                    "compravel": bool(rar_info["compravel"]),
                    "descricao": "Background PNG para perfil, rank e top",
                    "preco": obter_preco_background_loja(raiz),
                    "caminho_bg": caminho,
                }
            )

    # Separação estrita: cosméticos vinculados a eventos nunca aparecem na loja normal.
    if cat_norm in ("eventos", "evento"):
        itens = [x for x in itens if _evento_item(x) and evento_esta_ativo(_evento_item(x))]
        if aplicar_rotacao:
            itens = _obter_rotacao_loja("eventos", itens)
    else:
        itens = [x for x in itens if not _evento_item(x)]
        if aplicar_rotacao:
            itens = _obter_rotacao_loja("normal", itens)
    return itens
def limpar_emojis_para_canvas(texto: str) -> str:
    """Remove emojis e caracteres não-ASCII/especiais que causam caixas [X] em fontes padrão."""
    padrao_emoji = re.compile(
        "["
        "\U0001F1E0-\U0001F1FF"
        "\U0001F300-\U0001F5FF"
        "\U0001F600-\U0001F64F"
        "\U0001F680-\U0001F6FF"
        "\U0001F700-\U0001F77F"
        "\U0001F780-\U0001F7FF"
        "\U0001F800-\U0001F9FF"
        "\U0001FA70-\U0001FAFF"
        "\u200d"
        "\ufe0f"
        "]+",
        flags=re.UNICODE,
    )
    limpo = padrao_emoji.sub("", texto or "")
    limpo = "".join(
        ch if (ord(ch) < 0x2500 and ch not in ("\ufffd",)) else "" for ch in limpo
    )
    limpo = re.sub(r"\s{2,}", " ", limpo).strip()
    return limpo
async def enviar_modlog(guild: discord.Guild, embed: discord.Embed) -> None:
    """Envia logs de moderação respeitando os controles gerais e individuais."""
    cfg = get_server_cfg(guild.id)
    if not cfg.get("logs_enabled", cfg.get("modlog_enabled", True)):
        return
    categorias = cfg.get("logs_categories", {})
    if not categorias.get("moderacao", True):
        return
    canal_id = cfg.get("logs_channel_id", cfg.get("modlog_id"))
    if canal_id:
        canal = guild.get_channel(int(canal_id))
        if isinstance(canal, discord.TextChannel):
            try:
                await canal.send(embed=embed)
            except discord.HTTPException:
                pass
def _resolver_caminhos_fonte(
    nomes_relativos: list[str], caminhos_sistema: list[str]
) -> list[str]:
    pasta_script = _obter_pasta_base()
    locais = []
    for nome in nomes_relativos:
        locais.append(os.path.join(pasta_script, nome))
        locais.append(nome)
    return locais + caminhos_sistema
def carregar_fonte(tamanho: int) -> ImageFont.ImageFont:
    caminhos = _resolver_caminhos_fonte(
        ["fonte-bold.ttf", "fonte.ttf", "Roboto-Bold.ttf", "arialbd.ttf"],
        [
            "/system/fonts/Roboto-Bold.ttf",
            "/system/fonts/RobotoStatic-Bold.ttf",
            "/system/fonts/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
        ],
    )
    for caminho in caminhos:
        if os.path.exists(caminho):
            try:
                return ImageFont.truetype(caminho, tamanho)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=tamanho)
    except TypeError:
        return ImageFont.load_default()
def carregar_fonte_regular(tamanho: int) -> ImageFont.ImageFont:
    caminhos = _resolver_caminhos_fonte(
        ["fonte-regular.ttf", "fonte.ttf", "Roboto-Regular.ttf", "arial.ttf"],
        [
            "/system/fonts/Roboto-Regular.ttf",
            "/system/fonts/RobotoStatic-Regular.ttf",
            "/system/fonts/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
        ],
    )
    for caminho in caminhos:
        if os.path.exists(caminho):
            try:
                return ImageFont.truetype(caminho, tamanho)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=tamanho)
    except TypeError:
        return ImageFont.load_default()
async def obter_avatar_bytes(membro: discord.Member, size: int = 256) -> Optional[bytes]:
    try:
        avatar_asset = membro.display_avatar.with_size(size)
        return await avatar_asset.read()
    except Exception:
        try:
            with urllib.request.urlopen(membro.display_avatar.url, timeout=6) as resp:
                return resp.read()
        except Exception:
            return None
def _carregar_imagem_redimensionada(
    caminho: Optional[str], largura: int, altura: int, modo: str = "RGBA"
) -> Optional[Image.Image]:
    if not caminho or not os.path.exists(caminho):
        return None
    if os.path.splitext(caminho)[1].lower() not in EXTENSOES_IMAGEM:
        return None
    try:
        with Image.open(caminho) as raw:
            raw.load()
            convertida = raw.convert("RGBA")
            src_w, src_h = convertida.size
            if src_w > 0 and src_h > 0:
                escala_alvo = largura / altura
                escala_src = src_w / src_h
                if escala_src > escala_alvo:
                    novo_w = int(src_h * escala_alvo)
                    left = (src_w - novo_w) // 2
                    convertida = convertida.crop((left, 0, left + novo_w, src_h))
                elif escala_src < escala_alvo:
                    novo_h = int(src_w / escala_alvo)
                    top = (src_h - novo_h) // 2
                    convertida = convertida.crop((0, top, src_w, top + novo_h))
            redim = convertida.resize((largura, altura), Image.Resampling.LANCZOS)
            return redim.convert(modo) if modo != "RGBA" else redim
    except Exception as e:
        print(f"[BG] Erro ao carregar imagem PNG '{caminho}': {e}")
        return None
def _camada_base_ou_preto(
    caminho_bg: Optional[str], largura: int, altura: int
) -> tuple[Image.Image, bool]:
    """Usa o Background como base RGBA; se não existir, retorna fundo preto puro."""
    img_bg = _carregar_imagem_redimensionada(caminho_bg, largura, altura, "RGBA")
    if img_bg is not None:
        return img_bg.copy(), True
    return Image.new("RGBA", (largura, altura), (0, 0, 0, 255)), False
def _camada_avatar_circular(
    largura: int,
    altura: int,
    avatar_bytes: Optional[bytes],
    x: int,
    y: int,
    diametro: int,
    borda_cor: tuple[int, int, int],
    borda_largura: int = 5,
) -> Image.Image:
    """Retorna camada RGBA transparente contendo o avatar circular e sua borda."""
    camada = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    draw = ImageDraw.Draw(camada)
    if avatar_bytes:
        try:
            av = (
                Image.open(io.BytesIO(avatar_bytes))
                .convert("RGBA")
                .resize((diametro, diametro), Image.Resampling.LANCZOS)
            )
            fundo_solido = Image.new("RGBA", (diametro, diametro), (18, 22, 34, 255))
            av_composto = Image.alpha_composite(fundo_solido, av)
            mask = Image.new("L", (diametro, diametro), 0)
            ImageDraw.Draw(mask).ellipse([(0, 0), (diametro, diametro)], fill=255)
            camada.paste(av_composto, (x, y), mask)
            draw.ellipse(
                [
                    (x - borda_largura // 2, y - borda_largura // 2),
                    (
                        x + diametro + borda_largura // 2,
                        y + diametro + borda_largura // 2,
                    ),
                ],
                outline=(*borda_cor, 255),
                width=borda_largura,
            )
            return camada
        except Exception:
            pass

    draw.ellipse([(x, y), (x + diametro, y + diametro)], fill=(*borda_cor, 255))
    return camada
def _camada_estrutura_perfil(
    w: int,
    h: int,
    cor: tuple[int, int, int],
    tem_bg: bool,
) -> Image.Image:
    """Estrutura discreta: mantém o background em destaque como no novo padrão."""
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(camada)

    # Leve véu para melhorar a leitura sem esconder a arte de fundo.
    alpha = 18 if tem_bg else 225
    draw.rectangle([(0, 0), (w, h)], fill=(5, 7, 13, alpha))

    # Filete superior e detalhe lateral usam a cor do tema equipado.
    draw.rectangle([(0, 0), (w, 8)], fill=(*cor, 235))
    draw.rectangle([(0, h - 8), (w, h)], fill=(0, 0, 0, 105))
    return camada


def _camada_textos_perfil(
    w: int,
    h: int,
    membro: discord.Member,
    posicao: int,
    nivel: int,
    xp_atual: int,
    xp_meta: int,
    aura_coins: int,
    perfil: dict,
    cor: tuple[int, int, int],
    bg_status: str,
    layout: Optional[dict] = None,
) -> Image.Image:
    """Textos e indicadores do novo cartão de perfil."""
    camada = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(camada)

    pos = (layout or LAYOUT_PADRAO).get("posicoes", layout or LAYOUT_PADRAO)

    def xy(chave, padrao):
        item = pos.get(chave, {}) if isinstance(pos, dict) else {}
        return int(item.get("x", padrao[0])), int(item.get("y", padrao[1]))

    tx, nome_y = xy("nome", (472, 104))
    largura_nome = max(200, 1020 if tx < 1400 else w - tx - 40)
    nome_limpo = limpar_emojis_para_canvas(membro.display_name) or membro.name
    f_nome, nome_exib = ajustar_fonte_para_largura(
        draw, nome_limpo[:36], 66, largura_nome, negrito=True
    )
    draw.text((tx, nome_y), nome_exib, font=f_nome, fill=(255, 255, 255, 255),
              stroke_width=1, stroke_fill=(0, 0, 0, 150))

    titulo_limpo = (
        limpar_emojis_para_canvas(perfil.get("titulo", "Explorador do Servidor"))
        or "Explorador do Servidor"
    )
    titulo_x, titulo_y = xy("titulo", (tx, 190))
    f_titulo, titulo_exib = ajustar_fonte_para_largura(
        draw, f"* {titulo_limpo[:48]}", 36, max(250, largura_nome), negrito=True
    )
    draw.text((titulo_x, titulo_y), titulo_exib, font=f_titulo,
              fill=(*cor, 255), stroke_width=1, stroke_fill=(0, 0, 0, 130))

    bio_limpa = limpar_emojis_para_canvas(perfil.get("bio", ""))
    bio_x, bio_y = xy("bio", (tx, 246))
    f_bio, bio_exib = ajustar_fonte_para_largura(
        draw, bio_limpa[:80], 32, max(250, largura_nome), negrito=False
    )
    draw.text((bio_x, bio_y), bio_exib, font=f_bio,
              fill=(238, 240, 246, 255), stroke_width=1,
              stroke_fill=(0, 0, 0, 155))

    xp_pos = pos.get("xp", {}) if isinstance(pos, dict) else {}
    bx, by = xy("xp", (472, 312))
    bw = max(120, int(xp_pos.get("largura", 960)))
    bh = max(16, int(xp_pos.get("altura", 48)))
    draw.rounded_rectangle(
        [(bx, by), (bx + bw, by + bh)], radius=bh // 2,
        fill=(25, 34, 52, 235), outline=(0, 0, 0, 100), width=2
    )
    progresso = max(0.0, min(1.0, xp_atual / max(1, xp_meta)))
    if progresso > 0:
        larg_barra = max(bh, int(bw * progresso))
        draw.rounded_rectangle(
            [(bx, by), (bx + min(bw, larg_barra), by + bh)],
            radius=bh // 2, fill=(*cor, 250)
        )

    f_xp = carregar_fonte_regular(30)
    draw.text(
        (bx, by + bh + 12),
        f"Nível {nivel}  |  XP: {xp_atual}/{xp_meta} ({int(progresso * 100)}%)",
        font=f_xp, fill=(245, 245, 248, 255),
        stroke_width=1, stroke_fill=(0, 0, 0, 170)
    )

    rx, rank_y = xy("rank", (1540, 120))
    f_rank = carregar_fonte(48)
    draw.text((rx, rank_y), f"RANK #{posicao}", font=f_rank,
              fill=(255, 255, 255, 255), stroke_width=2,
              stroke_fill=(0, 0, 0, 175))

    aura_x, aura_y = xy("aura", (1504, 290))
    f_label = carregar_fonte(36)
    f_aura = carregar_fonte(50)
    draw.text((aura_x, aura_y), "AURA COIN", font=f_label,
              fill=(245, 245, 245, 255), stroke_width=1,
              stroke_fill=(0, 0, 0, 170))
    aura_fmt = f"{aura_coins:,}".replace(",", ".")
    f_aura, aura_exib = ajustar_fonte_para_largura(
        draw, f"{aura_fmt} AC", 50, max(180, w - aura_x - 24), negrito=True
    )
    draw.text((aura_x, aura_y + 54), aura_exib, font=f_aura,
              fill=(250, 204, 21, 255), stroke_width=1,
              stroke_fill=(0, 0, 0, 170))

    tema_info = obter_tema_info(perfil.get("tema", "aurora"))
    layout_nome = (layout or {}).get("nome", "Padrão")
    rodape_x, rodape_y = xy("rodape", (tx, 560))
    rodape = f"Tema: {tema_info.get('nome', 'Aurora')}  |  Layout: {layout_nome}"
    f_rodape, rodape_exib = ajustar_fonte_para_largura(
        draw, rodape, 28, max(250, w - rodape_x - 35), negrito=False
    )
    draw.text((rodape_x, rodape_y), rodape_exib, font=f_rodape,
              fill=(238, 240, 246, 255), stroke_width=1,
              stroke_fill=(0, 0, 0, 175))
    return camada


def gerar_imagem_perfil_hd(
    membro: discord.Member,
    posicao: int,
    nivel: int,
    xp_atual: int,
    xp_meta: int,
    aura_coins: int,
    perfil: dict,
    avatar_bytes: Optional[bytes] = None,
) -> io.BytesIO:
    """Gera cartão de perfil (1840x640) montando camadas sobre o Background (ou preto se não houver)."""
    w, h = 1840, 640
    tema_info = obter_tema_info(perfil.get("tema", "aurora"))
    cor = parse_hex_color(tema_info.get("cor_hex", "#7C3AED"))

    nome_bg_user = obter_nome_background_usuario(membro.id)
    caminho_bg_user = resolver_background_usuario(membro.id)
    base, tem_bg = _camada_base_ou_preto(caminho_bg_user, w, h)

    if tem_bg:
        nome_exib = (
            limpar_emojis_para_canvas(
                nome_bg_user or os.path.basename(caminho_bg_user or "")
            )
            or "Personalizado"
        )
        bg_status = f"Background: {nome_exib}.png"
    else:
        bg_status = f"Preto ({tema_info.get('nome', 'Aurora')})"

    layout_user = obter_layout(perfil.get("layout", "padrao"))
    if layout_user.get("codigo_fonte"):
        camada_custom = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw_custom = ImageDraw.Draw(camada_custom)
        try:
            executar_codigo_layout(
                layout_user["codigo_fonte"], draw_custom,
                membro=membro, perfil=perfil, posicao=posicao, nivel=nivel,
                xp_atual=xp_atual, xp_meta=xp_meta, aura=aura_coins,
                avatar_bytes=avatar_bytes, cor=cor,
            )
        except Exception as erro:
            print(f"[LAYOUT] Falha ao renderizar {layout_user.get('id')}: {erro!r}")
            camada_custom = _camada_estrutura_perfil(w, h, cor, tem_bg)
        final = Image.alpha_composite(base, camada_custom)
        out = io.BytesIO()
        final.convert("RGB").save(out, format="PNG", optimize=False)
        out.seek(0)
        return out

    cam_estrutura = _camada_estrutura_perfil(w, h, cor, tem_bg)
    pos_layout = layout_user.get("posicoes", layout_user)
    av = pos_layout.get("avatar", {}) if isinstance(pos_layout, dict) else {}
    cam_avatar = _camada_avatar_circular(
        w, h, avatar_bytes, x=int(av.get("x", 64)), y=int(av.get("y", 96)),
        diametro=max(80, min(500, int(av.get("diametro", 336)))), borda_cor=cor, borda_largura=8
    )
    cam_textos = _camada_textos_perfil(
        w,
        h,
        membro=membro,
        posicao=posicao,
        nivel=nivel,
        xp_atual=xp_atual,
        xp_meta=xp_meta,
        aura_coins=aura_coins,
        perfil=perfil,
        cor=cor,
        bg_status=bg_status,
        layout=layout_user,
    )

    final = base
    for camada in (cam_estrutura, cam_avatar, cam_textos):
        final = Image.alpha_composite(final, camada)

    out_rgb = final.convert("RGB")
    buf = io.BytesIO()
    out_rgb.save(buf, format="PNG", optimize=False)
    buf.seek(0)
    return buf
def ajustar_fonte_para_largura(
    draw: ImageDraw.ImageDraw,
    texto: str,
    tamanho_max: int,
    largura_max: int,
    negrito: bool = True,
) -> tuple[ImageFont.ImageFont, str]:
    tamanho = tamanho_max
    texto_atual = texto
    while tamanho >= 20:
        fonte = carregar_fonte(tamanho) if negrito else carregar_fonte_regular(tamanho)
        bbox = draw.textbbox((0, 0), texto_atual, font=fonte)
        if (bbox[2] - bbox[0]) <= largura_max:
            return fonte, texto_atual
        tamanho -= 2

    fonte = carregar_fonte(20) if negrito else carregar_fonte_regular(20)
    while len(texto_atual) > 3:
        texto_atual = texto_atual[:-1]
        bbox = draw.textbbox((0, 0), texto_atual + "...", font=fonte)
        if (bbox[2] - bbox[0]) <= largura_max:
            return fonte, texto_atual + "..."
    return fonte, texto_atual
def obter_paleta_faixa_perfil(
    perfil: dict, pos: int
) -> tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]:
    tema_info = obter_tema_info(perfil.get("tema", "aurora"))
    cor_hex = parse_hex_color(tema_info.get("cor_hex", "#7C3AED"))

    esq_raw = tema_info.get("base_esq", (22, 30, 52))
    dir_raw = tema_info.get("base_dir", (16, 20, 30))
    base_esq = (
        int(esq_raw[0]) if len(esq_raw) > 0 else 22,
        int(esq_raw[1]) if len(esq_raw) > 1 else 30,
        int(esq_raw[2]) if len(esq_raw) > 2 else 52,
    )
    base_dir = (
        int(dir_raw[0]) if len(dir_raw) > 0 else 16,
        int(dir_raw[1]) if len(dir_raw) > 1 else 20,
        int(dir_raw[2]) if len(dir_raw) > 2 else 30,
    )

    r_esq = min(255, int(base_esq[0] * 0.65 + cor_hex[0] * 0.35))
    g_esq = min(255, int(base_esq[1] * 0.65 + cor_hex[1] * 0.35))
    b_esq = min(255, int(base_esq[2] * 0.65 + cor_hex[2] * 0.35))

    r_dir = min(255, int(base_dir[0] * 0.85 + cor_hex[0] * 0.15))
    g_dir = min(255, int(base_dir[1] * 0.85 + cor_hex[1] * 0.15))
    b_dir = min(255, int(base_dir[2] * 0.85 + cor_hex[2] * 0.15))

    return cor_hex, (r_esq, g_esq, b_esq), (r_dir, g_dir, b_dir)
def _camada_painel_faixa_top(
    largura: int,
    faixa_h: int,
    cor_perfil: tuple[int, int, int],
    tem_bg: bool,
) -> Image.Image:
    camada = Image.new("RGBA", (largura, faixa_h), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(camada)
    alpha_veil = 105 if tem_bg else 205
    f_draw.rectangle([(0, 0), (largura, faixa_h)], fill=(12, 16, 26, alpha_veil))
    f_draw.rectangle([(0, 0), (10, faixa_h)], fill=(*cor_perfil, 255))
    f_draw.line(
        [(0, faixa_h - 1), (largura, faixa_h - 1)],
        fill=(255, 255, 255, 28),
        width=2,
    )
    return camada
def _camada_textos_faixa_top(
    largura: int,
    faixa_h: int,
    pos: int,
    item: dict,
    perfil: dict,
    tx: int,
    largura_texto_faixa: int,
) -> Image.Image:
    camada = Image.new("RGBA", (largura, faixa_h), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(camada)
    f_info = carregar_fonte_regular(34)

    nome_limpo = limpar_emojis_para_canvas(item["nome"]) or f"Membro {pos}"
    titulo_limpo = limpar_emojis_para_canvas(perfil.get("titulo") or "")
    cabecalho_linha = (
        f"#{pos} {nome_limpo}  // {titulo_limpo}".strip()
        if titulo_limpo
        else f"#{pos} {nome_limpo}"
    )

    f_cab, cab_ajustado = ajustar_fonte_para_largura(
        tdraw,
        cabecalho_linha,
        tamanho_max=64,
        largura_max=largura_texto_faixa,
        negrito=True,
    )

    sombra = (0, 0, 0, 220)
    branco = (255, 255, 255, 255)
    suave = (232, 238, 246, 255)

    bbox_c = tdraw.textbbox((0, 0), cab_ajustado, font=f_cab)
    y_cab = 14 - bbox_c[1]
    tdraw.text((tx + 3, y_cab + 2), cab_ajustado, font=f_cab, fill=sombra)
    tdraw.text((tx, y_cab), cab_ajustado, font=f_cab, fill=branco)

    y_meio = y_cab + (bbox_c[3] - bbox_c[1]) + 14
    linha_id = limpar_emojis_para_canvas(item.get("linha_meio") or "")
    tdraw.text((tx + 2, y_meio + 2), linha_id[:64], font=f_info, fill=sombra)
    tdraw.text((tx, y_meio), linha_id[:64], font=f_info, fill=suave)

    y_baixo = y_meio + 44
    linha_pts = limpar_emojis_para_canvas(item.get("linha_baixo") or "")
    tdraw.text((tx + 2, y_baixo + 2), linha_pts[:64], font=f_info, fill=sombra)
    tdraw.text((tx, y_baixo), linha_pts[:64], font=f_info, fill=branco)
    return camada
def gerar_imagem_top5_loritta(
    titulo_topo: str,
    subtitulo_topo: str,
    linhas_top5: list[dict],
    posicoes_iniciais: Optional[list[int]] = None,
) -> io.BytesIO:
    largura, altura = 1600, 1220
    header_h = 136
    faixa_h = (altura - header_h) // 5

    fundo = Image.new("RGB", (largura, altura), (0, 0, 0))
    draw = ImageDraw.Draw(fundo)

    draw.rectangle([(0, 0), (largura, header_h)], fill=(20, 23, 31))
    draw.line(
        [(0, header_h - 2), (largura, header_h - 2)], fill=(52, 58, 72), width=2
    )

    header_limpo = limpar_emojis_para_canvas(titulo_topo) or "RANKING"
    f_header, texto_header = ajustar_fonte_para_largura(
        draw,
        header_limpo,
        tamanho_max=84,
        largura_max=largura - 140,
        negrito=True,
    )
    bbox_h = draw.textbbox((0, 0), texto_header, font=f_header)
    w_h = bbox_h[2] - bbox_h[0]
    h_h = bbox_h[3] - bbox_h[1]
    draw.text(
        ((largura - w_h) // 2, (header_h - h_h) // 2 - bbox_h[1]),
        texto_header,
        font=f_header,
        fill=(255, 255, 255),
    )

    f_vazio = carregar_fonte_regular(38)

    for idx in range(5):
        cy = header_h + idx * faixa_h
        pos = (
            posicoes_iniciais[idx]
            if (posicoes_iniciais and idx < len(posicoes_iniciais))
            else (idx + 1)
        )

        if idx < len(linhas_top5):
            item = linhas_top5[idx]
            perfil = item.get("perfil") or {}
            cor_perfil, _c_esq, _c_dir = obter_paleta_faixa_perfil(perfil, pos)

            uid_raw = item.get("user_id")
            caminho_bg_item = (
                resolver_background_usuario(int(uid_raw))
                if uid_raw is not None and str(uid_raw).isdigit()
                else None
            )

            base_faixa, tem_bg = _camada_base_ou_preto(
                caminho_bg_item, largura, faixa_h
            )
            cam_painel = _camada_painel_faixa_top(
                largura, faixa_h, cor_perfil, tem_bg
            )

            diametro = 160
            av_x = 40
            av_y = (faixa_h - diametro) // 2
            cam_avatar = _camada_avatar_circular(
                largura,
                faixa_h,
                item.get("avatar_bytes"),
                x=av_x,
                y=av_y,
                diametro=diametro,
                borda_cor=cor_perfil,
                borda_largura=5,
            )

            tx = av_x + diametro + 34
            largura_texto_faixa = largura - tx - 36
            cam_textos = _camada_textos_faixa_top(
                largura,
                faixa_h,
                pos=pos,
                item=item,
                perfil=perfil,
                tx=tx,
                largura_texto_faixa=largura_texto_faixa,
            )

            faixa_composta = base_faixa
            for cam in (cam_painel, cam_avatar, cam_textos):
                faixa_composta = Image.alpha_composite(faixa_composta, cam)

            fundo.paste(faixa_composta.convert("RGB"), (0, cy))
            draw = ImageDraw.Draw(fundo)
        else:
            draw.rectangle([(0, cy), (largura, cy + faixa_h)], fill=(0, 0, 0))
            draw.line(
                [(0, cy + faixa_h - 1), (largura, cy + faixa_h - 1)],
                fill=(38, 43, 54),
                width=2,
            )
            draw.text(
                (64, cy + faixa_h // 2 - 20),
                f"#{pos}   —   Sem dados nesta posição",
                font=f_vazio,
                fill=(120, 130, 150),
            )

    buf = io.BytesIO()
    fundo.save(buf, format="PNG", optimize=False)
    buf.seek(0)
    return buf
def _obter_entradas_ordenadas(
    guild: Optional[discord.Guild], modo: str = "xp", escopo: str = "local"
) -> list[tuple[str, dict]]:
    escopo_norm = (escopo or "local").lower()
    if modo == "aura":
        # Os saldos de Aura Coin ficam armazenados globalmente, mas o ranking
        # local deve incluir somente usuários que pertencem ao servidor atual.
        global_econ = dados_bot.get("economy_global", {})
        if escopo_norm == "global":
            ordenado = sorted(
                global_econ.items(),
                key=lambda item: int(item[1].get("aura", 0)),
                reverse=True,
            )
            return ordenado[:MAX_POSICAO_RANKING]

        if guild is None:
            return []

        ordenado_local = [
            (uid, info)
            for uid, info in global_econ.items()
            if str(uid).isdigit() and guild.get_member(int(uid)) is not None
        ]
        ordenado_local.sort(
            key=lambda item: int(item[1].get("aura", 0)),
            reverse=True,
        )
        return ordenado_local[:MAX_POSICAO_RANKING]

    if escopo_norm == "global":
        totais_xp: dict[str, int] = {}
        for _gid_str, mapa_users in dados_bot.get("levels", {}).items():
            if not isinstance(mapa_users, dict):
                continue
            for uid_str, info in mapa_users.items():
                if isinstance(info, dict):
                    acum = xp_total_acumulado(
                        int(info.get("level", 1)), int(info.get("xp", 0))
                    )
                    totais_xp[uid_str] = totais_xp.get(uid_str, 0) + acum

        lista_reconstruida: list[tuple[str, dict]] = []
        for uid_str, total_xp in sorted(
            totais_xp.items(), key=lambda item: item[1], reverse=True
        )[:MAX_POSICAO_RANKING]:
            temp_lvl = {"level": 1, "xp": 0}
            aplicar_xp_total(temp_lvl, total_xp)
            lista_reconstruida.append(
                (
                    uid_str,
                    {
                        "level": temp_lvl["level"],
                        "xp": temp_lvl["xp"],
                        "xp_total": total_xp,
                    },
                )
            )
        return lista_reconstruida

    guild_levels = dados_bot.get("levels", {}).get(str(guild.id), {})
    ordenado = sorted(
        guild_levels.items(),
        key=lambda item: (int(item[1].get("level", 1)), int(item[1].get("xp", 0))),
        reverse=True,
    )
    return ordenado[:MAX_POSICAO_RANKING]
async def _construir_arquivo_e_legenda_ranking(
    guild: discord.Guild,
    modo: str,
    escopo: str,
    pagina: int,
) -> tuple[discord.File, str, int]:
    ordenado = _obter_entradas_ordenadas(guild, modo=modo, escopo=escopo)
    total_entradas = len(ordenado)
    total_paginas = max(
        1,
        min(
            MAX_PAGINAS_RANKING,
            (total_entradas + TAMANHO_PAGINA_RANKING - 1) // TAMANHO_PAGINA_RANKING,
        ),
    )

    pagina_clamp = max(0, min(pagina, MAX_PAGINAS_RANKING - 1))
    inicio_idx = pagina_clamp * TAMANHO_PAGINA_RANKING
    fim_idx = inicio_idx + TAMANHO_PAGINA_RANKING
    fatia = ordenado[inicio_idx:fim_idx]

    pos_inicio = inicio_idx + 1
    pos_fim = min(MAX_POSICAO_RANKING, inicio_idx + TAMANHO_PAGINA_RANKING)
    posicoes_faixas = [inicio_idx + i + 1 for i in range(5)]

    linhas_top5: list[dict] = []
    for offset, (uid, info) in enumerate(fatia):
        pos_real = inicio_idx + offset + 1
        uid_int = int(uid) if uid.isdigit() else 0
        membro = guild.get_member(uid_int) if (guild is not None and uid_int) else None
        if membro is None and escopo.lower() == "global" and uid_int:
            usuario_global = bot.get_user(uid_int)
            nome = usuario_global.display_name if usuario_global else f"Usuario {uid}"
            av_bytes = None
            if usuario_global:
                try:
                    av_bytes = await usuario_global.display_avatar.with_size(256).read()
                except Exception:
                    av_bytes = None
        else:
            nome = membro.display_name if membro else f"Usuario {uid}"
            av_bytes = await obter_avatar_bytes(membro, 256) if membro else None

        perfil = get_profile_user(uid_int) if uid_int else {}

        if modo == "aura":
            lvl = get_level_user(guild.id, uid_int) if (guild is not None and uid_int) else {"level": 1}
            aura_val = int(info.get("aura", 0))
            aura_fmt = f"{aura_val:,}".replace(",", ".")
            linhas_top5.append(
                {
                    "user_id": uid,
                    "posicao": pos_real,
                    "nome": nome,
                    "perfil": perfil,
                    "linha_meio": f"ID: {uid}",
                    "linha_baixo": f"{aura_fmt} Aura Coin (Nivel {lvl.get('level', 1)})",
                    "avatar_bytes": av_bytes,
                }
            )
        else:
            nv = int(info.get("level", 1))
            xp_at = int(info.get("xp", 0))
            xp_total = int(info.get("xp_total", xp_total_acumulado(nv, xp_at)))
            xp_fmt = f"{xp_total:,}".replace(",", ".")
            linhas_top5.append(
                {
                    "user_id": uid,
                    "posicao": pos_real,
                    "nome": nome,
                    "perfil": perfil,
                    "linha_meio": f"ID: {uid}",
                    "linha_baixo": f"{xp_fmt} XP (Nivel {nv})",
                    "avatar_bytes": av_bytes,
                }
            )

    escopo_label = "Global" if (escopo or "local").lower() == "global" else "Local"
    modo_label = "Aura Coin" if modo == "aura" else "XP"
    titulo_topo = f"Rank {escopo_label} de {modo_label} (#{pos_inicio}-#{pos_fim})"

    img_buf = gerar_imagem_top5_loritta(
        titulo_topo=titulo_topo,
        subtitulo_topo=f"Posições #{pos_inicio} a #{pos_fim}",
        linhas_top5=linhas_top5,
        posicoes_iniciais=posicoes_faixas,
    )

    nome_arq = f"top-{modo}-{escopo.lower()}-{pos_inicio}-{pos_fim}.png"
    arquivo = discord.File(fp=img_buf, filename=nome_arq)
    legenda = (
        f"📊 **Rank {escopo_label} — {modo_label}** • Posições **#{pos_inicio}–#{pos_fim}** "
        f"(Página **{pagina_clamp + 1}/{MAX_PAGINAS_RANKING}** • Máx. #100)"
    )
    return arquivo, legenda, total_paginas
class PaginacaoRankingView(discord.ui.View):
    def __init__(
        self,
        autor_id: int,
        modo: str = "xp",
        escopo: str = "local",
        pagina: int = 0,
    ):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.modo = modo
        self.escopo = escopo.lower()
        self.pagina = max(0, min(pagina, MAX_PAGINAS_RANKING - 1))
        self._atualizar_botoes()

    def _atualizar_botoes(self) -> None:
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                if child.custom_id == "rank_pag_prev":
                    child.disabled = self.pagina <= 0
                elif child.custom_id == "rank_pag_next":
                    child.disabled = self.pagina >= (MAX_PAGINAS_RANKING - 1)

    async def _mudar_pagina(self, interaction: discord.Interaction, delta: int) -> None:
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "ℹ️ Apenas quem executou o comando pode usar os botões de paginação deste ranking.",
                ephemeral=True,
            )
            return

        nova_pagina = max(0, min(MAX_PAGINAS_RANKING - 1, self.pagina + delta))
        if nova_pagina == self.pagina:
            await interaction.response.defer()
            return

        await interaction.response.defer()
        self.pagina = nova_pagina
        self._atualizar_botoes()

        arquivo, legenda, _ = await _construir_arquivo_e_legenda_ranking(
            guild=interaction.guild,
            modo=self.modo,
            escopo=self.escopo,
            pagina=self.pagina,
        )
        await interaction.edit_original_response(
            content=legenda, attachments=[arquivo], view=self
        )

    @discord.ui.button(
        label="<",
        style=discord.ButtonStyle.secondary,
        custom_id="rank_pag_prev",
    )
    async def botao_anterior(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self._mudar_pagina(interaction, -1)

    @discord.ui.button(
        label=">",
        style=discord.ButtonStyle.secondary,
        custom_id="rank_pag_next",
    )
    async def botao_proximo(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self._mudar_pagina(interaction, +1)
class LojaView(discord.ui.View):
    def __init__(
        self,
        autor_id: int,
        guild_id: int,
        categoria: str = "todos",
        indice: int = 0,
        membro=None,
        avatar_bytes: Optional[bytes] = None,
    ):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.guild_id = guild_id
        self.membro = membro
        self.avatar_bytes = avatar_bytes
        self.categoria = categoria
        self.itens = listar_itens_loja(categoria)
        self.indice = max(0, min(indice, max(0, len(self.itens) - 1)))
        self._montar_componentes()

    def _ja_possui_item(self, item: dict) -> bool:
        inv = get_inv_user(self.autor_id)
        if item["tipo"] == "titulo":
            return item["id"] in [str(x).lower() for x in inv.get("titulos", [])]
        if item["tipo"] == "tema":
            return item["id"] in [str(x).lower() for x in inv.get("temas", [])]
        if item["tipo"] == "layout":
            return item["id"] in [str(x).lower() for x in inv.get("layouts", [])]
        return item["id"] in [_normalizar_nome_background(str(x)).lower() for x in inv.get("backgrounds", [])]

    def _esta_equipado(self, item: dict) -> bool:
        perfil = get_profile_user(self.autor_id)
        if item["tipo"] == "titulo":
            return (perfil.get("titulo") or "").strip().lower() == item["nome"].lower()
        if item["tipo"] == "tema":
            return (perfil.get("tema") or "").strip().lower() == item["id"]
        if item["tipo"] == "layout":
            return (perfil.get("layout") or "padrao").strip().lower() == item["id"]
        return _normalizar_nome_background(perfil.get("background")).lower() == item["id"]

    def _montar_componentes(self) -> None:
        self.clear_items()
        total = len(self.itens)

        btn_prev = discord.ui.Button(
            label="<",
            style=discord.ButtonStyle.secondary,
            disabled=total <= 1 or self.indice <= 0,
            row=0,
        )
        btn_comprar = discord.ui.Button(
            label="Comprar",
            style=discord.ButtonStyle.success,
            emoji="🛒",
            disabled=total == 0,
            row=0,
        )
        btn_equipar = discord.ui.Button(
            label="Equipar",
            style=discord.ButtonStyle.primary,
            emoji="✨",
            disabled=total == 0,
            row=1,
        )
        btn_next = discord.ui.Button(
            label=">",
            style=discord.ButtonStyle.secondary,
            disabled=total <= 1 or self.indice >= (total - 1),
            row=1,
        )

        if total > 0:
            item_atual = self.itens[self.indice]
            possui = self._ja_possui_item(item_atual)
            equipado = self._esta_equipado(item_atual)
            compravel = bool(item_atual.get("compravel", True))
            preco_fmt = f"{int(item_atual['preco']):,}".replace(",", ".")

            if possui:
                btn_comprar.disabled = True
                btn_comprar.label = "Já comprado"
            elif not compravel:
                btn_comprar.disabled = True
                btn_comprar.label = "Secreto (Dono)"
            else:
                btn_comprar.disabled = False
                btn_comprar.label = f"Comprar ({preco_fmt} AC)"

            btn_equipar.disabled = not possui or equipado
            btn_equipar.label = "Equipado" if equipado else "Equipar"

        async def _prev_cb(interaction: discord.Interaction):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message(
                    "ℹ️ Apenas quem abriu esta loja pode navegar.", ephemeral=True
                )
                return
            self.indice = max(0, self.indice - 1)
            self._montar_componentes()
            embed, arq = self._montar_embed_e_arquivo()
            await interaction.response.edit_message(
                embed=embed, attachments=[arq] if arq else [], view=self
            )

        async def _next_cb(interaction: discord.Interaction):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message(
                    "ℹ️ Apenas quem abriu esta loja pode navegar.", ephemeral=True
                )
                return
            self.indice = min(len(self.itens) - 1, self.indice + 1)
            self._montar_componentes()
            embed, arq = self._montar_embed_e_arquivo()
            await interaction.response.edit_message(
                embed=embed, attachments=[arq] if arq else [], view=self
            )

        async def _comprar_cb(interaction: discord.Interaction):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message(
                    "ℹ️ Apenas quem abriu esta loja pode comprar aqui.", ephemeral=True
                )
                return
            self.itens = listar_itens_loja(self.categoria)
            if not self.itens:
                await interaction.response.send_message(
                    "A rotação da loja mudou e não há itens disponíveis nesta categoria.",
                    ephemeral=True,
                )
                return
            self.indice = min(self.indice, len(self.itens) - 1)
            item = self.itens[self.indice]
            if self._ja_possui_item(item):
                await interaction.response.send_message(
                    "ℹ️ Você já possui este item no inventário!", ephemeral=True
                )
                return

            if not item.get("compravel", True):
                await interaction.response.send_message(
                    "🌑 Itens **Secretos** não podem ser comprados diretamente: apenas o dono do bot pode distribuí-los!",
                    ephemeral=True,
                )
                return

            econ = get_econ_user(self.guild_id, self.autor_id)
            saldo = int(econ.get("aura", 0))
            preco = int(item["preco"])
            subtotal, desconto_aplicado, nome_cupom = aplicar_cupom_pendente(self.autor_id, preco)
            cfg_taxa = obter_config_taxa(self.guild_id)
            percentual_taxa = float(cfg_taxa.get("percentual", 0) or 0) if cfg_taxa.get("ativo") else 0.0
            valor_taxa = int(round(subtotal * percentual_taxa / 100)) if percentual_taxa > 0 else 0
            total_compra = subtotal + valor_taxa
            if saldo < total_compra:
                await interaction.response.send_message(
                    f"❌ Saldo insuficiente! Você tem **{saldo:,} Aura Coin** e precisa de **{total_compra:,} Aura Coin** (produto: {preco:,}; desconto: {desconto_aplicado:,}; taxa: {valor_taxa:,}).".replace(",", "."),
                    ephemeral=True,
                )
                return

            econ["aura"] = saldo - total_compra
            if nome_cupom:
                consumir_cupom_pendente(self.autor_id)
                cupom_registro = dados_bot.setdefault("cupons_loja", {}).get(str(nome_cupom).upper())
                if isinstance(cupom_registro, dict):
                    usados_cupom = cupom_registro.setdefault("utilizados", [])
                    if str(self.autor_id) not in [str(x) for x in usados_cupom]:
                        usados_cupom.append(str(self.autor_id))
            if valor_taxa > 0:
                reserva = obter_reserva_guild(self.guild_id)
                reserva["saldo"] = int(reserva.get("saldo", 0)) + valor_taxa
                reserva["total_arrecadado"] = int(reserva.get("total_arrecadado", 0)) + valor_taxa
                reserva["compras"] = int(reserva.get("compras", 0)) + 1
            registrar_transacao(
                self.autor_id, "compras", total_compra, "saida",
                f"Comprou {item.get('exibicao', item.get('nome', 'item'))}; preço {preco}, desconto {desconto_aplicado}, taxa {valor_taxa}",
                self.guild_id,
            )
            inv = get_inv_user(self.autor_id)
            if item["tipo"] == "titulo":
                if item["id"] not in [str(x).lower() for x in inv["titulos"]]:
                    inv["titulos"].append(item["id"])
            elif item["tipo"] == "tema":
                if item["id"] not in [str(x).lower() for x in inv["temas"]]:
                    inv["temas"].append(item["id"])
            elif item["tipo"] == "layout":
                if item["id"] not in [str(x).lower() for x in inv["layouts"]]:
                    inv["layouts"].append(item["id"])
            else:
                if item["id"] not in [_normalizar_nome_background(str(x)).lower() for x in inv["backgrounds"]]:
                    inv["backgrounds"].append(item["nome"])

            salvar_json(ARQUIVO_DADOS, dados_bot)
            self._montar_componentes()
            embed, arq = self._montar_embed_e_arquivo()
            await interaction.response.edit_message(
                embed=embed, attachments=[arq] if arq else [], view=self
            )
            mensagem_compra = (
                f"✅ Você comprou **{item['exibicao']}** por **{total_compra:,} Aura Coin**! "
                + (f"\n🎟️ Cupom **{nome_cupom}**: -{desconto_aplicado:,} AC." if nome_cupom else "")
                + (f"\n🏦 Taxa do servidor: +{valor_taxa:,} AC ({percentual_taxa:g}%)." if valor_taxa else "")
                + "\nClique em **Equipar** para usar no perfil."
            ).replace(",", ".")
            await interaction.followup.send(mensagem_compra, ephemeral=True)

        async def _equipar_cb(interaction: discord.Interaction):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message(
                    "ℹ️ Apenas quem abriu esta loja pode equipar itens aqui.",
                    ephemeral=True,
                )
                return
            item = self.itens[self.indice]
            if not self._ja_possui_item(item):
                await interaction.response.send_message(
                    "❌ Compre este item antes de equipar.", ephemeral=True
                )
                return

            perfil = get_profile_user(self.autor_id)
            if item["tipo"] == "titulo":
                info_tit = obter_titulo_catalogo(item["id"]) or {}
                perfil["titulo"] = info_tit.get("nome", item["nome"])
                perfil["titulo_icone"] = info_tit.get("icone", item.get("icone", ""))
            elif item["tipo"] == "tema":
                perfil["tema"] = item["id"]
                tema_info = obter_tema_info(item["id"])
                perfil["cor"] = tema_info.get("cor_hex", perfil.get("cor", "#7C3AED"))
            elif item["tipo"] == "layout":
                perfil["layout"] = item["id"]
            else:
                perfil["background"] = item["nome"]
                perfil.pop("background_url", None)

            salvar_json(ARQUIVO_DADOS, dados_bot)
            self._montar_componentes()
            embed, arq = self._montar_embed_e_arquivo()
            await interaction.response.edit_message(
                embed=embed, attachments=[arq] if arq else [], view=self
            )
            await interaction.followup.send(
                f"✨ Item **{item['exibicao']}** equipado no seu perfil!", ephemeral=True
            )

        btn_prev.callback = _prev_cb
        btn_comprar.callback = _comprar_cb
        btn_equipar.callback = _equipar_cb
        btn_next.callback = _next_cb

        self.add_item(btn_prev)
        self.add_item(btn_comprar)
        self.add_item(btn_equipar)
        self.add_item(btn_next)

    def _montar_embed_e_arquivo(self) -> tuple[discord.Embed, Optional[discord.File]]:
        econ = get_econ_user(self.guild_id, self.autor_id)
        saldo = int(econ.get("aura", 0))
        saldo_fmt = f"{saldo:,}".replace(",", ".")

        if not self.itens:
            emb = discord.Embed(
                title="🛍️ Loja de Títulos e Backgrounds",
                description=(
                    f"✨ **Seu saldo:** {saldo_fmt} Aura Coin\n\n"
                    "Nenhum item disponível nesta categoria no momento."
                ),
                color=discord.Color.gold(),
            )
            return emb, None

        item = self.itens[self.indice]
        possui = self._ja_possui_item(item)
        equipado = self._esta_equipado(item)
        preco_fmt = f"{int(item['preco']):,}".replace(",", ".")
        rar_info = obter_info_raridade(item.get("raridade"))

        if equipado:
            estado = "✨ Equipado no perfil"
        elif possui:
            estado = "🎒 No inventário"
        elif not item.get("compravel", True):
            estado = "🌑 Exclusivo (somente distribuído pelo dono)"
        else:
            estado = "🛒 Disponível para compra"

        preco_linha = (
            "Exclusivo (Dono)"
            if not item.get("compravel", True) and not possui
            else f"**{preco_fmt} Aura Coin**"
        )

        if item["tipo"] == "titulo":
            tipo_label = "🏷️ Título"
        elif item["tipo"] == "tema":
            tipo_label = "🎨 Tema"
        elif item["tipo"] == "layout":
            tipo_label = "📐 Layout de perfil"
        else:
            tipo_label = "🖼️ Background (PNG)"

        titulo_loja = "🎟️ Loja de Eventos" if self.categoria == "eventos" else "🛍️ Loja de Personalização"
        cfg_taxa_preview = obter_config_taxa(self.guild_id)
        percentual_preview = float(cfg_taxa_preview.get("percentual", 0) or 0) if cfg_taxa_preview.get("ativo") else 0.0
        preco_base_preview, desconto_preview, nome_cupom_preview = aplicar_cupom_pendente(self.autor_id, int(item.get("preco", 0)))
        valor_taxa_preview = int(round(preco_base_preview * percentual_preview / 100)) if percentual_preview > 0 else 0
        linha_taxa_preview = (
            f"\n\n⚠️ Existe uma taxa de **{percentual_preview:g}%** neste servidor. "
            f"O valor será de **{preco_base_preview + valor_taxa_preview:,} Aura Coins** "
            f"(+{valor_taxa_preview:,} Aura Coins).".replace(",", ".")
            if valor_taxa_preview > 0 else ""
        )
        linha_cupom_preview = (
            f"\n🎟️ Cupom **{nome_cupom_preview}** aplicado automaticamente: -{desconto_preview:,} AC.".replace(",", ".")
            if nome_cupom_preview else ""
        )
        evento_id = _evento_item(item)
        evento_info = obter_eventos_registrados().get(evento_id, {}) if evento_id else {}
        linha_evento = f"**Evento:** {evento_info.get('nome', evento_id)}\n" if self.categoria == "eventos" and evento_id else ""
        emb = discord.Embed(
            title=titulo_loja,
            description=(
                f"✨ **Seu saldo:** {saldo_fmt} Aura Coin\n\n"
                f"{linha_evento}"
                f"**Tipo:** {tipo_label}\n"
                f"**Raridade:** {rar_info['icone']} **{rar_info['nome']}** (`{rar_info['cor_hex']}`)\n"
                f"**Item:** {item['exibicao']}\n"
                f"**Preço:** {preco_linha}"
                f"{linha_cupom_preview}"
                f"{linha_taxa_preview}\n"
                f"**Descrição:** {item['descricao']}\n"
                f"**Estado:** {estado}"
            ),
            color=discord.Color.from_rgb(*rar_info["cor_rgb"]),
        )

        emb.set_footer(
            text=f"Item {self.indice + 1} de {len(self.itens)} • Reset em {tempo_ate_reset_loja()}"
        )

        arquivo: Optional[discord.File] = None
        if item["tipo"] == "background" and item.get("caminho_bg"):
            nome_anexo = f"loja_bg_{self.indice + 1}.png"
            arquivo = discord.File(item["caminho_bg"], filename=nome_anexo)
            emb.set_image(url=f"attachment://{nome_anexo}")
        elif item["tipo"] == "layout" and self.membro is not None:
            try:
                nivel_data = get_level_user(self.guild_id, self.autor_id)
                econ_data = get_econ_user(self.guild_id, self.autor_id)
                ranking = sorted(
                    dados_bot.get("levels", {}).get(str(self.guild_id), {}).items(),
                    key=lambda entry: (entry[1].get("level", 1), entry[1].get("xp", 0)),
                    reverse=True,
                )
                rank = next((i + 1 for i, (uid, _) in enumerate(ranking) if uid == str(self.autor_id)), 1)
                perfil_preview = dict(get_profile_user(self.autor_id))
                perfil_preview["layout"] = item["id"]
                imagem = gerar_imagem_perfil_hd(
                    self.membro, rank, int(nivel_data.get("level", 1)),
                    int(nivel_data.get("xp", 0)),
                    xp_para_proximo_nivel(int(nivel_data.get("level", 1))),
                    int(econ_data.get("aura", 0)), perfil_preview, self.avatar_bytes,
                )
                nome_anexo = f"loja_layout_{self.indice + 1}.png"
                arquivo = discord.File(imagem, filename=nome_anexo)
                emb.set_image(url=f"attachment://{nome_anexo}")
                emb.add_field(name="Prévia", value="Assim ficará no seu perfil.", inline=False)
            except Exception as erro:
                print(f"[LOJA] Não foi possível gerar a prévia do layout: {erro!r}")

        return emb, arquivo
class VisualizadorBackgroundView(discord.ui.View):
    def __init__(self, autor_id: int, caminhos: list[str], indice: int = 0):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.caminhos = caminhos
        self.indice = max(0, min(indice, max(0, len(caminhos) - 1)))
        self._atualizar_botoes()

    def _atualizar_botoes(self) -> None:
        total = len(self.caminhos)
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                if child.custom_id == "bg_view_prev":
                    child.disabled = total <= 1 or self.indice <= 0
                elif child.custom_id == "bg_view_next":
                    child.disabled = total <= 1 or self.indice >= (total - 1)
                elif child.custom_id == "bg_view_escolher":
                    child.disabled = total == 0

    def _montar_embed_e_arquivo(self) -> tuple[discord.Embed, discord.File]:
        caminho = self.caminhos[self.indice]
        nome_arq = os.path.basename(caminho)
        raiz_nome, _ext_arq = os.path.splitext(nome_arq)

        rar_info = obter_info_raridade(obter_raridade_background(raiz_nome))
        perfil_atual = get_profile_user(self.autor_id)
        bg_atual_user = (perfil_atual.get("background") or "").strip()
        esta_equipado = (
            _normalizar_nome_background(bg_atual_user).lower() == raiz_nome.lower()
        )

        status_txt = (
            "✅ **Atualmente equipado no seu perfil**"
            if esta_equipado
            else "Disponível para uso (PNG)"
        )
        embed = discord.Embed(
            title="🖼️ Galeria de Backgrounds (PNG)",
            description=(
                f"**Arquivo:** `{raiz_nome}.png`\n"
                f"**Raridade:** {rar_info['icone']} **{rar_info['nome']}**\n"
                f"**Nome para comando:** `{raiz_nome}`\n"
                f"**Status:** {status_txt}"
            ),
            color=discord.Color.from_rgb(*rar_info["cor_rgb"]),
        )
        embed.set_footer(text=f"Background {self.indice + 1} de {len(self.caminhos)}")

        nome_anexo = f"preview_bg_{self.indice + 1}.png"
        arquivo = discord.File(caminho, filename=nome_anexo)
        embed.set_image(url=f"attachment://{nome_anexo}")
        return embed, arquivo

    async def _navegar(self, interaction: discord.Interaction, delta: int) -> None:
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "ℹ️ Apenas quem abriu este visualizador pode navegar ou escolher o background.",
                ephemeral=True,
            )
            return

        nova_pos = max(0, min(len(self.caminhos) - 1, self.indice + delta))
        if nova_pos == self.indice:
            await interaction.response.defer()
            return

        await interaction.response.defer()
        self.indice = nova_pos
        self._atualizar_botoes()
        embed, arquivo = self._montar_embed_e_arquivo()
        await interaction.edit_original_response(
            embed=embed, attachments=[arquivo], view=self
        )

    @discord.ui.button(
        label="<", style=discord.ButtonStyle.secondary, custom_id="bg_view_prev", row=0
    )
    async def botao_anterior(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self._navegar(interaction, -1)

    @discord.ui.button(
        label="Usar este Background",
        style=discord.ButtonStyle.success,
        emoji="✅",
        custom_id="bg_view_escolher",
        row=1,
    )
    async def botao_escolher(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "ℹ️ Apenas quem abriu este visualizador pode selecionar o background.",
                ephemeral=True,
            )
            return

        caminho = self.caminhos[self.indice]
        raiz_check = os.path.splitext(os.path.basename(caminho))[0].lower()
        inv_check = get_inv_user(interaction.user.id)
        possuidos_check = {_normalizar_nome_background(str(x)).lower() for x in inv_check.get("backgrounds", [])}
        if raiz_check not in possuidos_check:
            await interaction.response.send_message("❌ Este background não está no seu inventário.", ephemeral=True)
            return
        caminho_png = converter_arquivo_para_png(caminho) or caminho
        nome_arq = os.path.basename(caminho_png)
        raiz_nome = os.path.splitext(nome_arq)[0]

        perfil = get_profile_user(interaction.user.id)
        perfil["background"] = raiz_nome
        perfil.pop("background_url", None)
        salvar_json(ARQUIVO_DADOS, dados_bot)

        await interaction.response.defer()
        self._atualizar_botoes()
        embed, arquivo = self._montar_embed_e_arquivo()
        await interaction.edit_original_response(
            embed=embed, attachments=[arquivo], view=self
        )
        await interaction.followup.send(
            f"✅ Background **`{raiz_nome}.png`** aplicado ao seu perfil! Use `/perfil` para visualizar.",
            ephemeral=True,
        )

    @discord.ui.button(
        label=">", style=discord.ButtonStyle.secondary, custom_id="bg_view_next", row=0
    )
    async def botao_proximo(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await self._navegar(interaction, +1)

class EventoAssociarView(discord.ui.View):
    """Dropdown de eventos registrados para associar um cosmético."""
    def __init__(self, autor_id: int, criar_modal):
        super().__init__(timeout=120)
        self.autor_id = autor_id
        self.criar_modal = criar_modal
        eventos = obter_eventos_registrados()
        opcoes = [discord.SelectOption(label="Sem evento (loja normal)", value="sem_evento")]
        for chave, info in list(eventos.items())[:24]:
            opcoes.append(discord.SelectOption(
                label=str(info.get("nome", chave))[:100],
                value=chave[:100],
                description=f"Evento registrado • {chave}"[:100],
            ))
        select = discord.ui.Select(placeholder="Escolha o evento associado", options=opcoes[:25])
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True)
                return
            try:
                modal = self.criar_modal("" if select.values[0] == "sem_evento" else select.values[0])
                await interaction.response.send_modal(modal)
            except Exception as erro:
                print(f"[TÍTULOS] Erro ao abrir formulário de edição/criação: {erro!r}")
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ Não foi possível abrir o formulário. Execute /titulo novamente.",
                        ephemeral=True,
                    )
        select.callback = callback
        self.add_item(select)

class ModalCriarTema(discord.ui.Modal, title="Criar Novo Tema"):
    def __init__(self, evento_id: str = ""):
        super().__init__()
        self.evento_id = evento_id

    nome_input = discord.ui.TextInput(
        label="Nome do tema",
        placeholder="Ex: Cyberpunk, Galáxia, Neon",
        max_length=32,
        required=True,
    )
    cor_primaria_input = discord.ui.TextInput(
        label="Cor principal (HEX)",
        placeholder="Ex: #00F5D4 ou #7C3AED",
        max_length=10,
        required=True,
    )
    cor_secundaria_input = discord.ui.TextInput(
        label="Cor secundária HEX (opcional)",
        placeholder="Ex: #090D16 (opcional)",
        max_length=10,
        required=False,
    )
    raridade_input = discord.ui.TextInput(
        label="Raridade (comum..secreto (inclui incomum))",
        placeholder="comum, incomum, raro, epico, lendario, mistico, secreto",
        max_length=20,
        required=True,
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            if not _tem_acesso_comando(interaction.user.id, "tema"):
                await interaction.response.send_message(
                    "❌ Apenas o dono do bot pode criar temas.", ephemeral=True
                )
                return

            if not re.fullmatch(
                r"#?[0-9a-fA-F]{6}", self.cor_primaria_input.value.strip()
            ):
                await interaction.response.send_message(
                    "❌ Cor principal inválida! Use formato HEX de 6 dígitos (ex: `#00F5D4`).",
                    ephemeral=True,
                )
                return

            if self.cor_secundaria_input.value.strip() and not re.fullmatch(
                r"#?[0-9a-fA-F]{6}", self.cor_secundaria_input.value.strip()
            ):
                await interaction.response.send_message(
                    "❌ Cor secundária inválida! Use formato HEX de 6 dígitos (ex: `#090D16`).",
                    ephemeral=True,
                )
                return

            rar_chave = normalizar_raridade(self.raridade_input.value, "raro")
            rar_info = obter_info_raridade(rar_chave)
            chave, info_tema = salvar_tema_catalogo(
                nome=self.nome_input.value,
                cor_hex=self.cor_primaria_input.value,
                raridade=rar_chave,
                cor_secundaria_hex=self.cor_secundaria_input.value or None,
            )
            if self.evento_id:
                if self.evento_id not in obter_eventos_registrados():
                    raise ValueError("Evento não encontrado na lista de eventos registrados.")
                info_tema["evento_id"] = self.evento_id
                salvar_json(ARQUIVO_DADOS, dados_bot)

            await interaction.response.send_message(
                f"✅ Tema **`{info_tema['nome']}`** (`{chave}`) criado!\n"
                f"• Raridade: {rar_info['icone']} **{rar_info['nome']}**\n"
                f"• Cor principal: `{info_tema['cor_hex']}`",
                ephemeral=True,
            )
        except Exception as e:
            msg = f"❌ Erro ao criar tema: `{e}`"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
class ModalEditarTema(discord.ui.Modal, title="Editar Tema Existente"):
    def __init__(self, evento_id: str = "", tema_id: str = ""):
        super().__init__()
        self.evento_id = evento_id
        self.evento_input.default = evento_id[:40]
        if tema_id:
            self.tema_atual_input.default = tema_id[:32]

    tema_atual_input = discord.ui.TextInput(
        label="Chave/nome do tema atual",
        placeholder="Ex: aurora, noite, cyberpunk",
        max_length=32,
        required=True,
    )
    novo_nome_input = discord.ui.TextInput(
        label="Novo nome (vazio = manter)",
        placeholder="Novo nome do tema",
        max_length=32,
        required=False,
    )
    nova_cor_input = discord.ui.TextInput(
        label="Nova cor HEX (vazio = manter)",
        placeholder="Ex: #10B981",
        max_length=10,
        required=False,
    )
    nova_raridade_input = discord.ui.TextInput(
        label="Nova raridade (vazio = manter)",
        placeholder="Vazio = manter atual",
        max_length=20,
        required=False,
    )

    evento_input = discord.ui.TextInput(
        label="Evento (vazio = loja normal)",
        placeholder="Chave do evento registrado; vazio remove associação",
        max_length=40, required=False,
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            if not _tem_acesso_comando(interaction.user.id, "tema"):
                await interaction.response.send_message(
                    "❌ Apenas o dono do bot pode editar temas.", ephemeral=True
                )
                return

            catalogo = obter_catalogo_temas()
            chave_antiga = self.tema_atual_input.value.strip().lower()
            tema_atual = catalogo.get(chave_antiga)
            if not tema_atual:
                await interaction.response.send_message(
                    f"❌ Tema `{self.tema_atual_input.value.strip()}` não encontrado.",
                    ephemeral=True,
                )
                return

            if self.nova_cor_input.value.strip() and not re.fullmatch(
                r"#?[0-9a-fA-F]{6}", self.nova_cor_input.value.strip()
            ):
                await interaction.response.send_message(
                    "❌ Nova cor HEX inválida! Use 6 dígitos (ex: `#10B981`).",
                    ephemeral=True,
                )
                return

            nome_final = (
                self.novo_nome_input.value.strip()[:32]
                if self.novo_nome_input.value.strip()
                else tema_atual["nome"]
            )
            cor_final = (
                self.nova_cor_input.value.strip()
                if self.nova_cor_input.value.strip()
                else tema_atual.get("cor_hex", "#7C3AED")
            )
            rar_final = (
                normalizar_raridade(
                    self.nova_raridade_input.value, tema_atual.get("raridade", "raro")
                )
                if self.nova_raridade_input.value.strip()
                else normalizar_raridade(tema_atual.get("raridade"), "raro")
            )

            chave_nova = nome_final.lower()
            if chave_nova != chave_antiga and chave_antiga in catalogo:
                del catalogo[chave_antiga]

            _chave, atualizado = salvar_tema_catalogo(
                nome=nome_final,
                cor_hex=cor_final,
                raridade=rar_final,
            )
            evento_novo = self.evento_id
            if evento_novo and evento_novo not in obter_eventos_registrados():
                raise ValueError("Evento não encontrado na lista de eventos registrados.")
            if evento_novo:
                atualizado["evento_id"] = evento_novo
            else:
                atualizado.pop("evento_id", None)
            salvar_json(ARQUIVO_DADOS, dados_bot)
            rar_info = obter_info_raridade(rar_final)
            await interaction.response.send_message(
                f"✅ Tema **`{atualizado['nome']}`** atualizado!\n"
                f"• Raridade: {rar_info['icone']} **{rar_info['nome']}**\n"
                f"• Cor principal: `{atualizado['cor_hex']}`",
                ephemeral=True,
            )
        except Exception as e:
            msg = f"❌ Erro ao editar tema: `{e}`"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
class SeletorTemaAdminView(discord.ui.View):
    """Seletor administrativo de temas, com 10 itens por página."""
    def __init__(self, autor_id: int, acao: str, temas: dict, pagina: int = 0):
        super().__init__(timeout=180)
        self.autor_id, self.acao, self.temas = autor_id, acao, temas
        self.pagina = max(0, int(pagina))
        self._montar()

    def _montar(self):
        itens = [(k, v) for k, v in self.temas.items() if isinstance(v, dict)]
        total_paginas = max(1, (len(itens) + 9) // 10)
        self.pagina = min(self.pagina, total_paginas - 1)
        pagina_itens = itens[self.pagina * 10:(self.pagina + 1) * 10]
        if pagina_itens:
            opcoes = [discord.SelectOption(label=str(info.get("nome", chave))[:100], value=chave)
                      for chave, info in pagina_itens]
            select = discord.ui.Select(placeholder="Selecione um tema", options=opcoes, row=0)
            async def selecionar(interaction: discord.Interaction):
                if interaction.user.id != self.autor_id:
                    await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
                chave = select.values[0]
                info = self.temas.get(chave, {})
                if self.acao == "editar":
                    await interaction.response.send_message(
                        "🎉 Selecione o evento associado ao tema (ou loja normal):",
                        view=EventoAssociarView(self.autor_id, lambda evento: ModalEditarTema(evento, chave)),
                        ephemeral=True,
                    )
                else:
                    nome = str(info.get("nome", chave))
                    catalogo = obter_catalogo_temas()
                    catalogo.pop(chave, None)
                    dados_bot.get("shop_prices", {}).get("temas", {}).pop(chave, None)
                    for inv in dados_bot.get("inventories", {}).values():
                        inv["temas"] = [x for x in inv.get("temas", []) if str(x).lower() != chave]
                    for perfil in dados_bot.get("profiles", {}).values():
                        if str(perfil.get("tema", "")).lower() == chave:
                            perfil["tema"] = "aurora"
                    salvar_json(ARQUIVO_DADOS, dados_bot)
                    await interaction.response.edit_message(content=f"🗑️ Tema **{nome}** removido.", view=None)
            select.callback = selecionar
            self.add_item(select)
        anterior = discord.ui.Button(label="Anterior", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina <= 0)
        proximo = discord.ui.Button(label="Próxima", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina >= total_paginas - 1)
        async def mudar(interaction: discord.Interaction, delta: int):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
            await interaction.response.edit_message(view=SeletorTemaAdminView(self.autor_id, self.acao, self.temas, self.pagina + delta))
        anterior.callback = lambda i: mudar(i, -1)
        proximo.callback = lambda i: mudar(i, 1)
        self.add_item(anterior); self.add_item(proximo)


class MenuTemaView(discord.ui.View):
    def __init__(self, autor_id: int):
        super().__init__(timeout=180)
        self.autor_id = autor_id

    @discord.ui.button(label="Criar Tema", style=discord.ButtonStyle.success, emoji="➕", custom_id="tema_menu_criar", row=0)
    async def btn_criar_tema(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not _tem_acesso_comando(interaction.user.id, "tema"):
            await interaction.response.send_message("❌ Apenas o dono do bot pode criar temas.", ephemeral=True); return
        await interaction.response.send_message("🎉 Selecione o evento ao qual este tema pertencerá:",
            view=EventoAssociarView(self.autor_id, lambda evento: ModalCriarTema(evento)), ephemeral=True)

    @discord.ui.button(label="Editar Tema", style=discord.ButtonStyle.primary, emoji="✏️", custom_id="tema_menu_editar", row=1)
    async def btn_editar_tema(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not _tem_acesso_comando(interaction.user.id, "tema"):
            await interaction.response.send_message("❌ Apenas o dono do bot pode editar temas.", ephemeral=True); return
        temas = obter_catalogo_temas()
        if not temas:
            await interaction.response.send_message("Não existem temas cadastrados.", ephemeral=True); return
        await interaction.response.send_message("Selecione o tema que deseja editar (10 por página):", view=SeletorTemaAdminView(self.autor_id, "editar", temas), ephemeral=True)

    @discord.ui.button(label="Remover Tema", style=discord.ButtonStyle.danger, emoji="🗑️", custom_id="tema_menu_remover", row=1)
    async def btn_remover_tema(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not _tem_acesso_comando(interaction.user.id, "tema"):
            await interaction.response.send_message("❌ Apenas o dono do bot pode remover temas.", ephemeral=True); return
        temas = obter_catalogo_temas()
        if not temas:
            await interaction.response.send_message("Não existem temas cadastrados.", ephemeral=True); return
        await interaction.response.send_message("Selecione o tema que deseja remover (10 por página):", view=SeletorTemaAdminView(self.autor_id, "remover", temas), ephemeral=True)
class ModalCriarTitulo(discord.ui.Modal, title="Criar Título"):
    def __init__(self, evento_id: str = ""):
        super().__init__()
        self.evento_id = evento_id

    nome_input = discord.ui.TextInput(
        label="Nome do título",
        placeholder="Ex: Caçador Supremo",
        max_length=36,
        required=True,
    )
    raridade_input = discord.ui.TextInput(
        label="Raridade (comum..secreto (inclui incomum))",
        placeholder="comum, incomum, raro, epico, lendario, mistico, secreto",
        max_length=20,
        required=True,
    )
    icone_input = discord.ui.TextInput(
        label="Emoji / Ícone (opcional)",
        placeholder="Ex: 👑 (vazio = sem ícone)",
        max_length=16,
        required=False,
    )
    desc_input = discord.ui.TextInput(
        label="Descrição (opcional)",
        placeholder="Ex: Título especial",
        max_length=100,
        required=False,
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            if not _is_dono_bot(interaction.user.id):
                await interaction.response.send_message(
                    "❌ Apenas o dono do bot pode criar títulos.", ephemeral=True
                )
                return

            nome_limpo = self.nome_input.value.strip()[:36]
            if not nome_limpo:
                await interaction.response.send_message(
                    "❌ Informe um nome válido para o título.", ephemeral=True
                )
                return

            chave = nome_limpo.lower()
            catalogo = dados_bot.setdefault("titulos_catalogo", {})
            if chave in catalogo:
                await interaction.response.send_message(
                    f"⚠️ Já existe um título chamado **{nome_limpo}**. Use **Editar**.",
                    ephemeral=True,
                )
                return

            rar_chave = normalizar_raridade(self.raridade_input.value, "comum")
            rar_info = obter_info_raridade(rar_chave)
            icone_limpo = self.icone_input.value.strip()[:16]
            desc_limpa = self.desc_input.value.strip()[:100]

            catalogo[chave] = {
                "nome": nome_limpo,
                "icone": icone_limpo,
                "raridade": rar_chave,
                "descricao": desc_limpa,
                **({"evento_id": self.evento_id} if self.evento_id else {}),
            }
            if self.evento_id and self.evento_id not in obter_eventos_registrados():
                catalogo.pop(chave, None)
                raise ValueError("Evento não encontrado na lista de eventos registrados.")
            dados_bot.setdefault("shop_prices", {}).setdefault("titulos", {})[
                chave
            ] = preco_padrao_raridade(rar_chave)
            salvar_json(ARQUIVO_DADOS, dados_bot)

            exibicao = formatar_titulo_com_icone(nome_limpo, icone_limpo)
            await interaction.response.send_message(
                f"✅ Título criado: **{exibicao}** • Raridade: {rar_info['icone']} **{rar_info['nome']}**",
                ephemeral=True,
            )
        except Exception as e:
            msg = f"❌ Erro ao criar título: `{e}`"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
class ModalEditarTitulo(discord.ui.Modal, title="Editar Título"):
    def __init__(self, evento_id: str = "", titulo_id: str = ""):
        super().__init__()
        self.evento_id = evento_id
        self.evento_input.default = evento_id[:40]
        if titulo_id:
            self.titulo_atual_input.default = titulo_id[:36]

    titulo_atual_input = discord.ui.TextInput(
        label="Nome exato do título atual",
        placeholder="Ex: O Mais Honrando",
        max_length=36,
        required=True,
    )
    novo_nome_input = discord.ui.TextInput(
        label="Novo nome (vazio = manter)",
        placeholder="Novo nome",
        max_length=36,
        required=False,
    )
    nova_raridade_input = discord.ui.TextInput(
        label="Nova raridade (vazio = manter)",
        placeholder="Vazio = manter atual",
        max_length=20,
        required=False,
    )
    novo_icone_input = discord.ui.TextInput(
        label="Novo ícone ('nenhum' = limpar)",
        placeholder="Ex: 🔥, nenhum ou vazio",
        max_length=16,
        required=False,
    )

    evento_input = discord.ui.TextInput(
        label="Evento (vazio = loja normal)",
        placeholder="Chave do evento registrado; vazio remove associação",
        max_length=40, required=False,
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            if not _is_dono_bot(interaction.user.id):
                await interaction.response.send_message(
                    "❌ Apenas o dono do bot pode editar títulos.", ephemeral=True
                )
                return

            catalogo = dados_bot.setdefault("titulos_catalogo", {})
            chave_antiga = self.titulo_atual_input.value.strip().lower()
            item = catalogo.get(chave_antiga)

            if not item:
                await interaction.response.send_message(
                    f"❌ Título `{self.titulo_atual_input.value.strip()}` não encontrado.",
                    ephemeral=True,
                )
                return

            nome_final = (
                self.novo_nome_input.value.strip()[:36]
                if self.novo_nome_input.value.strip()
                else item["nome"]
            )
            raw_icone = self.novo_icone_input.value.strip()
            if raw_icone:
                icone_final = (
                    ""
                    if raw_icone.lower() in ("nenhum", "none", "off", "remover")
                    else raw_icone[:16]
                )
            else:
                icone_final = item.get("icone", "")

            rar_final = (
                normalizar_raridade(
                    self.nova_raridade_input.value, item.get("raridade", "comum")
                )
                if self.nova_raridade_input.value.strip()
                else normalizar_raridade(item.get("raridade"), "comum")
            )
            rar_info = obter_info_raridade(rar_final)

            chave_nova = nome_final.lower()
            if chave_nova != chave_antiga:
                del catalogo[chave_antiga]

            catalogo[chave_nova] = {
                "nome": nome_final,
                "icone": icone_final,
                "raridade": rar_final,
                "descricao": item.get("descricao", ""),
                **({"evento_id": self.evento_input.value.strip().lower()} if self.evento_input.value.strip() else {}),
            }
            evento_novo = self.evento_id
            if evento_novo and evento_novo not in obter_eventos_registrados():
                raise ValueError("Evento não encontrado na lista de eventos registrados.")
            dados_bot.setdefault("shop_prices", {}).setdefault("titulos", {})[
                chave_nova
            ] = preco_padrao_raridade(rar_final)
            salvar_json(ARQUIVO_DADOS, dados_bot)

            exibicao = formatar_titulo_com_icone(nome_final, icone_final)
            await interaction.response.send_message(
                f"✅ Título atualizado: **{exibicao}** • Raridade: {rar_info['icone']} **{rar_info['nome']}**",
                ephemeral=True,
            )
        except Exception as e:
            msg = f"❌ Erro ao editar título: `{e}`"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)
class ModalRemoverTitulo(discord.ui.Modal, title="Remover Título"):
    def __init__(self, titulo_id: str = ""):
        super().__init__()
        if titulo_id:
            self.nome_input.default = titulo_id[:36]

    nome_input = discord.ui.TextInput(
        label="Nome do título para remover",
        placeholder="Digite o nome do título",
        max_length=36,
        required=True,
    )

    async def on_submit(self, interaction: discord.Interaction):
        if not _is_dono_bot(interaction.user.id):
            await interaction.response.send_message(
                "❌ Apenas o dono do bot pode remover títulos.", ephemeral=True
            )
            return

        catalogo = dados_bot.setdefault("titulos_catalogo", {})
        chave = self.nome_input.value.strip().lower()
        removido = catalogo.pop(chave, None)

        if not removido:
            await interaction.response.send_message(
                f"❌ Título `{self.nome_input.value.strip()}` não encontrado.",
                ephemeral=True,
            )
            return

        salvar_json(ARQUIVO_DADOS, dados_bot)
        exibicao = formatar_titulo_com_icone(
            removido.get("nome", chave), removido.get("icone", "")
        )
        await interaction.response.send_message(
            f"🗑️ Título removido: **{exibicao}**", ephemeral=True
        )
class SeletorTituloAdminView(discord.ui.View):
    def __init__(self, autor_id: int, acao: str, catalogo: dict, pagina: int = 0):
        super().__init__(timeout=180)
        self.autor_id, self.acao, self.catalogo = autor_id, acao, catalogo
        self.pagina = max(0, int(pagina))
        itens = [(k, v) for k, v in catalogo.items() if isinstance(v, dict)]
        self.total_paginas = max(1, (len(itens) + 9) // 10)
        self.pagina = min(self.pagina, self.total_paginas - 1)
        pagina_itens = itens[self.pagina * 10:(self.pagina + 1) * 10]
        if pagina_itens:
            opcoes = [discord.SelectOption(label=str(v.get("nome", k))[:100], value=k) for k, v in pagina_itens]
            select = discord.ui.Select(placeholder="Selecione um título", options=opcoes, row=0)
            async def selecionar(interaction: discord.Interaction):
                if interaction.user.id != self.autor_id:
                    await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
                chave = select.values[0]
                if self.acao == "editar":
                    await interaction.response.send_message("🎉 Selecione o evento associado ao título (ou loja normal):",
                        view=EventoAssociarView(self.autor_id, lambda evento: ModalEditarTitulo(evento, chave)), ephemeral=True)
                else:
                    await interaction.response.send_modal(ModalRemoverTitulo(chave))
            select.callback = selecionar
            self.add_item(select)
        anterior = discord.ui.Button(label="Anterior", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina <= 0)
        proximo = discord.ui.Button(label="Próxima", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina >= self.total_paginas - 1)
        async def mudar(interaction: discord.Interaction, delta: int):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
            await interaction.response.edit_message(view=SeletorTituloAdminView(self.autor_id, self.acao, self.catalogo, self.pagina + delta))
        anterior.callback = lambda i: mudar(i, -1)
        proximo.callback = lambda i: mudar(i, 1)
        self.add_item(anterior); self.add_item(proximo)


class MenuTituloView(discord.ui.View):
    def __init__(self, autor_id: int):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self._montar_select_titulos()

    def _montar_select_titulos(self) -> None:
        catalogo = dados_bot.get("titulos_catalogo", {})
        if not isinstance(catalogo, dict) or not catalogo:
            return

        opcoes: list[discord.SelectOption] = []
        for chave, info in list(catalogo.items())[:25]:
            if not isinstance(info, dict):
                continue
            nome_tit = info.get("nome", chave)
            icone_tit = (info.get("icone") or "").strip()
            rar_info = obter_info_raridade(info.get("raridade", "comum"))
            desc_tit = (info.get("descricao") or "").strip()

            emoji_option = None
            if icone_tit and not icone_tit.startswith("<"):
                emoji_option = icone_tit

            label_txt = f"[{rar_info['nome']}] {nome_tit}"[:100]
            if icone_tit and icone_tit.startswith("<"):
                label_txt = f"{icone_tit} [{rar_info['nome']}] {nome_tit}"[:100]

            opcoes.append(
                discord.SelectOption(
                    label=label_txt,
                    value=chave,
                    description=(desc_tit or "Equipar este título no perfil")[:100],
                    emoji=emoji_option,
                )
            )

        if opcoes:
            select = discord.ui.Select(
                placeholder="Escolha um título para equipar no seu perfil...",
                options=opcoes,
                row=0,
            )

            async def ao_selecionar(interaction: discord.Interaction):
                if interaction.user.id != self.autor_id:
                    await interaction.response.send_message(
                        "ℹ️ Apenas quem abriu este menu pode equipar um título aqui.",
                        ephemeral=True,
                    )
                    return

                chave_esc = select.values[0]
                item = obter_titulo_catalogo(chave_esc)
                if not item:
                    await interaction.response.send_message(
                        "❌ Título não encontrado no catálogo.", ephemeral=True
                    )
                    return

                perfil = get_profile_user(interaction.user.id)
                perfil["titulo"] = item["nome"]
                perfil["titulo_icone"] = item.get("icone", "")
                salvar_json(ARQUIVO_DADOS, dados_bot)

                exibicao = formatar_titulo_com_icone(
                    item["nome"], item.get("icone", "")
                )
                await interaction.response.send_message(
                    f"✅ Título equipado no seu perfil: **{exibicao}**",
                    ephemeral=True,
                )

            select.callback = ao_selecionar
            self.add_item(select)

    @discord.ui.button(
        label="Criar",
        style=discord.ButtonStyle.success,
        emoji="➕",
        custom_id="titulo_menu_criar",
        row=1,
    )
    async def btn_criar(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if not _is_dono_bot(interaction.user.id):
            await interaction.response.send_message(
                "❌ Apenas o dono do bot pode criar títulos.", ephemeral=True
            )
            return
        await interaction.response.send_message(
            "🎉 Selecione o evento ao qual este título pertencerá:",
            view=EventoAssociarView(self.autor_id, lambda evento: ModalCriarTitulo(evento)),
            ephemeral=True,
        )

    @discord.ui.button(
        label="Editar",
        style=discord.ButtonStyle.primary,
        emoji="✏️",
        custom_id="titulo_menu_editar",
        row=1,
    )
    async def btn_editar(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if not _is_dono_bot(interaction.user.id):
            await interaction.response.send_message(
                "❌ Apenas o dono do bot pode editar títulos.", ephemeral=True
            )
            return
        catalogo = dados_bot.get("titulos_catalogo", {})
        if not catalogo:
            await interaction.response.send_message("Não existem títulos cadastrados.", ephemeral=True); return
        await interaction.response.send_message("Selecione o título que deseja editar (10 por página):", view=SeletorTituloAdminView(self.autor_id, "editar", catalogo), ephemeral=True)

    @discord.ui.button(
        label="Remover",
        style=discord.ButtonStyle.danger,
        emoji="🗑️",
        custom_id="titulo_menu_remover",
        row=1,
    )
    async def btn_remover(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        if not _is_dono_bot(interaction.user.id):
            await interaction.response.send_message(
                "❌ Apenas o dono do bot pode remover títulos.", ephemeral=True
            )
            return
        catalogo = dados_bot.get("titulos_catalogo", {})
        if not catalogo:
            await interaction.response.send_message("Não existem títulos cadastrados.", ephemeral=True); return
        await interaction.response.send_message("Selecione o título que deseja remover (10 por página):", view=SeletorTituloAdminView(self.autor_id, "remover", catalogo), ephemeral=True)
def montar_embed_menu_titulo(user_id: int) -> discord.Embed:
    catalogo = dados_bot.get("titulos_catalogo", {})
    perfil = get_profile_user(user_id)
    titulo_atual = formatar_titulo_com_icone(
        perfil.get("titulo", "Explorador do Servidor"),
        perfil.get("titulo_icone", ""),
    )

    if isinstance(catalogo, dict) and catalogo:
        linhas = []
        for info in catalogo.values():
            if not isinstance(info, dict):
                continue
            rar_info = obter_info_raridade(info.get("raridade", "comum"))
            tit_fmt = formatar_titulo_com_icone(info.get("nome", ""), info.get("icone", ""))
            desc_fmt = (
                f" — *{info.get('descricao')}*"
                if (info.get("descricao") or "").strip()
                else ""
            )
            linhas.append(
                f"• {rar_info['icone']} **{tit_fmt}** (`{rar_info['nome']}`){desc_fmt}"
            )
        lista_txt = "\n".join(linhas[:20])
    else:
        lista_txt = "*Nenhum título cadastrado no catálogo ainda.*"

    permissao_txt = (
        "👑 **Modo Dono:** use os botões **Criar**, **Editar** e **Remover** (com raridade)."
        if _is_dono_bot(user_id)
        else "👤 Selecione um título no menu abaixo para equipar no seu perfil."
    )

    return discord.Embed(
        title="🏷️ Menu de Títulos",
        description=(
            f"**Seu título atual:** {titulo_atual}\n"
            f"{permissao_txt}\n\n"
            f"**Títulos disponíveis:**\n{lista_txt}"
        ),
        color=discord.Color.gold(),
    )
async def enviar_ranking_top5(
    interaction: discord.Interaction,
    modo: str = "xp",
    escopo: str = "local",
    posicao_inicial: int = 1,
):
    await interaction.response.defer()
    pos_clamp = max(1, min(MAX_POSICAO_RANKING, int(posicao_inicial)))
    pagina_inicial = (pos_clamp - 1) // TAMANHO_PAGINA_RANKING

    view = PaginacaoRankingView(
        autor_id=interaction.user.id,
        modo=modo,
        escopo=escopo,
        pagina=pagina_inicial,
    )
    arquivo, legenda, _ = await _construir_arquivo_e_legenda_ranking(
        guild=interaction.guild,
        modo=modo,
        escopo=escopo,
        pagina=pagina_inicial,
    )
    await interaction.followup.send(content=legenda, file=arquivo, view=view)
class ReactionRoleView(discord.ui.View):
    def __init__(self, opcoes: Optional[list[dict]] = None):
        super().__init__(timeout=None)
        if opcoes:
            for idx, item in enumerate(opcoes[:5]):
                btn = discord.ui.Button(
                    label=str(item["label"])[:80],
                    emoji=item.get("emoji") or None,
                    style=discord.ButtonStyle.secondary,
                    custom_id=f"rr_role_{item['role_id']}_{idx}",
                    row=idx,  # Um botão por linha evita cortes em nomes longos de cargos.
                )
                btn.callback = self._criar_callback(item["role_id"], item["label"])
                self.add_item(btn)

    def _criar_callback(self, role_id: int, label: str):
        async def callback(interaction: discord.Interaction):
            cargo = interaction.guild.get_role(role_id)
            if not cargo:
                await interaction.response.send_message(
                    "❌ Cargo não encontrado no servidor.", ephemeral=True
                )
                return

            membro = interaction.user
            if not isinstance(membro, discord.Member):
                return

            try:
                if cargo in membro.roles:
                    await membro.remove_roles(cargo, reason="Reaction Role toggle")
                    await interaction.response.send_message(
                        f"➖ Cargo **{cargo.name}** removido!", ephemeral=True
                    )
                else:
                    await membro.add_roles(cargo, reason="Reaction Role toggle")
                    await interaction.response.send_message(
                        f"➕ Cargo **{cargo.name}** adicionado!", ephemeral=True
                    )
            except discord.Forbidden:
                await interaction.response.send_message(
                    "❌ Não tenho permissão para gerenciar esse cargo (verifique a hierarquia dos cargos).",
                    ephemeral=True,
                )

        return callback
def _garantir_cfg_ticket(guild_id: int) -> dict:
    cfg = config_tickets.setdefault(str(guild_id), {})
    if "opcoes" not in cfg or not isinstance(cfg["opcoes"], list) or not cfg["opcoes"]:
        cfg["opcoes"] = [
            {"label": "Suporte Geral", "value": "suporte", "emoji": "🛠️", "description": "Dúvidas e ajuda técnica"},
            {"label": "Denúncias", "value": "denuncia", "emoji": "🚨", "description": "Reportar quebra de regras"},
            {"label": "Financeiro / VIP", "value": "financeiro", "emoji": "💎", "description": "Assuntos sobre doações ou benefícios"},
        ]
    cfg.setdefault("titulo", "🎫 Central de Atendimento")
    cfg.setdefault(
        "descricao",
        "Precisa de ajuda, quer fazer uma denúncia ou tirar dúvidas?\nSelecione o motivo abaixo para abrir um ticket privado com nossa equipe.",
    )
    cfg.setdefault("cor", "#5865F2")
    cfg.setdefault("thumbnail", "")
    cfg.setdefault("imagem", "")
    return cfg
def _normalizar_slug_opcao(texto: str) -> str:
    limpo = (texto or "").strip().lower()
    for a, b in (
        ("á", "a"), ("à", "a"), ("ã", "a"), ("â", "a"),
        ("é", "e"), ("ê", "e"), ("í", "i"),
        ("ó", "o"), ("ô", "o"), ("õ", "o"),
        ("ú", "u"), ("ç", "c"),
    ):
        limpo = limpo.replace(a, b)
    return re.sub(r"[^a-z0-9_-]+", "-", limpo).strip("-_")[:32]
def _validar_emoji_ui(emoji_str: Optional[str]) -> Optional[str]:
    em = (emoji_str or "").strip()
    if not em or em.startswith("<"):
        return None
    em_limpo = em.replace("\ufe0f", "").strip()
    return em_limpo if (em_limpo and len(em_limpo) <= 8) else None
def montar_embed_painel_ticket(guild: discord.Guild, cfg: dict) -> discord.Embed:
    embed = discord.Embed(
        title=(cfg.get("titulo") or "🎫 Central de Atendimento")[:256],
        description=(cfg.get("descricao") or "")[:4096],
        color=parse_cor_discord(cfg.get("cor") or "#5865F2"),
    )
    thumb = (cfg.get("thumbnail") or "").strip()
    img = (cfg.get("imagem") or "").strip()
    if thumb.startswith(("http://", "https://")):
        embed.set_thumbnail(url=thumb)
    if img.startswith(("http://", "https://")):
        embed.set_image(url=img)
    embed.set_footer(text=guild.name)
    return embed
async def _sincronizar_painel_ticket_se_existir(guild: discord.Guild, cfg: dict) -> bool:
    canal_id = cfg.get("canal_painel_id")
    msg_id = cfg.get("mensagem_painel_id")
    if not canal_id or not msg_id:
        return False
    canal = guild.get_channel(int(canal_id))
    if not isinstance(canal, discord.TextChannel):
        return False
    try:
        msg = await canal.fetch_message(int(msg_id))
        await msg.edit(embed=montar_embed_painel_ticket(guild, cfg), view=PainelTicketView(cfg.get("opcoes")))
        return True
    except discord.HTTPException:
        return False
class PainelTicketView(discord.ui.View):
    def __init__(self, opcoes: Optional[list[dict]] = None):
        super().__init__(timeout=None)
        padrao = [
            {"label": "Suporte Geral", "value": "suporte", "emoji": "🛠️", "description": "Dúvidas e ajuda técnica"},
            {"label": "Denúncias", "value": "denuncia", "emoji": "🚨", "description": "Reportar quebra de regras"},
            {"label": "Financeiro / VIP", "value": "financeiro", "emoji": "💎", "description": "Assuntos sobre doações ou benefícios"},
        ]
        lista_opcoes = opcoes if (isinstance(opcoes, list) and opcoes) else padrao
        select_options: list[discord.SelectOption] = []
        for item in lista_opcoes[:25]:
            if not isinstance(item, dict):
                continue
            label = (item.get("label") or "Atendimento").strip()[:100]
            value = _normalizar_slug_opcao(item.get("value") or label) or "suporte"
            desc = (item.get("description") or "Abrir atendimento").strip()[:100]
            emoji_ui = _validar_emoji_ui(item.get("emoji"))
            select_options.append(
                discord.SelectOption(
                    label=label,
                    value=value[:100],
                    description=desc or "Abrir atendimento",
                    emoji=emoji_ui,
                )
            )
        if not select_options:
            select_options = [
                discord.SelectOption(
                    label="Suporte Geral",
                    value="suporte",
                    description="Dúvidas e ajuda técnica",
                    emoji="🛠️",
                )
            ]
        select = discord.ui.Select(
            custom_id="ticket_select_motivo",
            placeholder="Escolha o assunto do atendimento...",
            min_values=1,
            max_values=1,
            options=select_options,
        )
        select.callback = self._ao_abrir_ticket
        self.add_item(select)

    async def _ao_abrir_ticket(self, interaction: discord.Interaction):
        guild = interaction.guild
        if not guild:
            return
        select_component = self.children[0]
        motivo_escolhido = (
            select_component.values[0]
            if isinstance(select_component, discord.ui.Select) and select_component.values
            else "suporte"
        )
        cfg = _garantir_cfg_ticket(guild.id)
        if "categoria_id" not in cfg or "cargo_id" not in cfg:
            await interaction.response.send_message(
                "❌ O sistema de tickets ainda não foi configurado por um administrador.",
                ephemeral=True,
            )
            return
        canal_existente = discord.utils.get(guild.text_channels, topic=f"ticket-{interaction.user.id}")
        if canal_existente:
            await interaction.response.send_message(
                f"⚠️ Você já possui um ticket aberto em {canal_existente.mention}!",
                ephemeral=True,
            )
            return
        # A criação do canal pode levar alguns segundos; defer evita expirar a interação.
        await interaction.response.defer(ephemeral=True, thinking=True)
        categoria = guild.get_channel(cfg["categoria_id"])
        cargo_staff = guild.get_role(cfg["cargo_id"])
        label_motivo = motivo_escolhido.capitalize()
        for op in cfg.get("opcoes", []):
            if isinstance(op, dict) and _normalizar_slug_opcao(op.get("value", "")) == motivo_escolhido:
                label_motivo = (op.get("label") or label_motivo).strip()
                break
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True),
        }
        if cargo_staff:
            overwrites[cargo_staff] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True)
        nome_canal = _normalizar_slug_opcao(f"{motivo_escolhido}-{interaction.user.name}") or f"ticket-{interaction.user.id}"
        canal_ticket = await guild.create_text_channel(
            name=nome_canal[:100],
            category=categoria if isinstance(categoria, discord.CategoryChannel) else None,
            topic=f"ticket-{interaction.user.id}",
            overwrites=overwrites,
        )
        embed = discord.Embed(
            title=f"🎫 Ticket — {label_motivo}",
            description=(
                f"Olá {interaction.user.mention}, explique seu problema com o máximo de detalhes possível.\n"
                f"Um membro da equipe ({cargo_staff.mention if cargo_staff else 'Staff'}) responderá em breve."
            ),
            color=parse_cor_discord(cfg.get("cor") or "#57F287"),
        )
        await canal_ticket.send(
            content=f"{interaction.user.mention} {cargo_staff.mention if cargo_staff else ''}",
            embed=embed,
            view=ControleTicketView(),
        )
        await interaction.followup.send(
            f"✅ Seu ticket foi criado: {canal_ticket.mention}",
            ephemeral=True,
        )
class ControleTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Assumir Ticket", style=discord.ButtonStyle.primary, emoji="🙋‍♂️", custom_id="ticket_assumir", row=0)
    async def assumir(self, interaction: discord.Interaction, button: discord.ui.Button):
        button.disabled = True
        button.label = f"Assumido por {interaction.user.display_name}"
        await interaction.response.edit_message(view=self)
        await interaction.channel.send(f"👮‍♂️ {interaction.user.mention} assumiu este atendimento!")

    @discord.ui.button(label="Fechar Ticket", style=discord.ButtonStyle.danger, emoji="🔒", custom_id="ticket_fechar", row=1)
    async def fechar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("🔒 Gerando transcrição e fechando o ticket em 5 segundos...")
        guild = interaction.guild
        canal = interaction.channel
        cfg = _garantir_cfg_ticket(guild.id)
        canal_logs_id = cfg.get("canal_logs_id")
        if canal_logs_id and isinstance(canal, discord.TextChannel):
            canal_logs = guild.get_channel(canal_logs_id)
            if isinstance(canal_logs, discord.TextChannel):
                linhas = [
                    f"=== TRANSCRIÇÃO DO TICKET: #{canal.name} ===",
                    f"Servidor: {guild.name} ({guild.id})",
                    f"Fechado por: {interaction.user} ({interaction.user.id})",
                    "=" * 45,
                    "",
                ]
                async for msg in canal.history(limit=None, oldest_first=True):
                    linhas.append(
                        f"[{msg.created_at.strftime('%d/%m/%Y %H:%M:%S')}] {msg.author}: {msg.content or '[Embed / Arquivo]'}"
                    )
                arquivo_log = discord.File(
                    fp=io.BytesIO("\n".join(linhas).encode("utf-8")),
                    filename=f"transcricao-{canal.name}.txt",
                )
                embed_log = discord.Embed(title="📑 Ticket Fechado", color=discord.Color.red())
                embed_log.add_field(name="Canal", value=canal.name, inline=True)
                embed_log.add_field(name="Fechado por", value=interaction.user.mention, inline=True)
                await canal_logs.send(embed=embed_log, file=arquivo_log)
        await asyncio.sleep(5)
        if canal:
            await canal.delete(reason=f"Ticket fechado por {interaction.user}")
class ModalTicketVisual(discord.ui.Modal, title="Editar Visual do Painel"):
    titulo_input = discord.ui.TextInput(
        label="Título do painel",
        placeholder="Ex: 🎫 Central de Atendimento",
        max_length=256,
        required=False,
    )
    descricao_input = discord.ui.TextInput(
        label="Descrição do painel",
        style=discord.TextStyle.paragraph,
        placeholder="Ex: Selecione o motivo abaixo.",
        max_length=4000,
        required=False,
    )
    cor_input = discord.ui.TextInput(
        label="Cor HEX (ex: #5865F2)",
        placeholder="#5865F2",
        max_length=10,
        required=False,
    )
    thumb_img_input = discord.ui.TextInput(
        label="Thumbnail URL ('nenhum' remove)",
        placeholder="https://... ou nenhum",
        max_length=500,
        required=False,
    )
    banner_img_input = discord.ui.TextInput(
        label="Imagem/Banner URL ('nenhum' remove)",
        placeholder="https://... ou nenhum",
        max_length=500,
        required=False,
    )

    def __init__(self, guild: discord.Guild):
        super().__init__()
        self.guild = guild
        cfg = _garantir_cfg_ticket(guild.id)
        self.titulo_input.default = str(cfg.get("titulo") or "")[:256]
        self.descricao_input.default = str(cfg.get("descricao") or "")[:4000]
        self.cor_input.default = str(cfg.get("cor") or "#5865F2")[:10]
        self.thumb_img_input.default = str(cfg.get("thumbnail") or "")[:500]
        self.banner_img_input.default = str(cfg.get("imagem") or "")[:500]

    async def on_submit(self, interaction: discord.Interaction):
        cfg = _garantir_cfg_ticket(self.guild.id)
        alteracoes: list[str] = []
        if self.titulo_input.value.strip():
            cfg["titulo"] = self.titulo_input.value.strip()[:256]
            alteracoes.append(f"Título: **{cfg['titulo']}**")
        if self.descricao_input.value.strip():
            cfg["descricao"] = self.descricao_input.value.strip()[:4096]
            alteracoes.append("Descrição atualizada")
        if self.cor_input.value.strip():
            if not re.fullmatch(r"#?[0-9a-fA-F]{6}", self.cor_input.value.strip()):
                await interaction.response.send_message("❌ Cor HEX inválida (ex: `#5865F2`).", ephemeral=True)
                return
            c = self.cor_input.value.strip().upper()
            cfg["cor"] = c if c.startswith("#") else f"#{c}"
            alteracoes.append(f"Cor: `{cfg['cor']}`")
        t_val = self.thumb_img_input.value.strip()
        if t_val:
            cfg["thumbnail"] = "" if t_val.lower() in ("nenhum", "none", "off", "remover") else t_val
            alteracoes.append(f"Thumbnail: `{'removida' if not cfg['thumbnail'] else cfg['thumbnail']}`")
        b_val = self.banner_img_input.value.strip()
        if b_val:
            cfg["imagem"] = "" if b_val.lower() in ("nenhum", "none", "off", "remover") else b_val
            alteracoes.append(f"Imagem: `{'removida' if not cfg['imagem'] else cfg['imagem']}`")

        salvar_json(ARQUIVO_CONFIG, config_tickets)
        sincronizado = await _sincronizar_painel_ticket_se_existir(self.guild, cfg)
        sync_txt = "\n🔄 Painel existente atualizado!" if sincronizado else ""
        resumo = "\n• ".join(alteracoes) if alteracoes else "Nenhuma alteração feita"
        preview = montar_embed_painel_ticket(self.guild, cfg)
        await interaction.response.send_message(
            content=f"✅ Visual salvo:\n• {resumo}{sync_txt}\n\n👁️ **Pré-visualização do painel:**",
            embed=preview,
            ephemeral=True,
        )
class ModalAdicionarOpcaoTicket(discord.ui.Modal, title="Adicionar Opção ao Ticket"):
    nome_input = discord.ui.TextInput(label="Nome da opção", placeholder="Ex: Suporte Técnico", max_length=100, required=True)
    desc_input = discord.ui.TextInput(label="Descrição curta", placeholder="Ex: Ajuda com bugs ou conta", max_length=100, required=False)
    emoji_input = discord.ui.TextInput(label="Emoji (opcional)", placeholder="Ex: 🛠️", max_length=16, required=False)
    codigo_input = discord.ui.TextInput(label="Código/slug (opcional)", placeholder="Ex: suporte-tecnico", max_length=32, required=False)

    def __init__(self, guild: discord.Guild):
        super().__init__()
        self.guild = guild

    async def on_submit(self, interaction: discord.Interaction):
        cfg = _garantir_cfg_ticket(self.guild.id)
        opcoes = cfg.setdefault("opcoes", [])
        if len(opcoes) >= 25:
            await interaction.response.send_message("❌ Limite máximo de 25 opções atingido.", ephemeral=True)
            return
        label = self.nome_input.value.strip()[:100]
        slug = _normalizar_slug_opcao(self.codigo_input.value or label)
        if not label or not slug:
            await interaction.response.send_message("❌ Nome ou código inválido.", ephemeral=True)
            return
        if any(_normalizar_slug_opcao(o.get("value", "")) == slug or (o.get("label") or "").lower() == label.lower() for o in opcoes):
            await interaction.response.send_message(f"⚠️ A opção **`{label}`** já existe.", ephemeral=True)
            return
        opcoes.append({
            "label": label,
            "value": slug,
            "emoji": self.emoji_input.value.strip()[:16],
            "description": (self.desc_input.value.strip() or "Abrir atendimento deste assunto")[:100],
        })
        salvar_json(ARQUIVO_CONFIG, config_tickets)
        sincronizado = await _sincronizar_painel_ticket_se_existir(self.guild, cfg)
        sync_txt = "\n🔄 Painel atualizado!" if sincronizado else ""
        await interaction.response.send_message(f"✅ Opção **`{label}`** (`{slug}`) adicionada!{sync_txt}", ephemeral=True)
class ModalRemoverOpcaoTicket(discord.ui.Modal, title="Remover Opção do Ticket"):
    alvo_input = discord.ui.TextInput(
        label="Nome ou código da opção a remover",
        placeholder="Ex: Denúncias ou denuncia",
        max_length=100,
        required=True,
    )

    def __init__(self, guild: discord.Guild):
        super().__init__()
        self.guild = guild

    async def on_submit(self, interaction: discord.Interaction):
        cfg = _garantir_cfg_ticket(self.guild.id)
        opcoes = cfg.setdefault("opcoes", [])
        alvo = self.alvo_input.value.strip()
        slug_alvo = _normalizar_slug_opcao(alvo)
        antes = len(opcoes)
        opcoes[:] = [
            o for o in opcoes
            if not (
                (slug_alvo and _normalizar_slug_opcao(o.get("value", "")) == slug_alvo)
                or (o.get("label") or "").strip().lower() == alvo.lower()
            )
        ]
        if len(opcoes) == antes:
            await interaction.response.send_message(f"❌ Opção `{alvo}` não encontrada.", ephemeral=True)
            return
        salvar_json(ARQUIVO_CONFIG, config_tickets)
        sincronizado = await _sincronizar_painel_ticket_se_existir(self.guild, cfg)
        sync_txt = "\n🔄 Painel atualizado!" if sincronizado else ""
        await interaction.response.send_message(f"🗑️ Opção **`{alvo}`** removida!{sync_txt}", ephemeral=True)
class MenuTicketCompletoView(discord.ui.View):
    def __init__(self, guild: discord.Guild):
        super().__init__(timeout=180)
        self.guild = guild

    @discord.ui.select(
        cls=discord.ui.ChannelSelect,
        channel_types=[discord.ChannelType.category],
        placeholder="1. Categoria onde os tickets serão abertos",
        min_values=1,
        max_values=1,
        row=0,
    )
    async def select_categoria(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        cfg = _garantir_cfg_ticket(self.guild.id)
        cfg["categoria_id"] = select.values[0].id
        salvar_json(ARQUIVO_CONFIG, config_tickets)
        await interaction.response.send_message(f"✅ Categoria: **{select.values[0].name}**", ephemeral=True)

    @discord.ui.select(
        cls=discord.ui.RoleSelect,
        placeholder="2. Cargo da Equipe (Staff) que verá os tickets",
        min_values=1,
        max_values=1,
        row=1,
    )
    async def select_cargo(self, interaction: discord.Interaction, select: discord.ui.RoleSelect):
        cfg = _garantir_cfg_ticket(self.guild.id)
        cfg["cargo_id"] = select.values[0].id
        salvar_json(ARQUIVO_CONFIG, config_tickets)
        await interaction.response.send_message(f"✅ Cargo Staff: {select.values[0].mention}", ephemeral=True)

    @discord.ui.select(
        cls=discord.ui.ChannelSelect,
        channel_types=[discord.ChannelType.text],
        placeholder="3. Canal do painel de atendimento",
        min_values=1,
        max_values=1,
        row=2,
    )
    async def select_canal_painel(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        cfg = _garantir_cfg_ticket(self.guild.id)
        cfg["canal_painel_id"] = select.values[0].id
        salvar_json(ARQUIVO_CONFIG, config_tickets)
        await interaction.response.send_message(f"✅ Canal do painel: {select.values[0].mention}", ephemeral=True)

    @discord.ui.select(
        cls=discord.ui.ChannelSelect,
        channel_types=[discord.ChannelType.text],
        placeholder="4. Canal de logs (transcrições ao fechar)",
        min_values=1,
        max_values=1,
        row=3,
    )
    async def select_canal_logs(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        cfg = _garantir_cfg_ticket(self.guild.id)
        cfg["canal_logs_id"] = select.values[0].id
        salvar_json(ARQUIVO_CONFIG, config_tickets)
        await interaction.response.send_message(f"✅ Canal de logs: {select.values[0].mention}", ephemeral=True)

    @discord.ui.button(label="Visual", style=discord.ButtonStyle.secondary, emoji="🎨", row=4)
    async def btn_visual(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalTicketVisual(self.guild))

    @discord.ui.button(label="+ Opção", style=discord.ButtonStyle.primary, emoji="➕", row=4)
    async def btn_add_opcao(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalAdicionarOpcaoTicket(self.guild))

    @discord.ui.button(label="- Opção", style=discord.ButtonStyle.secondary, emoji="➖", row=4)
    async def btn_rem_opcao(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ModalRemoverOpcaoTicket(self.guild))

    @discord.ui.button(label="Opções", style=discord.ButtonStyle.secondary, emoji="📋", row=4)
    async def btn_ver_opcoes(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = _garantir_cfg_ticket(self.guild.id)
        opcoes = cfg.get("opcoes", [])
        if not opcoes:
            await interaction.response.send_message("ℹ️ Nenhuma opção cadastrada.", ephemeral=True)
            return
        linhas = [f"• {o.get('emoji') or '🎫'} **{o.get('label')}** (`{o.get('value')}`)" for o in opcoes]
        await interaction.response.send_message("📋 **Opções do Ticket:**\n" + "\n".join(linhas), ephemeral=True)

    @discord.ui.button(label="Publicar", style=discord.ButtonStyle.green, emoji="📩", row=4)
    async def btn_publicar(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = _garantir_cfg_ticket(self.guild.id)
        if not all(k in cfg for k in ("categoria_id", "cargo_id", "canal_painel_id")):
            await interaction.response.send_message(
                "⚠️ Configure **Categoria**, **Cargo Staff** e **Canal do painel** antes de publicar!",
                ephemeral=True,
            )
            return
        canal = self.guild.get_channel(int(cfg["canal_painel_id"]))
        if not isinstance(canal, discord.TextChannel):
            await interaction.response.send_message("❌ Canal do painel não encontrado.", ephemeral=True)
            return
        msg_painel = await canal.send(embed=montar_embed_painel_ticket(self.guild, cfg), view=PainelTicketView(cfg.get("opcoes")))
        cfg["mensagem_painel_id"] = msg_painel.id
        salvar_json(ARQUIVO_CONFIG, config_tickets)
        await interaction.response.send_message(f"🚀 Painel publicado em {canal.mention}!", ephemeral=True)
def calcular_entradas_membro(
    membro: discord.Member, bonus_cargos: dict[str, int]
) -> int:
    entradas = 1
    for cargo in membro.roles:
        bonus = int(bonus_cargos.get(str(cargo.id), 0))
        if bonus > 0:
            entradas += bonus
    return max(1, entradas)
def total_tickets_sorteio(participantes_map: dict[str, int]) -> int:
    return sum(max(0, int(qtd)) for qtd in participantes_map.values())
def parse_cor_discord(cor_str: Optional[str]) -> discord.Color:
    if not cor_str:
        return discord.Color.fuchsia()
    r, g, b = parse_hex_color(cor_str, fallback=(217, 70, 239))
    return discord.Color.from_rgb(r, g, b)
def montar_embed_sorteio(guild: discord.Guild, dados_g: dict) -> discord.Embed:
    premio = dados_g.get("premio", "Prêmio")
    descricao_extra = (dados_g.get("descricao") or "").strip()
    vencedores = int(dados_g.get("vencedores", 1))
    fim_ts = int(dados_g.get("fim_ts", 0))
    organizador_id = int(dados_g.get("organizador_id", dados_g.get("criador_id", 0)))
    ativo = bool(dados_g.get("ativo", True))
    vencedores_ids = dados_g.get("vencedores_ids", [])
    participantes_map: dict[str, int] = dados_g.get("participantes", {})
    requisitos_ids: list[int] = [int(x) for x in dados_g.get("requisitos_ids", [])]
    bonus_cargos: dict[str, int] = dados_g.get("bonus_cargos", {})

    linhas = []
    if descricao_extra:
        linhas.append(descricao_extra)
        linhas.append("")

    if ativo:
        linhas.append("Clique no botão abaixo para participar!")
        linhas.append(f"⏳ Encerra: <t:{fim_ts}:R> (<t:{fim_ts}:f>)")
    else:
        if vencedores_ids:
            mencoes = ", ".join(f"<@{uid}>" for uid in vencedores_ids)
            linhas.append("🏁 **Sorteio encerrado!**")
            linhas.append(f"🏆 Vencedor(es): {mencoes}")
        else:
            linhas.append("🏁 **Sorteio encerrado sem participantes válidos.**")

    linhas.append(f"🏆 Vencedores: **{vencedores}**")
    linhas.append(
        f"🎟️ Entradas registradas: **{total_tickets_sorteio(participantes_map)}** "
        f"(*{len(participantes_map)} participante(s)*)"
    )
    linhas.append(f"👤 Organizado por: <@{organizador_id}>")

    if requisitos_ids:
        reqs_txt = ", ".join(f"<@&{rid}>" for rid in requisitos_ids)
        linhas.append(f"🔒 **Cargos obrigatórios:** {reqs_txt}")

    if bonus_cargos:
        bonus_txt = ", ".join(
            f"<@&{cid}>: **+{qtd}x**" for cid, qtd in bonus_cargos.items() if int(qtd) > 0
        )
        if bonus_txt:
            linhas.append(f"🎟️ **Entradas extras por cargo:** {bonus_txt}")

    cor = parse_cor_discord(dados_g.get("cor")) if ativo else discord.Color.dark_grey()
    embed = discord.Embed(
        title=f"🎉 SORTEIO: {premio}",
        description="\n".join(linhas),
        color=cor,
        timestamp=datetime.datetime.fromtimestamp(fim_ts, tz=datetime.timezone.utc)
        if fim_ts
        else discord.utils.utcnow(),
    )

    thumb_url = (dados_g.get("thumbnail_url") or dados_g.get("thumbnail") or "").strip()
    img_url = (dados_g.get("imagem_url") or dados_g.get("imagem") or "").strip()
    if thumb_url:
        embed.set_thumbnail(url=thumb_url)
    if img_url:
        embed.set_image(url=img_url)

    embed.set_footer(text=f"ID do Sorteio: {dados_g.get('id', '')}")
    return embed
def sortear_vencedores_ponderado(
    participantes_map: dict[str, int], qtd: int
) -> list[int]:
    pool_usuarios = [
        int(uid) for uid, entradas in participantes_map.items() if int(entradas) > 0
    ]
    if not pool_usuarios:
        return []

    escolhidos: list[int] = []
    disponiveis = list(pool_usuarios)

    while disponiveis and len(escolhidos) < qtd:
        pesos = [max(1, int(participantes_map.get(str(uid), 1))) for uid in disponiveis]
        ganhador = random.choices(disponiveis, weights=pesos, k=1)[0]
        escolhidos.append(ganhador)
        disponiveis.remove(ganhador)

    return escolhidos
class SorteioView(discord.ui.View):
    def __init__(
        self,
        giveaway_id: Optional[str] = None,
        total_tickets: int = 0,
        ativo: bool = True,
    ):
        super().__init__(timeout=None)
        self.giveaway_id = giveaway_id
        for item in self.children:
            if (
                isinstance(item, discord.ui.Button)
                and item.custom_id == "sorteio_participar"
            ):
                item.label = f"Participar ({total_tickets})"
                item.disabled = not ativo

    @discord.ui.button(
        label="Participar (0)",
        style=discord.ButtonStyle.success,
        emoji="🎉",
        custom_id="sorteio_participar",
    )
    async def participar(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        gid_key = self.giveaway_id or str(interaction.message.id)
        sorteios_guild = dados_bot["giveaways"].setdefault(str(interaction.guild.id), {})
        dados_g = sorteios_guild.get(gid_key)

        if not dados_g:
            await interaction.response.send_message(
                "❌ Dados deste sorteio não foram encontrados.", ephemeral=True
            )
            return

        if not dados_g.get("ativo", True):
            button.disabled = True
            await interaction.response.edit_message(view=self)
            await interaction.followup.send(
                "⏳ Este sorteio já foi encerrado.", ephemeral=True
            )
            return

        membro = interaction.user
        if not isinstance(membro, discord.Member):
            return

        participantes_map: dict[str, int] = dados_g.setdefault("participantes", {})
        uid_str = str(membro.id)

        if uid_str in participantes_map:
            del participantes_map[uid_str]
            salvar_json(ARQUIVO_DADOS, dados_bot)
            tot = total_tickets_sorteio(participantes_map)
            button.label = f"Participar ({tot})"
            await interaction.response.edit_message(
                embed=montar_embed_sorteio(interaction.guild, dados_g), view=self
            )
            await interaction.followup.send(
                "👋 Você saiu do sorteio.", ephemeral=True
            )
            return

        requisitos_ids = [int(x) for x in dados_g.get("requisitos_ids", [])]
        if requisitos_ids:
            ids_cargos_membro = {r.id for r in membro.roles}
            faltando = [rid for rid in requisitos_ids if rid not in ids_cargos_membro]
            if faltando:
                faltando_txt = ", ".join(f"<@&{rid}>" for rid in faltando)
                await interaction.response.send_message(
                    f"❌ Você não atende aos requisitos para participar. Cargo(s) necessário(s): {faltando_txt}",
                    ephemeral=True,
                )
                return

        entradas = calcular_entradas_membro(membro, dados_g.get("bonus_cargos", {}))
        participantes_map[uid_str] = entradas
        stats_conq = dados_bot.setdefault("conquistas_stats", {}).setdefault(uid_str, {})
        stats_conq["sorteio_participacoes"] = int(stats_conq.get("sorteio_participacoes", 0) or 0) + 1
        salvar_json(ARQUIVO_DADOS, dados_bot)
        bot.dispatch("conquista_verificar", membro.id)

        tot = total_tickets_sorteio(participantes_map)
        button.label = f"Participar ({tot})"
        await interaction.response.edit_message(
            embed=montar_embed_sorteio(interaction.guild, dados_g), view=self
        )
        await interaction.followup.send(
            f"🎉 Você entrou no sorteio com **{entradas} entrada(s)**! Boa sorte!",
            ephemeral=True,
        )
def montar_registro_participantes_sorteio(
    guild: discord.Guild, participantes_map: dict[str, int]
) -> tuple[str, int, int]:
    if not isinstance(participantes_map, dict) or not participantes_map:
        return "Nenhum participante registrou entrada neste sorteio.", 0, 0

    ordenados = sorted(
        (
            (str(uid), int(qtd))
            for uid, qtd in participantes_map.items()
            if int(qtd) > 0
        ),
        key=lambda item: item[1],
        reverse=True,
    )

    if not ordenados:
        return "Nenhum participante registrou entrada neste sorteio.", 0, 0

    linhas: list[str] = []
    total_entradas = 0

    for idx, (uid_str, qtd) in enumerate(ordenados, start=1):
        total_entradas += qtd
        membro = guild.get_member(int(uid_str)) if uid_str.isdigit() else None
        nome = membro.mention if membro else f"Usuário (`{uid_str}`)"
        palavra = "entrada" if qtd == 1 else "entradas"
        linhas.append(f"`{idx:02d}.` {nome} — **{qtd}** {palavra}")

    return "\n".join(linhas), len(ordenados), total_entradas
async def encerrar_sorteio_por_id(
    guild: discord.Guild,
    giveaway_id: str,
    anunciar_no_canal: bool = True,
) -> tuple[bool, str]:
    sorteios_guild = dados_bot["giveaways"].setdefault(str(guild.id), {})
    giveaway_id = str(giveaway_id)
    dados_g = sorteios_guild.get(giveaway_id)
    if not dados_g:
        return False, "Sorteio não encontrado."

    # Evita que a tarefa agendada e a verificação periódica encerrem/anunciem
    # o mesmo sorteio duas vezes.
    if not dados_g.get("ativo", False):
        return True, f"Sorteio `{giveaway_id}` já estava encerrado."

    task = sorteio_tasks.pop(giveaway_id, None)
    if task and task is not asyncio.current_task() and not task.done():
        task.cancel()

    participantes_map = dados_g.get("participantes", {})
    registro_txt, tot_participantes, tot_entradas = montar_registro_participantes_sorteio(
        guild, participantes_map
    )

    vencedores_qtd = int(dados_g.get("vencedores", 1))
    sorteados = sortear_vencedores_ponderado(participantes_map, vencedores_qtd)

    # Salva o estado encerrado antes de qualquer chamada à API do Discord.
    dados_g["ativo"] = False
    dados_g["vencedores_ids"] = sorteados
    for uid_vencedor in sorteados:
        stats_conq = dados_bot.setdefault("conquistas_stats", {}).setdefault(str(uid_vencedor), {})
        stats_conq["sorteio_vitorias"] = int(stats_conq.get("sorteio_vitorias", 0) or 0) + 1
        bot.dispatch("conquista_verificar", int(uid_vencedor))
    dados_g["registro_entradas"] = {
        "total_participantes": tot_participantes,
        "total_entradas": tot_entradas,
        "participantes": {
            str(uid): int(qtd)
            for uid, qtd in participantes_map.items()
            if int(qtd) > 0
        },
    }
    salvar_json(ARQUIVO_DADOS, dados_bot)

    canal_id = int(dados_g.get("canal_id", 0) or 0)
    canal = guild.get_channel(canal_id)
    if canal is None:
        try:
            canal = await guild.fetch_channel(canal_id)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            canal = None

    if isinstance(canal, discord.TextChannel):
        # A mensagem original pode ter sido apagada. Isso não impede o
        # encerramento nem o envio da mensagem separada com o resultado.
        try:
            msg = await canal.fetch_message(int(giveaway_id))
            view_encerrada = SorteioView(
                giveaway_id=giveaway_id,
                total_tickets=tot_entradas,
                ativo=False,
            )
            await msg.edit(
                embed=montar_embed_sorteio(guild, dados_g),
                view=view_encerrada,
            )
        except discord.NotFound:
            pass
        except (discord.Forbidden, discord.HTTPException):
            pass

        if anunciar_no_canal:
            premio = str(dados_g.get("premio", "Prêmio"))
            embed_resultado = discord.Embed(
                title="🏆 Resultado do Sorteio",
                description=(
                    f"**Prêmio:** {premio}\n"
                    f"**Sorteio:** `{giveaway_id}`\n"
                    f"**Participantes:** {tot_participantes}\n"
                    f"**Total de entradas:** {tot_entradas}"
                ),
                color=discord.Color.gold(),
                timestamp=discord.utils.utcnow(),
            )
            if sorteados:
                mencoes = "\n".join(
                    f"🏅 <@{uid}>" for uid in sorteados
                )
                embed_resultado.add_field(
                    name="🎉 Vencedor(es)",
                    value=mencoes[:1024],
                    inline=False,
                )
            else:
                embed_resultado.add_field(
                    name="Resultado",
                    value="O sorteio terminou sem participantes válidos.",
                    inline=False,
                )
            embed_resultado.set_footer(text=f"ID do Sorteio: {giveaway_id}")

            try:
                await canal.send(
                    embed=embed_resultado,
                    allowed_mentions=discord.AllowedMentions(users=True),
                )
                # Registro para impedir anúncio duplicado após reinicialização.
                dados_g["resultado_anunciado"] = True
                salvar_json(ARQUIVO_DADOS, dados_bot)
            except (discord.Forbidden, discord.HTTPException):
                pass

    return True, f"Sorteio `{giveaway_id}` encerrado."
async def agendar_encerramento_sorteio(
    guild_id: int, giveaway_id: str, fim_ts: int
) -> None:
    try:
        restante = max(
            0.0,
            float(fim_ts) - datetime.datetime.now(datetime.timezone.utc).timestamp(),
        )
        if restante > 0:
            await asyncio.sleep(restante)
        guild = bot.get_guild(guild_id)
        if guild:
            await encerrar_sorteio_por_id(guild, giveaway_id, anunciar_no_canal=True)
    except asyncio.CancelledError:
        pass
    finally:
        sorteio_tasks.pop(str(giveaway_id), None)
async def varrer_sorteios_vencidos() -> None:
    agora_ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    giveaways_all = dados_bot.get("giveaways", {})
    if not isinstance(giveaways_all, dict):
        return

    for gid_str, sorteios_guild in list(giveaways_all.items()):
        if not isinstance(sorteios_guild, dict):
            continue
        guild = bot.get_guild(int(gid_str)) if gid_str.isdigit() else None
        if not guild:
            continue

        for mid_str, dados_g in list(sorteios_guild.items()):
            if not isinstance(dados_g, dict):
                continue
            if not dados_g.get("ativo", False):
                continue
            fim_ts = int(dados_g.get("fim_ts", 0) or 0)
            if fim_ts > 0 and agora_ts >= fim_ts:
                await encerrar_sorteio_por_id(guild, mid_str, anunciar_no_canal=True)
@tasks.loop(seconds=2)
async def loop_verificar_sorteios():
    await varrer_sorteios_vencidos()

@loop_verificar_sorteios.before_loop
async def before_loop_verificar_sorteios():
    await bot.wait_until_ready()
def parse_entradas_cargos(texto: Optional[str]) -> dict[str, int]:
    resultado: dict[str, int] = {}
    if not texto:
        return resultado
    for parte in re.split(r"[,;\n]+", texto.strip()):
        parte = parte.strip()
        if not parte:
            continue
        match = re.search(r"<@&(\d+)>\s*[:=xX*]\s*(\d+)", parte) or re.search(
            r"(\d{15,22})\s*[:=xX*]\s*(\d+)", parte
        )
        if match:
            role_id = match.group(1)
            bonus = max(1, int(match.group(2)))
            resultado[role_id] = bonus
    return resultado
def parse_ids_cargos(texto: Optional[str]) -> list[int]:
    if not texto:
        return []
    ids: list[int] = []
    for raw in re.findall(r"<@&(\d+)>|(\d{15,22})", texto):
        val = raw[0] or raw[1]
        if val:
            rid = int(val)
            if rid not in ids:
                ids.append(rid)
    return ids
def obter_templates_sorteio(guild_id: int) -> dict[str, dict]:
    templates_root = dados_bot.setdefault("giveaway_templates", {})
    if not isinstance(templates_root, dict):
        templates_root = {}
        dados_bot["giveaway_templates"] = templates_root

    gid_str = str(guild_id)
    tpl_guild = templates_root.setdefault(gid_str, {})
    if not isinstance(tpl_guild, dict):
        tpl_guild = {}
        templates_root[gid_str] = tpl_guild
    return tpl_guild
def montar_embed_rascunho_sorteio(guild: discord.Guild, rascunho: dict) -> discord.Embed:
    premio = rascunho.get("premio") or "*(Não definido)*"
    duracao = rascunho.get("duracao") or "*(Não definida)*"
    vencedores = int(rascunho.get("vencedores", 1) or 1)
    descricao = rascunho.get("descricao") or "*(Padrão)*"
    cor_hex = rascunho.get("cor") or "#FF55AA"
    thumbnail = rascunho.get("thumbnail") or "*(Nenhuma)*"
    imagem = rascunho.get("imagem") or "*(Nenhuma)*"
    entradas_cargos = rascunho.get("entradas_cargos") or "*(Nenhuma)*"
    cargos_req = rascunho.get("cargos_requisitos") or "*(Nenhum)*"
    canal_id = rascunho.get("canal_id")
    canal_txt = f"<#{canal_id}>" if canal_id else "*(Canal atual)*"
    tpl_nome = rascunho.get("template_ativo") or "*(Nenhum)*"

    cor_embed = parse_cor_discord(cor_hex)

    embed = discord.Embed(
        title="🎛️ Painel de Criação de Sorteio",
        description="Configure os campos abaixo, escolha o canal, carregue ou salve um template e clique em **Publicar Sorteio**.",
        color=cor_embed,
    )
    embed.add_field(
        name="📌 Básico",
        value=(
            f"**Prêmio:** {premio}\n"
            f"**Duração:** `{duracao}`\n"
            f"**Vencedores:** `{vencedores}`\n"
            f"**Canal:** {canal_txt}\n"
            f"**Template carregado:** `{tpl_nome}`"
        ),
        inline=False,
    )
    embed.add_field(
        name="🎨 Visual e Descrição",
        value=(
            f"**Descrição:** {descricao[:180]}\n"
            f"**Cor:** `{cor_hex}`\n"
            f"**Thumbnail:** `{thumbnail[:80]}`\n"
            f"**Imagem:** `{imagem[:80]}`"
        ),
        inline=False,
    )
    embed.add_field(
        name="🎟️ Regras e Entradas",
        value=(
            f"**Entradas por cargo:** `{entradas_cargos[:180]}`\n"
            f"**Cargos obrigatórios:** `{cargos_req[:180]}`"
        ),
        inline=False,
    )
    embed.set_footer(text=f"Servidor: {guild.name}")
    return embed
async def publicar_sorteio_de_rascunho(
    interaction: discord.Interaction, rascunho: dict
) -> tuple[bool, str]:
    guild = interaction.guild
    if not guild:
        return False, "Este comando só pode ser usado em um servidor."

    premio = (rascunho.get("premio") or "").strip()
    duracao_str = (rascunho.get("duracao") or "").strip()
    vencedores = int(rascunho.get("vencedores", 1) or 1)

    if not premio:
        return False, "Defina o **Prêmio** antes de publicar o sorteio."
    if not duracao_str:
        return False, "Defina a **Duração** (ex.: `30s`, `10m`, `2h`, `1d`) antes de publicar."

    delta = parse_duracao(duracao_str)
    if not delta or delta.total_seconds() < 5:
        return False, "Duração inválida. Use formatos como `30s`, `10m`, `2h` ou `1d` (mínimo 5s)."

    canal_destino: Optional[discord.TextChannel] = None
    canal_id = rascunho.get("canal_id")
    if canal_id:
        ch = guild.get_channel(int(canal_id))
        if isinstance(ch, discord.TextChannel):
            canal_destino = ch
    if not canal_destino and isinstance(interaction.channel, discord.TextChannel):
        canal_destino = interaction.channel
    if not canal_destino:
        return False, "Não foi possível encontrar um canal de texto válido para publicar."

    agora_ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    fim_ts = int(agora_ts + delta.total_seconds())

    cor_hex = (rascunho.get("cor") or "#FF55AA").strip()
    bonus_cargos = parse_entradas_cargos(rascunho.get("entradas_cargos"))
    req_cargos = parse_ids_cargos(rascunho.get("cargos_requisitos"))

    dados_g = {
        "id": "pendente",
        "premio": premio,
        "descricao": (rascunho.get("descricao") or "").strip(),
        "vencedores": max(1, min(20, vencedores)),
        "cor": cor_hex,
        "thumbnail_url": (rascunho.get("thumbnail") or "").strip(),
        "imagem_url": (rascunho.get("imagem") or "").strip(),
        "bonus_cargos": bonus_cargos,
        "requisitos_ids": req_cargos,
        "canal_id": canal_destino.id,
        "organizador_id": interaction.user.id,
        "criador_id": interaction.user.id,
        "inicio_ts": agora_ts,
        "fim_ts": fim_ts,
        "ativo": True,
        "participantes": {},
        "vencedores_ids": [],
    }

    embed_sorteio = montar_embed_sorteio(guild, dados_g)
    view_sorteio = SorteioView(giveaway_id="temp", total_tickets=0, ativo=True)

    try:
        msg = await canal_destino.send(embed=embed_sorteio, view=view_sorteio)
    except discord.HTTPException as e:
        return False, f"Erro ao enviar mensagem no canal: {e}"

    msg_id_str = str(msg.id)
    dados_g["id"] = msg_id_str
    embed_sorteio = montar_embed_sorteio(guild, dados_g)
    view_final = SorteioView(giveaway_id=msg_id_str, total_tickets=0, ativo=True)
    try:
        await msg.edit(embed=embed_sorteio, view=view_final)
    except discord.HTTPException:
        pass

    sorteios_guild = dados_bot["giveaways"].setdefault(str(guild.id), {})
    sorteios_guild[msg_id_str] = dados_g
    salvar_json(ARQUIVO_DADOS, dados_bot)

    task_antiga = sorteio_tasks.pop(msg_id_str, None)
    if task_antiga and not task_antiga.done():
        task_antiga.cancel()
    sorteio_tasks[msg_id_str] = asyncio.create_task(
        agendar_encerramento_sorteio(guild.id, msg_id_str, fim_ts)
    )

    return True, f"✅ Sorteio publicado em {canal_destino.mention}! ID: `{msg_id_str}`"
class ModalSorteioBasico(discord.ui.Modal, title="Configurar Básico do Sorteio"):
    premio_input = discord.ui.TextInput(
        label="Prêmio do sorteio",
        placeholder="Ex.: Nitro Basic / 5000 Aura Coins",
        max_length=150,
        required=True,
    )
    duracao_input = discord.ui.TextInput(
        label="Duração (ex.: 30s, 10m, 2h, 1d)",
        placeholder="Ex.: 1h",
        max_length=25,
        required=True,
    )
    vencedores_input = discord.ui.TextInput(
        label="Quantidade de vencedores (1 a 20)",
        placeholder="Ex.: 1",
        max_length=3,
        required=True,
    )
    descricao_input = discord.ui.TextInput(
        label="Descrição personalizada (opcional)",
        style=discord.TextStyle.paragraph,
        placeholder="Detalhes ou regras extras do sorteio...",
        max_length=800,
        required=False,
    )

    def __init__(self, parent_view: "MenuCriacaoSorteioView"):
        super().__init__()
        self.parent_view = parent_view
        r = parent_view.rascunho
        self.premio_input.default = str(r.get("premio") or "")
        self.duracao_input.default = str(r.get("duracao") or "")
        self.vencedores_input.default = str(r.get("vencedores") or 1)
        self.descricao_input.default = str(r.get("descricao") or "")

    async def on_submit(self, interaction: discord.Interaction):
        vencedores_txt = self.vencedores_input.value.strip()
        if not vencedores_txt.isdigit() or not (1 <= int(vencedores_txt) <= 20):
            await interaction.response.send_message(
                "❌ A quantidade de vencedores deve ser um número entre `1` e `20`.",
                ephemeral=True,
            )
            return

        self.parent_view.rascunho["premio"] = self.premio_input.value.strip()
        self.parent_view.rascunho["duracao"] = self.duracao_input.value.strip()
        self.parent_view.rascunho["vencedores"] = int(vencedores_txt)
        self.parent_view.rascunho["descricao"] = self.descricao_input.value.strip()

        await self.parent_view.atualizar_mensagem(interaction)
class ModalSorteioVisualRegras(discord.ui.Modal, title="Visual, Entradas e Requisitos"):
    cor_input = discord.ui.TextInput(
        label="Cor HEX (ex.: #FF55AA)",
        placeholder="#FF55AA",
        max_length=12,
        required=False,
    )
    thumbnail_input = discord.ui.TextInput(
        label="URL da Thumbnail (opcional)",
        placeholder="https://...",
        max_length=400,
        required=False,
    )
    imagem_input = discord.ui.TextInput(
        label="URL da Imagem / Banner (opcional)",
        placeholder="https://...",
        max_length=400,
        required=False,
    )
    entradas_cargos_input = discord.ui.TextInput(
        label="Entradas por cargo (ex.: @VIP:3, @Booster:2)",
        placeholder="ID ou menção do cargo : quantidade",
        max_length=400,
        required=False,
    )
    cargos_req_input = discord.ui.TextInput(
        label="Cargos obrigatórios (IDs ou menções)",
        placeholder="Ex.: @Membro, @Verificado",
        max_length=400,
        required=False,
    )

    def __init__(self, parent_view: "MenuCriacaoSorteioView"):
        super().__init__()
        self.parent_view = parent_view
        r = parent_view.rascunho
        self.cor_input.default = str(r.get("cor") or "#FF55AA")
        self.thumbnail_input.default = str(r.get("thumbnail") or "")
        self.imagem_input.default = str(r.get("imagem") or "")
        self.entradas_cargos_input.default = str(r.get("entradas_cargos") or "")
        self.cargos_req_input.default = str(r.get("cargos_requisitos") or "")

    async def on_submit(self, interaction: discord.Interaction):
        cor_val = (self.cor_input.value or "#FF55AA").strip()
        cor_limpa = cor_val.lstrip("#")
        if len(cor_limpa) != 6:
            await interaction.response.send_message(
                "❌ Cor HEX inválida. Use o formato `#RRGGBB` (ex.: `#FF55AA`).",
                ephemeral=True,
            )
            return
        try:
            int(cor_limpa, 16)
        except ValueError:
            await interaction.response.send_message(
                "❌ Cor HEX inválida. Use caracteres hexadecimais válidos.",
                ephemeral=True,
            )
            return

        self.parent_view.rascunho["cor"] = f"#{cor_limpa.upper()}"
        self.parent_view.rascunho["thumbnail"] = self.thumbnail_input.value.strip()
        self.parent_view.rascunho["imagem"] = self.imagem_input.value.strip()
        self.parent_view.rascunho["entradas_cargos"] = self.entradas_cargos_input.value.strip()
        self.parent_view.rascunho["cargos_requisitos"] = self.cargos_req_input.value.strip()

        await self.parent_view.atualizar_mensagem(interaction)
class ModalSalvarTemplateSorteio(discord.ui.Modal, title="Salvar Template de Sorteio"):
    nome_input = discord.ui.TextInput(
        label="Nome do template",
        placeholder="Ex.: Sorteio VIP Semanal",
        max_length=60,
        required=True,
    )

    def __init__(self, parent_view: "MenuCriacaoSorteioView"):
        super().__init__()
        self.parent_view = parent_view
        atual = parent_view.rascunho.get("template_ativo")
        if atual:
            self.nome_input.default = str(atual)

    async def on_submit(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("❌ Sem servidor.", ephemeral=True)
            return

        nome = self.nome_input.value.strip()
        if not nome:
            await interaction.response.send_message(
                "❌ Informe um nome válido para o template.", ephemeral=True
            )
            return

        chave_tpl = nome.lower()
        tpl_guild = obter_templates_sorteio(interaction.guild.id)
        r = self.parent_view.rascunho
        tpl_guild[chave_tpl] = {
            "premio": r.get("premio", ""),
            "duracao": r.get("duracao", ""),
            "vencedores": int(r.get("vencedores", 1) or 1),
            "descricao": r.get("descricao", ""),
            "cor": r.get("cor", "#FF55AA"),
            "thumbnail": r.get("thumbnail", ""),
            "imagem": r.get("imagem", ""),
            "entradas_cargos": r.get("entradas_cargos", ""),
            "cargos_requisitos": r.get("cargos_requisitos", ""),
            "canal_id": r.get("canal_id"),
        }
        r["template_ativo"] = chave_tpl
        salvar_json(ARQUIVO_DADOS, dados_bot)

        self.parent_view.reconstruir_itens()
        await self.parent_view.atualizar_mensagem(
            interaction,
            aviso_ephemeral=f"💾 Template **{chave_tpl}** salvo com sucesso!",
        )
class SelectCarregarTemplateSorteio(discord.ui.Select):
    def __init__(self, parent_view: "MenuCriacaoSorteioView"):
        self.parent_view = parent_view
        tpl_guild = (
            obter_templates_sorteio(parent_view.guild.id)
            if parent_view.guild
            else {}
        )
        nomes = list(tpl_guild.keys())[:25]

        if nomes:
            options = [
                discord.SelectOption(
                    label=nome[:100],
                    description=f"Prêmio: {(tpl_guild[nome].get('premio') or 'Sem prêmio')[:80]}",
                    value=nome[:100],
                )
                for nome in nomes
            ]
            super().__init__(
                placeholder="📂 Carregar um template salvo...",
                min_values=1,
                max_values=1,
                options=options,
                row=0,
            )
            self.disabled = False
        else:
            super().__init__(
                placeholder="📂 Nenhum template salvo neste servidor",
                min_values=1,
                max_values=1,
                options=[discord.SelectOption(label="Vazio", value="__vazio__")],
                row=0,
                disabled=True,
            )

    async def callback(self, interaction: discord.Interaction):
        if not interaction.guild or self.values[0] == "__vazio__":
            await interaction.response.send_message(
                "❌ Nenhum template disponível.", ephemeral=True
            )
            return

        nome_tpl = self.values[0].lower()
        tpl_guild = obter_templates_sorteio(interaction.guild.id)
        dados_tpl = tpl_guild.get(nome_tpl)
        if not isinstance(dados_tpl, dict):
            await interaction.response.send_message(
                "❌ Template não encontrado.", ephemeral=True
            )
            return

        self.parent_view.rascunho = {
            "premio": dados_tpl.get("premio", ""),
            "duracao": dados_tpl.get("duracao", ""),
            "vencedores": int(dados_tpl.get("vencedores", 1) or 1),
            "descricao": dados_tpl.get("descricao", ""),
            "cor": dados_tpl.get("cor", "#FF55AA"),
            "thumbnail": dados_tpl.get("thumbnail", ""),
            "imagem": dados_tpl.get("imagem", ""),
            "entradas_cargos": dados_tpl.get("entradas_cargos", ""),
            "cargos_requisitos": dados_tpl.get("cargos_requisitos", ""),
            "canal_id": dados_tpl.get("canal_id"),
            "template_ativo": nome_tpl,
        }
        self.parent_view.reconstruir_itens()
        await self.parent_view.atualizar_mensagem(
            interaction,
            aviso_ephemeral=f"📂 Template **{nome_tpl}** carregado no menu!",
        )
class SelectCanalSorteio(discord.ui.ChannelSelect):
    def __init__(self, parent_view: "MenuCriacaoSorteioView"):
        self.parent_view = parent_view
        super().__init__(
            placeholder="📢 Selecione o canal de destino do sorteio...",
            channel_types=[discord.ChannelType.text],
            min_values=1,
            max_values=1,
            row=1,
        )

    async def callback(self, interaction: discord.Interaction):
        canal_escolhido = self.values[0]
        self.parent_view.rascunho["canal_id"] = canal_escolhido.id
        await self.parent_view.atualizar_mensagem(
            interaction,
            aviso_ephemeral=f"📢 Canal definido para <#{canal_escolhido.id}>.",
        )
class MenuCriacaoSorteioView(discord.ui.View):
    def __init__(
        self,
        guild: discord.Guild,
        autor_id: int,
        rascunho_inicial: Optional[dict] = None,
        timeout: float = 600.0,
    ):
        super().__init__(timeout=timeout)
        self.guild = guild
        self.autor_id = autor_id
        self.rascunho: dict = dict(rascunho_inicial) if rascunho_inicial else {
            "premio": "",
            "duracao": "",
            "vencedores": 1,
            "descricao": "",
            "cor": "#FF55AA",
            "thumbnail": "",
            "imagem": "",
            "entradas_cargos": "",
            "cargos_requisitos": "",
            "canal_id": None,
            "template_ativo": None,
        }
        self.reconstruir_itens()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "❌ Apenas quem abriu este menu de criação pode usá-lo.",
                ephemeral=True,
            )
            return False
        return True

    def reconstruir_itens(self):
        self.clear_items()
        self.add_item(SelectCarregarTemplateSorteio(self))
        self.add_item(SelectCanalSorteio(self))

        btn_basico = discord.ui.Button(
            label="Editar Básico",
            style=discord.ButtonStyle.primary,
            emoji="📝",
            row=2,
        )
        btn_basico.callback = self._on_editar_basico
        self.add_item(btn_basico)

        btn_visual = discord.ui.Button(
            label="Visual & Regras",
            style=discord.ButtonStyle.secondary,
            emoji="🎨",
            row=2,
        )
        btn_visual.callback = self._on_editar_visual
        self.add_item(btn_visual)

        btn_salvar_tpl = discord.ui.Button(
            label="Salvar Template",
            style=discord.ButtonStyle.secondary,
            emoji="💾",
            row=2,
        )
        btn_salvar_tpl.callback = self._on_salvar_template
        self.add_item(btn_salvar_tpl)

        tpl_ativo = self.rascunho.get("template_ativo")
        btn_excluir_tpl = discord.ui.Button(
            label="Excluir Template",
            style=discord.ButtonStyle.danger,
            emoji="🗑️",
            row=3,
            disabled=not bool(tpl_ativo),
        )
        btn_excluir_tpl.callback = self._on_excluir_template
        self.add_item(btn_excluir_tpl)

        btn_limpar = discord.ui.Button(
            label="Limpar",
            style=discord.ButtonStyle.danger,
            emoji="🧹",
            row=3,
        )
        btn_limpar.callback = self._on_limpar
        self.add_item(btn_limpar)

        btn_publicar = discord.ui.Button(
            label="Publicar Sorteio",
            style=discord.ButtonStyle.success,
            emoji="🎉",
            row=3,
        )
        btn_publicar.callback = self._on_publicar
        self.add_item(btn_publicar)

    async def atualizar_mensagem(
        self,
        interaction: discord.Interaction,
        aviso_ephemeral: Optional[str] = None,
    ):
        embed = montar_embed_rascunho_sorteio(self.guild, self.rascunho)
        if interaction.response.is_done():
            await interaction.edit_original_response(embed=embed, view=self)
            if aviso_ephemeral:
                await interaction.followup.send(aviso_ephemeral, ephemeral=True)
        else:
            await interaction.response.edit_message(embed=embed, view=self)
            if aviso_ephemeral:
                await interaction.followup.send(aviso_ephemeral, ephemeral=True)

    async def _on_editar_basico(self, interaction: discord.Interaction):
        await interaction.response.send_modal(ModalSorteioBasico(self))

    async def _on_editar_visual(self, interaction: discord.Interaction):
        await interaction.response.send_modal(ModalSorteioVisualRegras(self))

    async def _on_salvar_template(self, interaction: discord.Interaction):
        await interaction.response.send_modal(ModalSalvarTemplateSorteio(self))

    async def _on_excluir_template(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("❌ Sem servidor.", ephemeral=True)
            return

        nome_tpl = self.rascunho.get("template_ativo")
        if not nome_tpl:
            await interaction.response.send_message(
                "❌ Nenhum template carregado para excluir.", ephemeral=True
            )
            return

        tpl_guild = obter_templates_sorteio(interaction.guild.id)
        removido = tpl_guild.pop(str(nome_tpl).lower(), None)
        self.rascunho["template_ativo"] = None
        if removido is not None:
            salvar_json(ARQUIVO_DADOS, dados_bot)

        self.reconstruir_itens()
        if removido is not None:
            await self.atualizar_mensagem(
                interaction,
                aviso_ephemeral=f"🗑️ Template **{nome_tpl}** excluído com sucesso.",
            )
        else:
            await self.atualizar_mensagem(
                interaction,
                aviso_ephemeral=f"⚠️ O template **{nome_tpl}** já não existia na lista.",
            )

    async def _on_limpar(self, interaction: discord.Interaction):
        canal_atual = self.rascunho.get("canal_id")
        self.rascunho = {
            "premio": "",
            "duracao": "",
            "vencedores": 1,
            "descricao": "",
            "cor": "#FF55AA",
            "thumbnail": "",
            "imagem": "",
            "entradas_cargos": "",
            "cargos_requisitos": "",
            "canal_id": canal_atual,
            "template_ativo": None,
        }
        self.reconstruir_itens()
        await self.atualizar_mensagem(
            interaction, aviso_ephemeral="🧹 Rascunho limpo."
        )

    async def _on_publicar(self, interaction: discord.Interaction):
        ok, msg = await publicar_sorteio_de_rascunho(interaction, self.rascunho)
        if ok:
            for item in self.children:
                if isinstance(item, (discord.ui.Button, discord.ui.Select)):
                    item.disabled = True
            await self.atualizar_mensagem(interaction, aviso_ephemeral=msg)
        else:
            await interaction.response.send_message(f"❌ {msg}", ephemeral=True)
class MeuBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        async def prefixo_por_servidor(bot_instance, message):
            prefixo = "s!"
            if message.guild:
                cfg = dados_bot.setdefault("prefixos_servidores", {})
                prefixo = str(cfg.get(str(message.guild.id), "s!") or "s!")
            return commands.when_mentioned_or(prefixo)(bot_instance, message)
        super().__init__(command_prefix=prefixo_por_servidor, intents=intents)

    async def setup_hook(self):
        self.add_view(PainelTicketView())
        for _gid_str, _cfg_t in config_tickets.items():
            if isinstance(_cfg_t, dict) and _cfg_t.get("opcoes"):
                self.add_view(PainelTicketView(_cfg_t.get("opcoes")))
        self.add_view(ControleTicketView())
        self.add_view(SorteioView())

        for opcoes in dados_bot.get("reaction_roles", {}).values():
            self.add_view(ReactionRoleView(opcoes))

        for gid_str, sorteios_g in dados_bot.get("giveaways", {}).items():
            for mid_str, g_info in sorteios_g.items():
                ativo = bool(g_info.get("ativo", False))
                tot_tk = total_tickets_sorteio(g_info.get("participantes", {}))
                self.add_view(
                    SorteioView(giveaway_id=mid_str, total_tickets=tot_tk, ativo=ativo)
                )
                if ativo and g_info.get("fim_ts"):
                    sorteio_tasks[mid_str] = asyncio.create_task(
                        agendar_encerramento_sorteio(
                            int(gid_str), mid_str, int(g_info["fim_ts"])
                        )
                    )
        if not loop_verificar_sorteios.is_running():
            loop_verificar_sorteios.start()

        print("\n📋 COMANDOS REGISTRADOS:")

        for comando in self.tree.get_commands():
            print(f" - /{comando.name}")

        sincronizados = await self.tree.sync()

        print(f"✅ {len(sincronizados)} comandos sincronizados com o Discord."
        )
bot = MeuBot()
RARIDADES_BACKGROUND = [
    ("Comum", "comum"),
    ("Incomum", "incomum"),
    ("Raro", "raro"),
    ("Épico", "epico"),
    ("Lendário", "lendario"),
    ("Místico", "mistico"),
    ("Secreto", "secreto"),
    ("Especial (Tempo Limitado)", "especial"),
]
def _obter_backgrounds_admin():
    return [
        caminho
        for caminho in listar_arquivos_background_disponiveis()
        if os.path.isfile(caminho)
    ]
def _buscar_background_admin(nome):
    raiz = _normalizar_nome_background(nome).casefold()

    for caminho in _obter_backgrounds_admin():
        nome_arquivo = os.path.splitext(
            os.path.basename(caminho)
        )[0]

        if nome_arquivo.casefold() == raiz:
            return caminho

    return None
def _limpar_referencias_background(nome):
    chave = _normalizar_nome_background(nome).casefold()

    # Remove dos inventários
    for user_id in list(dados_bot.get("inventories", {})):
        inv = get_inv_user(int(user_id))

        inv["backgrounds"] = [
            item for item in inv.get("backgrounds", [])
            if _normalizar_nome_background(str(item)).casefold() != chave
        ]

    # Remove dos perfis equipados
    for perfil in dados_bot.get("profiles", {}).values():
        atual = _normalizar_nome_background(
            perfil.get("background")
        ).casefold()

        if atual == chave:
            perfil["background"] = ""
            perfil.pop("background_url", None)

    # Remove raridade e preço
    dados_bot.setdefault("backgrounds_raridades", {}).pop(chave, None)
    dados_bot.setdefault("shop_prices", {}).setdefault(
        "backgrounds", {}
    ).pop(chave, None)

    salvar_json(ARQUIVO_DADOS, dados_bot)
class BackgroundPreviewView(discord.ui.View):
    def __init__(
        self,
        autor_id,
        nome,
        raridade,
        preco,
        imagem_bytes,
        acao,
        caminho_antigo=None,
        evento="",
    ):
        super().__init__(timeout=180)

        self.autor_id = autor_id
        self.nome = nome
        self.raridade = raridade
        self.preco = preco
        self.imagem_bytes = imagem_bytes
        self.acao = acao
        self.caminho_antigo = caminho_antigo
        self.evento = evento or ""

    async def interaction_check(self, interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "Este painel pertence a outra pessoa.",
                ephemeral=True,
            )
            return False

        return True

    def montar_embed(self):
        info = obter_info_raridade(self.raridade)

        embed = discord.Embed(
            title="🖼️ Pré-visualização do Background",
            description=(
                f"**Nome:** `{self.nome}.png`\n"
                f"**Raridade:** {info['icone']} **{info['nome']}**\n"
                f"**Preço:** "
                f"{'Exclusivo do dono' if not info['compravel'] else f'{self.preco:,} Aura Coin'.replace(',', '.')}\n\n"
                "Confira a imagem e os dados antes de confirmar."
            ),
            color=discord.Color.from_rgb(*info["cor_rgb"]),
        )

        embed.set_image(url="attachment://preview_background.png")
        embed.set_footer(
            text="A alteração só será salva após a confirmação."
        )

        return embed

    @discord.ui.button(
        label="Confirmar",
        style=discord.ButtonStyle.success,
        emoji="✅",
    )
    async def confirmar(self, interaction, button):
        await interaction.response.defer(ephemeral=True)

        try:
            if self.acao == "criar":
                if _buscar_background_admin(self.nome):
                    await interaction.followup.send(
                        "❌ Já existe um background com esse nome.",
                        ephemeral=True,
                    )
                    return

            elif self.acao == "editar":
                if not self.caminho_antigo or not os.path.isfile(
                    self.caminho_antigo
                ):
                    await interaction.followup.send(
                        "❌ O background original não foi encontrado.",
                        ephemeral=True,
                    )
                    return

            salvo = salvar_background_usuario_de_bytes(
                interaction.user.id,
                self.imagem_bytes,
                ext=".png",
                nome_base=self.nome,
            )

            if not salvo:
                await interaction.followup.send(
                    "❌ Não foi possível salvar a imagem.",
                    ephemeral=True,
                )
                return

            if self.acao == "editar":
                nome_antigo = os.path.splitext(
                    os.path.basename(self.caminho_antigo)
                )[0]

                if nome_antigo.casefold() != self.nome.casefold():
                    # Não permite renomear para evitar quebrar inventários.
                    try:
                        os.remove(salvo)
                    except OSError:
                        pass

                    await interaction.followup.send(
                        "❌ A edição não pode mudar o nome do arquivo. "
                        "Use o nome original para preservar os inventários.",
                        ephemeral=True,
                    )
                    return

            definir_raridade_background(
                self.nome,
                self.raridade,
            )
            dados_bot.setdefault("backgrounds_eventos", {})[self.nome.casefold()] = self.evento or ""

            definir_preco_loja(
                "background",
                self.nome,
                self.preco,
            )

            salvar_json(ARQUIVO_DADOS, dados_bot)

            info = obter_info_raridade(self.raridade)

            await interaction.followup.send(
                f"✅ Background **{self.nome}.png** "
                f"{'criado' if self.acao == 'criar' else 'atualizado'}!\n"
                f"• Raridade: {info['icone']} **{info['nome']}**\n"
                f"• Preço: **{self.preco:,} Aura Coin**".replace(",", "."),
                ephemeral=True,
            )

            for item in self.children:
                item.disabled = True

            await interaction.message.edit(view=self)

        except Exception as erro:
            print(f"[BACKGROUND ADMIN] Erro: {erro!r}")

            await interaction.followup.send(
                "❌ Ocorreu um erro ao salvar o background.",
                ephemeral=True,
            )

    @discord.ui.button(
        label="Cancelar",
        style=discord.ButtonStyle.danger,
        emoji="✖️",
    )
    async def cancelar(self, interaction, button):
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content="Operação cancelada.",
            embed=None,
            attachments=[],
            view=self,
        )
class ModalBackgroundCriar(discord.ui.Modal):
    def __init__(self, autor_id, evento_id=""):
        super().__init__(title="Criar Background")

        self.autor_id = autor_id

        self.nome = discord.ui.TextInput(
            label="Nome do background",
            placeholder="Exemplo: Galaxia",
            max_length=40,
        )

        self.raridade = discord.ui.TextInput(
            label="Raridade",
            placeholder="comum, incomum, raro, epico, lendario, mistico, secreto ou especial",
            max_length=15,
        )

        self.preco = discord.ui.TextInput(
            label="Preço em Aura Coin",
            placeholder="Exemplo: 600",
            max_length=10,
        )

        self.evento = discord.ui.TextInput(
            label="Evento (obrigatório para Especial)",
            placeholder="Chave cadastrada em /ger-eventos",
            required=False,
            max_length=40,
            default=evento_id[:40],
        )

        self.url = discord.ui.TextInput(
            label="URL direta da imagem",
            placeholder="https://site.com/imagem.png",
            required=True,
            max_length=500,
        )

        self.add_item(self.nome)
        self.add_item(self.raridade)
        self.add_item(self.preco)
        self.add_item(self.evento)
        self.add_item(self.url)

    async def on_submit(self, interaction):
        nome = re.sub(
            r"[^a-zA-Z0-9_-]+",
            "_",
            _normalizar_nome_background(str(self.nome.value)),
        ).strip("_")

        raridade = normalizar_raridade(
            self.raridade.value.strip().lower(),
            "",
        )

        if raridade not in [
            valor for _, valor in RARIDADES_BACKGROUND
        ]:
            await interaction.response.send_message(
                "❌ Raridade inválida.",
                ephemeral=True,
            )
            return

        evento = (self.evento.value or "").strip().lower()
        if raridade == "especial":
            eventos_cfg = obter_eventos_registrados()
            if evento not in eventos_cfg:
                await interaction.response.send_message(
                    "❌ Para raridade Especial, informe uma categoria de evento existente em `/ger-eventos`.",
                    ephemeral=True,
                )
                return

        try:
            preco = int(self.preco.value)
            if preco < 0:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(
                "❌ Informe um preço numérico válido.",
                ephemeral=True,
            )
            return

        if not nome:
            await interaction.response.send_message(
                "❌ Nome inválido.",
                ephemeral=True,
            )
            return

        if _buscar_background_admin(nome):
            await interaction.response.send_message(
                "❌ Já existe um background com esse nome.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        imagem_bytes = _baixar_imagem_bytes(self.url.value)

        if not imagem_bytes:
            await interaction.followup.send(
                "❌ Não consegui baixar a imagem. Confira o link.",
                ephemeral=True,
            )
            return

        info = obter_info_raridade(raridade)

        preview = BackgroundPreviewView(
            self.autor_id,
            nome,
            raridade,
            preco,
            imagem_bytes,
            "criar",
            evento=evento,
        )

        arquivo = discord.File(
            io.BytesIO(converter_para_png_bytes(imagem_bytes)),
            filename="preview_background.png",
        )

        await interaction.followup.send(
            embed=preview.montar_embed(),
            file=arquivo,
            view=preview,
            ephemeral=True,
        )
class ModalBackgroundEditar(discord.ui.Modal):
    def __init__(self, autor_id, nome_atual, caminho, evento_id=None):
        super().__init__(title="Editar Background")

        self.autor_id = autor_id
        self.nome_atual = nome_atual
        self.caminho = caminho

        raridade_atual = obter_raridade_background(nome_atual)
        preco_atual = obter_preco_background_loja(nome_atual)

        self.raridade = discord.ui.TextInput(
            label="Nova raridade",
            default=raridade_atual,
            max_length=15,
        )

        self.preco = discord.ui.TextInput(
            label="Novo preço em Aura Coin",
            default=str(preco_atual),
            max_length=10,
        )

        self.url = discord.ui.TextInput(
            label="Nova URL da imagem (opcional)",
            placeholder="Deixe vazio para manter a imagem atual",
            required=False,
            max_length=500,
        )

        self.evento = discord.ui.TextInput(
            label="Evento (para raridade Especial)",
            default=(evento_id if evento_id is not None else dados_bot.get("backgrounds_eventos", {}).get(self.nome_atual.casefold(), ""))[:40],
            required=False,
            max_length=40,
        )
        self.add_item(self.raridade)
        self.add_item(self.preco)
        self.add_item(self.url)
        self.add_item(self.evento)

    async def on_submit(self, interaction):
        raridade = normalizar_raridade(
            self.raridade.value.strip().lower(),
            "",
        )

        if raridade not in [
            valor for _, valor in RARIDADES_BACKGROUND
        ]:
            await interaction.response.send_message(
                "❌ Raridade inválida.",
                ephemeral=True,
            )
            return

        evento = (self.evento.value or "").strip().lower()
        if raridade == "especial":
            eventos_cfg = obter_eventos_registrados()
            if evento not in eventos_cfg:
                await interaction.response.send_message(
                    "❌ Para raridade Especial, informe uma categoria de evento existente em `/ger-eventos`.",
                    ephemeral=True,
                )
                return

        try:
            preco = int(self.preco.value)
            if preco < 0:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(
                "❌ Preço inválido.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        if self.url.value.strip():
            imagem_bytes = _baixar_imagem_bytes(
                self.url.value.strip()
            )
        else:
            try:
                with open(self.caminho, "rb") as arquivo:
                    imagem_bytes = arquivo.read()
            except OSError:
                imagem_bytes = None

        if not imagem_bytes:
            await interaction.followup.send(
                "❌ Não foi possível carregar a imagem.",
                ephemeral=True,
            )
            return

        preview = BackgroundPreviewView(
            self.autor_id,
            self.nome_atual,
            raridade,
            preco,
            imagem_bytes,
            "editar",
            self.caminho,
            evento=evento,
        )

        arquivo = discord.File(
            io.BytesIO(converter_para_png_bytes(imagem_bytes)),
            filename="preview_background.png",
        )

        await interaction.followup.send(
            embed=preview.montar_embed(),
            file=arquivo,
            view=preview,
            ephemeral=True,
        )
class BackgroundSelecionarEditar(discord.ui.View):
    def __init__(self, autor_id, backgrounds, pagina=0):
        super().__init__(timeout=180)
        self.autor_id, self.backgrounds = autor_id, list(backgrounds)
        self.pagina = max(0, int(pagina))
        self._montar()

    def _montar(self):
        total = max(1, (len(self.backgrounds) + 9) // 10)
        self.pagina = min(self.pagina, total - 1)
        opcoes = []
        for caminho in self.backgrounds[self.pagina * 10:(self.pagina + 1) * 10]:
            nome = os.path.splitext(os.path.basename(caminho))[0]
            opcoes.append(discord.SelectOption(label=nome[:100], value=nome, description=f"Raridade: {obter_raridade_background(nome)}"))
        if opcoes:
            select = discord.ui.Select(placeholder="Selecione o background para editar", options=opcoes, row=0)
            select.callback = self.selecionar
            self.add_item(select)
        anterior = discord.ui.Button(label="Anterior", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina <= 0)
        proximo = discord.ui.Button(label="Próxima", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina >= total - 1)
        async def mudar(interaction, delta):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
            await interaction.response.edit_message(view=BackgroundSelecionarEditar(self.autor_id, self.backgrounds, self.pagina + delta))
        anterior.callback = lambda i: mudar(i, -1)
        proximo.callback = lambda i: mudar(i, 1)
        self.add_item(anterior); self.add_item(proximo)

    async def selecionar(self, interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
        nome = interaction.data["values"][0]
        caminho = _buscar_background_admin(nome)
        if not caminho:
            await interaction.response.send_message("❌ Background não encontrado.", ephemeral=True); return
        await interaction.response.send_message("🎉 Selecione o evento que ficará associado ao background:",
            view=EventoAssociarView(self.autor_id, lambda evento: ModalBackgroundEditar(self.autor_id, nome, caminho, evento)), ephemeral=True)


class BackgroundRemoverView(discord.ui.View):
    def __init__(self, autor_id, backgrounds, pagina=0):
        super().__init__(timeout=180)
        self.autor_id, self.backgrounds = autor_id, list(backgrounds)
        self.pagina = max(0, int(pagina))
        self._montar()

    def _montar(self):
        total = max(1, (len(self.backgrounds) + 9) // 10)
        self.pagina = min(self.pagina, total - 1)
        opcoes = []
        for caminho in self.backgrounds[self.pagina * 10:(self.pagina + 1) * 10]:
            nome = os.path.splitext(os.path.basename(caminho))[0]
            opcoes.append(discord.SelectOption(label=nome[:100], value=nome))
        if opcoes:
            select = discord.ui.Select(placeholder="Selecione o background para remover", options=opcoes, row=0)
            select.callback = self.selecionar
            self.add_item(select)
        anterior = discord.ui.Button(label="Anterior", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina <= 0)
        proximo = discord.ui.Button(label="Próxima", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina >= total - 1)
        async def mudar(interaction, delta):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
            await interaction.response.edit_message(view=BackgroundRemoverView(self.autor_id, self.backgrounds, self.pagina + delta))
        anterior.callback = lambda i: mudar(i, -1)
        proximo.callback = lambda i: mudar(i, 1)
        self.add_item(anterior); self.add_item(proximo)

    async def selecionar(self, interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
        nome = interaction.data["values"][0]
        await interaction.response.send_message(f"⚠️ Tem certeza que deseja remover **{nome}.png**?\nA remoção também retirará o item dos inventários.",
            view=BackgroundConfirmarRemocao(self.autor_id, nome), ephemeral=True)
class BackgroundConfirmarRemocao(discord.ui.View):
    def __init__(self, autor_id, nome):
        super().__init__(timeout=60)
        self.autor_id = autor_id
        self.nome = nome

    async def interaction_check(self, interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "Esta confirmação pertence a outra pessoa.",
                ephemeral=True,
            )
            return False

        return True

    @discord.ui.button(
        label="Confirmar remoção",
        style=discord.ButtonStyle.danger,
        emoji="🗑️",
        row=0,
    )
    async def confirmar(self, interaction, button):
        caminho = _buscar_background_admin(self.nome)

        if not caminho:
            await interaction.response.send_message(
                "❌ Background não encontrado.",
                ephemeral=True,
            )
            return

        try:
            os.remove(caminho)
        except OSError:
            await interaction.response.send_message(
                "❌ Não foi possível remover o arquivo.",
                ephemeral=True,
            )
            return

        _limpar_referencias_background(self.nome)

        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"✅ Background **{self.nome}.png** removido.",
            view=self,
        )

    @discord.ui.button(
        label="Cancelar",
        style=discord.ButtonStyle.secondary,
        emoji="✖️",
        row=1,
    )
    async def cancelar(self, interaction, button):
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content="Remoção cancelada.",
            view=self,
        )
class MenuBackgroundAdmin(discord.ui.View):
    def __init__(self, autor_id):
        super().__init__(timeout=180)
        self.autor_id = autor_id

    async def interaction_check(self, interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "Este painel pertence a outra pessoa.",
                ephemeral=True,
            )
            return False

        return True

    @discord.ui.button(
        label="Criar",
        emoji="➕",
        style=discord.ButtonStyle.success,
        row=0,
    )
    async def criar(self, interaction, button):
        await interaction.response.send_message(
            "🎉 Selecione o evento associado ao background:",
            view=EventoAssociarView(self.autor_id, lambda evento: ModalBackgroundCriar(self.autor_id, evento)),
            ephemeral=True,
        )

    @discord.ui.button(
        label="Editar",
        emoji="✏️",
        style=discord.ButtonStyle.primary,
        row=0,
    )
    async def editar(self, interaction, button):
        backgrounds = _obter_backgrounds_admin()

        if not backgrounds:
            await interaction.response.send_message(
                "Não existem backgrounds cadastrados.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            "Selecione o background que deseja editar:",
            view=BackgroundSelecionarEditar(
                self.autor_id,
                backgrounds,
            ),
            ephemeral=True,
        )

    @discord.ui.button(
        label="Remover",
        emoji="🗑️",
        style=discord.ButtonStyle.danger,
        row=0,
    )
    async def remover(self, interaction, button):
        backgrounds = _obter_backgrounds_admin()

        if not backgrounds:
            await interaction.response.send_message(
                "Não existem backgrounds para remover.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            "Selecione o background que deseja remover:",
            view=BackgroundRemoverView(
                self.autor_id,
                backgrounds,
            ),
            ephemeral=True,
        )
class ModalCriarLayout(discord.ui.Modal, title="Criar/editar layout em Python"):
    # O Discord aceita no máximo 5 campos por modal.
    nome = discord.ui.TextInput(label="Nome do layout", max_length=60, required=True)
    descricao = discord.ui.TextInput(label="Descrição", max_length=180, required=False, default="Layout personalizado em Python")
    codigo_fonte = discord.ui.TextInput(
        label="Código-fonte Python (API ctx)",
        style=discord.TextStyle.paragraph,
        required=True,
        max_length=4000,
        default='ctx.rounded_rectangle((20, 20, 1820, 620), radius=35, fill="#111827")\nctx.avatar((70, 150), 280)\nctx.text((400, 130), ctx.nome, size=64)\nctx.text((400, 220), ctx.titulo, size=34)\nctx.text((400, 300), ctx.bio, size=28)\nctx.text((400, 390), ctx.xp, size=30)\nctx.text((1450, 130), ctx.rank, size=42)\nctx.text((1450, 260), ctx.aura, size=38)\nctx.text((400, 560), ctx.rodape, size=24)',
    )
    raridade_input = discord.ui.TextInput(
        label="Raridade do layout",
        placeholder="Comum, Incomum, Raro, Épico, Lendário, Místico, Secreto ou Especial",
        required=True, max_length=20, default="Raro",
    )
    def __init__(self, editar_id: Optional[str] = None, evento_id: str = ""):
        super().__init__()
        self.editar_id = editar_id
        # O evento é escolhido no menu anterior ao modal.
        self.evento_id = (evento_id or "").strip().lower()
        if editar_id:
            info = listar_layouts().get(editar_id, {})
            self.nome.default = str(info.get("nome", editar_id))[:60]
            self.descricao.default = str(info.get("descricao", ""))[:180]
            self.codigo_fonte.default = str(info.get("codigo_fonte", ""))[:4000]
            self.raridade_input.default = obter_info_raridade(info.get("raridade", "raro"))["nome"]

    async def on_submit(self, interaction: discord.Interaction):
        try:
            codigo = validar_codigo_layout(self.codigo_fonte.value)
            raridade_nova = normalizar_raridade(self.raridade_input.value, "")
            if raridade_nova not in RARIDADES_INFO:
                nomes = ", ".join(info["nome"] for info in RARIDADES_INFO.values())
                raise ValueError(f"Raridade inválida. Escolha uma destas: {nomes}.")
            evento_novo = self.evento_id
            if evento_novo and evento_novo not in obter_eventos_registrados():
                raise ValueError("Evento não encontrado na lista de eventos registrados.")
            chave = _chave_layout(self.nome.value)
            if not chave or chave == LAYOUT_PADRAO_CHAVE:
                raise ValueError("Escolha um nome válido diferente de 'padrao'.")
            if not self.editar_id and chave in listar_layouts():
                raise ValueError("Já existe um layout com esse nome.")
            dados_base = {
                "chave": chave,
                "nome": self.nome.value.strip()[:60],
                "descricao": (self.descricao.value or "Layout personalizado em Python").strip()[:180],
                "codigo": codigo,
                "raridade": raridade_nova,
                "evento": evento_novo,
                "editar_id": self.editar_id,
            }
            preco_atual = 600
            if self.editar_id:
                preco_atual = dados_bot.get("shop_prices", {}).get("layouts", {}).get(
                    self.editar_id, preco_padrao_raridade(raridade_nova)
                )
            await interaction.response.send_message(
                "🪙 **Defina o preço do layout em Aura Coin** para continuar com a pré-visualização.",
                view=DefinirPrecoLayoutView(interaction.user.id, dados_base, preco_atual),
                ephemeral=True,
            )
        except Exception as erro:
            await interaction.response.send_message(
                f"❌ Não foi possível preparar o layout: {erro}", ephemeral=True
            )


class DefinirPrecoLayoutView(discord.ui.View):
    def __init__(self, autor_id: int, dados_base: dict, preco_padrao: int = 600):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.dados_base = dados_base
        self.preco_padrao = int(preco_padrao)

    @discord.ui.button(label="Definir preço", style=discord.ButtonStyle.primary, emoji="🪙", row=0)
    async def definir_preco(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id or not _tem_acesso_comando(interaction.user.id, "criar-layout"):
            await interaction.response.send_message("Somente quem iniciou esta operação pode continuar.", ephemeral=True)
            return
        await interaction.response.send_modal(ModalPrecoLayout(self.dados_base, self.preco_padrao))

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.danger, emoji="✖️", row=1)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True)
            return
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content="❎ Operação cancelada. Nenhuma alteração foi salva.", view=self)


class ModalPrecoLayout(discord.ui.Modal, title="Preço do layout"):
    preco_input = discord.ui.TextInput(label="Preço em Aura Coin", placeholder="Ex: 1500", required=True, max_length=12, default="600")

    def __init__(self, dados_base: dict, preco_padrao: int = 600):
        super().__init__()
        self.dados_base = dados_base
        self.preco_input.default = str(preco_padrao)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            try:
                preco = int(self.preco_input.value.strip().replace(".", "").replace(",", ""))
            except ValueError:
                raise ValueError("O preço deve ser um número inteiro de Aura Coin.")
            if preco < 0 or preco > 2_000_000_000:
                raise ValueError("O preço deve estar entre 0 e 2.000.000.000 Aura Coin.")
            if interaction.guild is None:
                raise ValueError("Este comando precisa ser usado em um servidor.")

            d = dict(self.dados_base)
            d["preco"] = preco
            membro = interaction.guild.get_member(interaction.user.id) or await interaction.guild.fetch_member(interaction.user.id)
            nivel = get_level_user(interaction.guild.id, membro.id)
            econ = get_econ_user(interaction.guild.id, membro.id)
            ranking = sorted(dados_bot.get("levels", {}).get(str(interaction.guild.id), {}).items(), key=lambda item: (item[1].get("level", 1), item[1].get("xp", 0)), reverse=True)
            posicao = next((i + 1 for i, (uid, _) in enumerate(ranking) if uid == str(membro.id)), 1)
            perfil_preview = dict(get_profile_user(membro.id))
            perfil_preview["layout"] = d["chave"]
            avatar = await obter_avatar_bytes(membro, 512)
            imagem = gerar_imagem_perfil_hd(membro, posicao, nivel.get("level", 1), nivel.get("xp", 0), xp_para_proximo_nivel(nivel.get("level", 1)), econ.get("aura", 0), perfil_preview, avatar)
            embed = discord.Embed(
                title="👁️ Pré-visualização do layout",
                description=(
                    f"**Nome:** {d['nome']}\n"
                    f"**Raridade:** {obter_info_raridade(d['raridade'])['nome']}\n"
                    f"**Preço:** {preco:,} Aura Coin\n\n"
                    "Confira como ficará no perfil. O layout só será cadastrado na loja após clicar em **Confirmar criação**."
                ).replace(",", "."),
                color=discord.Color.blurple(),
            )
            await interaction.response.send_message(
                embed=embed,
                file=discord.File(imagem, filename="layout-pendente.png"),
                view=ConfirmarLayoutView(interaction.user.id, d),
                ephemeral=True,
            )
        except Exception as erro:
            msg = f"❌ Não foi possível preparar a prévia do layout: {erro}"
            if interaction.response.is_done():
                await interaction.followup.send(msg, ephemeral=True)
            else:
                await interaction.response.send_message(msg, ephemeral=True)


class ConfirmarLayoutView(discord.ui.View):
    def __init__(self, autor_id: int, dados: dict):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.dados = dados
        self.finalizado = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autor_id or not _tem_acesso_comando(interaction.user.id, "criar-layout"):
            await interaction.response.send_message("Somente quem iniciou esta criação pode confirmar ou cancelar.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Confirmar criação", style=discord.ButtonStyle.success, emoji="✅", row=0)
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.finalizado:
            await interaction.response.send_message("Esta operação já foi finalizada.", ephemeral=True)
            return
        d = self.dados
        chave, antigo = d["chave"], d.get("editar_id")
        try:
            if not antigo and chave in listar_layouts():
                raise ValueError("Já existe um layout com esse nome.")
            if antigo and antigo != chave:
                caminho_antigo = os.path.join(PASTA_MODELOS, f"{antigo}.py")
                if os.path.exists(caminho_antigo):
                    os.remove(caminho_antigo)
                dados_bot.get("layouts_catalogo", {}).pop(antigo, None)
                dados_bot.get("shop_prices", {}).get("layouts", {}).pop(antigo, None)
            salvar_layout_modelo(d["nome"], d["descricao"], d["codigo"], d["raridade"])
            meta = _metadados_layouts_json()
            meta.setdefault(chave, {}).update({
                "nome": d["nome"], "descricao": d["descricao"], "raridade": d["raridade"],
            })
            if d["evento"]:
                meta[chave]["evento_id"] = d["evento"]
            else:
                meta[chave].pop("evento_id", None)
            dados_bot.setdefault("shop_prices", {}).setdefault("layouts", {})[chave] = d["preco"]
            salvar_json(ARQUIVO_DADOS, dados_bot)
            self.finalizado = True
            for item in self.children:
                item.disabled = True
            await interaction.response.edit_message(
                content=f"✅ Layout **{d['nome']}** {'atualizado' if antigo else 'criado'} e cadastrado na loja por **{d['preco']:,} Aura Coin**.".replace(",", "."),
                embed=None, attachments=[], view=self,
            )
        except Exception as erro:
            await interaction.response.send_message(f"❌ Não foi possível confirmar o layout: {erro}", ephemeral=True)

    @discord.ui.button(label="Cancelar criação", style=discord.ButtonStyle.danger, emoji="✖️", row=1)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.finalizado = True
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content="❎ Operação cancelada. Nenhuma alteração foi salva na loja.", embed=None, attachments=[], view=self)


class MenuCriarLayout(discord.ui.View):
    def __init__(self, autor_id: int):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        opcoes = [
            discord.SelectOption(label="Criar layout", value="criar", emoji="➕"),
            discord.SelectOption(label="Editar layout", value="editar", emoji="📝"),
            discord.SelectOption(label="Pré-visualizar layout", value="preview", emoji="👁️"),
            discord.SelectOption(label="Remover layout", value="remover", emoji="🗑️"),
        ]
        select = discord.ui.Select(placeholder="Escolha uma ação", options=opcoes)

        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.autor_id or not _tem_acesso_comando(interaction.user.id, "criar-layout"):
                await interaction.response.send_message("Apenas o dono do bot pode usar este menu.", ephemeral=True)
                return
            acao = select.values[0]
            layouts = listar_layouts()
            if acao == "criar":
                await interaction.response.send_message(
                    "🎉 **Selecione o evento associado ao novo layout:**",
                    view=EventoAssociarView(
                        self.autor_id,
                        lambda evento: ModalCriarLayout(evento_id=evento),
                    ),
                    ephemeral=True,
                )
                return
            if not layouts:
                await interaction.response.send_message("Não existem layouts na pasta modelos.", ephemeral=True)
                return
            await interaction.response.send_message(
                "Para localizar um layout, use o seletor paginado (10 por página).",
                view=SeletorLayoutAdminView(self.autor_id, acao, layouts),
                ephemeral=True,
            )
        select.callback = callback
        self.add_item(select)


class SeletorLayoutAdminView(discord.ui.View):
    def __init__(self, autor_id: int, acao: str, layouts: dict, pagina: int = 0):
        super().__init__(timeout=180)
        self.autor_id, self.acao, self.layouts = autor_id, acao, layouts
        self.pagina = pagina
        self._montar()

    def _montar(self):
        itens = list(self.layouts.items())
        paginas = max(1, (len(itens) + 9) // 10)
        self.pagina = max(0, min(self.pagina, paginas - 1))
        opcoes = [
            discord.SelectOption(label=str(info.get("nome", chave))[:100], value=chave)
            for chave, info in itens[self.pagina * 10:(self.pagina + 1) * 10]
        ]
        if opcoes:
            select = discord.ui.Select(placeholder="Selecione um layout", options=opcoes)
            async def escolher(interaction: discord.Interaction):
                if interaction.user.id != self.autor_id:
                    await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True)
                    return
                chave = select.values[0]
                if self.acao == "editar":
                    evento_atual = _metadados_layouts_json().get(chave, {}).get("evento_id", "")
                    await interaction.response.send_message(
                        "🎉 **Selecione o evento associado ao layout:**",
                        view=EventoAssociarView(
                            self.autor_id,
                            lambda evento: ModalCriarLayout(editar_id=chave, evento_id=evento),
                        ),
                        ephemeral=True,
                    )
                elif self.acao == "preview":
                    await interaction.response.defer(ephemeral=True, thinking=True)
                    try:
                        membro = interaction.guild.get_member(interaction.user.id) or await interaction.guild.fetch_member(interaction.user.id)
                        nivel = get_level_user(interaction.guild.id, membro.id)
                        econ = get_econ_user(interaction.guild.id, membro.id)
                        ranking = sorted(dados_bot.get("levels", {}).get(str(interaction.guild.id), {}).items(), key=lambda item: (item[1].get("level", 1), item[1].get("xp", 0)), reverse=True)
                        posicao = next((i + 1 for i, (uid, _) in enumerate(ranking) if uid == str(membro.id)), 1)
                        perfil_preview = dict(get_profile_user(membro.id)); perfil_preview["layout"] = chave
                        avatar = await obter_avatar_bytes(membro, 512)
                        imagem = gerar_imagem_perfil_hd(membro, posicao, nivel.get("level", 1), nivel.get("xp", 0), xp_para_proximo_nivel(nivel.get("level", 1)), econ.get("aura", 0), perfil_preview, avatar)
                        await interaction.followup.send(content=f"👁️ Prévia do layout **{self.layouts[chave].get('nome', chave)}** (sem equipar).", file=discord.File(imagem, filename="layout-preview.png"), ephemeral=True)
                    except Exception as erro:
                        await interaction.followup.send(f"Não consegui gerar a prévia: {erro}", ephemeral=True)
                else:
                    for ext in (".py", ".json", ".png"):
                        caminho = os.path.join(PASTA_MODELOS, f"{chave}{ext}")
                        if os.path.exists(caminho):
                            os.remove(caminho)
                    dados_bot.get("layouts_catalogo", {}).pop(chave, None)
                    for inv in dados_bot.get("inventories", {}).values():
                        if chave in inv.get("layouts", []):
                            inv["layouts"].remove(chave)
                    for perfil in dados_bot.get("profiles", {}).values():
                        if perfil.get("layout") == chave:
                            perfil["layout"] = "padrao"
                    dados_bot.get("shop_prices", {}).get("layouts", {}).pop(chave, None)
                    salvar_json(ARQUIVO_DADOS, dados_bot)
                    await interaction.response.send_message(f"🗑️ Layout **{self.layouts[chave].get('nome', chave)}** removido.", ephemeral=True)
            select.callback = escolher
            self.add_item(select)
        anterior = discord.ui.Button(label="Anterior", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina <= 0)
        proximo = discord.ui.Button(label="Próxima", style=discord.ButtonStyle.secondary, row=1, disabled=self.pagina >= paginas - 1)
        async def mudar(interaction: discord.Interaction, delta: int):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Este menu pertence a outra pessoa.", ephemeral=True); return
            nova = SeletorLayoutAdminView(self.autor_id, self.acao, self.layouts, self.pagina + delta)
            await interaction.response.edit_message(view=nova)
        anterior.callback = lambda i: mudar(i, -1)
        proximo.callback = lambda i: mudar(i, 1)
        self.add_item(anterior); self.add_item(proximo)


class DropAuraView(discord.ui.View):
    def __init__(self, valor: int, vencedores: int):
        super().__init__(timeout=3600)
        self.valor = valor
        self.vencedores = vencedores
        self.participantes: set[int] = set()

    @discord.ui.button(label="Resgatar Aura Coin", style=discord.ButtonStyle.success, emoji="🎁")
    async def resgatar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.bot:
            await interaction.response.send_message("Bots não podem resgatar drops.", ephemeral=True); return
        if interaction.user.id in self.participantes:
            await interaction.response.send_message("Você já resgatou uma vaga neste drop.", ephemeral=True); return
        if len(self.participantes) >= self.vencedores:
            await interaction.response.send_message("Este drop já foi totalmente resgatado.", ephemeral=True); return
        self.participantes.add(interaction.user.id)
        carteira = get_econ_user(interaction.guild_id or 0, interaction.user.id)
        carteira["aura"] = int(carteira.get("aura", 0)) + self.valor
        registrar_transacao(
            interaction.user.id, "drop", self.valor, "entrada",
            "Resgatou um drop de Aura Coin", interaction.guild_id,
        )
        salvar_json(ARQUIVO_DADOS, dados_bot)
        await interaction.response.send_message(f"Você recebeu **+{self.valor:,} Aura Coin**! Saldo global: **{carteira['aura']:,} AC**.".replace(",", "."), ephemeral=True)
        if len(self.participantes) >= self.vencedores:
            button.disabled = True
            try:
                await interaction.message.edit(view=self)
            except discord.HTTPException:
                pass
async def montar_e_enviar_cartao(
    interaction: discord.Interaction, membro: discord.Member
):
    await interaction.response.defer()
    guild_levels = dados_bot["levels"].get(str(interaction.guild.id), {})

    dados_membro = get_level_user(interaction.guild.id, membro.id)
    guild_levels[str(membro.id)] = dados_membro

    ranking_ordenado = sorted(
        guild_levels.items(),
        key=lambda item: (item[1].get("level", 1), item[1].get("xp", 0)),
        reverse=True,
    )
    posicao = next(
        (i + 1 for i, (uid, _) in enumerate(ranking_ordenado) if uid == str(membro.id)),
        len(ranking_ordenado),
    )

    econ = get_econ_user(interaction.guild.id, membro.id)
    perfil = get_profile_user(membro.id)
    avatar_bytes = await obter_avatar_bytes(membro, 512)

    imagem_buf = gerar_imagem_perfil_hd(
        membro=membro,
        posicao=posicao,
        nivel=dados_membro.get("level", 1),
        xp_atual=dados_membro.get("xp", 0),
        xp_meta=xp_para_proximo_nivel(dados_membro.get("level", 1)),
        aura_coins=econ.get("aura", 0),
        perfil=perfil,
        avatar_bytes=avatar_bytes,
    )

    arquivo = discord.File(fp=imagem_buf, filename=f"perfil-{membro.id}.png")
    texto_conquistas = ""
    try:
        with open("conquistas_data.json", "r", encoding="utf-8") as f:
            conq_data = json.load(f)
        equipadas = conq_data.get("usuarios", {}).get(str(membro.id), {}).get("equipadas", [])[:5]
        nomes_conq = [conq_data.get("conquistas", {}).get(k, {}).get("nome", k) for k in equipadas]
        if nomes_conq:
            texto_conquistas = "🏆 **Conquistas:** " + " • ".join(nomes_conq)
    except (OSError, json.JSONDecodeError, AttributeError):
        pass
    await interaction.followup.send(content=texto_conquistas or None, file=arquivo)
async def _autocomplete_titulos_disponiveis(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[str]]:
    catalogo = dados_bot.get("titulos_catalogo", {})
    if not isinstance(catalogo, dict):
        return []
    termo = (current or "").strip().lower()
    escolhas: list[app_commands.Choice[str]] = []
    for chave, info in catalogo.items():
        if not isinstance(info, dict):
            continue
        nome_tit = (info.get("nome") or chave).strip()
        icone_tit = (info.get("icone") or "").strip()
        exibicao = formatar_titulo_com_icone(nome_tit, icone_tit) or nome_tit
        if not termo or termo in nome_tit.lower() or termo in chave.lower():
            escolhas.append(app_commands.Choice(name=exibicao[:100], value=chave[:100]))
        if len(escolhas) >= 25:
            break
    return escolhas
async def _autocomplete_backgrounds_png(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[str]]:
    caminhos = listar_arquivos_background_disponiveis()
    termo = (current or "").strip().lower()
    escolhas: list[app_commands.Choice[str]] = []
    for cam in caminhos:
        nome_arq = os.path.basename(cam)
        raiz = os.path.splitext(nome_arq)[0]
        if not termo or termo in raiz.lower() or termo in nome_arq.lower():
            escolhas.append(
                app_commands.Choice(name=f"{raiz}.png"[:100], value=raiz[:100])
            )
        if len(escolhas) >= 25:
            break
    return escolhas
async def _autocomplete_temas_disponiveis(
    interaction: discord.Interaction, current: str
) -> list[app_commands.Choice[str]]:
    catalogo = obter_catalogo_temas()
    termo = (current or "").strip().lower()
    escolhas: list[app_commands.Choice[str]] = []
    for chave, info in catalogo.items():
        if not isinstance(info, dict):
            continue
        nome_t = info.get("nome", chave)
        rar_info = obter_info_raridade(info.get("raridade", "raro"))
        label_t = f"{rar_info['icone']} {nome_t} ({rar_info['nome']})"[:100]
        if not termo or termo in chave.lower() or termo in nome_t.lower():
            escolhas.append(app_commands.Choice(name=label_t, value=chave[:100]))
        if len(escolhas) >= 25:
            break
    return escolhas
class ModalCamposPerfil(discord.ui.Modal, title="Editar biografia"):
    bio = discord.ui.TextInput(
        label="Biografia",
        style=discord.TextStyle.paragraph,
        max_length=68,
        required=False,
        placeholder="Escreva algo sobre você...",
    )

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        perfil = get_profile_user(editor.autor_id)
        self.bio.default = str(perfil.get("bio", ""))[:68]

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id != self.editor.autor_id:
            await interaction.response.send_message(
                "Este menu pertence a outro usuário.",
                ephemeral=True,
            )
            return

        perfil = get_profile_user(interaction.user.id)
        perfil["bio"] = self.bio.value.strip()[:68]
        salvar_json(ARQUIVO_DADOS, dados_bot)

        # O envio do modal cria uma nova interação. A mensagem do editor
        # é guardada na View para que a prévia original seja atualizada.
        await self.editor.atualizar_preview(interaction)
class PerfilEditorView(discord.ui.View):
    def __init__(self, autor_id: int):
        super().__init__(timeout=240)
        self.autor_id = autor_id
        self.message: Optional[discord.Message] = None
        self._montar_selects()

    def montar_preview(self) -> discord.Embed:
        perfil = get_profile_user(self.autor_id)
        tema = obter_tema_info(perfil.get("tema", "aurora"))
        inv = get_inv_user(self.autor_id)
        cor_tema = parse_hex_color(tema.get("cor_hex", "#7C3AED"))
        embed = discord.Embed(
            title="Prévia do seu perfil",
            description=(
                f"**{perfil.get('titulo_icone', '')} {perfil.get('titulo', 'Sem título')}**\n"
                f"{perfil.get('bio', 'Sem bio definida.')}\n\n"
                f"🎨 **Tema:** {tema.get('nome', perfil.get('tema', 'Aurora'))}\n"
                f"🖼️ **Background:** `{perfil.get('background') or 'Nenhum'}`\n\n"
                f"🎒 **Itens comprados:** {len(inv.get('titulos', []))} títulos • "
                f"{len(inv.get('temas', []))} temas • "
                f"{len(inv.get('backgrounds', []))} backgrounds • "
                f"{len(inv.get('layouts', []))} layouts\n"
                f"📐 **Layout equipado:** {obter_layout(perfil.get('layout', 'padrao')).get('nome', 'Padrão')}"
            ),
            color=discord.Color.from_rgb(*cor_tema),
        )
        try:
            with open("conquistas_data.json", "r", encoding="utf-8") as f:
                conq_data = json.load(f)
            equipadas = conq_data.get("usuarios", {}).get(str(self.autor_id), {}).get("equipadas", [])
            nomes_conq = [conq_data.get("conquistas", {}).get(k, {}).get("nome", k) for k in equipadas[:5]]
            embed.add_field(name=f"🏆 Conquistas equipadas ({len(nomes_conq)}/5)", value=" • ".join(nomes_conq) if nomes_conq else "Nenhuma", inline=False)
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
        embed.set_footer(
            text="A prévia é atualizada automaticamente após cada alteração."
        )
        return embed

    async def gerar_preview_imagem(self, guild: discord.Guild):
        membro = guild.get_member(self.autor_id)
        if membro is None:
            membro = await guild.fetch_member(self.autor_id)

        nivel = get_level_user(guild.id, self.autor_id)
        econ = get_econ_user(guild.id, self.autor_id)
        ranking = sorted(
            dados_bot.get("levels", {}).get(str(guild.id), {}).items(),
            key=lambda item: (
                item[1].get("level", 1),
                item[1].get("xp", 0),
            ),
            reverse=True,
        )
        posicao = next(
            (
                i + 1
                for i, (uid, _) in enumerate(ranking)
                if uid == str(self.autor_id)
            ),
            1,
        )
        avatar = await obter_avatar_bytes(membro, 512)
        buf = gerar_imagem_perfil_hd(
            membro=membro,
            posicao=posicao,
            nivel=nivel.get("level", 1),
            xp_atual=nivel.get("xp", 0),
            xp_meta=xp_para_proximo_nivel(nivel.get("level", 1)),
            aura_coins=econ.get("aura", 0),
            perfil=get_profile_user(self.autor_id),
            avatar_bytes=avatar,
        )
        arquivo = discord.File(fp=buf, filename="perfil-preview.png")
        embed = self.montar_preview()
        embed.set_image(url="attachment://perfil-preview.png")
        return embed, arquivo

    async def atualizar_preview(self, interaction: discord.Interaction):
        """Atualiza a mensagem do editor, inclusive após o envio do modal."""
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)

            embed, arquivo = await self.gerar_preview_imagem(interaction.guild)

            # Interações de select/botão têm interaction.message.
            # O submit de um Modal não tem; nesse caso usamos self.message.
            mensagem = interaction.message or self.message
            if mensagem is None:
                raise RuntimeError(
                    "A mensagem do editor não está disponível para atualização."
                )

            await mensagem.edit(
                embed=embed,
                attachments=[arquivo],
                view=self,
            )
            self.message = mensagem

        except discord.NotFound:
            try:
                await interaction.followup.send(
                    "A mensagem do editor expirou. Use /perfil-editar novamente.",
                    ephemeral=True,
                )
            except discord.HTTPException:
                pass
        except Exception as erro:
            print(f"[PERFIL-EDITOR] Erro ao atualizar prévia: {erro!r}")
            try:
                await interaction.followup.send(
                    "Não consegui atualizar a prévia do perfil. Tente novamente.",
                    ephemeral=True,
                )
            except discord.HTTPException:
                pass

    def _montar_selects(self):
        inv = get_inv_user(self.autor_id)
        perfil = get_profile_user(self.autor_id)
        catalogo = obter_catalogo_temas()

        # Exibe somente temas que constam no inventário do usuário.
        temas = []
        for item in inv.get("temas", []):
            chave = str(item).strip().lower()
            if chave in catalogo and chave not in temas:
                temas.append(chave)

        if temas:
            opcoes = [
                discord.SelectOption(
                    label=str(catalogo[chave].get("nome", chave))[:100],
                    value=chave,
                    default=perfil.get("tema") == chave,
                )
                for chave in temas[:25]
            ]
            select_tema = discord.ui.Select(
                placeholder="Equipar tema comprado",
                options=opcoes,
                row=0,
            )

            async def tema_cb(interaction: discord.Interaction):
                if interaction.user.id != self.autor_id:
                    await interaction.response.send_message(
                        "Este menu pertence a outro usuário.",
                        ephemeral=True,
                    )
                    return

                chave = select_tema.values[0]
                tema = obter_tema_info(chave)
                perfil_atual = get_profile_user(self.autor_id)
                perfil_atual["tema"] = chave
                # Mantém a chave antiga por compatibilidade com outros trechos
                # do bot que ainda leem "cor"; a cor passa a vir do tema equipado.
                perfil_atual["cor"] = tema.get(
                    "cor_hex", "#7C3AED"
                )
                salvar_json(ARQUIVO_DADOS, dados_bot)
                await self.atualizar_preview(interaction)

            select_tema.callback = tema_cb
            self.add_item(select_tema)

        backgrounds = []
        for item in inv.get("backgrounds", []):
            raiz = _normalizar_nome_background(str(item))
            if raiz and resolver_background_por_nome(raiz):
                if raiz.lower() not in [x.lower() for x in backgrounds]:
                    backgrounds.append(raiz)

        if backgrounds:
            opcoes = [
                discord.SelectOption(
                    label=f"{nome}.png"[:100],
                    value=nome,
                    default=(
                        _normalizar_nome_background(
                            perfil.get("background")
                        ).lower()
                        == nome.lower()
                    ),
                )
                for nome in backgrounds[:25]
            ]
            select_bg = discord.ui.Select(
                placeholder="Equipar background comprado",
                options=opcoes,
                row=1,
            )

            async def bg_cb(interaction: discord.Interaction):
                if interaction.user.id != self.autor_id:
                    await interaction.response.send_message(
                        "Este menu pertence a outro usuário.",
                        ephemeral=True,
                    )
                    return

                nome = select_bg.values[0]
                perfil_atual = get_profile_user(self.autor_id)
                perfil_atual["background"] = nome
                perfil_atual.pop("background_url", None)
                salvar_json(ARQUIVO_DADOS, dados_bot)
                await self.atualizar_preview(interaction)

            select_bg.callback = bg_cb
            self.add_item(select_bg)

        layouts = []
        catalogo_layouts = listar_layouts()
        for item in inv.get("layouts", []):
            chave = _chave_layout(str(item))
            if chave in catalogo_layouts and chave not in layouts:
                layouts.append(chave)

        layout_atual = _chave_layout(perfil.get("layout", "padrao")) or "padrao"
        opcoes_layout = [discord.SelectOption(
            label="Padrão",
            value=LAYOUT_PADRAO_CHAVE,
            description="Voltar à organização original do perfil",
            default=layout_atual == LAYOUT_PADRAO_CHAVE,
        )]
        for chave in layouts:
            info_layout = catalogo_layouts[chave]
            rar_info = obter_info_raridade(info_layout.get("raridade", "raro"))
            opcoes_layout.append(discord.SelectOption(
                label=f"{rar_info['icone']} {str(info_layout.get('nome', chave))}"[:100],
                value=chave,
                description=f"{rar_info['nome']} • {info_layout.get('descricao', 'Layout de perfil')}"[:100],
                default=layout_atual == chave,
            ))
        select_layout = discord.ui.Select(
            placeholder="📐 Escolher layout do perfil",
            options=opcoes_layout[:25],
            row=3,
            min_values=1,
            max_values=1,
        )
        async def layout_cb(interaction: discord.Interaction):
            if interaction.user.id != self.autor_id:
                await interaction.response.send_message("Este menu pertence a outro usuário.", ephemeral=True)
                return
            chave = select_layout.values[0]
            if chave != LAYOUT_PADRAO_CHAVE:
                inv_atual = get_inv_user(self.autor_id)
                possui = any(_chave_layout(str(item)) == chave for item in inv_atual.get("layouts", []))
                if chave not in listar_layouts() or not possui:
                    await interaction.response.send_message("Você não possui esse layout ou ele não está mais disponível.", ephemeral=True)
                    return
            perfil_atual = get_profile_user(self.autor_id)
            perfil_atual["layout"] = chave
            salvar_json(ARQUIVO_DADOS, dados_bot)
            await self.atualizar_preview(interaction)
        select_layout.callback = layout_cb
        self.add_item(select_layout)

        titulos = [
            item
            for item in inv.get("titulos", [])
            if obter_titulo_catalogo(str(item))
        ]
        if titulos:
            opcoes = []
            for chave in titulos[:25]:
                info = obter_titulo_catalogo(str(chave)) or {}
                opcoes.append(
                    discord.SelectOption(
                        label=formatar_titulo_com_icone(
                            info.get("nome", str(chave)),
                            info.get("icone", ""),
                        )[:100],
                        value=str(chave),
                        default=(
                            perfil.get("titulo", "").lower()
                            == info.get("nome", "").lower()
                        ),
                    )
                )

            select_titulo = discord.ui.Select(
                placeholder="Equipar título comprado",
                options=opcoes,
                row=2,
            )

            async def titulo_cb(interaction: discord.Interaction):
                if interaction.user.id != self.autor_id:
                    await interaction.response.send_message(
                        "Este menu pertence a outro usuário.",
                        ephemeral=True,
                    )
                    return

                chave = select_titulo.values[0]
                info = obter_titulo_catalogo(chave) or {}
                perfil_atual = get_profile_user(self.autor_id)
                perfil_atual["titulo"] = info.get("nome", chave)
                perfil_atual["titulo_icone"] = info.get("icone", "")
                salvar_json(ARQUIVO_DADOS, dados_bot)
                await self.atualizar_preview(interaction)

            select_titulo.callback = titulo_cb
            self.add_item(select_titulo)

    @discord.ui.button(label="Conquistas", style=discord.ButtonStyle.secondary, emoji="🏆", row=4)
    async def abrir_conquistas(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id:
            return await interaction.response.send_message("Este menu pertence a outro usuário.", ephemeral=True)
        try:
            with open("conquistas_data.json", "r", encoding="utf-8") as f:
                cd = json.load(f)
        except (OSError, json.JSONDecodeError):
            cd = {"conquistas": {}, "usuarios": {}}
        desbloq = cd.get("usuarios", {}).get(str(self.autor_id), {}).get("desbloqueadas", [])
        if not desbloq:
            return await interaction.response.send_message("Você ainda não possui conquistas desbloqueadas.", ephemeral=True)

        class GerenciarConquistasPerfil(discord.ui.View):
            def __init__(self):
                super().__init__(timeout=120); self.selecionada = None
                opcoes = [discord.SelectOption(label=str(cd.get("conquistas", {}).get(k, {}).get("nome", k))[:100], value=k) for k in desbloq[:25]]
                sel = discord.ui.Select(placeholder="Escolha uma conquista", options=opcoes)
                async def selecionar(i):
                    if i.user.id != self_outer.autor_id:
                        return await i.response.send_message("Este menu pertence a outro usuário.", ephemeral=True)
                    self.selecionada = sel.values[0]
                    await i.response.send_message("Conquista selecionada. Escolha Equipar ou Remover.", ephemeral=True)
                sel.callback = selecionar; self.add_item(sel)
            async def alterar(self, i, remover):
                if i.user.id != self_outer.autor_id:
                    return await i.response.send_message("Este menu pertence a outro usuário.", ephemeral=True)
                if not self.selecionada:
                    return await i.response.send_message("Selecione uma conquista primeiro.", ephemeral=True)
                try:
                    with open("conquistas_data.json", "r", encoding="utf-8") as f: atual = json.load(f)
                except (OSError, json.JSONDecodeError): atual = {"usuarios": {}}
                reg = atual.setdefault("usuarios", {}).setdefault(str(self_outer.autor_id), {"desbloqueadas": [], "equipadas": []})
                equip = reg.setdefault("equipadas", []); key = self.selecionada
                if remover:
                    if key not in equip: return await i.response.send_message("Essa conquista não está equipada.", ephemeral=True)
                    equip.remove(key); msg = "Conquista removida do perfil."
                else:
                    if key in equip: return await i.response.send_message("Essa conquista já está equipada.", ephemeral=True)
                    if len(equip) >= 5: return await i.response.send_message("Você já equipou o máximo de 5 conquistas.", ephemeral=True)
                    equip.append(key); msg = "Conquista equipada no perfil!"
                with open("conquistas_data.json", "w", encoding="utf-8") as f: json.dump(atual, f, indent=2, ensure_ascii=False)
                await i.response.send_message("✅ " + msg, ephemeral=True)
            @discord.ui.button(label="Equipar", style=discord.ButtonStyle.success, emoji="⭐")
            async def equipar(self, i, b): await self.alterar(i, False)
            @discord.ui.button(label="Remover", style=discord.ButtonStyle.danger, emoji="➖")
            async def remover(self, i, b): await self.alterar(i, True)

        self_outer = self
        await interaction.response.send_message("Gerencie as conquistas exibidas no perfil (máximo 5):", view=GerenciarConquistasPerfil(), ephemeral=True)

    @discord.ui.button(
        label="Editar biografia",
        style=discord.ButtonStyle.primary,
        emoji="📝",
        row=4,
    )
    async def editar_campos(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "Este menu pertence a outro usuário.",
                ephemeral=True,
            )
            return

        await interaction.response.send_modal(ModalCamposPerfil(self))
