"""Imagem (PNG) do cartão do jogador e preparo da foto enviada. Não usa Streamlit.

A fonte vem, nesta ordem, de: assets/fonte.ttf e assets/fonte-negrito.ttf (se você quiser uma
fonte sua), fontes comuns do sistema (Windows/Linux/Mac) e a fonte embutida do Pillow."""

import io
import math
import re
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, UnidentifiedImageError

from .config import CORES_CHIP, COR_NOTA

LARGURA, ALTURA = 1080, 1350          # 4:5, bom para WhatsApp e Instagram
TAMANHO_FOTO = 512                    # lado da foto guardada (quadrada)
MAX_BYTES_FOTO = 8 * 1024 * 1024
MAX_PIXELS_FOTO = 40_000_000

PASTA_ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONTES_NORMAL = ["fonte.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
                 "/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
FONTES_NEGRITO = ["fonte-negrito.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
                  "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                  "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]

FUNDO_TOPO, FUNDO_BASE = (14, 17, 23), (30, 36, 50)
TEXTO, TEXTO_SUAVE = (250, 250, 250), (160, 166, 178)
PAINEL = (36, 42, 58)
ACENTOS = {"Alfa": "#E8E8E8", "Bravo": "#B5BBC4", "Charlie": "#E53935", "Delta": "#1E88E5"}
ACENTO_PADRAO = "#4C8BF5"
CORES_SELO = {"Matador": "#ff4d4d", "Maestro": "#9b59b6", "Controlador": "#3498db", "Muralha": "#2ecc71",
              "Driblador": "#f1c40f", "Completo": "#e67e22", "Em avaliação": "#a0a6b2"}

EIXOS_RADAR = ["Ataque", "Criação", "Passe", "Defesa", "Drible"]
METRICAS = {
    False: {"tiles": [("Gols", "gols"), ("Assistências", "assists"), ("G+A", "ga"),
                      ("Chances criadas", "chances_criadas"), ("Desarmes", "desarmes"),
                      ("Interceptações", "interceptacoes")],
            "barras": [("Passes certos", "pct_passes"), ("Dribles certos", "pct_dribles"),
                       ("Chutes no gol", "pct_chutes")]},
    True: {"tiles": [("Defesas", "defesas"), ("Defesas difíceis", "defesas_dificies"),
                     ("Tentativas de defesa", "tentativas_defesa"), ("Passes certos", "passes_certos"),
                     ("Desarmes", "desarmes"), ("Interceptações", "interceptacoes")],
           "barras": [("Defesas", "pct_defesas"), ("Defesas difíceis", "pct_defesas_dificeis"),
                      ("Passes certos", "pct_passes")]},
}


# ---------------------------------------------------------
# foto
# ---------------------------------------------------------

def preparar_foto(bytes_imagem):
    """Foto enviada -> PNG quadrado (recorte central) de TAMANHO_FOTO px. ValueError se não der."""
    if len(bytes_imagem) > MAX_BYTES_FOTO:
        raise ValueError(f"A imagem é grande demais (máximo {MAX_BYTES_FOTO // (1024 * 1024)} MB).")
    try:
        imagem = Image.open(io.BytesIO(bytes_imagem))
        if imagem.width * imagem.height > MAX_PIXELS_FOTO:
            raise ValueError("A imagem tem pixels demais.")
        imagem = ImageOps.exif_transpose(imagem)   # respeita a rotação do celular
        if imagem.mode in ("RGBA", "LA", "P"):
            imagem = imagem.convert("RGBA")
            fundo = Image.new("RGBA", imagem.size, FUNDO_BASE + (255,))
            imagem = Image.alpha_composite(fundo, imagem)
        imagem = ImageOps.fit(imagem.convert("RGB"), (TAMANHO_FOTO, TAMANHO_FOTO), Image.LANCZOS)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError("Não consegui abrir esse arquivo como imagem (use PNG, JPG ou WebP).") from None

    saida = io.BytesIO()
    imagem.save(saida, "PNG", optimize=True)
    return saida.getvalue()


# ---------------------------------------------------------
# desenho
# ---------------------------------------------------------

def _fonte(tamanho, negrito=False):
    for caminho in (FONTES_NEGRITO if negrito else FONTES_NORMAL):
        arquivo = PASTA_ASSETS / caminho if not Path(caminho).is_absolute() and ":" not in caminho else Path(caminho)
        if arquivo.is_file():
            try:
                return ImageFont.truetype(str(arquivo), tamanho)
            except OSError:
                continue
    return ImageFont.load_default(tamanho)   # fonte embutida do Pillow (>= 10.1)


def _hex(cor):
    cor = cor.lstrip("#")
    return tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))


def _sem_emoji(texto):
    return re.sub(r"[^\w\s+\-/%.,()ªº·]", "", texto or "").strip()


def _largura(d, texto, fonte):
    return d.textlength(texto, font=fonte)


def _ajustar(d, texto, tamanho, largura_max, negrito=True, minimo=34):
    """Maior fonte (até `tamanho`) em que o texto cabe na largura."""
    while tamanho > minimo:
        fonte = _fonte(tamanho, negrito)
        if _largura(d, texto, fonte) <= largura_max:
            return fonte
        tamanho -= 4
    return _fonte(minimo, negrito)


