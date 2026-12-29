"""Auditoria da nota: ela acompanha o que aconteceu em campo?

Não mexe em nada: só mede. Cada medida vira um veredicto em português (ok / info / atencao) para a
página "Nota". Com poucos jogos os números são indício, não conclusão (o aviso de amostra diz isso).
"""

import numpy as np

MIN_JOGOS_CONFIAVEL = 8
RESULTADOS = ["Vitória", "Empate", "Derrota"]


def _pearson(x, y):
    """Correlação de Pearson, ou None se não dá para calcular (poucos pontos ou valores todos iguais)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


class AuditoriaMixin:

    def _jogadores_com_resultado(self):
        """Uma linha por jogador em cada jogo com os dois times lançados, com resultado e saldo do time."""
        n = self.calcular_notas()
        n = n[n["adversario"].notna()]
        saldo = n["placar_time"] - n["placar_adv"]
        resultado = np.where(saldo > 0, "Vitória", np.where(saldo < 0, "Derrota", "Empate"))
        return n.assign(saldo=saldo, resultado=resultado)

    def auditoria_da_nota(self):
        """{"jogos", "por_resultado", "mvp", "corr_saldo", "goleiro", "gols", "distribuicao", "veredictos"}."""
        n = self._jogadores_com_resultado()
        n_jogos = int(n["id_jogo"].nunique())
        linha, goleiros = n[n["grupo"] == "linha"], n[n["grupo"] == "goleiro"]

        # 1) nota média por resultado do time
        por_resultado = (n.groupby(["grupo", "resultado"])["nota"].agg(["mean", "size"])
                         .rename(columns={"mean": "nota_media", "size": "atuacoes"}).reset_index())

        # 2) o melhor da partida é do time vencedor?
        decididos = n[n["saldo"] != 0]
        mvp_do_vencedor = total_decididos = 0
        if not decididos.empty:
            melhores = decididos.loc[decididos.groupby("id_jogo")["nota"].idxmax()]
            total_decididos = len(melhores)
            mvp_do_vencedor = int((melhores["saldo"] > 0).sum())
        mvp = {"jogos": total_decididos, "do_vencedor": mvp_do_vencedor,
               "pct": mvp_do_vencedor / total_decididos if total_decididos else None}

        # 3) a nota média do time (jogadores de linha) acompanha o saldo de gols?
        por_time = linha.groupby(["id_jogo", "time"]).agg(nota=("nota", "mean"), saldo=("saldo", "first"))
        corr_saldo = {"n": len(por_time), "r": _pearson(por_time["nota"], por_time["saldo"])}

        # 4) goleiros: nota x gols sofridos (a fórmula não desconta gol sofrido)
        goleiro = {"n": len(goleiros), "r_gols_sofridos": _pearson(goleiros["nota"], goleiros["placar_adv"]),
                   "r_defesas": _pearson(goleiros["nota"], goleiros["defesas"])}

        # 5) quem fez gol / assistência tem nota maior?
        def media(base, coluna, positivo):
            f = base[base[coluna] > 0]["nota"] if positivo else base[base[coluna] == 0]["nota"]
            return float(f.mean()) if len(f) else None
        gols = {"com_gol": media(linha, "gols", True), "sem_gol": media(linha, "gols", False),
                "com_assist": media(linha, "assists", True), "sem_assist": media(linha, "assists", False)}

        # 6) distribuição das notas
        distribuicao = n.groupby("grupo")["nota"].describe(percentiles=[.1, .5, .9]).rename(
            columns={"count": "atuacoes", "10%": "p10", "50%": "mediana", "90%": "p90"})[
            ["atuacoes", "min", "p10", "mediana", "p90", "max"]].reset_index()

        resultado = {"jogos": n_jogos, "por_resultado": por_resultado, "mvp": mvp, "corr_saldo": corr_saldo,
                     "goleiro": goleiro, "gols": gols, "distribuicao": distribuicao}
        resultado["veredictos"] = self._veredictos(resultado)
        return resultado

    @staticmethod
    def _veredictos(a):
        v = []

        def add(nivel, titulo, texto):
            v.append({"nivel": nivel, "titulo": titulo, "texto": texto})

        if a["jogos"] < MIN_JOGOS_CONFIAVEL:
            add("info", "Poucos jogos", f"Só {a['jogos']} jogo(s) com os dois times lançados: leia os números abaixo "
                "como indício, não como conclusão.")

        m = a["mvp"]
        if m["pct"] is not None:
            nivel = "ok" if m["pct"] >= 0.65 else "atencao" if m["pct"] < 0.5 else "info"
            add(nivel, "O melhor da partida é do time vencedor?",
                f"Em {m['do_vencedor']} de {m['jogos']} jogos decididos ({m['pct']:.0%}).")

        c = a["corr_saldo"]
        if c["r"] is not None:
            nivel = "ok" if c["r"] >= 0.4 else "atencao" if c["r"] < 0.2 else "info"
            add(nivel, "A nota do time acompanha o saldo de gols?",
                f"Correlação de {c['r']:+.2f} entre a nota média dos jogadores de linha e o saldo do time "
                f"({c['n']} atuações de time; 1 = acompanha totalmente, 0 = nada a ver).")

        r = a["por_resultado"]
        linha = r[r["grupo"] == "linha"].set_index("resultado")["nota_media"]
        if {"Vitória", "Derrota"} <= set(linha.index):
            nivel = "ok" if linha["Vitória"] > linha["Derrota"] + 0.3 else "atencao"
            partes = ", ".join(f"{k.lower()}s {linha[k]:.2f}" if k != "Empate" else f"empates {linha[k]:.2f}"
                               for k in RESULTADOS if k in linha.index)
            add(nivel, "Nota dos jogadores de linha por resultado",
                f"Nota média nas {partes}.".replace("nas vitórias", "nas vitórias"))

        g = a["gols"]
        if g["com_gol"] is not None and g["sem_gol"] is not None:
            nivel = "ok" if g["com_gol"] > g["sem_gol"] + 0.5 else "atencao"
            add(nivel, "Quem faz gol tem nota maior?",
                f"Nota média {g['com_gol']:.2f} com gol contra {g['sem_gol']:.2f} sem gol"
                + (f"; com assistência {g['com_assist']:.2f} contra {g['sem_assist']:.2f} sem."
                   if g["com_assist"] is not None and g["sem_assist"] is not None else "."))

        gk = a["goleiro"]
        if gk["r_gols_sofridos"] is not None and gk["n"] >= 5:
            rr = gk["r_gols_sofridos"]
            if rr >= 0.3:
                add("atencao", "Goleiros: gols sofridos x nota",
                    f"Correlação de {rr:+.2f} ({gk['n']} jogos de goleiro): quem sofre mais gols tende a ter nota "
                    "maior, porque a nota premia defesas e quem leva mais chutes defende mais. A fórmula não "
                    "desconta gol sofrido (decisão do projeto); a nota do goleiro mede o que ele defendeu.")
            elif rr <= -0.3:
                add("ok", "Goleiros: gols sofridos x nota",
                    f"Correlação de {rr:+.2f} ({gk['n']} jogos de goleiro): quem sofre menos gols tende a ter nota maior.")
            else:
                add("info", "Goleiros: gols sofridos x nota",
                    f"Correlação de {rr:+.2f} ({gk['n']} jogos de goleiro): sem relação clara entre gols sofridos e nota.")
        return v
