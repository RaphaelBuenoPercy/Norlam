import importlib.util
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

from edicoes import TODAS, edicoes_disponiveis

# set_page_config precisa ser o primeiro comando do Streamlit
st.set_page_config(page_title="Norlam - Estatísticas", page_icon="⚽", layout="wide")


@st.cache_resource(show_spinner="Carregando dados...")
def carregar_base(escopo):
    """Carrega uma cópia do backend.py para o escopo (1, 2... ou TODAS).
    Cada escopo tem a sua própria cópia, então trocar de edição não mexe nos
    dados das outras."""
    pasta = Path(__file__).resolve().parent
    spec = importlib.util.spec_from_file_location(f"norlam_backend_{escopo}", pasta / "backend.py")
    modulo = importlib.util.module_from_spec(spec)
    modulo.ESCOPO = escopo            # tem que vir antes de executar o módulo
    sys.modules[spec.name] = modulo
    spec.loader.exec_module(modulo)
    return modulo


B = None   # base do escopo escolhido (definida na parte "PÁGINA", lá embaixo)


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

.nl-rk-linha { display:flex; flex-wrap:wrap; gap:.3rem; margin-top:.45rem; }
.nl-rk { font-size:.72rem; padding:.04rem .48rem; border-radius:999px; white-space:nowrap;
  border:1px solid rgba(128,128,128,.35); background:rgba(128,128,128,.12); }
