import os
import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# ESCOPO DOS DADOS
# O app.py carrega uma cópia deste arquivo para cada escopo (1ª edição,
# 2ª edição ou todas juntas), definindo ESCOPO antes de executá-lo.
# Importando direto, vale a variável de ambiente NORLAM_EDICAO
# (um número, ou "todas"); sem ela, a 2ª edição.
# Os csv e a lista de edições ficam em edicoes.py.
# ---------------------------------------------------------
sys.path.insert(0, str(Path(__file__).resolve().parent))
from edicoes import TODAS, ARQUIVOS_EDICAO, carregar_dados, edicoes_disponiveis

_escopo = globals().get("ESCOPO", os.environ.get("NORLAM_EDICAO", "2"))
ESCOPO = TODAS if str(_escopo).lower() in ("todas", "todos", "all") else int(_escopo)

EDICAO = None if ESCOPO == TODAS else ESCOPO  # None = todas as edições
MULTI = ESCOPO == TODAS

df = carregar_dados(ESCOPO)

# participações em gol (colunas derivadas)
PARTICIPACOES = ["ga", "ga_pre"]
df["ga"] = df["gols"] + df["assists"]
df["ga_pre"] = df["gols"] + df["assists"] + df["pre_ast"]

FASES_MATA = ["Mata-Mata", "Final"]  # o mata-mata inclui a final


def get_jogador(nome):
    return df[df["nome_jogador"] == nome]


def stats_total(nome):
    jogador = get_jogador(nome)

    cols = colunas_goleiro() if eh_goleiro(nome) else colunas_linha() + PARTICIPACOES

    return jogador[cols].sum()


def medias(nome):
    jogador = get_jogador(nome)

    cols = colunas_goleiro() if eh_goleiro(nome) else colunas_linha() + PARTICIPACOES

    return jogador[cols].mean()


def colunas_linha():
    return [
        "passes_totais",
        "passes_certos",
        "chances_criadas",
        "desarmes",
        "interceptacoes",
        "bloqueios",
        "posse_ganha",
        "posse_perdida",
        "chutes_tentados",
        "chutes_no_gol",
        "boas_chances",
        "boas_chances_convertidas",
        "dribles_tentados",
        "dribles",
        "dribles_sofridos_tentados",
        "dribles_sofridos",
        "gols",
        "assists",
        "pre_ast",
    ]


def colunas_goleiro():
    return [
        "passes_totais",
        "passes_certos",
        "desarmes",
        "interceptacoes",
        "bloqueios",
        "posse_ganha",
        "posse_perdida",
        "tentativas_defesa",
        "defesas",
        "tentativas_defesas_dificies",
        "defesas_dificies",
        "assists",
        "pre_ast",
    ]


def score_linha(row):
    import numpy as np

    passes_eff = (
        row["passes_certos"] / row["passes_totais"] if row["passes_totais"] else 0
    )
    chute_eff = (
        row["chutes_no_gol"] / row["chutes_tentados"] if row["chutes_tentados"] else 0
    )
    conv_gol = row["gols"] / row["chutes_tentados"] if row["chutes_tentados"] else 0
    drible_eff = (
        row["dribles"] / row["dribles_tentados"] if row["dribles_tentados"] else 0
    )

    ataque = row["gols"] * 10 + chute_eff * 2 + conv_gol * 5

    criacao = row["assists"] * 5.5 + row["pre_ast"] * 3 + row["chances_criadas"] * 2.5

    construcao = (
        passes_eff * np.log1p(row["passes_totais"]) * 4
        - row["posse_perdida"] * 0.9
        + row["posse_ganha"] * 0.75
    )

    defesa = row["desarmes"] * 2.5 + row["interceptacoes"] * 3 + row["bloqueios"] * 2

    drible = (
        drible_eff * np.log1p(row["dribles_tentados"]) * 5.5
        - row["dribles_sofridos"] * 2
    )

    score = ataque + criacao + construcao + defesa + drible

    # penalizações
    if row["passes_totais"] < 5:
        score *= 0.8

    if passes_eff < 0.6:
        score -= 2

    return score


def score_goleiro(row):
    def_eff = (
        row["defesas"] / row["tentativas_defesa"] if row["tentativas_defesa"] else 0
    )
    def_dif_eff = (
        row["defesas_dificies"] / row["tentativas_defesas_dificies"]
        if row["tentativas_defesas_dificies"]
        else 0
    )

    score = (
        row["defesas"] * 2
        + row["defesas_dificies"] * 6
        + def_eff * 10
        + def_dif_eff * 6
        - row["gols"] * 2
    )

    return score


