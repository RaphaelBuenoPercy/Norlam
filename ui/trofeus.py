"""Troféus dos jogadores e Hall da Fama.

Prêmios de uma edição (só depois que ela termina, ou seja, com a final jogada):
  campeão         quem jogou pelo time campeão na edição
  craque          maior nota média entre jogadores de linha (mínimo MIN_JOGOS_TROFEU jogos)
  melhor goleiro  maior nota média entre goleiros (mesmo mínimo)
  artilheiro      mais gols (empate: todos os empatados)
  garçom          mais assistências (empate: todos)
Definidos pelo admin (veja salvar_selecao_edicao e salvar_hall_da_fama):
  seleção da edição e Hall da Fama (só TAMANHO_HALL_POR_EDICAO jogadores por edição).

Tudo é guardado e consultado pelo id_jogador. Para a carreira inteira use uma base com todas as
edições (Base("todas")); em uma base de uma edição só aparecem os troféus dela.
"""

import json
import re
from datetime import date

import numpy as np
import pandas as pd

from .constantes import MIN_JOGOS_TROFEU, TAMANHO_HALL_POR_EDICAO, TROFEUS


def sem_sufixo_goleiro(nome):
    """"Fernando (GOL)" -> "Fernando" (o sufixo só separa as estatísticas de goleiro e de linha)."""
    return re.sub(r"\s*\(GOL\)$", "", nome)


def _lideres(serie):
    """Ids empatados no topo da série (indexada por id); vazio se o topo é zero."""
    serie = serie.dropna()
    if serie.empty or serie.max() <= 0:
        return []
    return sorted(int(i) for i in serie.index[np.isclose(serie.to_numpy(dtype=float), float(serie.max()))])


