"""Peças visuais reutilizadas pelas abas (cartões, chips, tabelas lado a lado, gráficos)."""

import base64
import html as _html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .config import CORES_CHIP, COR_NOTA, COR_PLOT, MENOR_MELHOR, PCT_CARTAO
from .cartao_imagem import miniatura_jpeg
from .dados import trofeus_do_jogador
from .trofeus_texto import agrupar_trofeus, rotulo_trofeu


def html(txt):
    """Renderiza HTML. As linhas são coladas para o markdown não tratar
    texto indentado como bloco de código."""
    st.markdown("".join(linha.strip() for linha in txt.splitlines()),
                unsafe_allow_html=True)


# =========================================================
# FUNÇÕES DE APOIO (visual)
# =========================================================

def time_do(B, jogador):
    # juntando edições, é o time da edição mais recente do jogador
    return B.mapa_times.get(jogador, "").capitalize()


def _eh_escuro(cor_hex):
    r, g, b = (int(cor_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b < 70


def chip_time(nome_time, rotulo=None):
    fundo, texto = CORES_CHIP.get(nome_time, ("#555555", "#FFFFFF"))
    # camisa preta (Bravo) some no tema escuro: ganha um contorno claro
    borda = "border-color:rgba(255,255,255,.7);" if _eh_escuro(fundo) else ""
    return (f"<span class='nl-chip' style='background:{fundo};color:{texto};{borda}'>"
            f"{rotulo or nome_time or '—'}</span>")


@st.cache_data(show_spinner=False)
def _uri_da_miniatura(foto, lado):
    return "data:image/jpeg;base64," + base64.b64encode(miniatura_jpeg(foto, lado)).decode()


def _foto_ou_none(B, nome):
    try:
        return B.foto_do_jogador(nome)
    except OSError:      # sem conexão com o armazenamento: a página abre com as iniciais
        return None


def _iniciais(nome):
    partes = [p for p in nome.replace("(GOL)", "").replace(".", " ").split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def avatar_html(B, nome, tamanho=48, borda=None):
    """Foto redonda do jogador (miniatura da foto guardada) ou, sem foto, as iniciais na cor do time."""
    estilo = f"width:{tamanho}px;height:{tamanho}px;" + (f"border-color:{borda};" if borda else "")
    foto = _foto_ou_none(B, nome)
    if foto:
        return f"<img class='nl-avatar' style='{estilo}' src='{_uri_da_miniatura(foto, tamanho * 2)}' alt=''>"
    fundo, texto = CORES_CHIP.get(time_do(B, nome), ("#555555", "#FFFFFF"))
    return (f"<span class='nl-avatar' style='{estilo}font-size:{max(10, int(tamanho * 0.4))}px;"
            f"background:{fundo};color:{texto}'>{_html.escape(_iniciais(nome))}</span>")


def aviso_edicao_comecando(B):
    """Banner para as páginas de rankings, recordes e gráficos quando há poucos jogos lançados."""
    if B.edicao_comecando():
        n = B.total_de_jogos()
        st.info(f"🌱 A edição está começando: {'só ' if n < 2 else ''}{n} "
                f"jogo{'s' if n != 1 else ''} lançado{'s' if n != 1 else ''} até agora. "
                "Rankings, recordes e gráficos ficam mais interessantes depois da 2ª rodada.")


def chips_times(B, jogador):
    # juntando edições, mostra o time de cada edição (ex.: 1ª ed · Bravo, 2ª ed · Delta)
    historico = B.historico_times.get(jogador, [])
    if B.MULTI and historico:
        return "".join(chip_time(t, f"{e}ª ed · {t}") for e, t in historico)
    return chip_time(time_do(B, jogador))


def posicao_do(B, jogador):
    pos = B.get_jogador(jogador)["posicao"].dropna()
    return pos.mode().iloc[0] if not pos.empty else "sem posição"


def rotulo_jogador(B, jogador):
    return f"🧤 {jogador}" if B.eh_goleiro(jogador) else jogador


def trofeus_html(trofeus):
    chips = ""
    for titulo, emoji, edicoes in agrupar_trofeus(trofeus):
        detalhe = ", ".join(f"{e}ª" for e in edicoes)
        chips += (f"<span class='nl-trofeu' title='{titulo}: {detalhe} edição'>{emoji} "
                  f"{rotulo_trofeu(titulo, edicoes)}</span>")
    return f"<div class='trofeus'>{chips}</div>" if chips else ""


def hero(B, jogador, mini=False):
    nota = B.nota_media(jogador)
    cor = COR_NOTA[B.cor_nota(nota)]
    badge = B.badge_jogador(jogador)
    selo = B.badge_formatado(badge) if badge else ""
    n_jogos = len(B.get_jogador(jogador))
    icone = "🧤" if B.eh_goleiro(jogador) else "⚽"
    classe = "nl-hero nl-hero-mini" if mini else "nl-hero"
    cons = B.consistencia(jogador)
    chip_cons = (f"<span class='nl-chip' title='Desvio padrão das notas por jogo (menor = mais regular)'>"
                 f"Consistência ±{cons:.2f}</span>" if pd.notna(cons) else "")
    trofeus = trofeus_html(trofeus_do_jogador(B, jogador))

    html(f"""
    <div class='{classe}'>
      {avatar_html(B, jogador, 64 if mini else 104)}
      <div>
        <div class='nome'>{icone} {jogador}</div>
        <div class='meta'>{chips_times(B, jogador)}
          <span class='nl-chip'>{posicao_do(B, jogador)}</span>
          <span class='nl-chip'>{n_jogos} jogos</span>{chip_cons}</div>
        <div class='selo'>{selo}</div>
        {trofeus}
      </div>
      <div class='nl-nota'>
        <div class='valor' style='color:{cor}'>{nota:.2f}</div>
        <div class='rotulo'>NOTA MÉDIA</div>
      </div>
    </div>
    """)


def grid_cards(itens, largo=False):
    """itens: lista de dicts com rotulo, valor, sub e, se houver, pct e extra.
    largo=True usa cartões mais largos (textos longos)."""
    cards = ""
    for it in itens:
        pct = f"<div class='pct'>{it['pct']}</div>" if it.get("pct") else ""
        cards += (f"<div class='nl-card'><div class='rotulo'>{it['rotulo']}</div>"
                  f"<div class='valor'>{it['valor']}</div>{pct}"
                  f"<div class='sub'>{it.get('sub', '')}</div>{it.get('extra', '')}</div>")
    html(f"<div class='nl-grid{' nl-grid-largo' if largo else ''}'>{cards}</div>")


def texto_pct(coluna, valor):
    """valor entre 0 e 1 (ou vazio) -> '80.5% de acerto'"""
    if coluna not in PCT_CARTAO:
        return ""
    legenda = PCT_CARTAO[coluna][1]
    if pd.isna(valor):
        return "— sem tentativas"
    return f"{valor * 100:.1f}% {legenda}"


def barra(rotulo, valor):
    valor = 0 if pd.isna(valor) else min(max(float(valor), 0), 1)
    html(f"""
    <div class='nl-bar'>
      <div class='topo'><span>{rotulo}</span><b>{valor * 100:.1f}%</b></div>
      <div class='trilho'><div class='preench' style='width:{valor * 100:.1f}%'></div></div>
    </div>
    """)


def estilo_grafico(fig, altura=450):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#1A1F2B",
        plot_bgcolor="#1A1F2B",
        height=altura,
        margin=dict(l=20, r=20, t=50, b=20),
        font=dict(size=13, color="white"),
    )
    return fig


# ---------- posição do jogador em cada estatística ----------

def pools_ranking(B, jogador):
    """Quem entra na comparação: jogadores da mesma função (linha ou goleiro),
    no campeonato todo e só no time do jogador."""
    goleiro = B.eh_goleiro(jogador)
    campeonato = [p for p in B.stats.index if B.eh_goleiro(p) == goleiro]
    meu_time = B.mapa_times.get(jogador)
    do_time = [p for p in campeonato if B.mapa_times.get(p) == meu_time]
    return campeonato, do_time


def _classe_rank(posicao):
    return "ouro" if posicao == 1 else "top" if posicao <= 3 else ""


def pilulas_rank(B, jogador, coluna, pool_camp, pool_time):
    """🌍 posição no campeonato e 👥 posição no time (pela média por jogo)."""
    serie = B.stats[coluna]
    menos_melhor = coluna in MENOR_MELHOR

    # quem tem zero numa estatística de "mais é melhor" fica sem posição
    if not menos_melhor and serie[jogador] == 0:
        return ""

    def posicao(pool):
        return int(serie[pool].rank(method="min", ascending=menos_melhor)[jogador])

    onde = "no geral (todas as edições)" if B.MULTI else "no campeonato"
    dica = " (aqui, menos é melhor)" if menos_melhor else ""

    rc = posicao(pool_camp)
    saida = (f"<span class='nl-rk {_classe_rank(rc)}' "
             f"title='{rc}º {onde}, entre {len(pool_camp)} jogadores{dica}'>"
             f"🌍 #{rc}<small>/{len(pool_camp)}</small></span>")

    # com um só jogador no time (ex.: o goleiro) não há o que comparar
    if len(pool_time) > 1:
        rt = posicao(pool_time)
        qual = "no time atual" if B.MULTI else "no time"
        saida += (f"<span class='nl-rk {_classe_rank(rt)}' "
                  f"title='{rt}º {qual}, entre {len(pool_time)} jogadores{dica}'>"
                  f"👥 #{rt}<small>/{len(pool_time)}</small></span>")

    return f"<div class='nl-rk-linha'>{saida}</div>"


# =========================================================
# ABA 2 - COMPARAR
# =========================================================

def tabela_vs(cab_a, cab_b, linhas):
    """Tabela lado a lado (A | métrica | B).
    linhas: (rótulo, a, b, maior_melhor, formato) ou um texto (título de seção).
    maior_melhor None = sem destaque; formato = casas decimais ou "pct".
    Devolve [vitórias de A, vitórias de B, empates]."""

    def formatar(v, formato):
        if pd.isna(v):
            return "—"
        return f"{v:.1f}%" if formato == "pct" else f"{v:.{formato}f}"

    vitorias = [0, 0, 0]
    corpo = ""

    for linha in linhas:
        if isinstance(linha, str):
            corpo += f"<tr class='sec'><td colspan='3'>{linha}</td></tr>"
            continue

        rotulo, a, b, maior_melhor, formato = linha
        cls_a = cls_b = ""

        if maior_melhor is not None and not (pd.isna(a) or pd.isna(b)):  # sem dado: ninguém "vence"
            if a == b:
                vitorias[2] += 1
            elif (a > b) == maior_melhor:
                cls_a = "venc"
                vitorias[0] += 1
            else:
                cls_b = "venc"
                vitorias[1] += 1

        corpo += (
            f"<tr><td class='{cls_a}'>{formatar(a, formato)}</td>"
            f"<td class='rot'>{rotulo}</td>"
            f"<td class='{cls_b}'>{formatar(b, formato)}</td></tr>"
        )

    cabecalho = f"<tr class='head'><td>{cab_a}</td><td></td><td>{cab_b}</td></tr>"
    html(f"<div class='nl-rolagem'><table class='nl-vs'>{cabecalho}{corpo}</table></div>")

    return vitorias


def barras_confronto(time_a, time_b, linhas):
    """Barras proporcionais (100%) entre dois times, uma por estatística.
    linhas: (rótulo, valor do time A, valor do time B). Estatística zerada para os dois fica vazia."""
    linhas = list(linhas)
    rotulos = [r for r, _, _ in linhas][::-1]          # a primeira linha fica no topo

    def parte(valores, outros):
        return [v / (v + o) * 100 if (v + o) else 0 for v, o in zip(valores, outros)]

    a = [x for _, x, _ in linhas][::-1]
    b = [x for _, _, x in linhas][::-1]

    fig = go.Figure()
    for time, valores, outros in ((time_a, a, b), (time_b, b, a)):
        cor = COR_PLOT.get(time, "gray")
        fig.add_trace(go.Bar(
            y=rotulos, x=parte(valores, outros), orientation="h", name=time,
            marker=dict(color=cor, line=dict(color="white", width=1)),
            text=[f"{v:g}" for v in valores], textposition="inside", insidetextanchor="middle",
            textfont=dict(color="black" if cor == "white" else "white", size=14),
            hovertemplate="%{y}: %{text} (%{x:.0f}%)<extra>" + time + "</extra>"))
    fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.02, x=0))
    fig.update_xaxes(range=[0, 100], ticksuffix="%", title=None)
    fig.update_yaxes(title=None)
    st.plotly_chart(estilo_grafico(fig, 90 + 38 * len(linhas)))


