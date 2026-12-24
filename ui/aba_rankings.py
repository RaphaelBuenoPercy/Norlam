"""Aba Rankings: destaques e ranking por estatística."""

import pandas as pd
import streamlit as st
import plotly.express as px

from .componentes import aviso_edicao_comecando, estilo_grafico, html, time_do
from .config import CORES_CHIP, COR_PLOT
from .secao_selecoes import secao_selecoes


@st.cache_data(show_spinner=False)
def dados_rankings(escopo, _B):
    # "escopo" só existe para o cache não misturar as edições
    return _B.ranking_gols(), _B.ranking_assists(), _B.ranking_mvp(), _B.ranking_nota().round(2)


# =========================================================
# ABA 3 - RANKINGS
# =========================================================

def lista_ranking(B, titulo, serie, n=5, casas=0):
    medalhas = ["🥇", "🥈", "🥉"]
    linhas = ""

    for i, (nome, valor) in enumerate(serie.head(n).items()):
        marca = medalhas[i] if i < 3 else f"{i + 1}."
        fundo, _ = CORES_CHIP.get(time_do(B, nome), ("#555555", "#FFFFFF"))
        linhas += (
            f"<div class='linha'><span>{marca} "
            f"<span class='nl-dot' style='background:{fundo}'></span>{nome}</span>"
            f"<b>{valor:.{casas}f}</b></div>"
        )

    html(f"<div class='nl-rank'><div class='titulo'>{titulo}</div>{linhas}</div>")


def aba_rankings(B, escopo):
    aviso_edicao_comecando(B)
    r_gols, r_assists, r_mvp, r_nota = dados_rankings(escopo, B)

    # mínimo de jogos: vale para a nota (destaque e ranking) e para "Média por jogo"
    jogos_por_jogador = B.df.groupby("nome_jogador").size()
    minimo_jogos = st.number_input("Mínimo de jogos (nota e médias por jogo)",
                                   min_value=1, max_value=50, value=2, step=1)
    r_nota = r_nota[jogos_por_jogador.reindex(r_nota.index).fillna(0) >= minimo_jogos]

    st.markdown("##### 🏆 Destaques" + (" (somando todas as edições)" if B.MULTI else ""))
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        lista_ranking(B, "⚽ Gols", r_gols)
    with c2:
        lista_ranking(B, "🎯 Assistências", r_assists)
    with c3:
        lista_ranking(B, "⭐ MVP (jogos)", r_mvp)
    with c4:
        lista_ranking(B, "📊 Nota média", r_nota, casas=2)

    st.divider()
    secao_selecoes(B)

    st.divider()
    st.markdown("##### 📊 Ranking por estatística")

    f1, f2, f3, f4 = st.columns([1.3, 1.4, 1, 0.8])
    posicao = f1.radio("Posição", ["Jogadores de linha", "Goleiros"], horizontal=True,
                       key="rankings_posicao")
    goleiros = posicao == "Goleiros"

    if goleiros:
        opcoes = ["defesas", "tentativas_defesa", "pct_defesas", "pct_defesas_dificeis", "nota"]
    else:
        opcoes = ["gols", "assists", "ga", "ga_pre", "chances_criadas", "passes_totais", "desarmes",
                  "pct_passes", "pct_chutes", "pct_conversao", "pct_boas_chances",
                  "pct_dribles", "pct_posse", "nota"]

    stat = f2.selectbox("Estatística", opcoes, format_func=B.nome_bonito)

    # porcentagens e nota já são médias; nas demais dá para escolher
    eh_pct = stat.startswith("pct_")
    minimo = 0
    if eh_pct:
        # poucos lances distorcem a porcentagem (1 de 1 = 100%)
        minimo = f3.number_input("Mínimo de tentativas", min_value=0, max_value=100,
                                 value=3, step=1)
        modo = "Total"
    elif stat == "nota":
        modo = "Total"
    else:
        # juntando edições, quem jogou mais edições acumula mais: a média é mais justa
        modo = f3.radio("Valor", ["Total", "Média por jogo"],
                        index=1 if B.MULTI else 0, horizontal=True)

    if modo == "Média por jogo":
        ranking = B.stats[stat].sort_values(ascending=False)
    else:
        ranking = B.ranking_por_stat(stat)

    ranking = ranking.replace([float("inf"), -float("inf")], 0).fillna(0)
    ranking = ranking[ranking > 0]
    ranking = ranking[[B.eh_goleiro(p) == goleiros for p in ranking.index]]

    if stat == "nota" or modo == "Média por jogo":
        ranking = ranking[jogos_por_jogador.reindex(ranking.index).fillna(0) >= minimo_jogos]

    if eh_pct and minimo:
        tentativas = B.tentativas_pct[stat].reindex(ranking.index).fillna(0)
        ranking = ranking[tentativas >= minimo]

    if stat.startswith("pct_"):
        ranking = ranking * 100

    # os rótulos desta caixa são próprios (a aba Recordes tem uma "Quantos mostrar")
    quantos = int(f4.number_input("Mostrar no ranking", min_value=3, max_value=50, value=10, step=1,
                                  key="rankings_quantos"))
    ranking = ranking.head(quantos)

    if ranking.empty:
        st.info("Ainda não há dados para este ranking.")
        return

    dados_g = pd.DataFrame({"jogador": ranking.index, "valor": ranking.values})
    dados_g["time"] = dados_g["jogador"].map(lambda p: time_do(B, p))

    casas = 1 if stat.startswith("pct_") else 2 if (stat == "nota" or modo == "Média por jogo") else 0
    sufixo = " (média por jogo)" if modo == "Média por jogo" else ""
    fig = px.bar(dados_g, x="valor", y="jogador", orientation="h",
                 color="time", color_discrete_map=COR_PLOT, text="valor",
                 title=f"Top {len(dados_g)} - {B.nome_bonito(stat)}{sufixo}")
    fig.update_traces(texttemplate=f"%{{x:.{casas}f}}", textposition="outside",
                      marker_line_color="white", marker_line_width=1)
    fig.update_yaxes(categoryorder="total ascending", title=None)
    fig.update_xaxes(title=None)
    fig.update_layout(legend_title_text="")
    st.plotly_chart(estilo_grafico(fig, 120 + 40 * len(dados_g)))
