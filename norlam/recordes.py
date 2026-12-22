"""Recordes: maiores marcas em um jogo, em uma edição e de todos os tempos."""

import numpy as np
import pandas as pd

from .constantes import FASES_MATA, PORCENTAGENS, STATS_RECORDE, rotulo_etapa

COLUNAS_JOGO_UNICO = ["jogador", "time", "adversario", "placar", "edicao", "etapa", "valor"]
COLUNAS_EDICAO = ["jogador", "edicao", "time", "jogos", "valor"]
COLUNAS_TODOS_TEMPOS = ["jogador", "time", "edicoes", "jogos", "valor"]


class RecordesMixin:
    """Recordes (as curiosidades ficam em frivolities*.py).

    Aceitam os mesmos filtros opcionais:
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
        j["posicao_efetiva"] = self._posicao_efetiva_por_linha()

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

    def _posicao_efetiva_por_linha(self):
        """Posição do jogo; se faltar, a predominante do jogador; senão "Sem posição" (calculada uma vez)."""
        if self._posicao_efetiva is None:
            j = self.calcular_notas()
            predominante = j.groupby("nome_jogador")["posicao"].agg(
                lambda s: s.mode().iloc[0] if s.notna().any() else None)
            self._posicao_efetiva = (j["posicao"].fillna(j["nome_jogador"].map(predominante))
                                     .fillna("Sem posição"))
        return self._posicao_efetiva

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

    def _tentativas(self, j, chaves, stat):
        """Tentativas por grupo (o total que a porcentagem divide: ex. dribles tentados para
        % de dribles). None se a estatística não é uma porcentagem."""
        if stat not in PORCENTAGENS:
            return None
        g = j.groupby(chaves)
        return sum(g[c].sum() for c in PORCENTAGENS[stat][1])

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
            "etapa": [rotulo_etapa(f, e) for f, e in zip(j["fase"], j["etapa"])],
            "valor": j[stat],
        }).reset_index(drop=True)

    def recordes_edicao(self, stat, modo="total", min_jogos=1, posicoes=None, fase=None,
                        time=None, top_n=10, min_tentativas=0):
        """Maiores marcas de um jogador em uma única edição (soma, média ou porcentagem).
        Nas porcentagens, min_tentativas descarta quem tentou pouco (1 de 1 não é 100% de recorde);
        o resultado ganha a coluna `tentativas`."""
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
        })
        tentativas = self._tentativas(j, chaves, stat)
        if tentativas is not None:
            tabela["tentativas"] = tentativas
        tabela = tabela.reset_index()

        tabela = tabela[(tabela["jogos"] >= min_jogos) & (tabela["valor"] > 0)]
        if tentativas is not None:
            tabela = tabela[tabela["tentativas"] >= min_tentativas]
        tabela = tabela.sort_values(["valor", "jogos", "edicao", "nome_jogador"],
                                    ascending=[False, False, True, True])
        if top_n is not None:
            tabela = tabela.head(top_n)

        tabela["edicao"] = tabela["edicao"].astype(int)
        colunas = COLUNAS_EDICAO + (["tentativas"] if tentativas is not None else [])
        return tabela.rename(columns={"nome_jogador": "jogador"})[colunas].reset_index(drop=True)

    def recordes_todos_tempos(self, stat, modo="total", min_jogos=1, posicoes=None, fase=None,
                              time=None, top_n=10, min_tentativas=0):
        """Maiores marcas acumuladas no escopo carregado (carreira, quando há várias edições).
        Nas porcentagens, min_tentativas descarta quem tentou pouco e o resultado ganha `tentativas`."""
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
        })
        tentativas = self._tentativas(j, "nome_jogador", stat)
        if tentativas is not None:
            tabela["tentativas"] = tentativas
        tabela = tabela.reset_index()
        tabela["time"] = tabela["nome_jogador"].map(lambda n: atual[n].capitalize())
        tabela["edicoes"] = tabela["nome_jogador"].map(
            lambda n: ", ".join(f"{e}ª" for e, _ in historico[n]))

        tabela = tabela[(tabela["jogos"] >= min_jogos) & (tabela["valor"] > 0)]
        if tentativas is not None:
            tabela = tabela[tabela["tentativas"] >= min_tentativas]
        tabela = tabela.sort_values(["valor", "jogos", "nome_jogador"], ascending=[False, False, True])
        if top_n is not None:
            tabela = tabela.head(top_n)

        colunas = COLUNAS_TODOS_TEMPOS + (["tentativas"] if tentativas is not None else [])
        return tabela.rename(columns={"nome_jogador": "jogador"})[colunas].reset_index(drop=True)
