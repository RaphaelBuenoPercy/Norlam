"""Lista de partidas e resumo de cada jogo (MVP, coletivo, box score)."""

import pandas as pd
import numpy as np

from .constantes import COLUNAS_COLETIVO, MIN_JOGOS_ANALISE, rotulo_etapa


class PartidasMixin:
    """Lista de partidas e resumo de cada jogo (MVP, coletivo, box score)."""

    def total_de_jogos(self):
        """Quantos jogos já foram lançados no escopo."""
        return int(self.df[["edicao", "id_jogo"]].drop_duplicates().shape[0])

    def edicao_comecando(self):
        """True enquanto há poucos jogos para rankings, recordes e gráficos dizerem alguma coisa."""
        return self.total_de_jogos() < MIN_JOGOS_ANALISE

    def label_jogo(self, row):
        # enquanto só um time do jogo estiver no csv, o adversário aparece como "?"
        adversario = row["adversario"] if pd.notna(row["adversario"]) else "?"

        prefixo = f"{int(row['edicao'])}ª ed · " if self.MULTI else ""

        return (
            f"{prefixo}{row['time']} {row['placar_time']} x {row['placar_adv']} {adversario} | "
            f"{rotulo_etapa(row['fase'], row['etapa'])}"
        )

    # =========================================================
    # PARTIDAS
    # =========================================================

    def lista_partidas(self):
        """Uma linha por jogo (sem repetir o id_jogo), com o rótulo de label_jogo."""
        u = self.df.sort_values(["edicao", "jogo_num"], kind="stable").drop_duplicates("id_jogo")
        u = u.assign(label=u.apply(self.label_jogo, axis=1))
        return u[["edicao", "id_jogo", "jogo_num", "fase", "rodada", "etapa", "label"]].reset_index(drop=True)

    def resumo_partida(self, id_jogo):
        """Tudo de um jogo: times (na ordem do rótulo), placar, MVP, números coletivos e box score."""
        j = self.calcular_notas()
        j = j[j["id_jogo"] == id_jogo].copy()
        if j.empty:
            return None

        times = list(dict.fromkeys(j["time"]))
        placar = j.groupby("time")["placar_time"].first().to_dict()

        coletivo = j.groupby("time")[COLUNAS_COLETIVO].sum().reindex(times)
        coletivo["pct_passes"] = coletivo["passes_certos"] / coletivo["passes_totais"].replace(0, np.nan) * 100
        coletivo.insert(0, "gols", [placar[t] for t in times])

        box = j[["nome_jogador", "time", "posicao", "nota", "gols", "assists", "chutes_tentados",
                 "passes_certos", "passes_totais", "desarmes", "defesas"]].copy()
        box["pct_passes"] = (box["passes_certos"] / box["passes_totais"].replace(0, np.nan) * 100)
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
