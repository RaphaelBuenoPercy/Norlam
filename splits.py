"""Recortes do jogador: por fase, por adversário e evolução entre edições."""

import pandas as pd

from .constantes import FASES_MATA, INDICES_RADAR


class SplitsMixin:
    """Recortes do jogador: por fase, por adversário e evolução entre edições."""

    # =========================================================
    # SPLITS DO JOGADOR
    # =========================================================

    def splits_fase(self, nome):
        """Médias por jogo em Grupos x Mata-Mata (Mata-Mata + Final).
        Colunas: rotulo, grupos, mata, maior_melhor (None = sem destaque), fmt."""
        notas = self.calcular_notas()
        j = notas[notas["nome_jogador"] == nome]
        recortes = {"grupos": j[j["fase"] == "Grupos"], "mata": j[j["fase"].isin(FASES_MATA)]}
        goleiro = self.eh_goleiro(nome)

        def valores(d):
            if d.empty:
                return None
            pct = self.tabela_porcentagens(d)[0].iloc[0] * 100
            return d, pct

        # (rótulo, função(d, pct), maior_melhor, formato)
        if goleiro:
            metricas = [
                ("Jogos",               lambda d, p: len(d), None, 0),
                ("Nota",                lambda d, p: d["nota"].mean(), True, 2),
                ("Defesas por jogo",    lambda d, p: d["defesas"].mean(), True, 2),
                ("% de defesas",        lambda d, p: p["pct_defesas"], True, "pct"),
                ("% de defesas difíceis", lambda d, p: p["pct_defesas_dificeis"], True, "pct"),
                ("Passes por jogo",     lambda d, p: d["passes_totais"].mean(), True, 1),
                ("% de passes certos",  lambda d, p: p["pct_passes"], True, "pct"),
                ("Posse líquida por jogo", lambda d, p: (d["posse_ganha"] - d["posse_perdida"]).mean(), True, 2),
            ]
        else:
            metricas = [
                ("Jogos",               lambda d, p: len(d), None, 0),
                ("Nota",                lambda d, p: d["nota"].mean(), True, 2),
                ("Gols por jogo",       lambda d, p: d["gols"].mean(), True, 2),
                ("Assistências por jogo", lambda d, p: d["assists"].mean(), True, 2),
                ("G+A por jogo",        lambda d, p: d["ga"].mean(), True, 2),
                ("Chutes por jogo",     lambda d, p: d["chutes_tentados"].mean(), True, 2),
                ("Chances criadas por jogo", lambda d, p: d["chances_criadas"].mean(), True, 2),
                ("Passes por jogo",     lambda d, p: d["passes_totais"].mean(), True, 1),
                ("% de passes certos",  lambda d, p: p["pct_passes"], True, "pct"),
                ("% de dribles certos", lambda d, p: p["pct_dribles"], True, "pct"),
                ("Ações defensivas por jogo",
                 lambda d, p: (d["desarmes"] + d["interceptacoes"] + d["bloqueios"]).mean(), True, 2),
                ("Posse líquida por jogo", lambda d, p: (d["posse_ganha"] - d["posse_perdida"]).mean(), True, 2),
            ]

        calculados = {k: valores(d) for k, d in recortes.items()}
        linhas = []
        for rotulo, funcao, maior_melhor, fmt in metricas:
            linha = {"rotulo": rotulo, "maior_melhor": maior_melhor, "fmt": fmt}
            for k, v in calculados.items():
                linha[k] = float("nan") if v is None else funcao(*v)
            linhas.append(linha)

        return pd.DataFrame(linhas)

    def splits_adversario(self, nome):
        """Jogos, nota média, gols e assistências do jogador contra cada time."""
        notas = self.calcular_notas()
        j = notas[notas["nome_jogador"] == nome].copy()
        j["adversario"] = j["adversario"].fillna("?")

        g = j.groupby("adversario").agg(
            jogos=("id_jogo", "count"), nota=("nota", "mean"),
            gols=("gols", "sum"), assists=("assists", "sum"),
        )
        g["ga"] = g["gols"] + g["assists"]

        return g.sort_values(["jogos", "nota"], ascending=False).reset_index()

    def evolucao_por_edicao(self, nome):
        """Uma linha por edição. Os 5 índices são o percentil do jogador entre todos
        os jogadores daquela edição (a mesma lógica do radar)."""
        notas = self.calcular_notas()
        j = notas[notas["nome_jogador"] == nome]
        goleiro = self.eh_goleiro(nome)
        linhas = []

        for ed, g in j.groupby("edicao"):
            linha = {"edicao": int(ed), "jogos": len(g), "nota": g["nota"].mean()}

            if goleiro:
                pct = self.tabela_porcentagens(g)[0].iloc[0] * 100
                linha["defesas_jogo"] = g["defesas"].mean()
                linha["pct_defesas"] = pct["pct_defesas"]
            else:
                linha["ga_jogo"] = g["ga"].mean()
                perc = self.percentis_indices(self.features_por_jogador(self.df[self.df["edicao"] == ed]))
                for indice in INDICES_RADAR:
                    linha[indice] = perc.loc[nome, indice] if nome in perc.index else float("nan")

            linhas.append(linha)

        return pd.DataFrame(linhas)
