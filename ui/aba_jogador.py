"""Aba Jogador: visão geral, eficiência, jogo a jogo e splits."""

import pandas as pd
import streamlit as st
import plotly.express as px

from .aba_cartao import aba_cartao
from .componentes import barra, estilo_grafico, grid_cards, hero, html, pilulas_rank, pools_ranking, tabela_vs, texto_pct
from .config import CATEGORIAS_GOLEIRO, CATEGORIAS_LINHA, COR_NOTA, PCT_CARTAO


# =========================================================
# ABA 1 - JOGADOR
# =========================================================

def aba_visao_geral(B, jogador):
    goleiro = B.eh_goleiro(jogador)
    categorias = CATEGORIAS_GOLEIRO if goleiro else CATEGORIAS_LINHA
    total = B.stats_total(jogador)
    media = B.medias(jogador)
    pool_camp, pool_time = pools_ranking(B, jogador)

    onde = "entre todos os jogadores de todas as edições" if B.MULTI else "no campeonato"
    time_txt = "companheiros do time atual" if B.MULTI else "companheiros de time"
    funcao = "goleiros" if goleiro else "jogadores de linha"
    st.caption(f"🌍 posição {onde} · 👥 posição entre os {time_txt}. "
               f"As posições usam a média por jogo e comparam só {funcao}. "
               "Passe o mouse sobre a posição para ver os detalhes.")

    def cartao(c):
        pct = ""
        if c in PCT_CARTAO:
            pct = texto_pct(c, B.tabela_pct.loc[jogador, PCT_CARTAO[c][0]])
        return {"rotulo": B.nome_bonito(c), "valor": int(total[c]),
                "sub": f"média {media[c]:.2f} por jogo", "pct": pct,
                "extra": pilulas_rank(B, jogador, c, pool_camp, pool_time)}

    usados = set()
    for titulo, cols in categorias.items():
        cols = [c for c in cols if c in total.index]
        usados.update(cols)
        st.markdown(f"##### {titulo}")
        grid_cards([cartao(c) for c in cols])

    restantes = [c for c in total.index if c not in usados and c in B.stats.columns]
    if restantes:
        st.markdown("##### Outros")
        grid_cards([cartao(c) for c in restantes])


def aba_eficiencia(B, jogador):
    if B.eh_goleiro(jogador):
        st.markdown("##### 🧤 Goleiro")
        for chave, valor in B.stats_goleiro_avancado(jogador).items():
            barra(B.nome_bonito(chave), valor)
        st.markdown("##### Jogo de pés")

    col1, col2 = st.columns(2)
    for i, (nome, valor) in enumerate(B.eficiencia_avancada(jogador).items()):
        with (col1 if i % 2 == 0 else col2):
            barra(nome, valor)


def cartao_jogo(B, coluna, linha):
    """Cartão de uma estatística em um jogo (com a porcentagem daquele jogo)."""
    pct = ""
    if coluna in PCT_CARTAO:
        acertos, totais = B.PORCENTAGENS[PCT_CARTAO[coluna][0]]
        total = sum(linha[c] for c in totais)
        pct = texto_pct(coluna, linha[acertos] / total if total else float("nan"))
    return {"rotulo": B.nome_bonito(coluna), "valor": int(linha[coluna]), "sub": "", "pct": pct}


def _por_que_essa_nota(B, jogador, linha):
    """Os pedaços do score do jogo e onde ele fica na calibração: a nota deixa de ser uma caixa-preta."""
    e = B.explicar_nota(linha["id_jogo"], jogador)
    if e is None:
        return

    st.markdown("##### 🔍 Por que essa nota?")
    dados = pd.DataFrame(e["componentes"], columns=["parte", "pontos"])
    dados["sinal"] = dados["pontos"].map(lambda v: "soma" if v >= 0 else "tira")
    fig = px.bar(dados, x="pontos", y="parte", orientation="h", color="sinal", text="pontos",
                 color_discrete_map={"soma": "#2ecc71", "tira": "#e74c3c"})
    fig.update_traces(texttemplate="%{x:+.1f}", textposition="outside")
    fig.update_yaxes(autorange="reversed", title=None)
    fig.update_xaxes(title="pontos no score")
    fig.update_layout(showlegend=False)
    st.plotly_chart(estilo_grafico(fig, 90 + 46 * len(dados)))

    grupo = "goleiros" if e["grupo"] == "goleiro" else "jogadores de linha"
    referencia = (f"da referência congelada da {e['calibracao_edicao']}ª edição" if e["calibracao_edicao"]
                  else "da edição (referência provisória: ainda não há calibração congelada)")
    st.caption(f"Os pedaços somam o score do jogo: **{e['score']:.1f}**. A nota **{e['nota']:.2f}** é a posição desse "
               f"score entre os {e['n_referencia']} jogos de {grupo} {referencia}: ele ficou acima de "
               f"**{e['percentil']:.0%}** deles. Veja como o cálculo funciona na página **Nota**.")


