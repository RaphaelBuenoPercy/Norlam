"""Classificação, estatísticas coletivas e elenco dos times."""

import pandas as pd

from .constantes import FASES_MATA


class TimesMixin:
    """Classificação, estatísticas coletivas e elenco dos times."""

    # =========================================================
    # TIMES
    # =========================================================

    def partidas_por_time(self):
        """Uma linha por (edição, jogo, time), com o placar."""
        cols = ["edicao", "id_jogo", "jogo_num", "fase", "rodada", "etapa", "time", "placar_time", "placar_adv"]
        return self.df.drop_duplicates(["edicao", "id_jogo", "time"])[cols].reset_index(drop=True)

    def classificacao(self, fase=None, edicao=None):
        """Tabela de pontos corridos (3/1/0). fase: None (todos), "grupos" ou "mata".
        edicao: só os jogos dessa edição (None = todas as do escopo, somadas)."""
        p = self.partidas_por_time()
        if edicao is not None:
            p = p[p["edicao"] == edicao]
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
            J=("id_jogo", "count"), V=("V", "sum"), E=("E", "sum"), D=("D", "sum"),
            GP=("placar_time", "sum"), GC=("placar_adv", "sum"),
        )
        t["SG"] = t["GP"] - t["GC"]
        t["Pts"] = 3 * t["V"] + t["E"]

        return t.sort_values(["Pts", "SG", "GP"], ascending=False).reset_index()

    def stats_coletivas(self):
        """Média por jogo de cada time (soma dos jogadores do time em cada jogo).
        Os gols vêm do placar."""
        por_jogo = self.df.groupby(["edicao", "id_jogo", "time"]).agg(
            gols=("placar_time", "first"), gols_sofridos=("placar_adv", "first"),
            chutes=("chutes_tentados", "sum"), chutes_gol=("chutes_no_gol", "sum"),
            passes=("passes_totais", "sum"), passes_certos=("passes_certos", "sum"),
            desarmes=("desarmes", "sum"), posse_ganha=("posse_ganha", "sum"),
        ).reset_index()

        g = por_jogo.groupby("time")
        medias_time = g[["gols", "gols_sofridos", "chutes", "chutes_gol",
                         "passes", "desarmes", "posse_ganha"]].mean()
        medias_time["pct_passes"] = g["passes_certos"].sum() / g["passes"].sum() * 100
        medias_time.insert(0, "jogos", g.size())

        return medias_time.reset_index()

    def elenco_time(self, time):
        """Jogadores que atuaram pelo time (só os jogos pelo time): jogos, nota média, gols, assistências."""
        notas = self.calcular_notas()
        j = notas[notas["time"] == time]
        g = j.groupby("nome_jogador")

        elenco = pd.DataFrame({
            "posicao": g["posicao"].agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "—"),
            "edicoes": g["edicao"].agg(lambda s: ", ".join(f"{int(e)}ª" for e in sorted(s.unique()))),
            "jogos": g.size(),
            "nota": g["nota"].mean(),
            "gols": g["gols"].sum(),
            "assists": g["assists"].sum(),
        })
        elenco["ga"] = elenco["gols"] + elenco["assists"]

        return elenco.sort_values("nota", ascending=False).reset_index()

    def lideres_time(self, time, min_jogos=2):
        """Artilheiro, garçom e melhor nota do time (nome, valor); None se ninguém pontuou."""
        e = self.elenco_time(time)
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
