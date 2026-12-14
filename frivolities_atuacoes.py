"""Curiosidades de jogadores em um único jogo."""

import numpy as np


class FrivolitiesAtuacoesMixin:
    """Cartões da categoria "atuacoes" (uma partida de um jogador)."""

    def _friv_notas_extremas(self, j):
        cartoes = []

        def cartao(chave, titulo, linha):
            return self._cartao(
                chave, "atuacoes", titulo, f"{linha['nota']:.2f}", self._quem(linha),
                f"{int(linha['placar_time'])} x {int(linha['placar_adv'])} contra "
                f"{linha['adversario'] or '?'} · {self._contexto_jogo(linha)}")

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
        return [self._cartao(
            "carregou_piano", "atuacoes", "Carregou o piano", f"{linha['parte']:.0%} dos gols",
            self._quem(linha),
            f"{self._plural(linha['gols'], 'gol', 'gols')} + "
            f"{self._plural(linha['assists'], 'assistência', 'assistências')} nos "
            f"{int(linha['placar_time'])} gols do time · {self._contexto_jogo(linha)}")]

    def _friv_atuacoes_tabela(self, j):
        """Cartões definidos por uma tabela: (chave, título, filtro, ordem, valor, contexto).
        Para criar mais um, basta incluir uma linha em `especificacoes`."""
        j = j.assign(
            saldo_posse=j["posse_ganha"] - j["posse_perdida"],
            pct_passes_jogo=j["passes_certos"] / j["passes_totais"].replace(0, np.nan),
        )
        ctx = self._contexto_jogo
        plural = self._plural
        contra = lambda l: f"{int(l['placar_time'])} x {int(l['placar_adv'])} contra {l['adversario'] or '?'}"

        especificacoes = [
            ("pe_descalibrado", "Pé descalibrado",
             lambda d: (d["gols"] == 0) & (d["chutes_tentados"] > 0),
             [("chutes_tentados", False), ("chutes_no_gol", False)],
             lambda l: f"{int(l['chutes_tentados'])} chutes, 0 gols",
             lambda l: f"{int(l['chutes_no_gol'])} no alvo · {ctx(l)}"),
            ("garcom_raiz", "Garçom raiz",
             lambda d: (d["gols"] == 0) & (d["assists"] > 0),
             [("assists", False), ("chances_criadas", False)],
             lambda l: f"{plural(l['assists'], 'assistência', 'assistências')}, 0 gols",
             lambda l: f"{int(l['chances_criadas'])} chances criadas · {ctx(l)}"),
            ("ladrao_de_bolas", "Ladrão de bolas (maior saldo de posse)",
             lambda d: d["saldo_posse"] > 0,
             [("saldo_posse", False), ("posse_ganha", False)],
             lambda l: f"+{int(l['saldo_posse'])} no saldo de posse",
             lambda l: f"{int(l['posse_ganha'])} ganhas e {int(l['posse_perdida'])} perdidas · {ctx(l)}"),
            ("perdeu_ate_chinelo", "Perdeu até o chinelo",
             lambda d: d["posse_perdida"] > 0,
             [("posse_perdida", False), ("posse_ganha", True)],
             lambda l: f"{int(l['posse_perdida'])} posses perdidas",
             lambda l: f"{int(l['posse_ganha'])} ganhas · {ctx(l)}"),
            ("maestro", "Maestro dos passes",
             lambda d: d["passes_totais"] > 0,
             [("passes_totais", False), ("passes_certos", False)],
             lambda l: f"{int(l['passes_totais'])} passes",
             lambda l: f"{l['pct_passes_jogo']:.0%} de acerto · {ctx(l)}"),
            ("relojoeiro", "Passe de relojoeiro (melhor % de acerto, 15+ passes)",
             lambda d: d["passes_totais"] >= 15,
             [("pct_passes_jogo", False), ("passes_totais", False)],
             lambda l: f"{l['pct_passes_jogo']:.0%} de acerto",
             lambda l: f"{int(l['passes_certos'])} de {int(l['passes_totais'])} passes · {ctx(l)}"),
            ("dono_do_drible", "Dono do drible",
             lambda d: d["dribles"] > 0,
             [("dribles", False), ("dribles_tentados", True)],
             lambda l: plural(l["dribles"], "drible certo", "dribles certos"),
             lambda l: f"em {int(l['dribles_tentados'])} tentados · {ctx(l)}"),
            ("bambi", "Bambi no gelo (mais driblado)",
             lambda d: d["dribles_sofridos"] > 0,
             [("dribles_sofridos", False), ("dribles_sofridos_tentados", True)],
             lambda l: f"driblado {plural(l['dribles_sofridos'], 'vez', 'vezes')}",
             lambda l: f"em {int(l['dribles_sofridos_tentados'])} tentativas contra ele · {ctx(l)}"),
            ("sniper", "Mira de sniper (todos os chutes no alvo)",
             lambda d: (d["chutes_tentados"] >= 3) & (d["chutes_no_gol"] == d["chutes_tentados"]),
             [("chutes_tentados", False), ("gols", False)],
             lambda l: f"{int(l['chutes_tentados'])} chutes, todos no alvo",
             lambda l: f"{plural(l['gols'], 'gol', 'gols')} · {ctx(l)}"),
            ("garcom_do_garcom", "Garçom do garçom (pré-assistências)",
             lambda d: d["pre_ast"] > 0,
             [("pre_ast", False), ("assists", False)],
             lambda l: plural(l["pre_ast"], "pré-assistência", "pré-assistências"),
             lambda l: f"{plural(l['assists'], 'assistência', 'assistências')} · {ctx(l)}"),
            ("garcom_azarado", "Cria e ninguém finaliza",
             lambda d: (d["assists"] == 0) & (d["chances_criadas"] > 0),
             [("chances_criadas", False)],
             lambda l: f"{plural(l['chances_criadas'], 'chance criada', 'chances criadas')}, 0 assistências",
             lambda l: ctx(l)),
            ("dia_para_esquecer", "Dia para esquecer (menor nota)",
             lambda d: d["nota"].notna(),
             [("nota", True)],
             lambda l: f"{l['nota']:.2f}",
             lambda l: f"{contra(l)} · {ctx(l)}"),
        ]

        cartoes = []
        for chave, titulo, filtro, ordem, valor, contexto in especificacoes:
            d = j[filtro(j)]
            if d.empty:
                continue
            d = d.sort_values([c for c, _ in ordem] + ["edicao", "jogo_num", "nome_jogador"],
                              ascending=[a for _, a in ordem] + [True, True, True])
            linha = d.iloc[0]
            cartoes.append(self._cartao(chave, "atuacoes", titulo, valor(linha), self._quem(linha), contexto(linha)))
        return cartoes

    def _friv_atuacoes(self, j):
        por_chave = {c["chave"]: c for c in
                     self._friv_notas_extremas(j) + self._friv_participacao(j) + self._friv_atuacoes_tabela(j)}
        # a ordem na tela: as notas extremas e o piano primeiro, depois a tabela
        ordem = ["jogou_sozinho", "ganhou_no_susto", "carregou_piano", "pe_descalibrado", "garcom_raiz"]
        resto = [c for k, c in por_chave.items() if k not in ordem]
        return [por_chave[k] for k in ordem if k in por_chave] + resto