def _fundo():
    img = Image.new("RGB", (LARGURA, ALTURA), FUNDO_TOPO)
    d = ImageDraw.Draw(img)
    for y in range(ALTURA):
        t = y / (ALTURA - 1)
        d.line([(0, y), (LARGURA, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(FUNDO_TOPO, FUNDO_BASE)))
    return img


def _circulo(imagem, diametro):
    """Recorta a imagem em círculo (borda suave)."""
    imagem = ImageOps.fit(imagem.convert("RGB"), (diametro, diametro), Image.LANCZOS)
    mascara = Image.new("L", (diametro * 4, diametro * 4), 0)
    ImageDraw.Draw(mascara).ellipse([0, 0, diametro * 4 - 1, diametro * 4 - 1], fill=255)
    saida = imagem.convert("RGBA")
    saida.putalpha(mascara.resize((diametro, diametro), Image.LANCZOS))
    return saida


def _iniciais(nome):
    partes = [p for p in re.sub(r"\(.*?\)", "", nome).replace(".", " ").split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def _chip(d, x, y, texto, fundo, cor_texto, fonte, contorno=(120, 126, 140)):
    """Chip arredondado com o canto superior esquerdo em (x, y). Devolve o x do fim + espaço."""
    largura = _largura(d, texto, fonte) + 44
    altura = fonte.size + 22
    d.rounded_rectangle([x, y, x + largura, y + altura], radius=altura // 2, fill=fundo, outline=contorno, width=2)
    d.text((x + largura / 2, y + altura / 2), texto, font=fonte, fill=cor_texto, anchor="mm")
    return x + largura + 14


def _radar(base, centro, raio, valores, acento):
    cx, cy = centro
    pontos_eixo = [(cx + raio * math.cos(-math.pi / 2 + 2 * math.pi * i / 5),
                    cy + raio * math.sin(-math.pi / 2 + 2 * math.pi * i / 5)) for i in range(5)]

    sobreposicao = Image.new("RGBA", base.size, (0, 0, 0, 0))
    o = ImageDraw.Draw(sobreposicao)
    for nivel in (0.25, 0.5, 0.75, 1.0):
        o.polygon([(cx + (x - cx) * nivel, cy + (y - cy) * nivel) for x, y in pontos_eixo],
                  outline=(255, 255, 255, 60), width=2)
    for x, y in pontos_eixo:
        o.line([(cx, cy), (x, y)], fill=(255, 255, 255, 45), width=2)

    dados = [(cx + (x - cx) * v / 100, cy + (y - cy) * v / 100)
             for (x, y), v in zip(pontos_eixo, valores)]
    o.polygon(dados, fill=acento + (110,), outline=acento + (255,), width=6)
    for x, y in dados:
        o.ellipse([x - 9, y - 9, x + 9, y + 9], fill=acento + (255,))
    base.alpha_composite(sobreposicao)

    d = ImageDraw.Draw(base)
    for i, (rotulo, v) in enumerate(zip(EIXOS_RADAR, valores)):
        angulo = -math.pi / 2 + 2 * math.pi * i / 5
        x, y = cx + (raio + 62) * math.cos(angulo), cy + (raio + 52) * math.sin(angulo)
        d.text((x, y - 15), rotulo, font=_fonte(28), fill=TEXTO_SUAVE, anchor="mm")
        d.text((x, y + 17), f"{v:.0f}", font=_fonte(34, True), fill=acento, anchor="mm")


def _barra(d, x, y, largura, rotulo, valor, acento):
    d.text((x, y), rotulo, font=_fonte(30), fill=TEXTO_SUAVE, anchor="lm")
    texto = "—" if valor is None else f"{valor:.0f}%"
    d.text((x + largura, y), texto, font=_fonte(34, True), fill=TEXTO, anchor="rm")
    d.rounded_rectangle([x, y + 24, x + largura, y + 40], radius=8, fill=(58, 66, 86))
    if valor:
        d.rounded_rectangle([x, y + 24, x + max(16, largura * min(valor, 100) / 100), y + 40], radius=8, fill=acento)


def _numero(v):
    v = v or 0
    return f"{v:.0f}"


def gerar_cartao(dados, foto_png=None):
    """PNG (bytes) do cartão. dados: o dict de B.dados_cartao(); foto_png: bytes de preparar_foto()."""
    goleiro = dados["goleiro"]
    time = dados["time"]
    acento = _hex(ACENTOS.get(time, ACENTO_PADRAO))
    fundo_time, texto_time = CORES_CHIP.get(time, ("#555555", "#FFFFFF"))
    cor_nota = _hex(COR_NOTA[dados["cor_nota"]])

    base = _fundo().convert("RGBA")
    d = ImageDraw.Draw(base)
    margem = 60

    # faixa do time e cabeçalho
    d.rectangle([0, 0, LARGURA, 16], fill=acento)
    d.text((margem, 66), "NORLAM LEAGUE", font=_fonte(36, True), fill=TEXTO, anchor="lm")
    d.text((LARGURA - margem, 66), dados["escopo"], font=_fonte(32), fill=TEXTO_SUAVE, anchor="rm")

    # foto (ou iniciais)
    diametro, fx, fy = 340, margem, 120
    d.ellipse([fx - 10, fy - 10, fx + diametro + 10, fy + diametro + 10], fill=acento)
    if foto_png:
        base.alpha_composite(_circulo(Image.open(io.BytesIO(foto_png)), diametro), (fx, fy))
    else:
        d.ellipse([fx, fy, fx + diametro, fy + diametro], fill=_hex(fundo_time))
        d.text((fx + diametro / 2, fy + diametro / 2), _iniciais(dados["nome"]),
               font=_fonte(150, True), fill=_hex(texto_time), anchor="mm")

    # nome, chips, selo e nota
    x0, largura_texto = fx + diametro + 50, LARGURA - margem - (fx + diametro + 50)
    d.text((x0, 190), dados["nome"], font=_ajustar(d, dados["nome"], 84, largura_texto), fill=TEXTO, anchor="ls")

    chip = _fonte(28, True)
    x = _chip(d, x0, 222, time or "—", _hex(fundo_time), _hex(texto_time), chip)
    x = _chip(d, x, 222, dados["posicao"], PAINEL, TEXTO, chip)
    _chip(d, x, 222, f"{dados['jogos']} jogos", PAINEL, TEXTO, chip)

    # o selo vem do radar de jogadores de linha; para o goleiro não faz sentido
    selo = "Goleiro" if goleiro else _sem_emoji(dados["selo"])
    cores_selo = {**CORES_SELO, "Goleiro": ACENTOS.get(time, ACENTO_PADRAO)}
    x = x0
    for k, parte in enumerate(p for p in selo.split(" + ") if p):
        if k:
            d.text((x, 322), " + ", font=_fonte(40), fill=TEXTO_SUAVE, anchor="ls")
            x += _largura(d, " + ", _fonte(40))
        d.text((x, 322), parte, font=_fonte(40, True), fill=_hex(cores_selo.get(parte, "#ffffff")), anchor="ls")
        x += _largura(d, parte, _fonte(40, True))

    d.text((x0, 440), f"{dados['nota']:.2f}", font=_fonte(130, True), fill=cor_nota, anchor="ls")
    d.text((x0 + 330, 400), "NOTA MÉDIA", font=_fonte(30, True), fill=TEXTO_SUAVE, anchor="lm")
    d.text((x0 + 330, 438), "de 3 a 10", font=_fonte(26), fill=TEXTO_SUAVE, anchor="lm")

    # painel da esquerda: radar (linha) ou destaque de defesas (goleiro)
    top = 510
    d.rounded_rectangle([margem, top, 600, top + 480], radius=28, fill=PAINEL)
    if goleiro:
        defesas = dados["totais"].get("defesas", 0)
        d.text((330, top + 140), _numero(defesas), font=_fonte(190, True), fill=acento, anchor="mm")
        d.text((330, top + 270), "DEFESAS", font=_fonte(40, True), fill=TEXTO, anchor="mm")
        pct = dados["pct"].get("pct_defesas")
        d.text((330, top + 330), "—" if pct is None else f"{pct:.0f}% de aproveitamento",
               font=_fonte(32), fill=TEXTO_SUAVE, anchor="mm")
    else:
        radar = dados.get("radar") or {}
        _radar(base, (330, top + 258), 150, [radar.get(e, 0) for e in EIXOS_RADAR], acento)
        d = ImageDraw.Draw(base)

    # painel da direita: 6 números
    tiles = METRICAS[goleiro]["tiles"]
    for k, (rotulo, chave) in enumerate(tiles):
        col, lin = k % 2, k // 2
        tx, ty = 640 + col * 200, top + lin * 165
        d.rounded_rectangle([tx, ty, tx + 190, ty + 150], radius=24, fill=PAINEL)
        d.text((tx + 95, ty + 62), _numero(dados["totais"].get(chave, 0)), font=_fonte(68, True), fill=TEXTO, anchor="mm")
        d.text((tx + 95, ty + 116), rotulo, font=_ajustar(d, rotulo, 26, 170, negrito=False, minimo=18),
               fill=TEXTO_SUAVE, anchor="mm")

    # barras de eficiência
    by = top + 540
    d.rounded_rectangle([margem, by - 40, LARGURA - margem, by + 205], radius=28, fill=PAINEL)
    for k, (rotulo, chave) in enumerate(METRICAS[goleiro]["barras"]):
        _barra(d, margem + 40, by + 16 + k * 70, LARGURA - 2 * margem - 80, rotulo, dados["pct"].get(chave), acento)

    d.text((LARGURA / 2, ALTURA - 40), f"NorlamScore · {date.today().strftime('%d/%m/%Y')}",
           font=_fonte(26), fill=TEXTO_SUAVE, anchor="mm")

    saida = io.BytesIO()
    base.convert("RGB").save(saida, "PNG", optimize=True)
    return saida.getvalue()
