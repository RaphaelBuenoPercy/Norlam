"""Recordes (em um jogo, em uma edição e de todos os tempos) e curiosidades."""

import numpy as np
import pandas as pd

from .constantes import FASES_MATA, PORCENTAGENS, STATS_RECORDE

COLUNAS_JOGO_UNICO = ["jogador", "time", "adversario", "placar", "edicao", "rodada", "fase", "valor"]
COLUNAS_EDICAO = ["jogador", "edicao", "time", "jogos", "valor"]
COLUNAS_TODOS_TEMPOS = ["jogador", "time", "edicoes", "jogos", "valor"]


class RecordesMixin:
    """Recordes e curiosidades.

    Os recordes aceitam os mesmos filtros opcionais:
      posicoes  lista de posições (a do jogador no jogo; se faltar, a predominante dele)
      fase      "Grupos", "Mata-Mata" (inclui a final) ou None para todas
      time      time em que o jogador atuava no jogo, ou None para todos
      top_n     quantos mostrar (None = todos)
    """

    # ---------- base comum ----------

    def _linhas_recorde(self, posicoes=None, fase=None, time=None):
        """Uma linha por jogador em cada jogo, com os filtros aplicados e a coluna
        posicao_efetiva. É uma cópia: o cache de calcular_notas() não é alterado."""
        j = self.calcular_notas().copy()

        # posição do jogo; se faltar, a predominante do jogador; senão "Sem posição"
        predominante = j.groupby("nome_jogador")["posicao"].agg(
            lambda s: s.mode().iloc[0] if s.notna().any() else None)
        j["posicao_efetiva"] = j["posicao"].fillna(j["nome_jogador"].map(predominante)).fillna("Sem posição")

        if posicoes:
            j = j[j["posicao_efetiva"].isin(posicoes)]
        if fase == "Grupos":
            j = j[j["fase"] == "Grupos"]
        elif fase == "Mata-Mata":
            j = j[j["fase"].isin(FASES_MATA)]
        elif fase is not None:
            raise ValueError(f'fase deve ser "Grupos", "Mata-Mata" ou None (recebi {fase!r})')
        if time is not None:
            j = j[j["time"] == time]

        return j

    def posicoes_disponiveis(self, fase=None, time=None):
        """Posições que existem nos jogos filtrados (para montar o filtro de posição)."""
        if self.df.empty:
            return []
        return sorted(self._linhas_recorde(fase=fase, time=time)["posicao_efetiva"].unique())

    def times_disponiveis(self):
        """Times que aparecem nos jogos do escopo, em ordem alfabética."""
        return sorted(self.df["time"].dropna().unique())

    def _agregar(self, j, chaves, stat, modo):
        """Valor da estatística por grupo. Porcentagens vêm em 0–100; a nota é sempre a média."""
        if modo not in ("total", "media"):
            raise ValueError(f'modo deve ser "total" ou "media" (recebi {modo!r})')

        g = j.groupby(chaves)
        if stat in PORCENTAGENS:
            acertos, totais = PORCENTAGENS[stat]
            total = sum(g[c].sum() for c in totais)
            return g[acertos].sum() / total.replace(0, np.nan) * 100
        if stat == "nota" or modo == "media":
            return g[stat].mean()
        return g[stat].sum()

    def _validar_stat(self, stat, com_porcentagens):
        validas = STATS_RECORDE + (list(PORCENTAGENS) if com_porcentagens else [])
        if stat not in validas:
            raise ValueError(f"Estatística desconhecida: {stat!r}")

    # ---------- recordes ----------

    def recordes_jogo_unico(self, stat, posicoes=None, fase=None, time=None, top_n=10):
        """Maiores marcas em uma única partida."""
        self._validar_stat(stat, com_porcentagens=False)
        if self.df.empty:
            return pd.DataFrame(columns=COLUNAS_JOGO_UNICO)

        j = self._linhas_recorde(posicoes, fase, time)
        j = j[j[stat] > 0]
        j = j.sort_values([stat, "edicao", "jogo_num", "nome_jogador"],
                          ascending=[False, True, True, True])
        if top_n is not None:
            j = j.head(top_n)

        return pd.DataFrame({
            "jogador": j["nome_jogador"],
            "time": j["time"],
            "adversario": j["adversario"].fillna("?"),
            "placar": j["placar_time"].astype(int).astype(str) + " x " + j["placar_adv"].astype(int).astype(str),
            "edicao": j["edicao"].astype(int),
            "rodada": j["rodada"],
            "fase": j["fase"],
            "valor": j[stat],
        }).reset_index(drop=True)

    def recordes_edicao(self, stat, modo="total", min_jogos=1, posicoes=None, fase=None,
                        time=None, top_n=10):
        """Maiores marcas de um jogador em uma única edição (soma, média ou porcentagem)."""
        self._validar_stat(stat, com_porcentagens=True)
        if self.df.empty:
            return pd.DataFrame(columns=COLUNAS_EDICAO)

        j = self._linhas_recorde(posicoes, fase, time)
        chaves = ["edicao", "nome_jogador"]
        g = j.groupby(chaves)

        tabela = pd.DataFrame({
            "time": g["time"].agg(lambda s: s.mode().iloc[0]),
            "jogos": g.size(),
            "valor": self._agregar(j, chaves, stat, modo),
        }).reset_index()

        tabela = tabela[(tabela["jogos"] >= min_jogos) & (tabela["valor"] > 0)]
        tabela = tabela.sort_values(["valor", "jogos", "edicao", "nome_jogador"],
                                    ascending=[False, False, True, True])
        if top_n is not None:
            tabela = tabela.head(top_n)

        tabela["edicao"] = tabela["edicao"].astype(int)
        return tabela.rename(columns={"nome_jogador": "jogador"})[COLUNAS_EDICAO].reset_index(drop=True)

    def recordes_todos_tempos(self, stat, modo="total", min_jogos=1, posicoes=None, fase=None,
                              time=None, top_n=10):
        """Maiores marcas acumuladas no escopo carregado (carreira, quando há várias edições)."""
        self._validar_stat(stat, com_porcentagens=True)
        if self.df.empty:
            return pd.DataFrame(columns=COLUNAS_TODOS_TEMPOS)

        j = self._linhas_recorde(posicoes, fase, time)
        if j.empty:
            return pd.DataFrame(columns=COLUNAS_TODOS_TEMPOS)

        atual, historico = self.montar_mapas_de_times(j)

        tabela = pd.DataFrame({
            "jogos": j.groupby("nome_jogador").size(),
            "valor": self._agregar(j, "nome_jogador", stat, modo),
        }).reset_index()
        tabela["time"] = tabela["nome_jogador"].map(lambda n: atual[n].capitalize())
        tabela["edicoes"] = tabela["nome_jogador"].map(
            lambda n: ", ".join(f"{e}ª" for e, _ in historico[n]))

        tabela = tabela[(tabela["jogos"] >= min_jogos) & (tabela["valor"] > 0)]
        tabela = tabela.sort_values(["valor", "jogos", "nome_jogador"], ascending=[False, False, True])
        if top_n is not None:
            tabela = tabela.head(top_n)

        return tabela.rename(columns={"nome_jogador": "jogador"})[COLUNAS_TODOS_TEMPOS].reset_index(drop=True)

    # ---------- curiosidades ----------

    @staticmethod
    def _contexto_jogo(linha):
        return f"{int(linha['edicao'])}ª ed · Rodada {linha['rodada']} · {linha['fase']}"

    @staticmethod
    def _quem(linha):
        return f"{linha['nome_jogador']} · {linha['time']}"

    @staticmethod
    def _plural(n, singular, plural):
        return f"{int(n)} {singular if int(n) == 1 else plural}"

    def _jogos_unicos(self):
        """Uma linha por jogo, com os times na ordem em que foram lançados e o placar."""
        p = self.partidas_por_time().drop_duplicates("id_jogo")
        adversario = self.df.drop_duplicates("id_jogo").set_index("id_jogo")["adversario"]
        jogos = p.assign(time_b=p["id_jogo"].map(adversario).fillna("?"))
        return jogos.rename(columns={"time": "time_a", "placar_time": "gols_a", "placar_adv": "gols_b"})

    @staticmethod
    def _vencedor_primeiro(jogo):
        """(texto "Bravo x Charlie", texto "7 x 1") com o vencedor (ou o 1º time, se empate) na frente."""
        if jogo["gols_a"] >= jogo["gols_b"]:
            times, gols = (jogo["time_a"], jogo["time_b"]), (jogo["gols_a"], jogo["gols_b"])
        else:
            times, gols = (jogo["time_b"], jogo["time_a"]), (jogo["gols_b"], jogo["gols_a"])
        return f"{times[0]} x {times[1]}", f"{int(gols[0])} x {int(gols[1])}"

    def _friv_jogos(self):
        jogos = self._jogos_unicos().sort_values(["edicao", "jogo_num"])
        cartoes = []

        margem = (jogos["gols_a"] - jogos["gols_b"]).abs()
        if len(jogos) and margem.max() > 0:
            jogo = jogos.loc[margem.idxmax()]
            quem, placar = self._vencedor_primeiro(jogo)
            cartoes.append({"chave": "maior_goleada", "titulo": "Maior goleada", "valor": placar,
                            "quem": quem, "contexto": self._contexto_jogo(jogo)
                            + f" · saldo de {int(margem.max())} gols"})

        total = jogos["gols_a"] + jogos["gols_b"]
        if len(jogos) and total.max() > 0:
            jogo = jogos.loc[total.idxmax()]
            quem, placar = self._vencedor_primeiro(jogo)
            cartoes.append({"chave": "mais_gols", "titulo": "Jogo com mais gols", "valor": f"{int(total.max())} gols",
                            "quem": quem, "contexto": f"{placar} · " + self._contexto_jogo(jogo)})
        return cartoes

    def _friv_notas_extremas(self, j):
        cartoes = []

        def cartao(chave, titulo, linha):
            return {"chave": chave, "titulo": titulo, "valor": f"{linha['nota']:.2f}",
                    "quem": self._quem(linha),
                    "contexto": f"{int(linha['placar_time'])} x {int(linha['placar_adv'])} contra "
                                f"{linha['adversario'] or '?'} · " + self._contexto_jogo(linha)}

        derrotas = j[j["placar_time"] < j["placar_adv"]].sort_values(
            ["nota", "edicao", "jogo_num", "nome_jogador"], ascending=[False, True, True, True])
        if not derrotas.empty:
            cartoes.append(cartao("jogou_sozinho", "Jogou sozinho (maior nota em derrota)", derrotas.iloc[0]))

        vitorias = j[j["placar_time"] > j["placar_adv"]].sort_values(
            ["nota", "edicao", "jogo_num", "nome_jogador"], ascending=[True, True, True, True])
        if not vitorias.empty:
            cartoes.append(cartao("ganhou_no_susto", "Ganhou no susto (menor nota em vitória)", vitorias.iloc[0]))
        return cartoes

    def _friv_participacao(self, j):
        # ga maior que os gols do time é dado inconsistente: fica de fora
        base = j[(j["placar_time"] > 0) & (j["ga"] > 0) & (j["ga"] <= j["placar_time"])].copy()
        if base.empty:
            return []
        base["parte"] = base["ga"] / base["placar_time"]
        linha = base.sort_values(["parte", "ga", "edicao", "jogo_num", "nome_jogador"],
                                 ascending=[False, False, True, True, True]).iloc[0]
        return [{"chave": "carregou_piano", "titulo": "Carregou o piano",
                 "valor": f"{linha['parte']:.0%} dos gols",
                 "quem": self._quem(linha),
                 "contexto": f"{self._plural(linha['gols'], 'gol', 'gols')} + "
                             f"{self._plural(linha['assists'], 'assistência', 'assistências')} em "
                             f"{int(linha['placar_time'])} do time · " + self._contexto_jogo(linha)}]

    def _friv_sem_gol(self, j):
        cartoes = []

        chutou = j[(j["gols"] == 0) & (j["chutes_tentados"] > 0)].sort_values(
            ["chutes_tentados", "chutes_no_gol", "edicao", "jogo_num", "nome_jogador"],
            ascending=[False, False, True, True, True])
        if not chutou.empty:
            linha = chutou.iloc[0]
            cartoes.append({"chave": "pe_descalibrado", "titulo": "Pé descalibrado",
                            "valor": f"{int(linha['chutes_tentados'])} chutes, 0 gols",
                            "quem": self._quem(linha),
                            "contexto": f"{int(linha['chutes_no_gol'])} no alvo · " + self._contexto_jogo(linha)})

        serviu = j[(j["gols"] == 0) & (j["assists"] > 0)].sort_values(
            ["assists", "chances_criadas", "edicao", "jogo_num", "nome_jogador"],
            ascending=[False, False, True, True, True])
        if not serviu.empty:
            linha = serviu.iloc[0]
            cartoes.append({"chave": "garcom_raiz", "titulo": "Garçom raiz",
                            "valor": self._plural(linha["assists"], "assistência", "assistências") + ", 0 gols",
                            "quem": self._quem(linha),
                            "contexto": f"{int(linha['chances_criadas'])} chances criadas · " + self._contexto_jogo(linha)})
        return cartoes

    def _friv_paredao(self, j):
        goleiros = j[j["posicao"] == "GOL"]
        invicto = goleiros[(goleiros["placar_adv"] == 0) & (goleiros["defesas"] > 0)].sort_values(
            ["defesas", "nota", "edicao", "jogo_num", "nome_jogador"],
            ascending=[False, False, True, True, True])
        if not invicto.empty:
            linha = invicto.iloc[0]
            return [{"chave": "paredao", "titulo": "Paredão",
                     "valor": self._plural(linha["defesas"], "defesa", "defesas"),
                     "quem": self._quem(linha),
                     "contexto": "sem sofrer gol · " + self._contexto_jogo(linha)}]

        # ninguém fechou o gol com defesas: vale a maior nota de goleiro em um jogo
        if goleiros.empty:
            return []
        linha = goleiros.sort_values(["nota", "edicao", "jogo_num", "nome_jogador"],
                                     ascending=[False, True, True, True]).iloc[0]
        return [{"chave": "paredao", "titulo": "Paredão (maior nota de goleiro)",
                 "valor": f"{linha['nota']:.2f}", "quem": self._quem(linha),
                 "contexto": self._contexto_jogo(linha)}]

    def _friv_fases(self, j):
        grupos = j[j["fase"] == "Grupos"].groupby("nome_jogador")["nota"].agg(["mean", "size"])
        mata = j[j["fase"].isin(FASES_MATA)].groupby("nome_jogador")["nota"].agg(["mean", "size"])
        ambos = grupos.join(mata, lsuffix="_g", rsuffix="_m", how="inner")
        if ambos.empty:
            return []
        ambos["delta"] = ambos["mean_m"] - ambos["mean_g"]
        ambos = ambos.sort_index()

        def cartao(chave, titulo, nome, linha):
            return {"chave": chave, "titulo": titulo, "valor": f"{linha['delta']:+.2f}",
                    "quem": nome,
                    "contexto": f"Grupos {linha['mean_g']:.2f} ({int(linha['size_g'])} jogos) → "
                                f"Mata-Mata {linha['mean_m']:.2f} ({int(linha['size_m'])} jogos)"}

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
        return [{"chave": "nomades", "titulo": "Nômades da Liga", "valor": f"{mais} times",
                 "quem": ", ".join(nomes[:3]) + (f" (+{len(nomes) - 3})" if len(nomes) > 3 else ""),
                 "contexto": " · ".join(f"{n}: {' → '.join(times_por_jogador[n])}" for n in nomes[:2])}]

    def frivolities(self):
        """Curiosidades calculadas sobre os dados do escopo. Devolve uma lista de cartões
        (chave, titulo, valor, quem, contexto); o que não tiver dados suficientes não aparece."""
        if self.df.empty:
            return []

        j = self._linhas_recorde()
        return (self._friv_jogos() + self._friv_notas_extremas(j) + self._friv_participacao(j)
                + self._friv_sem_gol(j) + self._friv_paredao(j) + self._friv_fases(j)
                + self._friv_nomades())