class TrofeusMixin:

    # ---------- prêmios calculados dos números ----------

    def _edicoes(self):
        return sorted(int(e) for e in self.df["edicao"].unique())

    def premios_por_edicao(self):
        """Uma entrada por edição encerrada: {"edicao", "campeao" (time), "premios": {chave: [ids]}}."""
        if self._premios is not None:
            return self._premios

        notas = self.calcular_notas()
        premios = []
        for edicao in self._edicoes():
            campeao = self.campeonato(edicao)["campeao"]
            if campeao is None:
                continue
            j = notas[notas["edicao"] == edicao]
            resumo = self._resumo_jogadores(j).set_index("id_jogador")
            elegiveis = resumo[resumo["jogos"] >= MIN_JOGOS_TROFEU]

            premios.append({"edicao": edicao, "campeao": campeao, "premios": {
                "campeao": sorted(int(i) for i in j.loc[j["time"] == campeao, "id_jogador"].unique()),
                "craque": _lideres(elegiveis.loc[elegiveis["grupo"] == "linha", "nota"]),
                "melhor_goleiro": _lideres(elegiveis.loc[elegiveis["grupo"] == "goleiro", "nota"]),
                "artilheiro": _lideres(resumo["gols"]),
                "garcom": _lideres(resumo["assists"]),
            }})
        self._premios = premios
        return premios

    def edicao_encerrada(self, edicao):
        return any(p["edicao"] == int(edicao) for p in self.premios_por_edicao())

    # ---------- Hall da Fama (definido pelo admin) ----------

    @staticmethod
    def chave_hall_da_fama(edicao):
        return f"hall/hall_ed{int(edicao)}.json"

    def ler_hall_da_fama(self, edicao):
        """Ids dos jogadores do Hall da Fama da edição, ou None se ainda não foi definido."""
        bruto = self.armazenamento.ler(self.chave_hall_da_fama(edicao))
        if bruto is None:
            return None
        try:
            return [int(i) for i in json.loads(bruto.decode("utf-8")).get("jogadores", [])]
        except (ValueError, TypeError):
            return None

    def salvar_hall_da_fama(self, edicao, ids):
        """Grava os (no máximo TAMANHO_HALL_POR_EDICAO) jogadores do Hall da Fama da edição."""
        edicao, ids = int(edicao), [int(i) for i in ids]
        if len(set(ids)) != len(ids):
            raise ValueError("Há jogador repetido no Hall da Fama.")
        if len(ids) > TAMANHO_HALL_POR_EDICAO:
            raise ValueError(f"Só entram {TAMANHO_HALL_POR_EDICAO} jogadores no Hall da Fama por edição.")
        jogadores = self.jogadores_da_edicao(edicao).set_index("id_jogador")
        for i in ids:
            if i not in jogadores.index:
                raise ValueError(f"O id {i} não jogou na {edicao}ª edição.")

        chave = self.chave_hall_da_fama(edicao)
        conteudo = {"edicao": edicao, "jogadores": ids, "atualizado_em": date.today().isoformat()}
        self.armazenamento.escrever(chave, (json.dumps(conteudo, ensure_ascii=False, indent=1) + "\n").encode("utf-8"),
                                    f"Hall da Fama da {edicao}ª edição")
        return chave

    def hall_da_fama(self):
        """Quem está no Hall da Fama: uma linha por jogador e edição (números dele na edição)."""
        linhas = []
        for edicao in self._edicoes():
            ids = self.ler_hall_da_fama(edicao) or []
            jogadores = self.jogadores_da_edicao(edicao).set_index("id_jogador")
            for i in ids:
                if i in jogadores.index:
                    linhas.append({"edicao": edicao, "id_jogador": i, **jogadores.loc[i].to_dict()})
        colunas = ["edicao", "id_jogador", "nome_jogador", "time", "posicao", "grupo", "jogos", "nota", "gols", "assists"]
        return pd.DataFrame(linhas, columns=colunas)

    def sugestao_hall_da_fama(self, edicao):
        """Pelos números: craque e artilheiro da edição (se ela terminou). Só ajuda o admin a escolher."""
        for p in self.premios_por_edicao():
            if p["edicao"] == int(edicao):
                return {"craque": p["premios"]["craque"], "artilheiro": p["premios"]["artilheiro"]}
        return {"craque": [], "artilheiro": []}

    # ---------- troféus de cada jogador ----------

    def todos_os_trofeus(self):
        """{id_jogador: [troféus]} em ordem de importância e edição. Troféu = {"chave", "titulo",
        "emoji", "edicao"}. Seleção e hall são lidos do armazenamento a cada chamada."""
        achados = {}

        def dar(chave, edicao, ids):
            titulo, emoji, ordem = TROFEUS[chave]
            for i in ids:
                achados.setdefault(int(i), []).append(
                    {"chave": chave, "titulo": titulo, "emoji": emoji, "edicao": int(edicao), "_ordem": ordem})

        for p in self.premios_por_edicao():
            for chave, ids in p["premios"].items():
                dar(chave, p["edicao"], ids)

        for edicao in self._edicoes():
            selecao = self.ler_selecao_edicao(edicao)
            if selecao:
                dar("selecao_edicao", edicao, ([selecao["goleiro"]] if selecao["goleiro"] is not None else []) + selecao["linha"])
            dar("hall_da_fama", edicao, self.ler_hall_da_fama(edicao) or [])

        for lista in achados.values():
            lista.sort(key=lambda t: (t["_ordem"], t["edicao"]))
            for t in lista:
                del t["_ordem"]
        return achados

    def trofeus_do_jogador(self, id_jogador):
        return self.todos_os_trofeus().get(int(id_jogador), [])

    def quadro_de_premios(self):
        """Tabela dos prêmios das edições encerradas: edicao, campeao (time) e o nome de quem ganhou cada um."""
        nomes = self.df.drop_duplicates("id_jogador").set_index("id_jogador")["nome_jogador"].map(sem_sufixo_goleiro)
        linhas = []
        for p in self.premios_por_edicao():
            linha = {"edicao": p["edicao"], "campeao": p["campeao"]}
            for chave in ("craque", "artilheiro", "garcom", "melhor_goleiro"):
                linha[chave] = ", ".join(nomes[i] for i in p["premios"][chave])
            linhas.append(linha)
        return pd.DataFrame(linhas, columns=["edicao", "campeao", "craque", "artilheiro", "garcom", "melhor_goleiro"])
