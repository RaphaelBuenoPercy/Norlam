import pandas as pd
import streamlit as st
import plotly.express as px

from backend import *

# set_page_config precisa ser o primeiro comando do Streamlit
st.set_page_config(page_title="Norlam - Estatísticas", page_icon="⚽", layout="wide")


# =========================================================
# CONFIGURAÇÕES VISUAIS
# =========================================================

# Cores dos times (chips e gráficos). Se as camisas mudaram, troque aqui.
CORES_CHIP = {
    "Alfa":    ("#E8E8E8", "#111111"),   # (fundo, texto)
    "Bravo":   ("#111111", "#FFFFFF"),
    "Charlie": ("#E53935", "#FFFFFF"),
    "Delta":   ("#1E88E5", "#FFFFFF"),
}
COR_PLOT = {"Alfa": "white", "Bravo": "black", "Charlie": "red", "Delta": "blue"}

COR_NOTA = {"green": "#2ecc71", "orange": "#f39c12", "red": "#e74c3c"}

# nas comparações, nestas estatísticas quem tem MENOS é quem está melhor
MENOR_MELHOR = {"posse_perdida", "dribles_sofridos"}

# como os números aparecem agrupados na aba "Jogador"
CATEGORIAS_LINHA = {
    "⚽ Ataque": ["gols", "chutes_tentados", "chutes_no_gol",
                 "boas_chances", "boas_chances_convertidas"],
    "🎯 Criação e passe": ["assists", "pre_ast", "chances_criadas",
                          "passes_totais", "passes_certos"],
    "🛡️ Defesa": ["desarmes", "interceptacoes", "bloqueios"],
    "🔄 Posse": ["posse_ganha", "posse_perdida"],
    "⚡ Dribles": ["dribles_tentados", "dribles",
                  "dribles_sofridos_tentados", "dribles_sofridos"],
}
CATEGORIAS_GOLEIRO = {
    "🧤 Goleiro": ["tentativas_defesa", "defesas",
                  "tentativas_defesas_dificies", "defesas_dificies"],
    "🎯 Distribuição": ["passes_totais", "passes_certos", "assists", "pre_ast"],
    "🛡️ Defesa e posse": ["desarmes", "interceptacoes", "bloqueios",
                         "posse_ganha", "posse_perdida"],
}

CSS = """
<style>
.block-container { padding-top: 2.2rem; max-width: 1250px; }

.nl-hero { display:flex; align-items:center; gap:1.2rem; padding:1.2rem 1.5rem;
  border-radius:18px; border:1px solid rgba(128,128,128,.28);
  background: linear-gradient(135deg, rgba(76,139,245,.20), rgba(128,128,128,.06));
  margin-bottom:1rem; }
.nl-hero .nome { font-size:2rem; font-weight:800; line-height:1.1; }
.nl-hero .meta { margin-top:.5rem; }
.nl-hero .selo { margin-top:.55rem; font-size:1.05rem; }
.nl-hero-mini { padding:.9rem 1.1rem; }
.nl-hero-mini .nome { font-size:1.4rem; }
.nl-nota { margin-left:auto; text-align:center; min-width:110px; }
.nl-nota .valor { font-size:2.6rem; font-weight:800; line-height:1; }
.nl-nota .rotulo { font-size:.7rem; letter-spacing:.08em; opacity:.7; margin-top:.3rem; }

.nl-chip { display:inline-block; padding:.12rem .65rem; margin-right:.4rem;
  border-radius:999px; font-size:.78rem; font-weight:600;
  border:1px solid rgba(128,128,128,.45); }

.nl-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr));
  gap:.7rem; margin:.3rem 0 1.3rem; }
.nl-card { padding:.75rem .95rem; border-radius:14px;
  background:rgba(128,128,128,.10); border:1px solid rgba(128,128,128,.20); }
.nl-card .rotulo { font-size:.74rem; opacity:.75; }
.nl-card .valor { font-size:1.65rem; font-weight:700; line-height:1.25; }
.nl-card .sub { font-size:.72rem; opacity:.6; }

.nl-bar { margin:.15rem 0 1rem; }
.nl-bar .topo { display:flex; justify-content:space-between; font-size:.88rem; margin-bottom:.25rem; }
.nl-bar .trilho { height:9px; border-radius:99px; background:rgba(128,128,128,.22); overflow:hidden; }
.nl-bar .preench { height:100%; border-radius:99px; background:#4C8BF5; }

.nl-rank { padding:.9rem 1rem; border-radius:14px;
  background:rgba(128,128,128,.10); border:1px solid rgba(128,128,128,.20); height:100%; }
.nl-rank .titulo { font-weight:700; margin-bottom:.5rem; }
.nl-rank .linha { display:flex; justify-content:space-between; gap:.6rem;
  padding:.22rem 0; font-size:.92rem; border-bottom:1px solid rgba(128,128,128,.12); }
.nl-rank .linha:last-child { border-bottom:none; }
.nl-dot { display:inline-block; width:.6rem; height:.6rem; border-radius:50%;
  margin-right:.4rem; border:1px solid rgba(255,255,255,.55); }

.nl-vs { width:100%; border-collapse:collapse; text-align:center; font-size:.95rem; }
.nl-vs td { padding:.38rem .4rem; border-bottom:1px solid rgba(128,128,128,.15); }
.nl-vs .rot { opacity:.75; font-size:.82rem; }
.nl-vs .venc { color:#2ecc71; font-weight:800; }
.nl-vs .head td { font-weight:700; border-bottom:2px solid rgba(128,128,128,.35); }
</style>
"""


