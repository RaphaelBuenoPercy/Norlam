"""Acesso básico aos dados do escopo (jogador, colunas, adversário, times)."""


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
        global df

        self.df["adversario"] = None

        for jogo_id in self.df["id_jogo"].unique():
            jogo = self.df[self.df["id_jogo"] == jogo_id]

            times = jogo["time"].unique()

            if len(times) == 2:
                t1, t2 = times

                self.df.loc[(self.df["id_jogo"] == jogo_id) & (self.df["time"] == t1), "adversario"] = t2
                self.df.loc[(self.df["id_jogo"] == jogo_id) & (self.df["time"] == t2), "adversario"] = t1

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
        jogador = self.get_jogador(nome)
        return (jogador["posicao"] == "GOL").any()