def score_jogo(row):
    if row["posicao"] == "GOL":
        return score_goleiro(row)
    else:
        return score_linha(row)


@lru_cache(maxsize=1)
def calcular_notas():
    # (resultado em cache: o df não muda enquanto o app está no ar; não altere o retorno)
    df_copy = df.copy()

    df_copy["score"] = df_copy.apply(score_jogo, axis=1)

    # rank percentual (0–1)
    df_copy["percentil"] = df_copy["score"].rank(pct=True)

    # transformar em nota 0–10
    df_copy["nota"] = 3 + df_copy["percentil"] * 7
    # -> varia de 3 a 10 (tipo Sofascore)

    return df_copy


def nota_jogo(row):
    df_notas = calcular_notas()

    linha = df_notas.loc[row.name]

    return round(linha["nota"], 2)


def nota_media(nome):
    df_notas = calcular_notas()

    jogador = df_notas[df_notas["nome_jogador"] == nome]

    return jogador["nota"].mean()


def ranking_nota():
    jogadores = df["nome_jogador"].unique()

    ranking = {nome: nota_media(nome) for nome in jogadores}

    return pd.Series(ranking).sort_values(ascending=False)


def notas_por_jogo(nome):
    jogador = get_jogador(nome).copy()

    jogador["nota"] = jogador.apply(nota_jogo, axis=1)

    return jogador[["edicao", "jogo_num", "id_jogo", "nota"]]


def cor_nota(nota):
    if nota >= 8:
        return "green"
    elif nota >= 6.5:
        return "orange"
    else:
        return "red"


def ranking_gols():
    ranking = df.groupby("nome_jogador")["gols"].sum()

    ranking = ranking[ranking > 0]

    return ranking.sort_values(ascending=False)


def ranking_assists():
    ranking = df.groupby("nome_jogador")["assists"].sum()

    ranking = ranking[ranking > 0]

    return ranking.sort_values(ascending=False)


def ranking_mvp():
    mvps = calcular_mvp_por_jogo()

    ranking = mvps["nome_jogador"].value_counts()

    return ranking


def calcular_mvp_por_jogo():
    df_notas = calcular_notas()

    mvps = df_notas.loc[df_notas.groupby("id_jogo")["nota"].idxmax()]

    return mvps


def ranking_geral():
    jogadores = df["nome_jogador"].unique()

    ranking = {nome: score_geral(nome) for nome in jogadores}

    return pd.Series(ranking).sort_values(ascending=False)


def normalizar_liga(features):
    norm = (features - features.min()) / (features.max() - features.min())
    norm = norm.fillna(0)

    return norm * 100


def features_por_jogador(dados=None):
    # "dados" permite calcular sobre um recorte (ex.: só mata-mata); sem ele, usa tudo
    dados = df if dados is None else dados

    grouped = dados.groupby("nome_jogador").mean(numeric_only=True)

    features = pd.DataFrame(index=grouped.index)

    # 🔴 ATAQUE (qualidade)
    tent = grouped["chutes_tentados"]
    succ = grouped["chutes_no_gol"]

    media_liga = dados["chutes_no_gol"].sum() / dados["chutes_tentados"].sum()
    features["Ataque"] = (
        grouped["gols"] * 3
        + (succ + 10 * media_liga) / (tent + 15)
        + (grouped["boas_chances_convertidas"] / grouped["boas_chances"].replace(0, 1))
        * 5
    )

    # 🟡 CRIAÇÃO
    features["Criação"] = (
        grouped["assists"] * 5 + grouped["pre_ast"] * 3 + grouped["chances_criadas"] * 2
    )

    # 🔵 PASSE (eficiência pura)
    tent = grouped["passes_totais"]
    succ = grouped["passes_certos"]

    media_liga = dados["passes_certos"].sum() / dados["passes_totais"].sum()

    features["Passe"] = (succ + 30 * media_liga) / (tent + 45)

    # 🟢 DEFESA (equilíbrio)
    features["Defesa"] = (
        grouped["desarmes"] + grouped["interceptacoes"] + grouped["bloqueios"]
    )

    # suavização (regressão à média)
    tent = grouped["dribles_tentados"]
    succ = grouped["dribles"]

    media_liga = dados["dribles"].sum() / dados["dribles_tentados"].sum()

    features["Drible"] = (succ + 40 * media_liga) / (tent + 65)

    return features