def html(txt):
    """Renderiza HTML. As linhas são coladas para o markdown não tratar
    texto indentado como bloco de código."""
    st.markdown("".join(linha.strip() for linha in txt.splitlines()),
                unsafe_allow_html=True)


# =========================================================
# FUNÇÕES DE APOIO (visual)
# =========================================================

def time_do(jogador):
    return mapa_times.get(jogador, "").capitalize()


def chip_time(nome_time):
    fundo, texto = CORES_CHIP.get(nome_time, ("#555555", "#FFFFFF"))
    return f"<span class='nl-chip' style='background:{fundo};color:{texto}'>{nome_time or '—'}</span>"


def posicao_do(jogador):
    pos = get_jogador(jogador)["posicao"].dropna()
    return pos.mode().iloc[0] if not pos.empty else "sem posição"


def rotulo_jogador(jogador):
    return f"🧤 {jogador}" if eh_goleiro(jogador) else jogador


def hero(jogador, mini=False):
    nota = nota_media(jogador)
    cor = COR_NOTA[cor_nota(nota)]
    badge = badge_jogador(jogador)
    selo = badge_formatado(badge) if badge else ""
    n_jogos = len(get_jogador(jogador))
    icone = "🧤" if eh_goleiro(jogador) else "⚽"
    classe = "nl-hero nl-hero-mini" if mini else "nl-hero"

    html(f"""
    <div class='{classe}'>
      <div>
        <div class='nome'>{icone} {jogador}</div>
        <div class='meta'>{chip_time(time_do(jogador))}
          <span class='nl-chip'>{posicao_do(jogador)}</span>
          <span class='nl-chip'>{n_jogos} jogos</span></div>
        <div class='selo'>{selo}</div>
      </div>
      <div class='nl-nota'>
        <div class='valor' style='color:{cor}'>{nota:.2f}</div>
        <div class='rotulo'>NOTA MÉDIA</div>
      </div>
    </div>
    """)


def grid_cards(itens):
    """itens: lista de (rótulo, valor, subtítulo)"""
    cards = "".join(
        f"<div class='nl-card'><div class='rotulo'>{r}</div>"
        f"<div class='valor'>{v}</div><div class='sub'>{s}</div></div>"
        for r, v, s in itens
    )
    html(f"<div class='nl-grid'>{cards}</div>")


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


@st.cache_data(show_spinner=False)
def dados_rankings():
    return ranking_gols(), ranking_assists(), ranking_mvp(), ranking_nota().round(2)


# =========================================================
# ABA 1 - JOGADOR
# =========================================================

def aba_visao_geral(jogador):
    categorias = CATEGORIAS_GOLEIRO if eh_goleiro(jogador) else CATEGORIAS_LINHA
    total = stats_total(jogador)
    media = medias(jogador)

    usados = set()
    for titulo, cols in categorias.items():
        cols = [c for c in cols if c in total.index]
        usados.update(cols)
        st.markdown(f"##### {titulo}")
        grid_cards([(nome_bonito(c), int(total[c]), f"média {media[c]:.2f} por jogo")
                    for c in cols])

    restantes = [c for c in total.index if c not in usados]
    if restantes:
        st.markdown("##### Outros")
        grid_cards([(nome_bonito(c), int(total[c]), f"média {media[c]:.2f} por jogo")
                    for c in restantes])