def tabela_classificacao(cl):
    """Tabela de pontos corridos (a saída de B.classificacao); o 1º fica em destaque."""
    linhas = ""
    for pos, r in enumerate(cl.itertuples(), start=1):
        classe = "lider" if pos == 1 else ""
        linhas += (
            f"<tr class='{classe}'><td>{pos}</td><td class='esq'>{chip_time(r.time)}</td>"
            f"<td>{r.J}</td><td>{r.V}</td><td>{r.E}</td><td>{r.D}</td>"
            f"<td>{r.GP}</td><td>{r.GC}</td><td>{r.SG:+d}</td><td><b>{r.Pts}</b></td></tr>"
        )
    cab = "".join(f"<th{' class=esq' if t == 'TIME' else ''}>{t}</th>"
                  for t in ["#", "TIME", "J", "V", "E", "D", "GP", "GC", "SG", "PTS"])
    html(f"<div class='nl-rolagem'><table class='nl-tab'><tr>{cab}</tr>{linhas}</table></div>")


def jogo_html(jogo, meta=""):
    """Cartão de um jogo (dois times, placar, vencedor em verde). jogo: uma linha de B.campeonato."""
    def linha(time, gols):
        vence = "vence" if jogo["vencedor"] == time else ""
        return f"<div class='linha {vence}'><span>{chip_time(time)}</span><span class='gols'>{int(gols)}</span></div>"

    legenda = f"<div class='meta'>{meta}</div>" if meta else ""
    return (f"<div class='nl-jogo'>{linha(jogo['time_a'], jogo['gols_a'])}"
            f"{linha(jogo['time_b'], jogo['gols_b'])}{legenda}</div>")


def lista_jogadores(B):
    """Nomes dos jogadores do escopo, em ordem alfabética."""
    return sorted(B.df["nome_jogador"].unique(), key=str.lower)


def tabela_nl(cabecalhos, linhas, esquerda=()):
    """Tabela .nl-tab; a primeira linha ganha o destaque de líder.
    esquerda: índices das colunas alinhadas à esquerda."""
    cab = "".join(f"<th{' class=esq' if i in esquerda else ''}>{c}</th>"
                  for i, c in enumerate(cabecalhos))
    corpo = ""
    for k, celulas in enumerate(linhas):
        tds = "".join(f"<td{' class=esq' if i in esquerda else ''}>{c}</td>"
                      for i, c in enumerate(celulas))
        corpo += f"<tr class='{'lider' if k == 0 else ''}'>{tds}</tr>"
    html(f"<div class='nl-rolagem'><table class='nl-tab'><tr>{cab}</tr>{corpo}</table></div>")