def historico_jogos(nome):
    jogador = get_jogador(nome)

    cols = [
        "id_jogo",
        "rodada",
        "fase",
        "time",
        "gols",
        "assists",
        "chutes_tentados",
        "chutes_no_gol",
    ]

    return jogador[cols].sort_values("id_jogo")


def adicionar_adversario():
    global df

    df["adversario"] = None

    for jogo_id in df["id_jogo"].unique():
        jogo = df[df["id_jogo"] == jogo_id]

        times = jogo["time"].unique()

        if len(times) == 2:
            t1, t2 = times

            df.loc[(df["id_jogo"] == jogo_id) & (df["time"] == t1), "adversario"] = t2
            df.loc[(df["id_jogo"] == jogo_id) & (df["time"] == t2), "adversario"] = t1


adicionar_adversario()


# Time de cada jogador (usado nas cores e nos rankings "do time").
# Vem dos próprios dados: se o elenco mudar, não precisa editar nada.
# Juntando edições, vale o time da edição mais recente do jogador.
def montar_mapas_de_times(dados=None):
    dados = df if dados is None else dados
    atual, historico = {}, {}

    for nome, g in dados.groupby("nome_jogador"):
        por_edicao = [
            (int(e), gg["time"].mode().iloc[0])
            for e, gg in sorted(g.groupby("edicao"), key=lambda x: x[0])
        ]
        historico[nome] = por_edicao
        atual[nome] = por_edicao[-1][1].lower()

    return atual, historico


mapa_times, historico_times = ({}, {}) if df.empty else montar_mapas_de_times()


def label_jogo(row):
    # enquanto só um time do jogo estiver no csv, o adversário aparece como "?"
    adversario = row["adversario"] if pd.notna(row["adversario"]) else "?"

    prefixo = f"{int(row['edicao'])}ª ed · " if MULTI else ""

    return (
        f"{prefixo}{row['time']} {row['placar_time']} x {row['placar_adv']} {adversario} | "
        f"Rodada {row['rodada']} ({row['fase']})"
    )


def score_geral(nome):
    j = get_jogador(nome).sum(numeric_only=True)

    score = (
        j["gols"] * 5
        + j["assists"] * 4
        + j["chances_criadas"] * 2
        + j["desarmes"] * 1.5
        + j["interceptacoes"] * 1.5
        + j["passes_certos"] * 0.05
        - j["posse_perdida"] * 1
    )

    return score


def comparar(jogador1, jogador2):
    j1 = stats_total(jogador1)
    j2 = stats_total(jogador2)

    comp = pd.DataFrame({jogador1: j1, jogador2: j2})

    return comp


def radar_dados(nome):
    features = features_por_jogador()
    stats = stats_por_jogo()

    df_plot = features.join(stats, how="inner")
    df_plot["jogador"] = df_plot.index

    percentil = features.rank(pct=True) * 100
    percentil = percentil.clip(0, 100)

    if nome not in percentil.index:
        return None

    return percentil.loc[nome].fillna(0).to_dict()


def radar_comparar_plotly(j1, j2):
    import plotly.graph_objects as go

    d1 = radar_dados(j1)
    d2 = radar_dados(j2)

    if d1 is None or d2 is None:
        return None

    labels = [nome_bonito(l) for l in d1.keys()]

    v1 = list(d1.values())
    v2 = list(d2.values())

    # fecha o radar
    labels += [labels[0]]
    v1 += [v1[0]]
    v2 += [v2[0]]

    fig = go.Figure()

    # 🔵 jogador 1
    fig.add_trace(
        go.Scatterpolar(
            r=v1,
            theta=labels,
            fill="toself",
            name=j1,
            line=dict(color="#00C2FF", width=3),
            fillcolor="rgba(0,194,255,0.3)",
        )
    )

    # 🔴 jogador 2
    fig.add_trace(
        go.Scatterpolar(
            r=v2,
            theta=labels,
            fill="toself",
            name=j2,
            line=dict(color="#FF4D4D", width=3),
            fillcolor="rgba(255,77,77,0.25)",
        )
    )

    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        template="plotly_dark",
        margin=dict(l=20, r=20, t=20, b=20),
        height=450,
    )

    return fig


