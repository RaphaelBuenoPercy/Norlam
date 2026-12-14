"""Curiosidades (frivolities): placares, goleiros, times e o conjunto de todas elas."""

import numpy as np
import pandas as pd

from .constantes import FASES_MATA, rotulo_etapa


class FrivolitiesMixin:
    """Cada curiosidade vira um cartão {chave, categoria, titulo, valor, quem, contexto}.
    Sem dados suficientes, o cartão simplesmente não aparece.

    Categorias: jogos, atuacoes, carreira, goleiros, times. Os cartões de jogadores ficam em
    frivolities_atuacoes.py (um jogo) e frivolities_carreira.py (ao longo do campeonato)."""

    # ---------- peças comuns ----------

    @staticmethod
    def _cartao(chave, categoria, titulo, valor, quem, contexto):
        return {"chave": chave, "categoria": categoria, "titulo": titulo,
                "valor": valor, "quem": quem, "contexto": contexto}

    @staticmethod
    def _contexto_jogo(linha):
        return f"{int(linha['edicao'])}ª ed · {rotulo_etapa(linha['fase'], linha['etapa'])}"

    @staticmethod
    def _plural(n, singular, plural):
        return f"{int(n)} {singular if int(n) == 1 else plural}"

    @staticmethod
    def _quem(linha):
        return f"{linha['nome_jogador']} · {linha['time']}"

    def _nome_time(self, nome):
        return f"{nome} · {self.mapa_times[nome].capitalize()}"

    def _quem_lideres(self, nomes):
        """Um nome com o time, ou os empatados (até 3) quando há mais de um no topo."""
        if len(nomes) == 1:
            return self._nome_time(nomes[0])
        return ", ".join(nomes[:3]) + (f" (+{len(nomes) - 3})" if len(nomes) > 3 else "")

    @staticmethod
    def _lideres(serie, maior=True):
        """(valor, nomes empatados em ordem alfabética) do topo de uma série indexada por jogador."""
        serie = serie.dropna()
        if serie.empty:
            return None
        alvo = serie.max() if maior else serie.min()
        return alvo, sorted(serie.index[np.isclose(serie.values.astype(float), float(alvo))])

    def _jogos_unicos(self):
        """Uma linha por jogo, com os times na ordem em que foram lançados e o placar."""
        p = self.partidas_por_time().drop_duplicates("id_jogo")
        adversario = self.df.drop_duplicates("id_jogo").set_index("id_jogo")["adversario"]
        jogos = p.assign(time_b=p["id_jogo"].map(adversario).fillna("?"))
        return jogos.rename(columns={"time": "time_a", "placar_time": "gols_a", "placar_adv": "gols_b"})

    @staticmethod
    def _vencedor_primeiro(jogo):
        """("Bravo x Charlie", "7 x 1") com o vencedor (ou o 1º time, se empate) na frente."""
        if jogo["gols_a"] >= jogo["gols_b"]:
            times, gols = (jogo["time_a"], jogo["time_b"]), (jogo["gols_a"], jogo["gols_b"])
        else:
            times, gols = (jogo["time_b"], jogo["time_a"]), (jogo["gols_b"], jogo["gols_a"])
        return f"{times[0]} x {times[1]}", f"{int(gols[0])} x {int(gols[1])}"

    # ---------- jogos e placares ----------

    def _friv_jogos(self):
        jogos = self._jogos_unicos().sort_values(["edicao", "jogo_num"]).reset_index(drop=True)
        if jogos.empty:
            return []
        jogos["total"] = jogos["gols_a"] + jogos["gols_b"]
        jogos["margem"] = (jogos["gols_a"] - jogos["gols_b"]).abs()
        cartoes = []

        if jogos["margem"].max() > 0:
            linha = jogos.loc[jogos["margem"].idxmax()]
            quem, placar = self._vencedor_primeiro(linha)
            cartoes.append(self._cartao(
                "maior_goleada", "jogos", "Maior goleada", placar, quem,
                f"{self._contexto_jogo(linha)} · saldo de {int(linha['margem'])} gols"))

        if jogos["total"].max() > 0:
            linha = jogos.loc[jogos["total"].idxmax()]
            quem, placar = self._vencedor_primeiro(linha)
            cartoes.append(self._cartao(
                "mais_gols", "jogos", "Jogo com mais gols", f"{int(linha['total'])} gols", quem,
                f"{placar} · {self._contexto_jogo(linha)}"))

        empates = jogos[(jogos["margem"] == 0) & (jogos["total"] > 0)]
        if not empates.empty:
            linha = empates.loc[empates["total"].idxmax()]
            quem, placar = self._vencedor_primeiro(linha)
            cartoes.append(self._cartao(
                "empate_animado", "jogos", "Empate mais animado", placar, quem,
                f"{int(linha['total'])} gols · {self._contexto_jogo(linha)}"))

        if len(jogos) >= 2 and jogos["total"].min() < jogos["total"].max():
            linha = jogos.loc[jogos["total"].idxmin()]
            quem, placar = self._vencedor_primeiro(linha)
            cartoes.append(self._cartao(
                "jogo_truncado", "jogos", "Jogo mais truncado", placar, quem,
                f"só {self._plural(linha['total'], 'gol', 'gols')} · {self._contexto_jogo(linha)}"))

        apertados = jogos[jogos["margem"] == 1]
        if not apertados.empty:
            ultimo = apertados.iloc[-1]
            _, placar = self._vencedor_primeiro(ultimo)
            cartoes.append(self._cartao(
                "sufoco", "jogos", "Sufoco (decididos por 1 gol)",
                f"{len(apertados)} de {len(jogos)} jogos", "decididos por 1 gol de diferença",
                f"o último foi {placar} · {self._contexto_jogo(ultimo)}"))

        return cartoes

    # ---------- goleiros ----------

    def _friv_goleiros(self, j):
        gk = j[j["posicao"] == "GOL"]
        if gk.empty:
            return []

        cartoes = []
        desempate = ["edicao", "jogo_num", "nome_jogador"]

        invicto = gk[(gk["placar_adv"] == 0) & (gk["defesas"] > 0)]
        if not invicto.empty:
            linha = invicto.sort_values(["defesas", "nota"] + desempate,
                                        ascending=[False, False, True, True, True]).iloc[0]
            cartoes.append(self._cartao(
                "paredao", "goleiros", "Paredão", self._plural(linha["defesas"], "defesa", "defesas"),
                self._quem(linha), f"sem sofrer gol · {self._contexto_jogo(linha)}"))
        else:
            # ninguém fechou o gol com defesas: vale a maior nota de goleiro em um jogo
            linha = gk.sort_values(["nota"] + desempate, ascending=[False, True, True, True]).iloc[0]
            cartoes.append(self._cartao(
                "paredao", "goleiros", "Paredão (maior nota de goleiro)", f"{linha['nota']:.2f}",
                self._quem(linha), self._contexto_jogo(linha)))

        dificeis = gk[gk["defesas_dificies"] > 0]
        if not dificeis.empty:
            linha = dificeis.sort_values(["defesas_dificies", "defesas"] + desempate,
                                         ascending=[False, False, True, True, True]).iloc[0]
            cartoes.append(self._cartao(
                "milagre", "goleiros", "Milagre (defesas difíceis)",
                self._plural(linha["defesas_dificies"], "defesa difícil", "defesas difíceis"),
                self._quem(linha), f"{int(linha['defesas'])} defesas no jogo · {self._contexto_jogo(linha)}"))

        # aproveitamento ao longo do campeonato (com um mínimo de tentativas)
        total = gk.groupby("nome_jogador")[["defesas", "tentativas_defesa"]].sum()
        total = total[total["tentativas_defesa"] >= 10].assign(
            pct=lambda t: t["defesas"] / t["tentativas_defesa"])
        if not total.empty:
            melhor = total.sort_values(["pct", "tentativas_defesa"], ascending=[False, False]).iloc[0]
            pior = total.sort_values(["pct", "tentativas_defesa"], ascending=[True, False]).iloc[0]
            for chave, titulo, linha in (("mao_de_deus", "Mão de Deus (melhor % de defesas)", melhor),
                                         ("peneira", "Peneira (pior % de defesas)", pior)):
                if chave == "peneira" and (len(total) < 2 or pior["pct"] >= melhor["pct"]):
                    continue
                cartoes.append(self._cartao(
                    chave, "goleiros", titulo, f"{linha['pct']:.1%}", self._nome_time(linha.name),
                    f"{int(linha['defesas'])} defesas em {int(linha['tentativas_defesa'])} tentativas"))

        return cartoes

    # ---------- times ----------

    def _friv_times(self, j):
        cartoes = []
        soma = " (edições somadas)" if self.MULTI else ""

        sc = self.stats_coletivas()
        sc = sc[sc["jogos"] >= 3].reset_index(drop=True)
        if len(sc) >= 2:
            linha = sc.loc[sc["gols_sofridos"].idxmin()]
            cartoes.append(self._cartao(
                "defesa_de_ferro", "times", "Defesa de ferro", f"{linha['gols_sofridos']:.1f} gols sofridos por jogo",
                linha["time"], f"{int(linha['jogos'])} jogos{soma}"))
            linha = sc.loc[sc["gols"].idxmax()]
            cartoes.append(self._cartao(
                "ataque_de_fogo", "times", "Ataque de fogo", f"{linha['gols']:.1f} gols por jogo",
                linha["time"], f"{int(linha['jogos'])} jogos{soma}"))

        # um time em um jogo
        tg = j.groupby(["edicao", "id_jogo", "time"]).agg(
            jogo_num=("jogo_num", "first"), fase=("fase", "first"), rodada=("rodada", "first"), etapa=("etapa", "first"),
            chutes=("chutes_tentados", "sum"), gols=("placar_time", "first"),
            sofridos=("placar_adv", "first"), adversario=("adversario", "first"),
        ).reset_index().sort_values(["edicao", "jogo_num", "time"]).reset_index(drop=True)
        tg["adversario"] = tg["adversario"].fillna("?")

        sem_vencer = tg[tg["gols"] <= tg["sofridos"]]
        if not sem_vencer.empty and sem_vencer["chutes"].max() > 0:
            linha = sem_vencer.loc[sem_vencer["chutes"].idxmax()]
            resultado = "empatou" if linha["gols"] == linha["sofridos"] else "perdeu"
            cartoes.append(self._cartao(
                "chutou_e_nada", "times", "Chutou, chutou e nada", f"{int(linha['chutes'])} chutes",
                linha["time"], f"{resultado} {int(linha['gols'])} x {int(linha['sofridos'])} contra "
                               f"{linha['adversario']} · {self._contexto_jogo(linha)}"))

        venceu = tg[(tg["gols"] > tg["sofridos"]) & (tg["chutes"] > 0)]
        if not venceu.empty:
            linha = venceu.loc[venceu["chutes"].idxmin()]
            cartoes.append(self._cartao(
                "contra_ataque", "times", "Matou no contra-ataque",
                self._plural(linha["chutes"], "chute", "chutes"), linha["time"],
                f"venceu {int(linha['gols'])} x {int(linha['sofridos'])} contra "
                f"{linha['adversario']} · {self._contexto_jogo(linha)}"))

        return cartoes

    # ---------- todas ----------

    def frivolities(self):
        """Curiosidades calculadas sobre os dados do escopo: lista de cartões
        (chave, categoria, titulo, valor, quem, contexto)."""
        if self.df.empty:
            return []

        j = self._linhas_recorde()
        return (self._friv_jogos() + self._friv_atuacoes(j) + self._friv_carreira(j)
                + self._friv_goleiros(j) + self._friv_times(j))
