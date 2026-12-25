"""Seleção da rodada (automática, pelas notas) e seleção da edição (votação; o admin define)."""

import json
from datetime import date

import pandas as pd

from .constantes import ORDEM_POSICOES, TAMANHO_SELECAO_EDICAO_LINHA, TAMANHO_SELECAO_RODADA_LINHA

COLUNAS_RESUMO = ["id_jogador", "nome_jogador", "time", "posicao", "grupo", "jogos", "nota", "gols", "assists"]


class SelecoesMixin:
    """Seleção da rodada: 1 goleiro + 6 de linha. Seleção da edição: 11 jogadores (1 goleiro + 10 de linha).

    Da rodada: 1 goleiro + 6 de linha, os de maior nota na rodada (calculada sozinha).
    Da edição: escolhida por votação; o admin salva (selecoes/selecao_ed<N>.json, veja
    armazenamento.py) guardando o id_jogador de cada escolhido."""

    # ---------- peças comuns ----------

    def _resumo_jogadores(self, j):
        """Uma linha por jogador (id) com time, posição, jogos, nota média, gols e assistências."""
        if j.empty:
            return pd.DataFrame(columns=COLUNAS_RESUMO)
        g = j.groupby("id_jogador")
        resumo = pd.DataFrame({
            "nome_jogador": g["nome_jogador"].first(),
            "time": g["time"].agg(lambda s: s.mode().iloc[0]),
            "posicao": g["posicao"].agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "—"),
            "grupo": g["grupo"].agg(lambda s: "goleiro" if (s == "goleiro").any() else "linha"),
            "jogos": g["id_jogo"].nunique(),
            "nota": g["nota"].mean(),
            "gols": g["gols"].sum(),
            "assists": g["assists"].sum(),
        })
        return resumo.reset_index()[COLUNAS_RESUMO]

    # ---------- seleção da rodada ----------

    def rodadas_disponiveis(self):
        """Uma linha por (edição, rodada): edicao, rodada, jogos e o rótulo para mostrar."""
        jogos = (self.df.dropna(subset=["rodada"]).drop_duplicates(["edicao", "id_jogo"])
                 .sort_values(["edicao", "jogo_num"]))
        linhas = []
        for (edicao, rodada), g in jogos.groupby(["edicao", "rodada"]):
            etapas = list(dict.fromkeys(g["etapa"]))
            nome = etapas[0] if g["fase"].iloc[0] == "Grupos" else f"Rodada {int(rodada)} · {' e '.join(etapas)}"
            prefixo = f"{int(edicao)}ª ed · " if self.MULTI else ""
            linhas.append({"edicao": int(edicao), "rodada": int(rodada), "jogos": len(g),
                           "rotulo": prefixo + nome})
        return pd.DataFrame(linhas, columns=["edicao", "rodada", "jogos", "rotulo"])

    def selecao_da_rodada(self, edicao, rodada):
        """O goleiro (1º) e os 6 jogadores de linha de maior nota na rodada. Empate: mais
        participações em gol, depois ordem alfabética."""
        notas = self.calcular_notas()
        resumo = self._resumo_jogadores(notas[(notas["edicao"] == edicao) & (notas["rodada"] == rodada)])
        if resumo.empty:
            return resumo
        r = resumo.assign(ga=resumo["gols"] + resumo["assists"]).sort_values(
            ["nota", "ga", "nome_jogador"], ascending=[False, False, True]).drop(columns="ga")
        return pd.concat([r[r["grupo"] == "goleiro"].head(1),
                          r[r["grupo"] == "linha"].head(TAMANHO_SELECAO_RODADA_LINHA)], ignore_index=True)

    # ---------- seleção da edição ----------

    def jogadores_da_edicao(self, edicao):
        """Quem jogou na edição (para escolher a seleção), em ordem alfabética."""
        notas = self.calcular_notas()
        resumo = self._resumo_jogadores(notas[notas["edicao"] == edicao])
        return resumo.sort_values("nome_jogador", key=lambda s: s.str.lower()).reset_index(drop=True)

    @staticmethod
    def chave_selecao_edicao(edicao):
        return f"selecoes/selecao_ed{int(edicao)}.json"

    def ler_selecao_edicao(self, edicao):
        """{"goleiro": id ou None, "linha": [ids], "atualizado_em": texto} ou None se não foi definida."""
        bruto = self.armazenamento.ler(self.chave_selecao_edicao(edicao))
        if bruto is None:
            return None
        try:
            dados = json.loads(bruto.decode("utf-8"))
        except ValueError:
            return None
        return {"goleiro": dados.get("goleiro"), "linha": list(dados.get("linha", [])),
                "atualizado_em": dados.get("atualizado_em")}

    def selecao_da_edicao(self, edicao):
        """A seleção salva, com os números de cada um na edição (goleiro primeiro, depois a
        linha da defesa para o ataque). None se ainda não foi definida."""
        salvo = self.ler_selecao_edicao(edicao)
        if salvo is None:
            return None
        jogadores = self.jogadores_da_edicao(edicao).set_index("id_jogador")
        ids = ([salvo["goleiro"]] if salvo["goleiro"] is not None else []) + salvo["linha"]
        sel = jogadores.loc[[i for i in ids if i in jogadores.index]].reset_index()
        if sel.empty:
            return sel
        ordem = sel["posicao"].map(lambda p: ORDEM_POSICOES.index(p) if p in ORDEM_POSICOES else len(ORDEM_POSICOES))
        return (sel.assign(_linha=(sel["grupo"] != "goleiro").astype(int), _ordem=ordem)
                .sort_values(["_linha", "_ordem", "nota"], ascending=[True, True, False])
                .drop(columns=["_linha", "_ordem"]).reset_index(drop=True))

    def salvar_selecao_edicao(self, edicao, goleiro, linha):
        """Grava a seleção da edição (ids). goleiro pode ser None. Confere se cada id jogou na
        edição e na função certa; devolve o nome do arquivo gravado."""
        edicao = int(edicao)
        jogadores = self.jogadores_da_edicao(edicao).set_index("id_jogador")
        if jogadores.empty:
            raise ValueError(f"A {edicao}ª edição não tem jogadores.")

        linha = [int(i) for i in linha]
        if len(set(linha)) != len(linha):
            raise ValueError("Há jogador repetido na seleção.")
        if len(linha) > TAMANHO_SELECAO_EDICAO_LINHA:
            raise ValueError(f"A seleção tem no máximo {TAMANHO_SELECAO_EDICAO_LINHA} jogadores de linha "
                             f"(mais o goleiro, são {TAMANHO_SELECAO_EDICAO_LINHA + 1}).")
        if goleiro is not None:
            goleiro = int(goleiro)
            if goleiro not in jogadores.index or jogadores.loc[goleiro, "grupo"] != "goleiro":
                raise ValueError("O goleiro da seleção precisa ser um goleiro da edição.")
        for i in linha:
            if i not in jogadores.index or jogadores.loc[i, "grupo"] != "linha":
                raise ValueError(f"O id {i} não é um jogador de linha da {edicao}ª edição.")

        conteudo = {"edicao": edicao, "goleiro": goleiro, "linha": linha,
                    "atualizado_em": date.today().isoformat()}
        chave = self.chave_selecao_edicao(edicao)
        self.armazenamento.escrever(chave, (json.dumps(conteudo, ensure_ascii=False, indent=1) + "\n").encode("utf-8"),
                                    f"Seleção da {edicao}ª edição")
        return chave