def percentil(stat):
    grouped = df.groupby("nome_jogador")[stat].sum()
    return grouped.rank(pct=True)


def eficiencia_avancada(nome):
    j = get_jogador(nome).sum(numeric_only=True)

    metrics = {}

    metrics["Porcentagem de passes certos"] = (
        j["passes_certos"] / j["passes_totais"] if j["passes_totais"] else 0
    )
    metrics["Porcentagem de chutes certos"] = (
        j["chutes_no_gol"] / j["chutes_tentados"] if j["chutes_tentados"] else 0
    )
    metrics["Conversão de gols por finalização"] = (
        j["gols"] / j["chutes_tentados"] if j["chutes_tentados"] else 0
    )
    metrics["Sucesso dos dribles"] = (
        j["dribles"] / j["dribles_tentados"] if j["dribles_tentados"] else 0
    )
    metrics["Eficiência defensiva"] = (
        (
            j["dribles_sofridos_tentados"]
            / (j["dribles_sofridos_tentados"] + j["dribles_sofridos"] + 1)
        )
        + (j["posse_ganha"] / (j["posse_ganha"] + j["posse_perdida"] + 1))
    ) / 2

    return metrics


def eh_goleiro(nome):
    jogador = get_jogador(nome)
    return (jogador["posicao"] == "GOL").any()


def stats_goleiro_avancado(nome):
    j = get_jogador(nome).sum(numeric_only=True)

    stats = {}

    # % defesas
    stats["pct_defesas"] = (
        j["defesas"] / j["tentativas_defesa"] if j["tentativas_defesa"] else 0
    )

    # % defesas difíceis
    stats["pct_defesas_dificeis"] = (
        j["defesas_dificies"] / j["tentativas_defesas_dificies"]
        if j["tentativas_defesas_dificies"]
        else 0
    )

    # eficiência geral (mistura)
    stats["eficiencia_goleiro"] = (
        stats["pct_defesas"] * 0.7 + stats["pct_defesas_dificeis"] * 0.3
    )

    return stats


def ranking_por_stat(stat):
    grouped = df.groupby("nome_jogador").sum(numeric_only=True)

    if stat == "pct_passes":
        valores = grouped["passes_certos"] / grouped["passes_totais"].replace(0, 1)

    elif stat == "pct_chutes":
        valores = grouped["chutes_no_gol"] / grouped["chutes_tentados"].replace(0, 1)

    elif stat == "pct_dribles":
        valores = grouped["dribles"] / grouped["dribles_tentados"].replace(0, 1)

    elif stat == "pct_defesas":
        valores = grouped["defesas"] / grouped["tentativas_defesa"].replace(0, 1)

    elif stat == "nota":
        return ranking_nota()

    elif stat in PORCENTAGENS:
        valores = tabela_pct[stat]

    else:
        valores = grouped[stat]

    valores = valores.fillna(0)

    return valores.sort_values(ascending=False)


def badge_jogador(nome):
    f = radar_dados(nome)

    if f is None:
        return None

    # transforma pra 0–1
    valores = {k: v / 100 for k, v in f.items()}

    ataque = valores["Ataque"]
    criacao = valores["Criação"]
    passe = valores["Passe"]
    defesa = valores["Defesa"]
    drible = valores["Drible"]

    stats = {
        "Matador🎯": ataque,
        "Maestro🧠": criacao,
        "Controlador🎮": passe,
        "Muralha🛡️": defesa,
        "Driblador⚡": drible,
    }

    vals = list(stats.values())

    media = np.mean(vals)
    desvio = np.std(vals)

    ordenado = sorted(stats.items(), key=lambda x: x[1], reverse=True)

    top_nome, top_valor = ordenado[0]
    segundo_valor = ordenado[1][1]

    # 🔥 COMPLETO (AGORA RARO DE VERDADE)
    if media > 0.8 and desvio < 0.12:
        return "🔥 Completo"

    # 💪 DOMINANTE
    if top_valor > 0.75 and (top_valor - segundo_valor) > 0.15:
        return top_nome

    # 🎭 HÍBRIDO
    return f"{top_nome.split()[0]} + {ordenado[1][0].split()[0]}"