.nl-rk small { opacity:.6; }
.nl-rk.top { border-color:rgba(241,196,15,.7); }
.nl-rk.ouro { background:#f1c40f; border-color:#f1c40f; color:#111; font-weight:700; }
.nl-rk.ouro small { opacity:.75; }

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
    # juntando edições, é o time da edição mais recente do jogador
    return B.mapa_times.get(jogador, "").capitalize()


def chip_time(nome_time, rotulo=None):
    fundo, texto = CORES_CHIP.get(nome_time, ("#555555", "#FFFFFF"))
    return (f"<span class='nl-chip' style='background:{fundo};color:{texto}'>"
            f"{rotulo or nome_time or '—'}</span>")


def chips_times(jogador):
    # juntando edições, mostra o time de cada edição (ex.: 1ª ed · Bravo, 2ª ed · Delta)
    historico = B.historico_times.get(jogador, [])
    if B.MULTI and historico:
        return "".join(chip_time(t, f"{e}ª ed · {t}") for e, t in historico)
    return chip_time(time_do(jogador))


def posicao_do(jogador):
    pos = B.get_jogador(jogador)["posicao"].dropna()
    return pos.mode().iloc[0] if not pos.empty else "sem posição"


def rotulo_jogador(jogador):
    return f"🧤 {jogador}" if B.eh_goleiro(jogador) else jogador


def hero(jogador, mini=False):
    nota = B.nota_media(jogador)
    cor = COR_NOTA[B.cor_nota(nota)]
    badge = B.badge_jogador(jogador)
    selo = B.badge_formatado(badge) if badge else ""
    n_jogos = len(B.get_jogador(jogador))
    icone = "🧤" if B.eh_goleiro(jogador) else "⚽"
    classe = "nl-hero nl-hero-mini" if mini else "nl-hero"

    html(f"""
    <div class='{classe}'>
      <div>
        <div class='nome'>{icone} {jogador}</div>
        <div class='meta'>{chips_times(jogador)}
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
    """itens: lista de (rótulo, valor, subtítulo) ou (rótulo, valor, subtítulo, html extra)"""
    cards = ""
    for item in itens:
        rotulo, valor, sub = item[:3]
        extra = item[3] if len(item) > 3 else ""
        cards += (f"<div class='nl-card'><div class='rotulo'>{rotulo}</div>"
                  f"<div class='valor'>{valor}</div><div class='sub'>{sub}</div>{extra}</div>")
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
def dados_rankings(escopo):
    # "escopo" só existe para o cache não misturar as edições
    return B.ranking_gols(), B.ranking_assists(), B.ranking_mvp(), B.ranking_nota().round(2)


# ---------- posição do jogador em cada estatística ----------

def pools_ranking(jogador):
    """Quem entra na comparação: jogadores da mesma função (linha ou goleiro),
    no campeonato todo e só no time do jogador."""
    goleiro = B.eh_goleiro(jogador)
    campeonato = [p for p in B.stats.index if B.eh_goleiro(p) == goleiro]
    meu_time = B.mapa_times.get(jogador)
    do_time = [p for p in campeonato if B.mapa_times.get(p) == meu_time]
    return campeonato, do_time


def _classe_rank(posicao):
    return "ouro" if posicao == 1 else "top" if posicao <= 3 else ""


def pilulas_rank(jogador, coluna, pool_camp, pool_time):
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
# ABA 1 - JOGADOR
# =========================================================

def aba_visao_geral(jogador):
    goleiro = B.eh_goleiro(jogador)
    categorias = CATEGORIAS_GOLEIRO if goleiro else CATEGORIAS_LINHA
    total = B.stats_total(jogador)
    media = B.medias(jogador)
    pool_camp, pool_time = pools_ranking(jogador)

    onde = "entre todos os jogadores de todas as edições" if B.MULTI else "no campeonato"
    time_txt = "companheiros do time atual" if B.MULTI else "companheiros de time"
    funcao = "goleiros" if goleiro else "jogadores de linha"
    st.caption(f"🌍 posição {onde} · 👥 posição entre os {time_txt}. "
               f"As posições usam a média por jogo e comparam só {funcao}. "
               "Passe o mouse sobre a posição para ver os detalhes.")

    def cartao(c):
        return (nome_bonito(c), int(total[c]), f"média {media[c]:.2f} por jogo",
                pilulas_rank(jogador, c, pool_camp, pool_time))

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


def aba_eficiencia(jogador):
    if B.eh_goleiro(jogador):
        st.markdown("##### 🧤 Goleiro")
        for chave, valor in B.stats_goleiro_avancado(jogador).items():
            barra(nome_bonito(chave), valor)
        st.markdown("##### Jogo de pés")

    col1, col2 = st.columns(2)
    for i, (nome, valor) in enumerate(B.eficiencia_avancada(jogador).items()):
        with (col1 if i % 2 == 0 else col2):
            barra(nome, valor)


def aba_jogo_a_jogo(jogador):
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

    categorias = CATEGORIAS_GOLEIRO if B.eh_goleiro(jogador) else CATEGORIAS_LINHA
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
    t1, t2 = B.stats_total(j1), B.stats_total(j2)

    # (rótulo, valor 1, valor 2, quanto maior melhor?, casas decimais)
    linhas = [("Nota Média", B.nota_media(j1), B.nota_media(j2), True, 2)]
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
              if p != jogador_base and B.eh_goleiro(p) == B.eh_goleiro(jogador_base)]
    idx_b = nomes.index(mesmos[0]) if mesmos else (1 if idx_a == 0 else 0)

    c1, c2 = st.columns(2)
    # sem "key": se a barra lateral mudar, o jogador A acompanha
    j1 = c1.selectbox("Jogador A", nomes, index=idx_a, format_func=rotulo_jogador)
    j2 = c2.selectbox("Jogador B", nomes, index=idx_b, format_func=rotulo_jogador)

    if j1 == j2:
        st.info("Escolha dois jogadores diferentes para comparar.")
        return

    if B.eh_goleiro(j1) != B.eh_goleiro(j2):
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
        fig = B.radar_comparar_plotly(j1, j2)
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


def aba_rankings(escopo):
    r_gols, r_assists, r_mvp, r_nota = dados_rankings(escopo)

    st.markdown("##### 🏆 Destaques" + (" (somando todas as edições)" if B.MULTI else ""))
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

    f1, f2, f3 = st.columns([1.3, 1.4, 1])
    posicao = f1.radio("Posição", ["Jogadores de linha", "Goleiros"], horizontal=True)
    goleiros = posicao == "Goleiros"

    if goleiros:
        opcoes = ["defesas", "tentativas_defesa", "pct_defesas", "nota"]
    else:
        opcoes = ["gols", "assists", "chances_criadas", "passes_totais", "desarmes",
                  "pct_passes", "pct_chutes", "pct_dribles", "nota"]

    stat = f2.selectbox("Estatística", opcoes, format_func=nome_bonito)

    # porcentagens e nota já são médias; nas demais dá para escolher
    eh_taxa = stat.startswith("pct_") or stat == "nota"
    if eh_taxa:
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

    if stat.startswith("pct_"):
        ranking = ranking * 100

    ranking = ranking.head(10)

    if ranking.empty:
        st.info("Ainda não há dados para este ranking.")
        return

    dados_g = pd.DataFrame({"jogador": ranking.index, "valor": ranking.values})
    dados_g["time"] = dados_g["jogador"].map(time_do)

    casas = 1 if stat.startswith("pct_") else 2 if (stat == "nota" or modo == "Média por jogo") else 0
    sufixo = " (média por jogo)" if modo == "Média por jogo" else ""
    fig = px.bar(dados_g, x="valor", y="jogador", orientation="h",
                 color="time", color_discrete_map=COR_PLOT, text="valor",
                 title=f"Top {len(dados_g)} - {nome_bonito(stat)}{sufixo}")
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

    colunas_stat = [c for c in B.colunas_linha() if c in B.stats.columns]
    df_plot = B.features.join(B.stats[colunas_stat], how="inner")
    df_plot["jogador"] = df_plot.index
    df_plot["time"] = df_plot["jogador"].map(time_do)

    opcoes = list(B.features.columns) + colunas_stat

    def rotulo_eixo(c):
        return nome_bonito(c) if c in B.features.columns else f"{nome_bonito(c)} (média/jogo)"

    f1, f2, f3 = st.columns([1, 1, 1])
    x_axis = f1.selectbox("Eixo X", opcoes, index=opcoes.index("Criação"), format_func=rotulo_eixo)
    y_axis = f2.selectbox("Eixo Y", opcoes, index=opcoes.index("Ataque"), format_func=rotulo_eixo)
    times_disp = sorted(df_plot["time"].unique())
    times_sel = f3.multiselect("Times", times_disp, default=times_disp)

    incluir_gol = st.checkbox("Incluir goleiros", value=False)

    df_plot = df_plot[df_plot["time"].isin(times_sel)]
    if not incluir_gol:
        df_plot = df_plot[[not B.eh_goleiro(p) for p in df_plot["jogador"]]]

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

def nome_bonito(coluna):
    return B.nome_bonito(coluna)


def rotulo_escopo(escopo):
    return "📚 Todas as edições juntas" if escopo == TODAS else f"🏟️ {escopo}ª edição"


st.markdown(CSS, unsafe_allow_html=True)

disponiveis = edicoes_disponiveis()

if not disponiveis:
    st.title("📊 Estatísticas do Campeonato")
    st.info("Nenhum csv de edição com jogos foi encontrado na pasta do app. "
            "Exporte os dados pelo Utilitarios.R e copie para cá.")
    st.stop()

# mais recente primeiro; "todas juntas" só aparece com 2 ou mais edições
opcoes_escopo = list(reversed(disponiveis))
if len(disponiveis) > 1:
    opcoes_escopo.append(TODAS)

# ---------- barra lateral: edição e escolha do jogador ----------
with st.sidebar:
    st.markdown("## ⚽ Norlam")

    escopo = st.radio("Dados exibidos", opcoes_escopo, format_func=rotulo_escopo)

    try:
        B = carregar_base(escopo)
    except Exception as erro:
        st.error(f"Não consegui carregar os dados: {erro}")
        st.stop()

    if B.df.empty:
        st.info("A base desta edição ainda está vazia.")
        st.stop()

    jogadores_lista = sorted(B.df["nome_jogador"].unique(), key=str.lower)
    times_lista = sorted({t.capitalize() for t in B.mapa_times.values()})
    n_jogos = B.df[["edicao", "jogo_num"]].drop_duplicates().shape[0]

    st.caption(f"{n_jogos} jogos · {len(jogadores_lista)} jogadores")
    st.divider()

    time_filtro = st.selectbox("Time", ["Todos"] + times_lista)

    opcoes_jogador = [
        p for p in jogadores_lista
        if time_filtro == "Todos" or B.mapa_times.get(p) == time_filtro.lower()
    ]
    jogador = st.selectbox("Jogador", opcoes_jogador, format_func=rotulo_jogador)

    st.caption("O jogador escolhido aqui aparece na aba **Jogador** "
               "e já vem selecionado na aba **Comparar**.")

    st.divider()
    if st.button("🔄 Recarregar dados"):
        # use depois de copiar um csv novo para a pasta
        st.cache_resource.clear()
        st.cache_data.clear()
        st.rerun()

# ---------- conteúdo ----------
st.title("📊 Estatísticas do Campeonato")

if B.MULTI:
    eds = ", ".join(f"{e}ª" for e in disponiveis)
    st.caption(f"📚 Todas as edições juntas ({eds}). Os totais somam as edições e a nota de "
               "cada jogo é calculada em relação ao conjunto de todos os jogos. "
               "Quem mudou de time mostra o time mais recente.")
else:
    st.caption(f"🏟️ {B.EDICAO}ª edição")

tab_jogador, tab_comparar, tab_rankings, tab_xy = st.tabs(
    ["👤 Jogador", "⚔️ Comparar", "🏆 Rankings", "📈 Gráficos XY"]
)

with tab_jogador:
    aba_jogador(jogador)

with tab_comparar:
    aba_comparar(jogador)

with tab_rankings:
    aba_rankings(escopo)

with tab_xy:
    aba_xy()
