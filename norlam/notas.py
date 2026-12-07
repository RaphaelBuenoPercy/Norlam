"""Nota de cada jogo e de cada jogador (score → percentil → nota)."""

import numpy as np


class NotasMixin:
    """Nota de cada jogo e de cada jogador (score → percentil → nota)."""

    def score_linha(self, row):
        passes_eff = row["passes_certos"] / row["passes_totais"] if row["passes_totais"] else 0
        chute_eff = row["chutes_no_gol"] / row["chutes_tentados"] if row["chutes_tentados"] else 0
        conv_gol = row["gols"] / row["chutes_tentados"] if row["chutes_tentados"] else 0
        drible_eff = row["dribles"] / row["dribles_tentados"] if row["dribles_tentados"] else 0

        ataque = (
            row["gols"] * 10 +
            chute_eff * 2 +
            conv_gol * 5
        )

        criacao = (
            row["assists"] * 5.5 +
            row["pre_ast"] * 3 +
            row["chances_criadas"] * 2.5
        )

        construcao = (
            passes_eff * np.log1p(row["passes_totais"]) * 4 -
            row["posse_perdida"] * 0.9 +
            row["posse_ganha"] * 0.75
        )

        defesa = (
            row["desarmes"] * 2.5 +
            row["interceptacoes"] * 3 +
            row["bloqueios"] * 2
        )

        drible = (
            drible_eff * np.log1p(row["dribles_tentados"]) * 5.5 -
            row["dribles_sofridos"] * 2
        )

        score = ataque + criacao + construcao + defesa + drible

        # penalizações
        if row["passes_totais"] < 5:
            score *= 0.8

        if passes_eff < 0.6:
            score -= 2

        return score

    def score_goleiro(self, row):
        def_eff = row["defesas"] / row["tentativas_defesa"] if row["tentativas_defesa"] else 0
        def_dif_eff = row["defesas_dificies"] / row["tentativas_defesas_dificies"] if row["tentativas_defesas_dificies"] else 0

        score = (
            row["defesas"] * 2 +
            row["defesas_dificies"] * 6 +
            def_eff * 10 +
            def_dif_eff * 6 -
            row["gols"] * 2
        )

        return score

    def score_jogo(self, row):
        if row["posicao"] == "GOL":
            return self.score_goleiro(row)
        else:
            return self.score_linha(row)


    def calcular_notas(self):
        # (resultado em cache: o df não muda enquanto o app está no ar; não altere o retorno)
        if self._notas is None:
            df_copy = self.df.copy()

            df_copy["score"] = df_copy.apply(self.score_jogo, axis=1)

            # rank percentual (0–1)
            df_copy["percentil"] = df_copy["score"].rank(pct=True)

            # transformar em nota 0–10
            df_copy["nota"] = 3 + df_copy["percentil"] * 7
            # -> varia de 3 a 10 (tipo Sofascore)

            self._notas = df_copy
        return self._notas

    def nota_jogo(self, row):
        df_notas = self.calcular_notas()

        linha = df_notas.loc[row.name]

        return round(linha["nota"], 2)

    def nota_media(self, nome):
        df_notas = self.calcular_notas()

        jogador = df_notas[df_notas["nome_jogador"] == nome]

        return jogador["nota"].mean()

    def notas_por_jogo(self, nome):
        jogador = self.get_jogador(nome).copy()

        jogador["nota"] = jogador.apply(self.nota_jogo, axis=1)

        return jogador[["edicao", "jogo_num", "id_jogo", "nota"]]

    def calcular_mvp_por_jogo(self):
        df_notas = self.calcular_notas()

        mvps = df_notas.loc[df_notas.groupby("id_jogo")["nota"].idxmax()]

        return mvps

    # =========================================================
    # CONSISTÊNCIA
    # =========================================================

    def consistencia(self, nome):
        """Desvio padrão das notas do jogador nos jogos (menor = mais regular).
        Vazio com menos de 2 jogos."""
        notas = self.calcular_notas()
        n = notas.loc[notas["nome_jogador"] == nome, "nota"]
        return n.std() if len(n) >= 2 else float("nan")
