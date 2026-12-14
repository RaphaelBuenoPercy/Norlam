"""Curiosidades de jogadores ao longo do campeonato (edição ou todas as edições)."""

from .constantes import FASES_MATA


class FrivolitiesCarreiraMixin:
    """Cartões da categoria "carreira" (somas e médias de cada jogador)."""

    def _friv_fases(self, j):
        grupos = j[j["fase"] == "Grupos"].groupby("nome_jogador")["nota"].agg(["mean", "size"])
        mata = j[j["fase"].isin(FASES_MATA)].groupby("nome_jogador")["nota"].agg(["mean", "size"])
        ambos = grupos.join(mata, lsuffix="_g", rsuffix="_m", how="inner")
        if ambos.empty:
            return []
        ambos["delta"] = ambos["mean_m"] - ambos["mean_g"]
        ambos = ambos.sort_index()

        def cartao(chave, titulo, nome, linha):
            return self._cartao(
                chave, "carreira", titulo, f"{linha['delta']:+.2f}", self._nome_time(nome),
                f"Grupos {linha['mean_g']:.2f} ({int(linha['size_g'])} jogos) → "
                f"Mata-Mata {linha['mean_m']:.2f} ({int(linha['size_m'])} jogos)")

        cartoes = []
        subiu = ambos["delta"].idxmax()
        if ambos.loc[subiu, "delta"] > 0:
            cartoes.append(cartao("rei_mata_mata", "Rei do Mata-Mata (maior subida)", subiu, ambos.loc[subiu]))
        caiu = ambos["delta"].idxmin()
        if ambos.loc[caiu, "delta"] < 0:
            cartoes.append(cartao("leao_grupos", "Leão de Grupos (maior queda no mata-mata)", caiu, ambos.loc[caiu]))
        return cartoes

    def _friv_nomades(self):
        if not self.MULTI:
            return []
        times_por_jogador = {n: list(dict.fromkeys(t for _, t in h)) for n, h in self.historico_times.items()}
        mais = max((len(t) for t in times_por_jogador.values()), default=0)
        if mais < 2:
            return []
        nomes = sorted(n for n, t in times_por_jogador.items() if len(t) == mais)
        return [self._cartao(
            "nomades", "carreira", "Nômades da Liga", f"{mais} times",
            ", ".join(nomes[:3]) + (f" (+{len(nomes) - 3})" if len(nomes) > 3 else ""),
            " · ".join(f"{n}: {' → '.join(times_por_jogador[n])}" for n in nomes[:2]))]

    def _friv_totais(self, j):
        """Somas e médias de cada jogador no campeonato."""
        cartoes = []
        plural = self._plural

        # gols marcados em jogos que o time perdeu
        honra = j[j["placar_time"] < j["placar_adv"]].groupby("nome_jogador")["gols"].sum()
        lider = self._lideres(honra[honra > 0])
        if lider:
            valor, nomes = lider
            cartoes.append(self._cartao(
                "gol_de_honra", "carreira", "Gol de honra (gols em derrotas)", plural(valor, "gol", "gols"),
                self._quem_lideres(nomes), "marcados em jogos que o time perdeu"))

        por_jogador = j.groupby("nome_jogador")[["gols", "chutes_tentados"]].sum()
        jogos = j.groupby("nome_jogador").size()

        # muitos chutes e nenhum gol
        sem_gol = por_jogador[(por_jogador["gols"] == 0) & (por_jogador["chutes_tentados"] >= 5)]
        lider = self._lideres(sem_gol["chutes_tentados"])
        if lider:
            valor, nomes = lider
            cartoes.append(self._cartao(
                "sem_sorte", "carreira", "Sem sorte (chutes sem gol)", f"{int(valor)} chutes, 0 gols",
                self._quem_lideres(nomes), f"em {int(jogos[nomes[0]])} jogos"))

        # melhor aproveitamento de chutes (mínimo de 8)
        chutadores = por_jogador[por_jogador["chutes_tentados"] >= 8].assign(
            pct=lambda t: t["gols"] / t["chutes_tentados"])
        if not chutadores.empty and chutadores["pct"].max() > 0:
            melhor = chutadores.sort_values(["pct", "chutes_tentados"], ascending=[False, False]).iloc[0]
            cartoes.append(self._cartao(
                "matador_frio", "carreira", "Matador frio (melhor % gol por chute, 8+ chutes)",
                f"{melhor['pct']:.0%}", self._nome_time(melhor.name),
                f"{int(melhor['gols'])} gols em {int(melhor['chutes_tentados'])} chutes"))

        # regularidade das notas (mínimo de 3 jogos)
        notas = j.groupby("nome_jogador")["nota"].agg(["std", "mean", "size"])
        notas = notas[notas["size"] >= 3].dropna().sort_index()
        if len(notas) >= 2:
            regular, instavel = notas["std"].idxmin(), notas["std"].idxmax()
            for chave, titulo, nome in (("mr_regularidade", "Mr. Regularidade (notas mais parecidas)", regular),
                                        ("montanha_russa", "Montanha-russa (notas mais variadas)", instavel)):
                if chave == "montanha_russa" and instavel == regular:
                    continue
                linha = notas.loc[nome]
                cartoes.append(self._cartao(
                    chave, "carreira", titulo, f"±{linha['std']:.2f}", self._nome_time(nome),
                    f"nota média {linha['mean']:.2f} em {int(linha['size'])} jogos"))

        # participações em gol no mata-mata
        mata = j[j["fase"].isin(FASES_MATA)]
        if not mata.empty:
            soma = mata.groupby("nome_jogador")[["ga", "gols", "assists"]].sum()
            soma["jogos"] = mata.groupby("nome_jogador").size()
            soma = soma[soma["ga"] > 0]
            if not soma.empty:
                linha = soma.sort_values(["ga", "gols"], ascending=[False, False]).sort_index(kind="stable") \
                    .sort_values(["ga", "gols"], ascending=[False, False], kind="stable").iloc[0]
                cartoes.append(self._cartao(
                    "decisivo", "carreira", "Decide no mata-mata (participações em gols)",
                    plural(linha["ga"], "participação", "participações"), self._nome_time(linha.name),
                    f"{plural(linha['gols'], 'gol', 'gols')} + {plural(linha['assists'], 'assistência', 'assistências')} "
                    f"em {int(linha['jogos'])} jogos de mata-mata"))

        return cartoes

    def _friv_carreira(self, j):
        return self._friv_fases(j) + self._friv_nomades() + self._friv_totais(j)
