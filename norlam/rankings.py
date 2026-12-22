"""Rankings de jogadores."""

from .constantes import PORCENTAGENS


class RankingsMixin:
    """Rankings de jogadores."""

    def ranking_nota(self):
        return (self.calcular_notas().groupby("nome_jogador")["nota"].mean()
                .sort_values(ascending=False, kind="stable"))

    def ranking_gols(self):
        ranking = self.df.groupby("nome_jogador")["gols"].sum()

        ranking = ranking[ranking > 0]

        return ranking.sort_values(ascending=False)

    def ranking_assists(self):
        ranking = self.df.groupby("nome_jogador")["assists"].sum()

        ranking = ranking[ranking > 0]

        return ranking.sort_values(ascending=False)

    def ranking_mvp(self):
        mvps = self.calcular_mvp_por_jogo()

        ranking = mvps["nome_jogador"].value_counts()

        return ranking

    def ranking_por_stat(self, stat):
        grouped = self.df.groupby("nome_jogador").sum(numeric_only=True)

        if stat == "pct_passes":
            valores = grouped["passes_certos"] / grouped["passes_totais"].replace(0, 1)

        elif stat == "pct_chutes":
            valores = grouped["chutes_no_gol"] / grouped["chutes_tentados"].replace(0, 1)

        elif stat == "pct_dribles":
            valores = grouped["dribles"] / grouped["dribles_tentados"].replace(0, 1)

        elif stat == "pct_defesas":
            valores = grouped["defesas"] / grouped["tentativas_defesa"].replace(0, 1)

        elif stat == "nota":
            return self.ranking_nota()

        elif stat in PORCENTAGENS:
            valores = self.tabela_pct[stat]

        else:
            valores = grouped[stat]

        valores = valores.fillna(0)

        return valores.sort_values(ascending=False)