def aba_jogo_a_jogo(B, jogador):
    jogos_j = B.get_jogador(jogador).copy()
    jogos_j["label"] = jogos_j.apply(B.label_jogo, axis=1)

    # evolução da nota
    notas = B.notas_por_jogo(jogador).copy()
    notas["jogo"] = [
        f"{int(e)}ª ed · J{int(j)}" if B.MULTI else f"Jogo {int(j)}"
        for e, j in zip(notas["edicao"], notas["jogo_num"])
    ]
    fig = px.bar(notas, x="jogo", y="nota", text="nota", title="Nota em cada jogo")
    fig.update_traces(texttemplate="%{y:.2f}", textposition="outside",
                      marker_color="#4C8BF5")
    fig.update_yaxes(range=[0, 10.8], title=None)
    fig.update_xaxes(title=None)
    st.plotly_chart(estilo_grafico(fig, 300))

    escolhido = st.selectbox("Escolha o jogo", jogos_j["label"])
    linha = jogos_j[jogos_j["label"] == escolhido].iloc[0]

    nota = B.nota_jogo(linha)
    cor = COR_NOTA[B.cor_nota(nota)]
    html(f"""
    <div style='margin:.4rem 0 1rem'>Nota no jogo:
    <span style='font-size:1.6rem;font-weight:800;color:{cor}'>&nbsp;{nota:.2f}</span></div>
    """)

    _por_que_essa_nota(B, jogador, linha)

    categorias = CATEGORIAS_GOLEIRO if B.eh_goleiro(jogador) else CATEGORIAS_LINHA
    for titulo, cols in categorias.items():
        st.markdown(f"##### {titulo}")
        grid_cards([cartao_jogo(B, c, linha) for c in cols])


def aba_splits(B, jogador):
    # a) fase
    st.markdown("##### 🆚 Fase: Grupos x Mata-Mata")
    st.caption("Médias por jogo; as porcentagens somam acertos e tentativas. "
               "O mata-mata inclui a final.")
    sf = B.splits_fase(jogador)
    linhas = [
        (r.rotulo, r.grupos, r.mata,
         r.maior_melhor if r.maior_melhor in (True, False) else None, r.fmt)
        for r in sf.itertuples()
    ]
    tabela_vs("Grupos", "Mata-Mata", linhas)

    # b) adversário
    st.markdown("##### 🎯 Por adversário")
    adv = B.splits_adversario(jogador)
    if adv.empty:
        st.info("Sem jogos para mostrar.")
    else:
        adv_tab = pd.DataFrame({
            "Adversário": adv["adversario"], "Jogos": adv["jogos"],
            "Nota média": adv["nota"].round(2), "Gols": adv["gols"],
            "Assistências": adv["assists"], "G+A": adv["ga"],
        })
        st.dataframe(adv_tab, hide_index=True)

    # c) evolução entre edições (só juntando edições)
    if not B.MULTI:
        return

    st.markdown("##### 📈 Evolução entre edições")
    ev = B.evolucao_por_edicao(jogador)

    if len(ev) < 2:
        st.info(f"{jogador} jogou só uma edição, então ainda não há evolução para comparar.")
        return

    goleiro = B.eh_goleiro(jogador)
    if goleiro:
        metricas = [("Nota média", "nota", 2), ("Defesas por jogo", "defesas_jogo", 2),
                    ("% de defesas", "pct_defesas", 1)]
        graf_cols = ["pct_defesas"]
    else:
        metricas = [("Nota média", "nota", 2), ("G+A por jogo", "ga_jogo", 2)] + \
                   [(i, i, 0) for i in B.INDICES_RADAR]
        graf_cols = list(B.INDICES_RADAR)

    ultima, anterior = ev.iloc[-1], ev.iloc[-2]
    for col, (rotulo, chave, casas) in zip(st.columns(len(metricas)), metricas):
        col.metric(rotulo, f"{ultima[chave]:.{casas}f}",
                   delta=f"{ultima[chave] - anterior[chave]:+.{casas}f}")
    st.caption(f"Valores da {int(ultima['edicao'])}ª edição, com a variação em relação à "
               f"{int(anterior['edicao'])}ª. Os índices são o percentil do jogador entre os "
               "jogadores de cada edição (como no radar).")

    longo = ev.assign(edição=ev["edicao"].map(lambda e: f"{int(e)}ª ed")).melt(
        id_vars=["edição"], value_vars=graf_cols, var_name="índice", value_name="valor")
    fig = px.line(longo, x="edição", y="valor", color="índice", markers=True,
                  title="Índices por edição" if not goleiro else "% de defesas por edição")
    fig.update_xaxes(title=None)
    fig.update_yaxes(title=None, range=[0, 100])
    st.plotly_chart(estilo_grafico(fig, 340))

    ev_tab = ev.rename(columns={
        "edicao": "Edição", "jogos": "Jogos", "nota": "Nota média", "ga_jogo": "G+A por jogo",
        "defesas_jogo": "Defesas por jogo", "pct_defesas": "% de defesas"}).round(2)
    st.dataframe(ev_tab, hide_index=True)


def aba_jogador(B, jogador):
    hero(B, jogador)

    t1, t2, t3, t4, t5 = st.tabs(["📋 Visão geral", "📈 Eficiência", "🗓️ Jogo a jogo", "📊 Splits", "🪪 Cartão"])

    with t1:
        aba_visao_geral(B, jogador)
    with t2:
        aba_eficiencia(B, jogador)
    with t3:
        aba_jogo_a_jogo(B, jogador)
    with t4:
        aba_splits(B, jogador)
    with t5:
        aba_cartao(B, jogador)
