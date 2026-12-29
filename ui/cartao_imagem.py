"""Imagem (PNG) do cartão do jogador e preparo da foto enviada. Não usa Streamlit.

A fonte vem, nesta ordem, de: assets/fonte.ttf e assets/fonte-negrito.ttf (vão junto com o projeto,
para o cartão sair igual em qualquer máquina e no servidor), fontes comuns do sistema e, por último,
a fonte embutida do Pillow, que não tem acentos (nesse caso o texto sai sem acento em vez de quebrado)."""

import io
import math
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps, UnidentifiedImageError

from .config import CORES_CHIP, COR_NOTA
from .trofeus_texto import agrupar_trofeus, rotulo_trofeu

LARGURA, ALTURA = 1080, 1350          # 4:5, bom para WhatsApp e Instagram
TAMANHO_FOTO = 512                    # lado da foto guardada (quadrada)
LADO_MAX_FOTO = 1280                  # a foto enviada é reduzida a isso (guardada na sessão para reenquadrar)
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
BARRAS = {
    False: [("Passes certos", "pct_passes"), ("Dribles certos", "pct_dribles"), ("Chutes no gol", "pct_chutes")],
    True: [("Defesas", "pct_defesas"), ("Defesas difíceis", "pct_defesas_dificeis"), ("Passes certos", "pct_passes")],
}
COR_OURO = (241, 196, 15)


# ---------------------------------------------------------
# foto
# ---------------------------------------------------------

def normalizar_foto(bytes_imagem):
    """Foto enviada -> JPEG (bytes) sem recorte, girada como o celular indicou e com no máximo
    LADO_MAX_FOTO px. É a base para enquadrar_foto. ValueError se não for uma imagem aceitável."""
    if len(bytes_imagem) > MAX_BYTES_FOTO:
        raise ValueError(f"A imagem é grande demais (máximo {MAX_BYTES_FOTO // (1024 * 1024)} MB).")
    try:
        imagem = Image.open(io.BytesIO(bytes_imagem))
        if imagem.width * imagem.height > MAX_PIXELS_FOTO:
            raise ValueError("A imagem tem pixels demais.")
        imagem = ImageOps.exif_transpose(imagem)
        if imagem.mode in ("RGBA", "LA", "P"):
            imagem = imagem.convert("RGBA")
            imagem = Image.alpha_composite(Image.new("RGBA", imagem.size, FUNDO_BASE + (255,)), imagem)
        imagem = imagem.convert("RGB")
        imagem.thumbnail((LADO_MAX_FOTO, LADO_MAX_FOTO), Image.LANCZOS)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError("Não consegui abrir esse arquivo como imagem (use PNG, JPG ou WebP).") from None

    saida = io.BytesIO()
    imagem.save(saida, "JPEG", quality=92)
    return saida.getvalue()


def miniatura_jpeg(foto, lado):
    """JPEG quadrado de `lado` px a partir da foto guardada: leve o bastante para ir dentro do HTML da página
    (a foto guardada tem 512 px e centenas de KB)."""
    imagem = Image.open(io.BytesIO(foto)).convert("RGB")
    imagem = ImageOps.fit(imagem, (lado, lado), Image.LANCZOS)
    saida = io.BytesIO()
    imagem.save(saida, "JPEG", quality=85)
    return saida.getvalue()


def enquadrar_foto(foto, horizontal=50, vertical=50, zoom=1.0):
    """Recorta um quadrado da foto e devolve PNG (bytes) de TAMANHO_FOTO px.
    horizontal e vertical (0 a 100) dizem para onde o quadrado vai (50 = centro; 0 = esquerda/topo);
    zoom (1 a 4) aproxima: 1 usa o maior quadrado possível."""
    try:
        imagem = Image.open(io.BytesIO(foto)).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise ValueError("Foto inválida.") from None

    largura, altura = imagem.size
    zoom = min(max(float(zoom), 1.0), 4.0)
    lado = min(largura, altura) / zoom
    esquerda = (largura - lado) * min(max(float(horizontal), 0), 100) / 100
    topo = (altura - lado) * min(max(float(vertical), 0), 100) / 100
    recorte = imagem.crop((round(esquerda), round(topo), round(esquerda + lado), round(topo + lado)))

    saida = io.BytesIO()
    recorte.resize((TAMANHO_FOTO, TAMANHO_FOTO), Image.LANCZOS).save(saida, "PNG", optimize=True)
    return saida.getvalue()


# ---------------------------------------------------------
# desenho
# ---------------------------------------------------------

@lru_cache(maxsize=None)
def _caminho_fonte(negrito):
    for caminho in (FONTES_NEGRITO if negrito else FONTES_NORMAL):
        arquivo = Path(caminho) if (Path(caminho).is_absolute() or ":" in caminho) else PASTA_ASSETS / caminho
        if arquivo.is_file():
            try:
                ImageFont.truetype(str(arquivo), 12)
                return str(arquivo)
            except OSError:
                continue
    return None


@lru_cache(maxsize=None)
def _fonte(tamanho, negrito=False):
    caminho = _caminho_fonte(negrito)
    return ImageFont.truetype(caminho, tamanho) if caminho else ImageFont.load_default(tamanho)