def badge_formatado(badge):
    cores = {
        "Matador🎯": "#ff4d4d",
        "Maestro🧠": "#9b59b6",
        "Controlador🎮": "#3498db",
        "Muralha🛡️": "#2ecc71",
        "Driblador⚡": "#f1c40f",
        "🔥 Completo": "#e67e22",
    }

    # 🔥 COMPLETO
    if badge == "🔥 Completo":
        return f"<span class='badge' style='color:{cores.get(badge)}'>{badge}</span>"

    # 🎭 HÍBRIDO
    if " + " in badge:
        b1, b2 = badge.split(" + ")

        cor1 = cores.get(b1, "white")
        cor2 = cores.get(b2, "white")

        return (
            f"<span style='color:{cor1}'><b>{b1}</b></span>"
            f" + "
            f"<span style='color:{cor2}'><b>{b2}</b></span>"
        )

    # 💪 NORMAL
    cor = cores.get(badge, "white")
    return f"<span style='color:{cor}'><b>{badge}</b></span>"


# ---------------------------------------------------------
# PORCENTAGENS
# chave: (estatística que "deu certo", [estatísticas que formam o total])
# A porcentagem é sempre soma dos acertos / soma das tentativas
# (e não a média das porcentagens de cada jogo).
# ---------------------------------------------------------
PORCENTAGENS = {
    "pct_passes": ("passes_certos", ["passes_totais"]),
    "pct_chutes": ("chutes_no_gol", ["chutes_tentados"]),
    "pct_conversao": ("gols", ["chutes_tentados"]),
    "pct_boas_chances": ("boas_chances_convertidas", ["boas_chances"]),
    "pct_dribles": ("dribles", ["dribles_tentados"]),
    "pct_dribles_sofridos": ("dribles_sofridos", ["dribles_sofridos_tentados"]),
    "pct_posse": ("posse_ganha", ["posse_ganha", "posse_perdida"]),
    "pct_defesas": ("defesas", ["tentativas_defesa"]),
    "pct_defesas_dificeis": ("defesas_dificies", ["tentativas_defesas_dificies"]),
}


def tabela_porcentagens(dados=None):
    """Devolve duas tabelas (uma linha por jogador): as porcentagens (0 a 1,
    vazio quando não houve tentativa) e o número de tentativas de cada uma."""
    dados = df if dados is None else dados
    soma = dados.groupby("nome_jogador").sum(numeric_only=True)

    pct, tentativas = {}, {}
    for chave, (acertos, totais) in PORCENTAGENS.items():
        total = sum(soma[c] for c in totais)
        tentativas[chave] = total
        pct[chave] = soma[acertos] / total.replace(0, np.nan)

    return pd.DataFrame(pct), pd.DataFrame(tentativas)


def stats_por_jogo(dados=None):
    dados = df if dados is None else dados
    grouped = dados.groupby("nome_jogador").mean(numeric_only=True)

    # "edicao" e "jogo_num" são identificação, não estatística
    return grouped.drop(columns=["edicao", "jogo_num"], errors="ignore")


# (com a base vazia o app mostra um aviso, então não calcula nada aqui)
features = pd.DataFrame() if df.empty else features_por_jogador()
stats = pd.DataFrame() if df.empty else stats_por_jogo()
tabela_pct, tentativas_pct = (
    (pd.DataFrame(), pd.DataFrame()) if df.empty else tabela_porcentagens()
)


def nome_bonito(col):
    mapa = {
        "passes_totais": "Passes Totais",
        "passes_certos": "Passes Certos",
        "chances_criadas": "Chances Criadas",
        "desarmes": "Desarmes",
        "interceptacoes": "Interceptações",
        "bloqueios": "Bloqueios",
        "posse_ganha": "Posse Ganha",
        "posse_perdida": "Posse Perdida",
        "chutes_tentados": "Chutes Tentados",
        "chutes_no_gol": "Chutes no Gol",
        "boas_chances": "Boas Chances",
        "boas_chances_convertidas": "Boas Chances Convertidas",
        "dribles_tentados": "Dribles Tentados",
        "dribles": "Dribles",
        "dribles_sofridos_tentados": "Tentativas de Dribles Sofridos",
        "dribles_sofridos": "Dribles Sofridos",
        "gols": "Gols",
        "assists": "Assistências",
        "pre_ast": "Pré-Assistências",
        "tentativas_defesa": "Tentativas de Defesa",
        "defesas": "Defesas",
        "tentativas_defesas_dificies": "Tentativas Difíceis",
        "defesas_dificies": "Defesas Difíceis",
        "pct_defesas": "% de Defesas",
        "pct_defesas_dificeis": "% de Defesas Difíceis",
        "eficiencia_goleiro": "Eficiência do Goleiro",
        "pct_passes": "% de Passes Certos",
        "pct_chutes": "% de Chutes no Gol",
        "pct_dribles": "% de Sucesso no Drible",
        "ga": "G+A",
        "ga_pre": "G+A+Pré",
        "pct_conversao": "% de Conversão em Gol",
        "pct_boas_chances": "% de Boas Chances Convertidas",
        "pct_dribles_sofridos": "% de Dribles Sofridos",
        "pct_posse": "% de Posse Ganha",
        "pct_defesas": "% de Defesas",
        "nota": "Nota Média",
        "Ataque": "Ataque",
        "Criação": "Criação",
        "Passe": "Passe",
        "Defesa": "Defesa",
        "Drible": "Drible",
    }

    return mapa.get(col, col)


