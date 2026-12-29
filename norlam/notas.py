"""Nota de cada jogo e de cada jogador (score → posição na calibração congelada → nota)."""

import numpy as np
import pandas as pd

from .calibracao import grupo_do_jogo, nota_por_referencia
from .constantes import LIMITE_PASSE_RUIM, LIMITE_POUCOS_PASSES, PESOS_GOLEIRO, PESOS_LINHA, ROTULOS_SCORE


class NotasMixin:
    """Nota de cada jogo e de cada jogador (score → percentil → nota)."""

    @staticmethod
    def _razao(a, b):
        """a / b, ou 0 onde b é 0."""
        return (a / b.where(b != 0, 1)).where(b != 0, 0.0)

    def _partes_linha(self, d):
        """Os cinco pedaços do score de jogador de linha (e o aproveitamento de passes, que a penalização usa).
        Se mudar a fórmula, mexa em PESOS_LINHA (constantes.py), aumente VERSAO_FORMULA em calibracao.py e
        congele de novo."""
        p = PESOS_LINHA
        razao = self._razao
        passes_eff = razao(d["passes_certos"], d["passes_totais"])
        chute_eff = razao(d["chutes_no_gol"], d["chutes_tentados"])
        conv_gol = razao(d["gols"], d["chutes_tentados"])
        drible_eff = razao(d["dribles"], d["dribles_tentados"])

        return {
            "passes_eff": passes_eff,
            "ataque": d["gols"] * p["gol"] + chute_eff * p["chute_no_alvo"] + conv_gol * p["conversao"],
            "criacao": (d["assists"] * p["assistencia"] + d["pre_ast"] * p["pre_assistencia"]
                        + d["chances_criadas"] * p["chance_criada"]),
            "construcao": (passes_eff * np.log1p(d["passes_totais"]) * p["passe"]
                           - d["posse_perdida"] * p["posse_perdida"] + d["posse_ganha"] * p["posse_ganha"]),
            "defesa": (d["desarmes"] * p["desarme"] + d["interceptacoes"] * p["interceptacao"]
                       + d["bloqueios"] * p["bloqueio"]),
            "drible": (drible_eff * np.log1p(d["dribles_tentados"]) * p["drible"]
                       - d["dribles_sofridos"] * p["drible_sofrido"]),
        }

    def _scores_linha(self, d):
        """Score de jogador de linha em um jogo (uma linha de d = um jogador em um jogo)."""
        p = self._partes_linha(d)
        score = p["ataque"] + p["criacao"] + p["construcao"] + p["defesa"] + p["drible"]

        # penalizações
        score = score.where(~(d["passes_totais"] < LIMITE_POUCOS_PASSES), score * PESOS_LINHA["penal_poucos_passes"])
        score = score.where(~(p["passes_eff"] < LIMITE_PASSE_RUIM), score - PESOS_LINHA["penal_passe_ruim"])

        return score

    def _partes_goleiro(self, d):
        p = PESOS_GOLEIRO
        return {
            "defesas": d["defesas"] * p["defesa"],
            "dificeis": d["defesas_dificies"] * p["defesa_dificil"],
            "aproveitamento": self._razao(d["defesas"], d["tentativas_defesa"]) * p["aproveitamento"],
            "aproveitamento_dificil": (self._razao(d["defesas_dificies"], d["tentativas_defesas_dificies"])
                                       * p["aproveitamento_dificil"]),
        }

    def _scores_goleiro(self, d):
        """Score de goleiro em um jogo (mesma observação de _partes_linha sobre a versão).
        Versão 2: saiu o desconto `gols * 2` (os gols que o próprio goleiro marcou)."""
        p = self._partes_goleiro(d)
        return p["defesas"] + p["dificeis"] + p["aproveitamento"] + p["aproveitamento_dificil"]

    def decompor_scores(self, d):
        """Quanto cada pedaço da fórmula pôs no score de cada jogo de d (as colunas somam o score).
        Jogador de linha: ataque, criação, construção, defesa, drible e penalização (o que a regra dos poucos
        passes e do passe ruim tirou). Goleiro: defesas, difíceis e os dois aproveitamentos."""
        linha = self._partes_linha(d)
        partes_linha = {k: linha[k] for k in ("ataque", "criacao", "construcao", "defesa", "drible")}
        partes_linha["penalizacao"] = self._scores_linha(d) - sum(partes_linha.values())
        goleiro = self._partes_goleiro(d)

        eh_gol = d["posicao"] == "GOL"
        colunas = {}
        for k, v in partes_linha.items():
            colunas[k] = v.where(~eh_gol, 0.0)
        for k, v in goleiro.items():
            colunas[k] = v.where(eh_gol, 0.0)
        return pd.DataFrame(colunas, index=d.index)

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

    def explicar_nota(self, id_jogo, nome):
        """Por que o jogador tirou essa nota nesse jogo: os pedaços do score (somam o score), o score, a nota,
        quantos % dos jogos da referência (calibração congelada) ele superou e de qual edição é a referência.
        None se o jogador não jogou o jogo."""
        notas = self.calcular_notas()
        linha = notas[(notas["id_jogo"] == id_jogo) & (notas["nome_jogador"] == nome)]
        if linha.empty:
            return None
        r = linha.iloc[0]
        grupo = r["grupo"]
        partes = self.decompor_scores(linha).iloc[0]
        origem = self.calibracoes.origem(int(r["edicao"]))
        n_referencia = (len(self.calibracoes.referencia(origem, grupo)) if origem is not None
                        else int((notas[(notas["edicao"] == r["edicao"])]["grupo"] == grupo).sum()))
        return {
            "grupo": grupo,
            "componentes": [(rotulo, float(partes[chave])) for chave, rotulo in ROTULOS_SCORE[grupo].items()],
            "score": float(r["score"]), "nota": float(r["nota"]), "percentil": float(r["percentil"]),
            "n_referencia": n_referencia, "calibracao_edicao": origem, "edicao": int(r["edicao"]),
        }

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
