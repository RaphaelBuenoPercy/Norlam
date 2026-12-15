"""Confronto entre dois times: jogos entre eles, campanha e números coletivos."""

import numpy as np
import pandas as pd

from .constantes import COLUNAS_COLETIVO, rotulo_etapa

COLUNAS_JOGOS = ["edicao", "jogo_num", "etapa", "gols_a", "gols_b", "resultado"]


class ConfrontosMixin:
    """Tudo o que os dois times fizeram nos jogos em que se enfrentaram (no escopo carregado)."""

    def confronto_times(self, time_a, time_b):
        """Devolve {"jogos": DataFrame, "resumo": dict, "coletivo": DataFrame}; resumo e coletivo
        são None se os times nunca se enfrentaram (ou se são o mesmo time)."""
        vazio = {"jogos": pd.DataFrame(columns=COLUNAS_JOGOS), "resumo": None, "coletivo": None}
        if time_a == time_b:
            return vazio

        d = self.df
        do_a = d[(d["time"] == time_a) & (d["adversario"] == time_b)]
        if do_a.empty:
            return vazio

        jogos = (do_a.drop_duplicates("id_jogo")
                 [["edicao", "id_jogo", "jogo_num", "fase", "etapa", "placar_time", "placar_adv"]]
                 .rename(columns={"placar_time": "gols_a", "placar_adv": "gols_b"})
                 .sort_values(["edicao", "jogo_num"]).reset_index(drop=True))
        jogos["resultado"] = np.where(jogos["gols_a"] > jogos["gols_b"], time_a,
                                      np.where(jogos["gols_a"] < jogos["gols_b"], time_b, "Empate"))
        jogos["etapa"] = [rotulo_etapa(f, e) for f, e in zip(jogos["fase"], jogos["etapa"])]

        resumo = {
            "jogos": len(jogos),
            "vitorias_a": int((jogos["resultado"] == time_a).sum()),
            "empates": int((jogos["resultado"] == "Empate").sum()),
            "vitorias_b": int((jogos["resultado"] == time_b).sum()),
            "gols_a": int(jogos["gols_a"].sum()),
            "gols_b": int(jogos["gols_b"].sum()),
        }

        nesses_jogos = d[d["id_jogo"].isin(jogos["id_jogo"])]
        coletivo = nesses_jogos.groupby("time")[COLUNAS_COLETIVO].sum().reindex([time_a, time_b])
        coletivo.insert(0, "gols", [resumo["gols_a"], resumo["gols_b"]])

        return {"jogos": jogos[COLUNAS_JOGOS], "resumo": resumo, "coletivo": coletivo}
