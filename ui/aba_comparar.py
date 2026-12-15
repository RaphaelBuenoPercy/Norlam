"""Aba Comparar: dois jogadores lado a lado."""

import streamlit as st

from .componentes import estilo_grafico, hero, lista_jogadores, rotulo_jogador, tabela_vs
from .config import MENOR_MELHOR, PCT_GOLEIRO, PCT_LINHA


MODOS = ["Média por jogo", "Total"]


def tabela_versus(B, j1, j2, modo=MODOS[0]):
    """modo: "Média por jogo" (justo quando um jogou mais partidas) ou "Total"."""
    por_jogo = modo == MODOS[0]
    t1, t2 = (B.medias(j1), B.medias(j2)) if por_jogo else (B.stats_total(j1), B.stats_total(j2))
    casas = 2 if por_jogo else 0
    p1, p2 = B.tabela_pct.loc[j1] * 100, B.tabela_pct.loc[j2] * 100

    linhas = [("Jogos", len(B.get_jogador(j1)), len(B.get_jogador(j2)), None, 0),
              ("Nota Média", B.nota_media(j1), B.nota_media(j2), True, 2)]
    for c in t1.index:
        linhas.append((B.nome_bonito(c), t1[c], t2.get(c, 0), c not in MENOR_MELHOR, casas))
    linhas.append("PORCENTAGENS")
    for k in (PCT_GOLEIRO if B.eh_goleiro(j1) else PCT_LINHA):
        linhas.append((B.nome_bonito(k), p1[k], p2[k], k not in MENOR_MELHOR, "pct"))

    return tabela_vs(j1, j2, linhas)


def aba_comparar(B, jogador_base):
    nomes = lista_jogadores(B)
    idx_a = nomes.index(jogador_base)

    # sugestão para o jogador B: outro jogador da mesma posição (linha ou goleiro)
    mesmos = [p for p in nomes
              if p != jogador_base and B.eh_goleiro(p) == B.eh_goleiro(jogador_base)]
    idx_b = nomes.index(mesmos[0]) if mesmos else (1 if idx_a == 0 else 0)

    c1, c2 = st.columns(2)
    # sem "key": se a barra lateral mudar, o jogador A acompanha
    j1 = c1.selectbox("Jogador A", nomes, index=idx_a, format_func=lambda p: rotulo_jogador(B, p))
    j2 = c2.selectbox("Jogador B", nomes, index=idx_b, format_func=lambda p: rotulo_jogador(B, p))

    if j1 == j2:
        st.info("Escolha dois jogadores diferentes para comparar.")
        return

    if B.eh_goleiro(j1) != B.eh_goleiro(j2):
        st.warning("⚠️ Compare apenas jogadores da mesma posição "
                   "(linha com linha ou goleiro com goleiro).")
        return

    h1, h2 = st.columns(2)
    with h1:
        hero(B, j1, mini=True)
    with h2:
        hero(B, j2, mini=True)

    modo = st.radio("Valores da tabela", MODOS, horizontal=True, key="comparar_modo")

    col_radar, col_tab = st.columns([1, 1])

    with col_radar:
        fig = B.radar_comparar_plotly(j1, j2)
        if fig:
            st.plotly_chart(estilo_grafico(fig, 480))

    with col_tab:
        v = tabela_versus(B, j1, j2, modo)

    st.caption(f"{j1} vence em {v[0]} estatísticas · {j2} vence em {v[1]} · empates: {v[2]}")
