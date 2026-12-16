"""Visão do campeonato: tabela e resultados da fase de grupos, chaveamento do mata-mata e campeão."""

import numpy as np
import pandas as pd

# etapas do mata-mata em ordem de colunas no chaveamento (o 3º lugar fica junto da final)
ORDEM_ETAPAS = ["Oitavas de final", "Quartas de final", "Semifinal", "Mata-Mata", "Final"]
TERCEIRO_LUGAR = "3º lugar"

COLUNAS_JOGO = ["edicao", "id_jogo", "jogo_num", "etapa", "time_a", "time_b", "gols_a", "gols_b", "vencedor"]


class CampeonatoMixin:
    """Uma edição vista como campeonato: grupos (tabela + resultados) e mata-mata (chaveamento)."""

    def _jogos_da_edicao(self, edicao):
        jogos = self._jogos_unicos()
        jogos = jogos[(jogos["edicao"] == edicao) & (jogos["time_b"] != "?")].sort_values("jogo_num")
        jogos = jogos.assign(vencedor=np.where(jogos["gols_a"] > jogos["gols_b"], jogos["time_a"],
                                               np.where(jogos["gols_a"] < jogos["gols_b"], jogos["time_b"], "")))
        return jogos

    def campeonato(self, edicao):
        """{"classificacao": DataFrame da fase de grupos,
            "grupos": [{"rodada", "etapa", "jogos"}],
            "mata": [{"etapa", "jogos"}] na ordem do chaveamento (3º lugar por último; etapa
                    que ainda não foi jogada vem com jogos vazio),
            "campeao": nome do time ou None}"""
        edicao = int(edicao)
        jogos = self._jogos_da_edicao(edicao)
        grupos_df = jogos[jogos["fase"] == "Grupos"]
        mata_df = jogos[jogos["fase"] != "Grupos"]

        grupos = [{"rodada": int(r), "etapa": g["etapa"].iloc[0], "jogos": g[COLUNAS_JOGO]}
                  for r, g in grupos_df.groupby("rodada")]

        etapas = {e: g for e, g in mata_df.groupby("etapa")}
        ordem = [e for e in ORDEM_ETAPAS if e in etapas] + [e for e in etapas if e not in ORDEM_ETAPAS + [TERCEIRO_LUGAR]]
        # com as semifinais jogadas, mostra a final e o 3º lugar mesmo que ainda não tenham sido
        if "Semifinal" in etapas:
            for faltando in ("Final", TERCEIRO_LUGAR):
                if faltando not in etapas:
                    etapas[faltando] = mata_df.iloc[0:0]
            if "Final" not in ordem:
                ordem.append("Final")
        if TERCEIRO_LUGAR in etapas:
            ordem.append(TERCEIRO_LUGAR)
        mata = [{"etapa": e, "jogos": etapas[e][COLUNAS_JOGO] if len(etapas[e]) else pd.DataFrame(columns=COLUNAS_JOGO)}
                for e in ordem]

        final = etapas.get("Final")
        campeao = None
        if final is not None and len(final) and final["vencedor"].iloc[-1]:
            campeao = final["vencedor"].iloc[-1]

        return {"classificacao": self.classificacao("grupos", edicao), "grupos": grupos,
                "mata": mata, "campeao": campeao}
