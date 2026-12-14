"""Totais, médias, porcentagens e índices (features) dos jogadores."""

import pandas as pd
import numpy as np

from .constantes import PARTICIPACOES, PORCENTAGENS


class EstatisticasMixin:
    """Totais, médias, porcentagens e índices (features) dos jogadores."""

    def stats_total(self, nome):
        jogador = self.get_jogador(nome)

        cols = self.colunas_goleiro() if self.eh_goleiro(nome) else self.colunas_linha() + PARTICIPACOES

        return jogador[cols].sum()

    def medias(self, nome):
        jogador = self.get_jogador(nome)

        cols = self.colunas_goleiro() if self.eh_goleiro(nome) else self.colunas_linha() + PARTICIPACOES

        return jogador[cols].mean()

    def normalizar_liga(self, features):
        norm = (features - features.min()) / (features.max() - features.min())
        norm = norm.fillna(0)

        return norm * 100

    def features_por_jogador(self, dados=None):
        # "dados" permite calcular sobre um recorte (ex.: só mata-mata); sem ele, usa tudo
        dados = self.df if dados is None else dados

        grouped = dados.groupby("nome_jogador").mean(numeric_only=True)

        features = pd.DataFrame(index=grouped.index)

        # 🔴 ATAQUE (qualidade)
        tent = grouped["chutes_tentados"]
        succ = grouped["chutes_no_gol"]

        media_liga = dados["chutes_no_gol"].sum() / dados["chutes_tentados"].sum()
        features["Ataque"] = (
        grouped["gols"] * 3 +
        (succ + 10 * media_liga) / (tent + 15) +
        (grouped["boas_chances_convertidas"] / grouped["boas_chances"].replace(0,1)) * 5
        )

        # 🟡 CRIAÇÃO
        features["Criação"] = (
        grouped["assists"] * 5 +
        grouped["pre_ast"] * 3 +
        grouped["chances_criadas"] * 2
        )

        # 🔵 PASSE (eficiência pura)
        tent = grouped["passes_totais"]
        succ = grouped["passes_certos"]

        media_liga = dados["passes_certos"].sum() / dados["passes_totais"].sum()

        features["Passe"] = (succ + 30 * media_liga) / (tent + 45)

        # 🟢 DEFESA (equilíbrio)
        features["Defesa"] = (
        grouped["desarmes"] +
        grouped["interceptacoes"] +
        grouped["bloqueios"]
        )

        # suavização (regressão à média)
        tent = grouped["dribles_tentados"]
        succ = grouped["dribles"]

        media_liga = (dados["dribles"].sum() / dados["dribles_tentados"].sum())

        features["Drible"] = (
        (succ + 40 * media_liga) / (tent + 65)
        )

        return features

    def percentis_indices(self, features):
        """Percentil (0–100) de cada índice, comparando goleiros só com goleiros e jogadores de
        linha só com jogadores de linha. Empates ficam na posição mais baixa (quem tem zero não
        ganha percentil por empatar com outros zeros)."""
        goleiro = pd.Series([self.eh_goleiro(n) for n in features.index], index=features.index)
        return (features.groupby(goleiro).rank(pct=True, method="min") * 100).clip(0, 100)

    def historico_jogos(self, nome):
        jogador = self.get_jogador(nome)

        cols = [
            "id_jogo", "rodada", "fase", "time",
            "gols", "assists", "chutes_tentados", "chutes_no_gol"
        ]

        return jogador[cols].sort_values("id_jogo")

    def percentil(self, stat):
        grouped = self.df.groupby("nome_jogador")[stat].sum()
        return grouped.rank(pct=True)

    def eficiencia_avancada(self, nome):
        j = self.get_jogador(nome).sum(numeric_only=True)

        metrics = {}

        metrics["Porcentagem de passes certos"] = j["passes_certos"] / j["passes_totais"] if j["passes_totais"] else 0
        metrics["Porcentagem de chutes certos"] = j["chutes_no_gol"] / j["chutes_tentados"] if j["chutes_tentados"] else 0
        metrics["Conversão de gols por finalização"] = j["gols"] / j["chutes_tentados"] if j["chutes_tentados"] else 0
        metrics["Sucesso dos dribles"] = j["dribles"] / j["dribles_tentados"] if j["dribles_tentados"] else 0
        metrics["Eficiência defensiva"] = (
        (j["dribles_sofridos_tentados"] / (j["dribles_sofridos_tentados"] + j["dribles_sofridos"] + 1)) +
        (j["posse_ganha"] / (j["posse_ganha"] + j["posse_perdida"] + 1))
        ) / 2

        return metrics

    def stats_goleiro_avancado(self, nome):
        j = self.get_jogador(nome).sum(numeric_only=True)

        stats = {}

        # % defesas
        stats["pct_defesas"] = (
            j["defesas"] / j["tentativas_defesa"]
            if j["tentativas_defesa"] else 0
        )

        # % defesas difíceis
        stats["pct_defesas_dificeis"] = (
            j["defesas_dificies"] / j["tentativas_defesas_dificies"]
            if j["tentativas_defesas_dificies"] else 0
        )

        # eficiência geral (mistura)
        stats["eficiencia_goleiro"] = (
            stats["pct_defesas"] * 0.7 +
            stats["pct_defesas_dificeis"] * 0.3
        )

        return stats

    def tabela_porcentagens(self, dados=None):
        """Devolve duas tabelas (uma linha por jogador): as porcentagens (0 a 1,
        vazio quando não houve tentativa) e o número de tentativas de cada uma."""
        dados = self.df if dados is None else dados
        soma = dados.groupby("nome_jogador").sum(numeric_only=True)

        pct, tentativas = {}, {}
        for chave, (acertos, totais) in PORCENTAGENS.items():
            total = sum(soma[c] for c in totais)
            tentativas[chave] = total
            pct[chave] = soma[acertos] / total.replace(0, np.nan)

        return pd.DataFrame(pct), pd.DataFrame(tentativas)

    def stats_por_jogo(self, dados=None):
        dados = self.df if dados is None else dados
        grouped = dados.groupby("nome_jogador").mean(numeric_only=True)

        # "edicao" e "jogo_num" são identificação, não estatística
        return grouped.drop(columns=["edicao", "jogo_num"], errors="ignore")
