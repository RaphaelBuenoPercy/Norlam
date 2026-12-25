"""Imagem (PNG) de uma seleção: os jogadores em campo, cada um na sua posição. Não usa Streamlit.

Serve para a seleção da rodada (7 jogadores) e para a da edição (11): as linhas do campo são montadas
pelas posições (ataque, meio, defesa e goleiro) e a fonte, o recorte em círculo e as cores vêm do
cartao_imagem.py."""

import io
import math
from datetime import date

from PIL import Image

from .cartao_imagem import (ACENTO_PADRAO, ACENTOS, COR_OURO, FUNDO_TOPO, TEXTO, TEXTO_SUAVE, _ajustar, _circulo,
                            _Desenho, _fonte, _hex, _iniciais)
from .config import COR_NOTA, CORES_CHIP

LARGURA, ALTURA = 1080, 1350
CAMPO = (40, 230, 1040, 1250)             # esquerda, topo, direita, base
GRAMADO_TOPO, GRAMADO_BASE = (18, 58, 40), (24, 78, 52)
POR_LINHA_MAX = 5

DEFESA = {"Fixo", "Ala"}
ATAQUE = {"Pivô", "Atacante"}


def _estrela(d, cx, cy, raio, cor):
    pontos = []
    for i in range(10):
        r = raio if i % 2 == 0 else raio * 0.45
        angulo = -math.pi / 2 + i * math.pi / 5
        pontos.append((cx + r * math.cos(angulo), cy + r * math.sin(angulo)))
    d.polygon(pontos, fill=cor)


def _centro_para_fora(lista):
    """Reordena para o primeiro da lista (o de maior nota) ficar no meio da linha."""
    esquerda, direita = [], []
    for k, item in enumerate(lista[1:]):
        (esquerda if k % 2 == 0 else direita).append(item)
    return esquerda[::-1] + lista[:1] + direita


def _repartir(lista):
    """Divide uma linha com gente demais em duas ou mais, de tamanhos parecidos."""
    if len(lista) <= POR_LINHA_MAX:
        return [lista] if lista else []
    n_linhas = math.ceil(len(lista) / POR_LINHA_MAX)
    tamanho = math.ceil(len(lista) / n_linhas)
    return [lista[i:i + tamanho] for i in range(0, len(lista), tamanho)]


def montar_linhas(jogadores):
    """Linhas do campo, do ataque (topo) ao goleiro (base). Em cada linha os de maior nota ficam no
    centro; na defesa os alas ficam nas pontas."""
    goleiros = [j for j in jogadores if j["grupo"] == "goleiro"]
    de_linha = sorted((j for j in jogadores if j["grupo"] != "goleiro"), key=lambda j: -j["nota"])

    ataque = [j for j in de_linha if j["posicao"] in ATAQUE]
    defesa = [j for j in de_linha if j["posicao"] in DEFESA]
    meio = [j for j in de_linha if j["posicao"] not in ATAQUE | DEFESA]

    def arrumar_defesa(parte):
        """Alas nas pontas da linha e os fixos (e o que sobrar) no meio, o de maior nota no centro."""
        alas = [j for j in parte if j["posicao"] == "Ala"][:2]
        return alas[:1] + _centro_para_fora([j for j in parte if j not in alas]) + alas[1:2]

    linhas = []
    for parte in _repartir(ataque):
        linhas.append(_centro_para_fora(parte))
    for parte in _repartir(meio):
        linhas.append(_centro_para_fora(parte))
    for parte in _repartir(defesa):
        linhas.append(arrumar_defesa(parte))
    linhas.append(goleiros[:1])
    return [linha for linha in linhas if linha]


