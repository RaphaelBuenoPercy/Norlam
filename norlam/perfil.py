"""Perfil visual do jogador: radar e selos."""

import pandas as pd
import numpy as np

from .constantes import (CANDIDATAS_CARTAO_GOLEIRO, CANDIDATAS_CARTAO_LINHA, FIXAS_CARTAO_GOLEIRO,
                         FIXAS_CARTAO_LINHA, MIN_JOGOS_SELO, ROTULOS_CARTAO)


class PerfilMixin:
    """Perfil visual do jogador: radar e selos."""

    def comparar(self, jogador1, jogador2):
        j1 = self.stats_total(jogador1)
        j2 = self.stats_total(jogador2)

        comp = pd.DataFrame({
            jogador1: j1,
            jogador2: j2
        })

        return comp

    def radar_dados(self, nome):
        features = self.features_por_jogador()
        stats = self.stats_por_jogo()

        df_plot = features.join(stats, how="inner")
        df_plot["jogador"] = df_plot.index

        percentil = self.percentis_indices(features)

        if nome not in percentil.index:
            return None

        return percentil.loc[nome].fillna(0).to_dict()

    def radar_comparar_plotly(self, j1, j2):
        import plotly.graph_objects as go

        d1 = self.radar_dados(j1)
        d2 = self.radar_dados(j2)

        if d1 is None or d2 is None:
            return None

        labels = [self.nome_bonito(l) for l in d1.keys()]

        v1 = list(d1.values())
        v2 = list(d2.values())

        # fecha o radar
        labels += [labels[0]]
        v1 += [v1[0]]
        v2 += [v2[0]]

        fig = go.Figure()

        # 🔵 jogador 1
        fig.add_trace(go.Scatterpolar(
            r=v1,
            theta=labels,
            fill='toself',
            name=j1,
            line=dict(color='#00C2FF', width=3),
            fillcolor='rgba(0,194,255,0.3)'
        ))

        # 🔴 jogador 2
        fig.add_trace(go.Scatterpolar(
            r=v2,
            theta=labels,
            fill='toself',
            name=j2,
            line=dict(color='#FF4D4D', width=3),
            fillcolor='rgba(255,77,77,0.25)'
        ))

        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0,100]
                )
            ),
            showlegend=True,
            template="plotly_dark",
            margin=dict(l=20, r=20, t=20, b=20),
            height=450
        )

        return fig

    def badge_jogador(self, nome):
        f = self.radar_dados(nome)

        if f is None:
            return None

        # poucos jogos: o perfil ainda não diz nada
        if len(self.get_jogador(nome)) < MIN_JOGOS_SELO:
            return "🔎 Em avaliação"

        # transforma pra 0–1
        valores = {k: v/100 for k, v in f.items()}

        ataque = valores["Ataque"]
        criacao = valores["Criação"]
        passe = valores["Passe"]
        defesa = valores["Defesa"]
        drible = valores["Drible"]

        stats = {
            "Matador🎯": ataque,
            "Maestro🧠": criacao,
            "Controlador🎮": passe,
            "Muralha🛡️": defesa,
            "Driblador⚡": drible,
        }

        vals = list(stats.values())

        media = np.mean(vals)
        desvio = np.std(vals)

        ordenado = sorted(stats.items(), key=lambda x: x[1], reverse=True)

        top_nome, top_valor = ordenado[0]
        segundo_valor = ordenado[1][1]

        # 🔥 COMPLETO (AGORA RARO DE VERDADE)
        if media > 0.8 and desvio < 0.12:
            return "🔥 Completo"

        # 💪 DOMINANTE
        if top_valor > 0.75 and (top_valor - segundo_valor) > 0.15:
            return top_nome

        # 🎭 HÍBRIDO
        return f"{top_nome.split()[0]} + {ordenado[1][0].split()[0]}"

    def destaques_cartao(self, nome, quantos=4):
        """Os números do cartão: 2 fixos (gols e assistências; defesas e defesas difíceis para goleiro)
        e as `quantos` estatísticas em que o jogador aparece melhor na liga (posição pela média por
        jogo, entre jogadores da mesma função; empate: quem mais se destaca da média). Cada item:
        rotulo, valor (total), posicao (None se zerado) e de (quantos jogadores na comparação)."""
        goleiro = bool(self.eh_goleiro(nome))
        totais = self.stats_total(nome)
        pool = [p for p in self.stats.index if self.eh_goleiro(p) == goleiro]

        def item(coluna):
            serie = self.stats.loc[pool, coluna]
            posicao, z = None, 0.0
            if nome in serie.index and serie[nome] > 0:
                posicao = int(serie.rank(method="min", ascending=False)[nome])
                desvio = serie.std()
                z = float((serie[nome] - serie.mean()) / desvio) if desvio and desvio == desvio else 0.0
            return {"coluna": coluna, "rotulo": ROTULOS_CARTAO[coluna], "valor": float(totais.get(coluna, 0)),
                    "posicao": posicao, "de": len(pool), "z": z}

        fixas = FIXAS_CARTAO_GOLEIRO if goleiro else FIXAS_CARTAO_LINHA
        candidatas = CANDIDATAS_CARTAO_GOLEIRO if goleiro else CANDIDATAS_CARTAO_LINHA
        melhores = sorted((i for i in map(item, candidatas) if i["posicao"] is not None),
                          key=lambda i: (i["posicao"], -i["z"]))[:quantos]
        return [item(c) for c in fixas] + melhores

    def dados_cartao(self, nome):
        """Tudo o que o cartão compartilhável do jogador precisa (sem layout nem imagem)."""
        jogos = self.get_jogador(nome)
        nota = self.nota_media(nome)
        goleiro = bool(self.eh_goleiro(nome))
        posicoes = jogos["posicao"].dropna()
        pct = (self.tabela_pct.loc[nome] * 100).where(lambda s: s.notna(), None).to_dict()

        return {
            "nome": nome,
            "time": self.mapa_times.get(nome, "").capitalize(),
            "posicao": posicoes.mode().iloc[0] if not posicoes.empty else "sem posição",
            "jogos": len(jogos),
            "goleiro": goleiro,
            "nota": float(nota),
            "cor_nota": self.cor_nota(nota),
            "selo": self.badge_jogador(nome) or "",
            "radar": None if goleiro else self.radar_dados(nome),
            "destaques": self.destaques_cartao(nome),
            "totais": {k: float(v) for k, v in self.stats_total(nome).items()},
            "pct": {k: (None if v is None or v != v else float(v)) for k, v in pct.items()},
            "escopo": "Todas as edições" if self.MULTI else f"{self.EDICAO}ª edição",
        }

    def badge_formatado(self, badge):
        cores = {
            "Matador🎯": "#ff4d4d",
            "Maestro🧠": "#9b59b6",
            "Controlador🎮": "#3498db",
            "Muralha🛡️": "#2ecc71",
            "Driblador⚡": "#f1c40f",
            "🔥 Completo": "#e67e22"
        }

        # 🔥 COMPLETO
        if badge == "🔥 Completo":
            return f"<span class='badge' style='color:{cores.get(badge)}'>{badge}</span>"

        # 🎭 HÍBRIDO
        if " + " in badge:
            b1, b2 = badge.split(" + ")

            cor1 = cores.get(b1, "white")
            cor2 = cores.get(b2, "white")

            return (
                f"<span style='color:{cor1}'><b>{b1}</b></span>"
                f" + "
                f"<span style='color:{cor2}'><b>{b2}</b></span>"
            )

        # 💪 NORMAL
        cor = cores.get(badge, "white")
        return f"<span style='color:{cor}'><b>{badge}</b></span>"
