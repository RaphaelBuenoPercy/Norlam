"""Nota de cada jogo e de cada jogador (score → posição na calibração congelada → nota)."""

import numpy as np
import pandas as pd

from .calibracao import grupo_do_jogo, nota_por_referencia


class NotasMixin:
    """Nota de cada jogo e de cada jogador (score → percentil → nota)."""

    @staticmethod
    def _razao(a, b):
        """a / b, ou 0 onde b é 0."""
        return (a / b.where(b != 0, 1)).where(b != 0, 0.0)

    def _scores_linha(self, d):
        """Score de jogador de linha em um jogo (uma linha de d = um jogador em um jogo).
        Se mudar estes pesos, aumente VERSAO_FORMULA em calibracao.py e congele de novo."""
        razao = self._razao
        passes_eff = razao(d["passes_certos"], d["passes_totais"])
        chute_eff = razao(d["chutes_no_gol"], d["chutes_tentados"])
        conv_gol = razao(d["gols"], d["chutes_tentados"])
        drible_eff = razao(d["dribles"], d["dribles_tentados"])

        ataque = (
            d["gols"] * 10 +
            chute_eff * 2 +
            conv_gol * 5
        )

        criacao = (
            d["assists"] * 5.5 +
            d["pre_ast"] * 3 +
            d["chances_criadas"] * 2.5
        )

        construcao = (
            passes_eff * np.log1p(d["passes_totais"]) * 4 -
            d["posse_perdida"] * 0.9 +
            d["posse_ganha"] * 0.75
        )

        defesa = (
            d["desarmes"] * 2.5 +
            d["interceptacoes"] * 3 +
            d["bloqueios"] * 2
        )

        drible = (
            drible_eff * np.log1p(d["dribles_tentados"]) * 5.5 -
            d["dribles_sofridos"] * 2
        )

        score = ataque + criacao + construcao + defesa + drible

        # penalizações
        score = score.where(~(d["passes_totais"] < 5), score * 0.8)
        score = score.where(~(passes_eff < 0.6), score - 2)

        return score

    def _scores_goleiro(self, d):
        """Score de goleiro em um jogo (mesma observação de _scores_linha sobre a versão).
        Versão 2: saiu o desconto `gols * 2` (os gols que o próprio goleiro marcou)."""
        def_eff = self._razao(d["defesas"], d["tentativas_defesa"])
        def_dif_eff = self._razao(d["defesas_dificies"], d["tentativas_defesas_dificies"])

        return (
            d["defesas"] * 2 +
            d["defesas_dificies"] * 6 +
            def_eff * 10 +
            def_dif_eff * 6
        )

    def calcular_scores(self, dados=None):
        """Score de cada jogo (Series com o índice de `dados`; sem argumento, os dados do escopo)."""
        d = self.df if dados is None else dados
        return pd.Series(np.where(d["posicao"] == "GOL", self._scores_goleiro(d), self._scores_linha(d)),
                         index=d.index)

    def calcular_notas(self):
        # (resultado em cache: o df não muda enquanto o app está no ar; não altere o retorno)
        if self._notas is None:
            df_copy = self.df.copy()

            df_copy["score"] = self.calcular_scores(df_copy)
            df_copy["grupo"] = [grupo_do_jogo(p) for p in df_copy["posicao"]]

            # nota de 3 a 10: posição do score na calibração congelada da edição do jogo, no grupo
            # dele (linha ou goleiro). Os outros jogos não entram na conta (veja calibracao.py).
            df_copy["nota"] = np.nan
            for (edicao, grupo), g in df_copy.groupby(["edicao", "grupo"]):
                origem = self.calibracoes.origem(edicao)
                # sem calibração utilizável: nota provisória, calculada sobre os próprios jogos
                referencia = g["score"].to_numpy() if origem is None else self.calibracoes.referencia(origem, grupo)
                df_copy.loc[g.index, "nota"] = nota_por_referencia(g["score"].to_numpy(), referencia)

            df_copy["percentil"] = (df_copy["nota"] - 3) / 7

            self._notas = df_copy
        return self._notas

    def descricao_calibracao(self):
        """Uma linha dizendo de onde vêm as notas de cada edição do escopo."""
        cal = self.calibracoes
        if self.df.empty:
            return ""
        if not cal.edicoes:
            return "Notas provisórias: nenhuma calibração congelada (norlam/calibracao.json)."
        if not cal.valida:
            return "Notas provisórias: a calibração congelada é de outra versão da fórmula; congele de novo."
        partes = []
        for edicao in sorted(int(e) for e in self.df["edicao"].unique()):
            origem = cal.origem(edicao)
            partes.append(f"{edicao}ª ed: calibração própria" if origem == edicao
                          else f"{edicao}ª ed: calibração da {origem}ª (ainda não congelada)")
        return "Notas: " + " · ".join(partes)

    def nota_jogo(self, row):
        df_notas = self.calcular_notas()

        linha = df_notas.loc[row.name]

        return round(linha["nota"], 2)

    def nota_media(self, nome):
        df_notas = self.calcular_notas()

        jogador = df_notas[df_notas["nome_jogador"] == nome]

        return jogador["nota"].mean()

    def notas_por_jogo(self, nome):
        jogador = self.get_jogador(nome)
        notas = self.calcular_notas().loc[jogador.index, "nota"].round(2)   # igual ao arredondamento de nota_jogo

        return jogador.assign(nota=notas)[["edicao", "jogo_num", "id_jogo", "nota"]]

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