def descricao_fonte():
    """Nome da fonte que o cartão está usando (ou aviso de que caiu na embutida, sem acentos)."""
    caminho = _caminho_fonte(False)
    return Path(caminho).name if caminho else "fonte embutida do Pillow (sem acentos: falta assets/fonte.ttf)"


def _t(texto):
    """Sem nenhuma fonte TrueType a fonte embutida do Pillow não tem acentos: tira os acentos."""
    if _caminho_fonte(False) is not None:
        return texto
    texto = texto.replace("—", "-").replace("·", "-")
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


class _Desenho(ImageDraw.ImageDraw):
    """ImageDraw que passa todo texto por _t()."""

    def text(self, xy, text, *args, **kwargs):
        return super().text(xy, _t(text), *args, **kwargs)

    def textlength(self, text, *args, **kwargs):
        return super().textlength(_t(text), *args, **kwargs)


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

    d = _Desenho(base)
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


def _estrela_pequena(d, cx, cy, raio, cor):
    pontos = []
    for i in range(10):
        r = raio if i % 2 == 0 else raio * 0.45
        angulo = -math.pi / 2 + i * math.pi / 5
        pontos.append((cx + r * math.cos(angulo), cy + r * math.sin(angulo)))
    d.polygon(pontos, fill=cor)


def _trofeus(d, trofeus, x, y, limite):
    """Uma fileira de fichas douradas com os troféus (os que não couberem viram "+N")."""
    fonte = _fonte(24, True)
    rotulos = [rotulo_trofeu(titulo, edicoes) for titulo, _, edicoes in agrupar_trofeus(trofeus)]
    for k, rotulo in enumerate(rotulos):
        largura = d.textlength(rotulo, font=fonte) + 64
        reserva = 90 if k < len(rotulos) - 1 else 0          # espaço para o "+N" se ainda faltar gente
        if x + largura + reserva > limite:
            texto = f"+{len(rotulos) - k}"
            d.rounded_rectangle([x, y, x + 78, y + 44], radius=22, fill=(52, 46, 18), outline=COR_OURO, width=2)
            d.text((x + 39, y + 22), texto, font=fonte, fill=COR_OURO, anchor="mm")
            return
        d.rounded_rectangle([x, y, x + largura, y + 44], radius=22, fill=(52, 46, 18), outline=COR_OURO, width=2)
        _estrela_pequena(d, x + 28, y + 22, 11, COR_OURO)
        d.text((x + 48, y + 22), rotulo, font=fonte, fill=(250, 232, 160), anchor="lm")
        x += largura + 12


def _numero(v):
    v = v or 0
    return f"{v:.0f}"


def gerar_cartao(dados, foto_png=None):
    """PNG (bytes) do cartão. dados: o dict de B.dados_cartao(); foto_png: bytes de enquadrar_foto()."""
    goleiro = dados["goleiro"]
    time = dados["time"]
    acento = _hex(ACENTOS.get(time, ACENTO_PADRAO))
    fundo_time, texto_time = CORES_CHIP.get(time, ("#555555", "#FFFFFF"))
    cor_nota = _hex(COR_NOTA[dados["cor_nota"]])

    base = _fundo().convert("RGBA")
    d = _Desenho(base)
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
    d.text((x0 + 330, 420), "NOTA MÉDIA", font=_fonte(30, True), fill=TEXTO_SUAVE, anchor="lm")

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
        d = _Desenho(base)

    # painel da direita: gols e assistências (ou defesas) + onde o jogador aparece melhor na liga
    for k, t in enumerate(dados["destaques"][:6]):
        col, lin = k % 2, k // 2
        tx, ty = 640 + col * 200, top + lin * 165
        d.rounded_rectangle([tx, ty, tx + 190, ty + 150], radius=24, fill=PAINEL)
        d.text((tx + 95, ty + 48), _numero(t["valor"]), font=_fonte(62, True), fill=TEXTO, anchor="mm")
        d.text((tx + 95, ty + 92), t["rotulo"], font=_ajustar(d, t["rotulo"], 26, 172, negrito=False, minimo=18),
               fill=TEXTO_SUAVE, anchor="mm")
        if t["posicao"]:
            cor = COR_OURO if t["posicao"] == 1 else acento if t["posicao"] <= 3 else TEXTO_SUAVE
            d.text((tx + 95, ty + 124), f"#{t['posicao']} de {t['de']}", font=_fonte(24, True), fill=cor, anchor="mm")

    # barras de eficiência
    by = top + 530
    d.rounded_rectangle([margem, by - 40, LARGURA - margem, by + 182], radius=28, fill=PAINEL)
    for k, (rotulo, chave) in enumerate(BARRAS[goleiro]):
        _barra(d, margem + 40, by + 6 + k * 62, LARGURA - 2 * margem - 80, rotulo, dados["pct"].get(chave), acento)

    # troféus (só aparece se o jogador tem algum)
    if dados.get("trofeus"):
        _trofeus(d, dados["trofeus"], margem, by + 200, LARGURA - margem)

    d.text((LARGURA / 2, ALTURA - 26), f"NorlamScore · {date.today().strftime('%d/%m/%Y')}",
           font=_fonte(26), fill=TEXTO_SUAVE, anchor="mm")

    saida = io.BytesIO()
    base.convert("RGB").save(saida, "PNG", optimize=True)
    return saida.getvalue()
