"""Acesso básico aos dados do escopo (jogador, colunas, adversário, times)."""

import pandas as pd


class AcessoMixin:
    """Acesso básico aos dados do escopo (jogador, colunas, adversário, times)."""

    def get_jogador(self, nome):
        return self.df[self.df["nome_jogador"] == nome]

    def colunas_linha(self):
        return [
            "passes_totais", "passes_certos", "chances_criadas",
            "desarmes", "interceptacoes", "bloqueios",
            "posse_ganha", "posse_perdida",
            "chutes_tentados", "chutes_no_gol",
            "boas_chances", "boas_chances_convertidas",
            "dribles_tentados", "dribles",
            "dribles_sofridos_tentados", "dribles_sofridos",
            "gols", "assists", "pre_ast"
        ]

    def colunas_goleiro(self):
        return [
            "passes_totais", "passes_certos",
            "desarmes", "interceptacoes", "bloqueios",
            "posse_ganha", "posse_perdida",
            "tentativas_defesa", "defesas",
            "tentativas_defesas_dificies", "defesas_dificies",
            "assists", "pre_ast"
        ]

    def adicionar_adversario(self):
        """Coluna `adversario`: o outro time do jogo (None enquanto só um time foi lançado)."""
        mapa = {}
        for id_jogo, times in self.df.groupby("id_jogo")["time"].unique().items():
            if len(times) == 2:
                mapa[(id_jogo, times[0])] = times[1]
                mapa[(id_jogo, times[1])] = times[0]

        self.df["adversario"] = pd.Series(
            [mapa.get(chave) for chave in zip(self.df["id_jogo"], self.df["time"])],
            index=self.df.index, dtype=object)

    # Time de cada jogador (usado nas cores e nos rankings "do time").
    # Vem dos próprios dados: se o elenco mudar, não precisa editar nada.
    # Juntando edições, vale o time da edição mais recente do jogador.
    def montar_mapas_de_times(self, dados=None):
        dados = self.df if dados is None else dados
        atual, historico = {}, {}

        for nome, g in dados.groupby("nome_jogador"):
            por_edicao = [
                (int(e), gg["time"].mode().iloc[0])
                for e, gg in sorted(g.groupby("edicao"), key=lambda x: x[0])
            ]
            historico[nome] = por_edicao
            atual[nome] = por_edicao[-1][1].lower()

        return atual, historico

    def eh_goleiro(self, nome):
        """True se o jogador atuou como goleiro em algum jogo (consulta em um conjunto, sem varrer a tabela)."""
        if self._goleiros is None:
            self._goleiros = set(self.df.loc[self.df["posicao"] == "GOL", "nome_jogador"])
        return nome in self._goleiros