def aba_eficiencia(jogador):
    if eh_goleiro(jogador):
        st.markdown("##### 🧤 Goleiro")
        for chave, valor in stats_goleiro_avancado(jogador).items():
            barra(nome_bonito(chave), valor)
        st.markdown("##### Jogo de pés")

    col1, col2 = st.columns(2)
    for i, (nome, valor) in enumerate((eficiencia_avancada(jogador)).items()):
        with (col1 if i % 2 == 0 else col2):
            barra(nome, valor)


def aba_jogo_a_jogo(jogador):
    jogos_j = get_jogador(jogador).copy()
    jogos_j["label"] = jogos_j.apply(label_jogo, axis=1)

    # evolução da nota
    notas = notas_por_jogo(jogador).copy()
    notas["jogo"] = "Jogo " + notas["id_jogo"].astype(str)
    fig = px.bar(notas, x="jogo", y="nota", text="nota", title="Nota em cada jogo")
    fig.update_traces(texttemplate="%{y:.2f}", textposition="outside",
                      marker_color="#4C8BF5")
    fig.update_yaxes(range=[0, 10.8], title=None)
    fig.update_xaxes(title=None)
    st.plotly_chart(estilo_grafico(fig, 300))

    escolhido = st.selectbox("Escolha o jogo", jogos_j["label"])
    linha = jogos_j[jogos_j["label"] == escolhido].iloc[0]

    nota = nota_jogo(linha)
    cor = COR_NOTA[cor_nota(nota)]
    html(f"""
    <div style='margin:.4rem 0 1rem'>Nota no jogo:
    <span style='font-size:1.6rem;font-weight:800;color:{cor}'>&nbsp;{nota:.2f}</span></div>
    """)

    categorias = CATEGORIAS_GOLEIRO if eh_goleiro(jogador) else CATEGORIAS_LINHA
    for titulo, cols in categorias.items():
        st.markdown(f"##### {titulo}")
        grid_cards([(nome_bonito(c), int(linha[c]), "") for c in cols])


def aba_jogador(jogador):
    hero(jogador)

    t1, t2, t3 = st.tabs(["📋 Visão geral", "📈 Eficiência", "🗓️ Jogo a jogo"])

    with t1:
        aba_visao_geral(jogador)
    with t2:
        aba_eficiencia(jogador)
    with t3:
        aba_jogo_a_jogo(jogador)


# =========================================================
# ABA 2 - COMPARAR
# =========================================================

def tabela_versus(j1, j2):
    t1, t2 = stats_total(j1), stats_total(j2)

    # (rótulo, valor 1, valor 2, quanto maior melhor?, casas decimais)
    linhas = [("Nota Média", nota_media(j1), nota_media(j2), True, 2)]
    for c in t1.index:
        linhas.append((nome_bonito(c), t1[c], t2.get(c, 0), c not in MENOR_MELHOR, 0))

    vitorias = [0, 0, 0]  # jogador 1, jogador 2, empates
    corpo = ""

    for rotulo, a, b, maior_melhor, casas in linhas:
        if a == b:
            cls_a = cls_b = ""
            vitorias[2] += 1
        elif (a > b) == maior_melhor:
            cls_a, cls_b = "venc", ""
            vitorias[0] += 1
        else:
            cls_a, cls_b = "", "venc"
            vitorias[1] += 1

        corpo += (
            f"<tr><td class='{cls_a}'>{a:.{casas}f}</td>"
            f"<td class='rot'>{rotulo}</td>"
            f"<td class='{cls_b}'>{b:.{casas}f}</td></tr>"
        )

    cabecalho = f"<tr class='head'><td>{j1}</td><td></td><td>{j2}</td></tr>"
    html(f"<table class='nl-vs'>{cabecalho}{corpo}</table>")

    return vitorias


