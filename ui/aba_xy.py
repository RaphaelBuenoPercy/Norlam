"""Aba Gráficos XY: dispersão entre duas estatísticas, com filtros de edição e fase."""

import streamlit as st
import plotly.express as px

from norlam import TODAS

from .componentes import aviso_edicao_comecando, estilo_grafico
from .config import COR_PLOT, PCT_GOLEIRO, PCT_LINHA
from .dados import carregar_base


# =========================================================
# ABA 4 - GRÁFICOS XY
# =========================================================

FASES_XY = {
    "Ambas": None,
    "Só fase de grupos": "grupos",
    "Só mata-mata": "mata",
}


def filtrar_fase(dados, fase):
    # o mata-mata inclui a final (que no csv aparece como fase "Final")
    if fase == "grupos":
        return dados[dados["fase"] == "Grupos"]
    if fase == "mata":
        return dados[dados["fase"].isin(["Mata-Mata", "Final"])]
    return dados


def aba_xy(B, escopo, disponiveis):
    # Os filtros desta aba valem só para o gráfico (não dependem da barra lateral);
    # as edições já vêm marcadas conforme a barra lateral.
    aviso_edicao_comecando(B)
    Bx = carregar_base(TODAS) if len(disponiveis) > 1 else B

    st.caption("Cada ponto é um jogador. Estatísticas “média/jogo” são a média por partida; "
               "as porcentagens somam os acertos e dividem pelas tentativas; "
               "Ataque, Criação, Passe, Defesa e Drible são os índices do app.")

    # ---------- filtros dos dados ----------
    f1, f2, f3 = st.columns([1.2, 1.6, 1.3])
    padrao_edicoes = list(disponiveis) if escopo == TODAS else [escopo]
    edicoes_sel = f1.multiselect("Edições", list(disponiveis), default=padrao_edicoes,
                                 format_func=lambda e: f"{e}ª edição")
    fase_txt = f2.radio("Fase", list(FASES_XY), horizontal=True)
    posicao = f3.radio("Posição", ["Jogadores de linha", "Goleiros"], horizontal=True,
                       key="xy_posicao")
    goleiros = posicao == "Goleiros"

    if not edicoes_sel:
        st.info("Escolha pelo menos uma edição.")
        return

    dados = Bx.df[Bx.df["edicao"].isin(edicoes_sel)]
    dados = filtrar_fase(dados, FASES_XY[fase_txt])

    if dados.empty:
        st.info("Não há jogos com essa combinação de edição e fase.")
        return

    n_jogos = dados[["edicao", "jogo_num"]].drop_duplicates().shape[0]

    # ---------- números calculados só sobre o recorte escolhido ----------
    indices = Bx.features_por_jogador(dados)
    medias_jogo = Bx.stats_por_jogo(dados)
    pct, tentativas = Bx.tabela_porcentagens(dados)
    pct = pct * 100   # em %; o mínimo de tentativas é aplicado em cada eixo, mais abaixo
    mapa = Bx.montar_mapas_de_times(dados)[0]

    if goleiros:
        cols_media = [c for c in Bx.colunas_goleiro() if c in medias_jogo.columns]
        cols_pct = PCT_GOLEIRO
        cols_indice = []
        padrao_x, padrao_y = "defesas", "pct_defesas"
    else:
        cols_media = [c for c in Bx.colunas_linha() + Bx.PARTICIPACOES if c in medias_jogo.columns]
        cols_pct = PCT_LINHA
        cols_indice = list(indices.columns)
        padrao_x, padrao_y = "Criação", "Ataque"

    tabela = medias_jogo[cols_media].join(pct[cols_pct], how="left")
    if cols_indice:
        tabela = tabela.join(indices[cols_indice], how="left")

    tabela = tabela[[Bx.eh_goleiro(p) == goleiros for p in tabela.index]]
    tabela["jogador"] = tabela.index
    tabela["time"] = tabela["jogador"].map(lambda p: mapa.get(p, "").capitalize())

    opcoes = cols_indice + cols_media + cols_pct

    def rotulo_eixo(c):
        if c in cols_indice or c in Bx.PORCENTAGENS:
            return Bx.nome_bonito(c)
        return f"{Bx.nome_bonito(c)} (média/jogo)"

    g1, g2, g3 = st.columns([1, 1, 1])
    x_axis = g1.selectbox("Eixo X", opcoes, index=opcoes.index(padrao_x), format_func=rotulo_eixo)
    y_axis = g2.selectbox("Eixo Y", opcoes, index=opcoes.index(padrao_y), format_func=rotulo_eixo)
    times_disp = sorted(t for t in tabela["time"].unique() if t)
    times_sel = g3.multiselect("Times", times_disp, default=times_disp)

    # mínimo de tentativas de cada eixo: só aparece (e só vale) quando o eixo é uma porcentagem
    m1, m2, _ = st.columns([1, 1, 1])
    minimos = {}
    for coluna, eixo, nome in ((m1, x_axis, "X"), (m2, y_axis, "Y")):
        minimos[nome] = 0
        if eixo in Bx.PORCENTAGENS:
            minimos[nome] = int(coluna.number_input(
                f"Mínimo de tentativas (eixo {nome})", min_value=0, max_value=100, value=3, step=1,
                key=f"xy_min_{nome.lower()}"))

    df_plot = tabela[tabela["time"].isin(times_sel)].copy()
    total_antes = len(df_plot)

    def valores_do_eixo(eixo, minimo):
        """Valores do eixo; quem tentou menos que o mínimo fica vazio (sai do gráfico)."""
        valores = df_plot[eixo]
        if eixo in Bx.PORCENTAGENS and minimo:
            valores = valores.where(tentativas[eixo].reindex(df_plot.index).fillna(0) >= minimo)
        return valores

    # colunas próprias de cada eixo: X e Y podem ser a mesma porcentagem com mínimos diferentes
    df_plot["__x"] = valores_do_eixo(x_axis, minimos["X"])
    df_plot["__y"] = valores_do_eixo(y_axis, minimos["Y"])
    df_plot = df_plot.dropna(subset=["__x", "__y"])
    fora = total_antes - len(df_plot)

    desc_edicoes = ", ".join(f"{e}ª" for e in sorted(edicoes_sel))
    st.caption(f"{n_jogos} jogo(s) considerado(s) · edição(ões): {desc_edicoes} · "
               f"fase: {fase_txt.lower()} · {len(df_plot)} jogadores no gráfico"
               + (f" · {fora} sem tentativas suficientes para a porcentagem" if fora else ""))

    if df_plot.empty:
        st.info("Nenhum jogador para mostrar com esses filtros.")
        return

    fig = px.scatter(
        df_plot, x="__x", y="__y", color="time", text="jogador",
        color_discrete_map=COR_PLOT, hover_name="jogador",
        labels={"__x": rotulo_eixo(x_axis), "__y": rotulo_eixo(y_axis)},
        title=f"{rotulo_eixo(x_axis)} vs {rotulo_eixo(y_axis)}",
    )
    fig.update_traces(
        textposition="top center",
        marker=dict(size=11, opacity=0.95, line=dict(width=1, color="white")),
    )
    # linhas tracejadas na média, para ver quem está acima/abaixo
    fig.add_vline(x=df_plot["__x"].mean(), line_dash="dot", opacity=0.35)
    fig.add_hline(y=df_plot["__y"].mean(), line_dash="dot", opacity=0.35)
    fig.update_layout(
        xaxis_title=rotulo_eixo(x_axis),
        yaxis_title=rotulo_eixo(y_axis),
        legend_title_text="",
    )
    if x_axis in Bx.PORCENTAGENS:
        fig.update_xaxes(ticksuffix="%")
    if y_axis in Bx.PORCENTAGENS:
        fig.update_yaxes(ticksuffix="%")

    st.plotly_chart(estilo_grafico(fig, 620), config={"displayModeBar": False})