# =========================================================
# CONSISTÊNCIA
# =========================================================


def consistencia(nome):
    """Desvio padrão das notas do jogador nos jogos (menor = mais regular).
    Vazio com menos de 2 jogos."""
    notas = calcular_notas()
    n = notas.loc[notas["nome_jogador"] == nome, "nota"]
    return n.std() if len(n) >= 2 else float("nan")


# =========================================================
# SPLITS DO JOGADOR
# =========================================================


def splits_fase(nome):
    """Médias por jogo em Grupos x Mata-Mata (Mata-Mata + Final).
    Colunas: rotulo, grupos, mata, maior_melhor (None = sem destaque), fmt."""
    notas = calcular_notas()
    j = notas[notas["nome_jogador"] == nome]
    recortes = {
        "grupos": j[j["fase"] == "Grupos"],
        "mata": j[j["fase"].isin(FASES_MATA)],
    }
    goleiro = eh_goleiro(nome)

    def valores(d):
        if d.empty:
            return None
        pct = tabela_porcentagens(d)[0].iloc[0] * 100
        return d, pct

    # (rótulo, função(d, pct), maior_melhor, formato)
    if goleiro:
        metricas = [
            ("Jogos", lambda d, p: len(d), None, 0),
            ("Nota", lambda d, p: d["nota"].mean(), True, 2),
            ("Defesas por jogo", lambda d, p: d["defesas"].mean(), True, 2),
            ("% de defesas", lambda d, p: p["pct_defesas"], True, "pct"),
            (
                "% de defesas difíceis",
                lambda d, p: p["pct_defesas_dificeis"],
                True,
                "pct",
            ),
            ("Passes por jogo", lambda d, p: d["passes_totais"].mean(), True, 1),
            ("% de passes certos", lambda d, p: p["pct_passes"], True, "pct"),
            (
                "Posse líquida por jogo",
                lambda d, p: (d["posse_ganha"] - d["posse_perdida"]).mean(),
                True,
                2,
            ),
        ]
    else:
        metricas = [
            ("Jogos", lambda d, p: len(d), None, 0),
            ("Nota", lambda d, p: d["nota"].mean(), True, 2),
            ("Gols por jogo", lambda d, p: d["gols"].mean(), True, 2),
            ("Assistências por jogo", lambda d, p: d["assists"].mean(), True, 2),
            ("G+A por jogo", lambda d, p: d["ga"].mean(), True, 2),
            ("Chutes por jogo", lambda d, p: d["chutes_tentados"].mean(), True, 2),
            (
                "Chances criadas por jogo",
                lambda d, p: d["chances_criadas"].mean(),
                True,
                2,
            ),
            ("Passes por jogo", lambda d, p: d["passes_totais"].mean(), True, 1),
            ("% de passes certos", lambda d, p: p["pct_passes"], True, "pct"),
            ("% de dribles certos", lambda d, p: p["pct_dribles"], True, "pct"),
            (
                "Ações defensivas por jogo",
                lambda d, p: (
                    d["desarmes"] + d["interceptacoes"] + d["bloqueios"]
                ).mean(),
                True,
                2,
            ),
            (
                "Posse líquida por jogo",
                lambda d, p: (d["posse_ganha"] - d["posse_perdida"]).mean(),
                True,
                2,
            ),
        ]

    calculados = {k: valores(d) for k, d in recortes.items()}
    linhas = []
    for rotulo, funcao, maior_melhor, fmt in metricas:
        linha = {"rotulo": rotulo, "maior_melhor": maior_melhor, "fmt": fmt}
        for k, v in calculados.items():
            linha[k] = float("nan") if v is None else funcao(*v)
        linhas.append(linha)

    return pd.DataFrame(linhas)