def aba_comparar(jogador_base):
    nomes = jogadores_lista
    idx_a = nomes.index(jogador_base)

    # sugestão para o jogador B: outro jogador da mesma posição (linha ou goleiro)
    mesmos = [p for p in nomes
              if p != jogador_base and eh_goleiro(p) == eh_goleiro(jogador_base)]
    idx_b = nomes.index(mesmos[0]) if mesmos else (1 if idx_a == 0 else 0)

    c1, c2 = st.columns(2)
    # sem "key": se a barra lateral mudar, o jogador A acompanha
    j1 = c1.selectbox("Jogador A", nomes, index=idx_a, format_func=rotulo_jogador)
    j2 = c2.selectbox("Jogador B", nomes, index=idx_b, format_func=rotulo_jogador)

    if j1 == j2:
        st.info("Escolha dois jogadores diferentes para comparar.")
        return

    if eh_goleiro(j1) != eh_goleiro(j2):
        st.warning("⚠️ Compare apenas jogadores da mesma posição "
                   "(linha com linha ou goleiro com goleiro).")
        return

    h1, h2 = st.columns(2)
    with h1:
        hero(j1, mini=True)
    with h2:
        hero(j2, mini=True)

    col_radar, col_tab = st.columns([1, 1])

    with col_radar:
        fig = radar_comparar_plotly(j1, j2)
        if fig:
            st.plotly_chart(estilo_grafico(fig, 480))

    with col_tab:
        v = tabela_versus(j1, j2)

    st.caption(f"{j1} vence em {v[0]} estatísticas · {j2} vence em {v[1]} · empates: {v[2]}")


# =========================================================
# ABA 3 - RANKINGS
# =========================================================

def lista_ranking(titulo, serie, n=5, casas=0):
    medalhas = ["🥇", "🥈", "🥉"]
    linhas = ""

    for i, (nome, valor) in enumerate(serie.head(n).items()):
        marca = medalhas[i] if i < 3 else f"{i + 1}."
        fundo, _ = CORES_CHIP.get(time_do(nome), ("#555555", "#FFFFFF"))
        linhas += (
            f"<div class='linha'><span>{marca} "
            f"<span class='nl-dot' style='background:{fundo}'></span>{nome}</span>"
            f"<b>{valor:.{casas}f}</b></div>"
        )

    html(f"<div class='nl-rank'><div class='titulo'>{titulo}</div>{linhas}</div>")


def aba_rankings():
    r_gols, r_assists, r_mvp, r_nota = dados_rankings()

    st.markdown("##### 🏆 Destaques")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        lista_ranking("⚽ Gols", r_gols)
    with c2:
        lista_ranking("🎯 Assistências", r_assists)
    with c3:
        lista_ranking("⭐ MVP (jogos)", r_mvp)
    with c4:
        lista_ranking("📊 Nota média", r_nota, casas=2)

    st.divider()
    st.markdown("##### 📊 Ranking por estatística")

    f1, f2 = st.columns([1, 2])
    posicao = f1.radio("Posição", ["Jogadores de linha", "Goleiros"], horizontal=True)
    goleiros = posicao == "Goleiros"

    if goleiros:
        opcoes = ["defesas", "tentativas_defesa", "pct_defesas", "nota"]
    else:
        opcoes = ["gols", "assists", "chances_criadas", "passes_totais", "desarmes",
                  "pct_passes", "pct_chutes", "pct_dribles", "nota"]

    stat = f2.selectbox("Estatística", opcoes, format_func=nome_bonito)

    ranking = ranking_por_stat(stat)
    ranking = ranking.replace([float("inf"), -float("inf")], 0).fillna(0)
    ranking = ranking[ranking > 0]
    ranking = ranking[[eh_goleiro(p) == goleiros for p in ranking.index]]

    if stat.startswith("pct_"):
        ranking = ranking * 100

    ranking = ranking.head(10)

    if ranking.empty:
        st.info("Ainda não há dados para este ranking.")
        return

    dados_g = pd.DataFrame({"jogador": ranking.index, "valor": ranking.values})
    dados_g["time"] = dados_g["jogador"].map(time_do)

    casas = 1 if stat.startswith("pct_") else 2 if stat == "nota" else 0
    fig = px.bar(dados_g, x="valor", y="jogador", orientation="h",
                 color="time", color_discrete_map=COR_PLOT, text="valor",
                 title=f"Top {len(dados_g)} - {nome_bonito(stat)}")
    fig.update_traces(texttemplate=f"%{{x:.{casas}f}}", textposition="outside",
                      marker_line_color="white", marker_line_width=1)
    fig.update_yaxes(categoryorder="total ascending", title=None)
    fig.update_xaxes(title=None)
    fig.update_layout(legend_title_text="")
    st.plotly_chart(estilo_grafico(fig, 120 + 40 * len(dados_g)))