def _gramado():
    esq, topo, dir_, base = CAMPO
    img = Image.new("RGBA", (LARGURA, ALTURA), FUNDO_TOPO + (255,))
    d = _Desenho(img)
    for y in range(topo, base):
        t = (y - topo) / (base - topo)
        d.line([(esq, y), (dir_, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(GRAMADO_TOPO, GRAMADO_BASE)) + (255,))

    linhas = Image.new("RGBA", img.size, (0, 0, 0, 0))
    o = _Desenho(linhas)
    faixa = (base - topo) // 8
    for k in range(0, 8, 2):                       # faixas do gramado cortado
        o.rectangle([esq, topo + k * faixa, dir_, topo + (k + 1) * faixa], fill=(255, 255, 255, 12))
    cor, largura = (255, 255, 255, 80), 4
    meio_x, meio_y = (esq + dir_) // 2, (topo + base) // 2
    o.rectangle([esq + 20, topo + 20, dir_ - 20, base - 20], outline=cor, width=largura)
    o.line([(esq + 20, meio_y), (dir_ - 20, meio_y)], fill=cor, width=largura)
    o.ellipse([meio_x - 110, meio_y - 110, meio_x + 110, meio_y + 110], outline=cor, width=largura)
    for lado in (-1, 1):                           # áreas dos dois gols
        y0 = topo + 20 if lado < 0 else base - 20
        o.rectangle([meio_x - 290, min(y0, y0 - lado * 190), meio_x + 290, max(y0, y0 - lado * 190)], outline=cor, width=largura)
        o.rectangle([meio_x - 130, min(y0, y0 - lado * 80), meio_x + 130, max(y0, y0 - lado * 80)], outline=cor, width=largura)
    img.alpha_composite(linhas)
    return img


def _jogador(base, d, j, cx, cy, diametro, largura_nome):
    time = j["time"]
    acento = _hex(ACENTOS.get(time, ACENTO_PADRAO))
    fundo_time, texto_time = CORES_CHIP.get(time, ("#555555", "#FFFFFF"))
    raio = diametro // 2

    d.ellipse([cx - raio - 6, cy - raio - 6, cx + raio + 6, cy + raio + 6], fill=acento)
    if j.get("foto"):
        base.alpha_composite(_circulo(Image.open(io.BytesIO(j["foto"])), diametro), (cx - raio, cy - raio))
    else:
        d.ellipse([cx - raio, cy - raio, cx + raio, cy + raio], fill=_hex(fundo_time))
        d.text((cx, cy), _iniciais(j["nome"]), font=_fonte(int(diametro * 0.42), True), fill=_hex(texto_time), anchor="mm")

    if j.get("estrela"):
        d.ellipse([cx + raio - 34, cy - raio - 12, cx + raio + 14, cy - raio + 36], fill=(30, 36, 50), outline=COR_OURO, width=3)
        _estrela(d, cx + raio - 10, cy - raio + 12, 17, COR_OURO)

    tamanho_nome = max(20, int(diametro * 0.21))
    nome = j["nome"].replace(" (GOL)", "")
    d.text((cx, cy + raio + tamanho_nome + 4), nome, font=_ajustar(d, nome, tamanho_nome, largura_nome, minimo=18),
           fill=TEXTO, anchor="mm", stroke_width=3, stroke_fill=(8, 22, 14))

    cor_nota = _hex(COR_NOTA[j["cor_nota"]])
    fonte_nota = _fonte(max(18, int(diametro * 0.17)), True)
    texto = f"{j['nota']:.2f}"
    ny = cy + raio + tamanho_nome * 2 + 20
    meia = d.textlength(texto, font=fonte_nota) / 2 + 16
    d.rounded_rectangle([cx - meia, ny - 17, cx + meia, ny + 17], radius=17, fill=(14, 20, 30), outline=cor_nota, width=2)
    d.text((cx, ny), texto, font=fonte_nota, fill=cor_nota, anchor="mm")


def gerar_selecao(titulo, subtitulo, jogadores, legenda_estrela=""):
    """PNG (bytes) da seleção. jogadores: lista de dicts com nome, time, posicao, grupo ("goleiro" ou
    "linha"), nota, cor_nota ("green", "orange" ou "red"), foto (PNG em bytes ou None) e estrela (bool)."""
    base = _gramado()
    d = _Desenho(base)
    esq, topo, dir_, baixo = CAMPO

    d.text((60, 62), "NORLAM LEAGUE", font=_fonte(34, True), fill=TEXTO, anchor="lm")
    d.text((LARGURA - 60, 62), "NorlamScore", font=_fonte(30), fill=TEXTO_SUAVE, anchor="rm")
    d.text((LARGURA / 2, 130), titulo, font=_ajustar(d, titulo, 70, LARGURA - 120, minimo=40), fill=TEXTO, anchor="mm")
    d.text((LARGURA / 2, 188), subtitulo, font=_fonte(34), fill=TEXTO_SUAVE, anchor="mm")

    linhas = montar_linhas(jogadores)
    n = len(linhas)
    diametro = 150
    while True:
        reserva_topo, reserva_base = diametro // 2 + 40, diametro // 2 + 20 + int(diametro * 0.21) * 2 + 60
        passo = (baixo - topo - reserva_topo - reserva_base) / max(n - 1, 1)
        if n == 1 or passo >= diametro + int(diametro * 0.21) * 2 + 50 or diametro <= 76:
            break
        diametro -= 6
    y0 = topo + reserva_topo

    for k, linha in enumerate(linhas):
        cy = round(y0 + k * passo) if n > 1 else round((topo + baixo) / 2)
        largura_faixa = (dir_ - esq - 40) / len(linha)
        for i, j in enumerate(linha):
            cx = round(esq + 20 + largura_faixa * (i + 0.5))
            _jogador(base, d, j, cx, cy, diametro, int(min(largura_faixa - 10, 230)))

    rodape_y = ALTURA - 52
    if legenda_estrela and any(j.get("estrela") for j in jogadores):
        _estrela(d, 70, rodape_y, 15, COR_OURO)
        d.text((96, rodape_y), legenda_estrela, font=_fonte(28), fill=TEXTO_SUAVE, anchor="lm")
    d.text((LARGURA - 60, rodape_y), date.today().strftime("%d/%m/%Y"), font=_fonte(28), fill=TEXTO_SUAVE, anchor="rm")

    saida = io.BytesIO()
    base.convert("RGB").save(saida, "PNG", optimize=True)
    return saida.getvalue()