def splits_adversario(nome):
    """Jogos, nota média, gols e assistências do jogador contra cada time."""
    notas = calcular_notas()
    j = notas[notas["nome_jogador"] == nome].copy()
    j["adversario"] = j["adversario"].fillna("?")

    g = j.groupby("adversario").agg(
        jogos=("id_jogo", "count"),
        nota=("nota", "mean"),
        gols=("gols", "sum"),
        assists=("assists", "sum"),
    )
    g["ga"] = g["gols"] + g["assists"]

    return g.sort_values(["jogos", "nota"], ascending=False).reset_index()


INDICES_RADAR = ["Ataque", "Criação", "Passe", "Defesa", "Drible"]


def evolucao_por_edicao(nome):
    """Uma linha por edição. Os 5 índices são o percentil do jogador entre todos
    os jogadores daquela edição (a mesma lógica do radar)."""
    notas = calcular_notas()
    j = notas[notas["nome_jogador"] == nome]
    goleiro = eh_goleiro(nome)
    linhas = []

    for ed, g in j.groupby("edicao"):
        linha = {"edicao": int(ed), "jogos": len(g), "nota": g["nota"].mean()}

        if goleiro:
            pct = tabela_porcentagens(g)[0].iloc[0] * 100
            linha["defesas_jogo"] = g["defesas"].mean()
            linha["pct_defesas"] = pct["pct_defesas"]
        else:
            linha["ga_jogo"] = g["ga"].mean()
            perc = features_por_jogador(df[df["edicao"] == ed]).rank(pct=True) * 100
            for indice in INDICES_RADAR:
                linha[indice] = (
                    perc.loc[nome, indice] if nome in perc.index else float("nan")
                )

        linhas.append(linha)

    return pd.DataFrame(linhas)


# =========================================================
# TIMES
# =========================================================


def partidas_por_time():
    """Uma linha por (edição, jogo, time), com o placar."""
    cols = [
        "edicao",
        "id_jogo",
        "jogo_num",
        "fase",
        "rodada",
        "time",
        "placar_time",
        "placar_adv",
    ]
    return df.drop_duplicates(["edicao", "id_jogo", "time"])[cols].reset_index(
        drop=True
    )


def classificacao(fase=None):
    """Tabela de pontos corridos (3/1/0). fase: None (todos), "grupos" ou "mata"."""
    p = partidas_por_time()
    if fase == "grupos":
        p = p[p["fase"] == "Grupos"]
    elif fase == "mata":
        p = p[p["fase"].isin(FASES_MATA)]

    p = p.assign(
        V=(p["placar_time"] > p["placar_adv"]).astype(int),
        E=(p["placar_time"] == p["placar_adv"]).astype(int),
        D=(p["placar_time"] < p["placar_adv"]).astype(int),
    )
    t = p.groupby("time").agg(
        J=("id_jogo", "count"),
        V=("V", "sum"),
        E=("E", "sum"),
        D=("D", "sum"),
        GP=("placar_time", "sum"),
        GC=("placar_adv", "sum"),
    )
    t["SG"] = t["GP"] - t["GC"]
    t["Pts"] = 3 * t["V"] + t["E"]

    return t.sort_values(["Pts", "SG", "GP"], ascending=False).reset_index()


def stats_coletivas():
    """Média por jogo de cada time (soma dos jogadores do time em cada jogo).
    Os gols vêm do placar."""
    por_jogo = (
        df.groupby(["edicao", "id_jogo", "time"])
        .agg(
            gols=("placar_time", "first"),
            gols_sofridos=("placar_adv", "first"),
            chutes=("chutes_tentados", "sum"),
            chutes_gol=("chutes_no_gol", "sum"),
            passes=("passes_totais", "sum"),
            passes_certos=("passes_certos", "sum"),
            desarmes=("desarmes", "sum"),
            posse_ganha=("posse_ganha", "sum"),
        )
        .reset_index()
    )

    g = por_jogo.groupby("time")
    medias_time = g[
        [
            "gols",
            "gols_sofridos",
            "chutes",
            "chutes_gol",
            "passes",
            "desarmes",
            "posse_ganha",
        ]
    ].mean()
    medias_time["pct_passes"] = g["passes_certos"].sum() / g["passes"].sum() * 100
    medias_time.insert(0, "jogos", g.size())

    return medias_time.reset_index()