# =========================================================
# ABA 4 - GRÁFICOS XY
# =========================================================

def aba_xy():
    st.caption("Cada ponto é um jogador. As estatísticas marcadas como "
               "“média/jogo” são a média por partida; Ataque, Criação, Passe, "
               "Defesa e Drible são os índices do app.")

    colunas_stat = [c for c in colunas_linha() if c in stats.columns]
    df_plot = features.join(stats[colunas_stat], how="inner")
    df_plot["jogador"] = df_plot.index
    df_plot["time"] = df_plot["jogador"].map(time_do)

    opcoes = list(features.columns) + colunas_stat

    def rotulo_eixo(c):
        return nome_bonito(c) if c in features.columns else f"{nome_bonito(c)} (média/jogo)"

    f1, f2, f3 = st.columns([1, 1, 1])
    x_axis = f1.selectbox("Eixo X", opcoes, index=opcoes.index("Criação"), format_func=rotulo_eixo)
    y_axis = f2.selectbox("Eixo Y", opcoes, index=opcoes.index("Ataque"), format_func=rotulo_eixo)
    times_disp = sorted(df_plot["time"].unique())
    times_sel = f3.multiselect("Times", times_disp, default=times_disp)

    incluir_gol = st.checkbox("Incluir goleiros", value=False)

    df_plot = df_plot[df_plot["time"].isin(times_sel)]
    if not incluir_gol:
        df_plot = df_plot[[not eh_goleiro(p) for p in df_plot["jogador"]]]

    if df_plot.empty:
        st.info("Nenhum jogador para mostrar com esses filtros.")
        return

    fig = px.scatter(
        df_plot, x=x_axis, y=y_axis, color="time", text="jogador",
        color_discrete_map=COR_PLOT, hover_name="jogador",
        title=f"{rotulo_eixo(x_axis)} vs {rotulo_eixo(y_axis)}",
    )
    fig.update_traces(
        textposition="top center",
        marker=dict(size=11, opacity=0.95, line=dict(width=1, color="white")),
    )
    # linhas tracejadas na média, para ver quem está acima/abaixo
    fig.add_vline(x=df_plot[x_axis].mean(), line_dash="dot", opacity=0.35)
    fig.add_hline(y=df_plot[y_axis].mean(), line_dash="dot", opacity=0.35)
    fig.update_layout(
        xaxis_title=rotulo_eixo(x_axis),
        yaxis_title=rotulo_eixo(y_axis),
        legend_title_text="",
    )
    st.plotly_chart(estilo_grafico(fig, 620), config={"displayModeBar": False})


# =========================================================
# PÁGINA
# =========================================================

st.markdown(CSS, unsafe_allow_html=True)

if df.empty:
    st.title("📊 Estatísticas do Campeonato")
    st.info("A base ainda está vazia. Exporte os dados da edição pelo Utilitarios.R.")
    st.stop()

jogadores_lista = sorted(df["nome_jogador"].unique(), key=str.lower)
times_lista = sorted(df["time"].dropna().unique())
n_jogos = df[["edicao", "id_jogo"]].drop_duplicates().shape[0]

# ---------- barra lateral: escolha do jogador ----------
with st.sidebar:
    st.markdown(f"## ⚽ Norlam · {EDICAO}ª edição")
    st.caption(f"{n_jogos} jogos · {len(jogadores_lista)} jogadores")

    time_filtro = st.selectbox("Time", ["Todos"] + times_lista)

    opcoes_jogador = [
        p for p in jogadores_lista
        if time_filtro == "Todos" or mapa_times.get(p) == time_filtro.lower()
    ]
    jogador = st.selectbox("Jogador", opcoes_jogador, format_func=rotulo_jogador)

    st.caption("O jogador escolhido aqui aparece na aba **Jogador** "
               "e já vem selecionado na aba **Comparar**.")

# ---------- conteúdo ----------
st.title("📊 Estatísticas do Campeonato")

tab_jogador, tab_comparar, tab_rankings, tab_xy = st.tabs(
    ["👤 Jogador", "⚔️ Comparar", "🏆 Rankings", "📈 Gráficos XY"]
)

with tab_jogador:
    aba_jogador(jogador)

with tab_comparar:
    aba_comparar(jogador)

with tab_rankings:
    aba_rankings()

with tab_xy:
    aba_xy()