def elenco_time(time):
    """Jogadores que atuaram pelo time (só os jogos pelo time): jogos, nota média, gols, assistências."""
    notas = calcular_notas()
    j = notas[notas["time"] == time]
    g = j.groupby("nome_jogador")

    elenco = pd.DataFrame(
        {
            "posicao": g["posicao"].agg(
                lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "—"
            ),
            "edicoes": g["edicao"].agg(
                lambda s: ", ".join(f"{int(e)}ª" for e in sorted(s.unique()))
            ),
            "jogos": g.size(),
            "nota": g["nota"].mean(),
            "gols": g["gols"].sum(),
            "assists": g["assists"].sum(),
        }
    )
    elenco["ga"] = elenco["gols"] + elenco["assists"]

    return elenco.sort_values("nota", ascending=False).reset_index()


def lideres_time(time, min_jogos=2):
    """Artilheiro, garçom e melhor nota do time (nome, valor); None se ninguém pontuou."""
    e = elenco_time(time)
    if e.empty:
        return {"artilheiro": None, "garcom": None, "melhor_nota": None}

    def lider(coluna, base):
        base = base[base[coluna] > 0]
        if base.empty:
            return None
        linha = base.sort_values(coluna, ascending=False).iloc[0]
        return linha["nome_jogador"], linha[coluna]

    # melhor nota: só quem jogou o mínimo de jogos (se ninguém, vale todo mundo)
    elegiveis = e[e["jogos"] >= min_jogos]
    return {
        "artilheiro": lider("gols", e),
        "garcom": lider("assists", e),
        "melhor_nota": lider("nota", elegiveis if not elegiveis.empty else e),
    }


# =========================================================
# PARTIDAS
# =========================================================


def lista_partidas():
    """Uma linha por jogo (sem repetir o id_jogo), com o rótulo de label_jogo."""
    u = df.sort_values(["edicao", "jogo_num"], kind="stable").drop_duplicates("id_jogo")
    u = u.assign(label=u.apply(label_jogo, axis=1))
    return u[
        ["edicao", "id_jogo", "jogo_num", "fase", "rodada", "etapa", "label"]
    ].reset_index(drop=True)


COLUNAS_COLETIVO = [
    "chutes_tentados",
    "chutes_no_gol",
    "boas_chances",
    "chances_criadas",
    "passes_totais",
    "passes_certos",
    "dribles",
    "desarmes",
    "interceptacoes",
    "bloqueios",
    "posse_ganha",
    "posse_perdida",
    "defesas",
]


def resumo_partida(id_jogo):
    """Tudo de um jogo: times (na ordem do rótulo), placar, MVP, números coletivos e box score."""
    j = calcular_notas()
    j = j[j["id_jogo"] == id_jogo].copy()
    if j.empty:
        return None

    times = list(dict.fromkeys(j["time"]))
    placar = j.groupby("time")["placar_time"].first().to_dict()

    coletivo = j.groupby("time")[COLUNAS_COLETIVO].sum().reindex(times)
    coletivo["pct_passes"] = (
        coletivo["passes_certos"] / coletivo["passes_totais"].replace(0, np.nan) * 100
    )
    coletivo.insert(0, "gols", [placar[t] for t in times])

    box = j[
        [
            "nome_jogador",
            "time",
            "posicao",
            "nota",
            "gols",
            "assists",
            "chutes_tentados",
            "passes_certos",
            "passes_totais",
            "desarmes",
            "defesas",
        ]
    ].copy()
    box["pct_passes"] = (
        box["passes_certos"] / box["passes_totais"].replace(0, np.nan) * 100
    )
    box = box.sort_values("nota", ascending=False).reset_index(drop=True)

    mvp = box.iloc[0]
    return {
        "id_jogo": id_jogo,
        "edicao": int(j["edicao"].iloc[0]),
        "jogo_num": int(j["jogo_num"].iloc[0]),
        "fase": j["fase"].iloc[0],
        "rodada": j["rodada"].iloc[0],
        "etapa": j["etapa"].iloc[0],
        "times": times,
        "placar": placar,
        "mvp": {"nome": mvp["nome_jogador"], "time": mvp["time"], "nota": mvp["nota"]},
        "coletivo": coletivo,
        "box": box,
    }
