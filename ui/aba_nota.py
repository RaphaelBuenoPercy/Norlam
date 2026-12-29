"""Página Nota: como a nota é calculada, de onde vem a referência e se ela acompanha o que acontece em campo."""

import pandas as pd
import plotly.express as px
import streamlit as st

from norlam.constantes import (LIMITE_PASSE_RUIM, LIMITE_POUCOS_PASSES, PESOS_GOLEIRO, PESOS_LINHA)

from .componentes import estilo_grafico

ICONES = {"ok": "✅", "info": "🟡", "atencao": "⚠️"}


def _tabela_de_pesos():
    p, g = PESOS_LINHA, PESOS_GOLEIRO
    linhas = [
        ("Linha", "Ataque", f"gols ×{p['gol']:g} · % de chutes no gol ×{p['chute_no_alvo']:g} · % de gols por chute ×{p['conversao']:g}"),
        ("Linha", "Criação", f"assistências ×{p['assistencia']:g} · pré-assistências ×{p['pre_assistencia']:g} · chances criadas ×{p['chance_criada']:g}"),
        ("Linha", "Construção", f"% de passes certos × log(1 + passes) ×{p['passe']:g} · posse ganha ×{p['posse_ganha']:g} · posse perdida −{p['posse_perdida']:g}"),
        ("Linha", "Defesa", f"desarmes ×{p['desarme']:g} · interceptações ×{p['interceptacao']:g} · bloqueios ×{p['bloqueio']:g}"),
        ("Linha", "Drible", f"% de dribles certos × log(1 + tentados) ×{p['drible']:g} · dribles sofridos −{p['drible_sofrido']:g}"),
        ("Linha", "Penalização", f"menos de {LIMITE_POUCOS_PASSES} passes: score ×{p['penal_poucos_passes']:g} · passes certos abaixo de "
                                 f"{LIMITE_PASSE_RUIM:.0%}: −{p['penal_passe_ruim']:g}"),
        ("Goleiro", "Defesas", f"defesas ×{g['defesa']:g} · defesas difíceis ×{g['defesa_dificil']:g}"),
        ("Goleiro", "Aproveitamento", f"% de defesas ×{g['aproveitamento']:g} · % de defesas difíceis ×{g['aproveitamento_dificil']:g}"),
    ]
    return pd.DataFrame(linhas, columns=["Função", "Pedaço", "O que conta (peso)"])


def _calibracao(B):
    cal = B.calibracoes
    st.markdown("##### 📌 De onde vem a referência")
    st.caption(B.descricao_calibracao() or "Sem jogos.")
    if cal.edicoes:
        st.dataframe(pd.DataFrame([
            {"Edição": f"{e}ª", "Congelada em": dados.get("criada_em", "?"),
             "Jogos de linha": len(dados["linha"]), "Jogos de goleiro": len(dados["goleiro"])}
            for e, dados in sorted(cal.edicoes.items())]), hide_index=True)
        st.caption(f"Versão da fórmula: {cal.versao}. A referência é uma lista de scores de jogos já terminados, salva "
                   "em `norlam/calibracao.json`: lançar, corrigir ou apagar outro jogo nunca muda uma nota.")


def _auditoria(B):
    st.markdown("##### 🧪 A nota acompanha o que acontece em campo?")
    a = B.auditoria_da_nota()
    if not a["jogos"]:
        st.info("Ainda não há jogos com os dois times lançados para auditar.")
        return

    for v in a["veredictos"]:
        st.markdown(f"{ICONES[v['nivel']]} **{v['titulo']}** — {v['texto']}")
    st.caption(f"Medido em {a['jogos']} jogo(s) {'da edição escolhida' if not B.MULTI else 'de todas as edições'}. "
               "Isto só mede: nada é ajustado sozinho.")

    r = a["por_resultado"].assign(nota_media=lambda t: t["nota_media"].round(2))
    st.markdown("**Nota média por resultado do time**")
    st.dataframe(r.rename(columns={"grupo": "Função", "resultado": "Resultado", "nota_media": "Nota média",
                                   "atuacoes": "Atuações"}), hide_index=True)

    st.markdown("**Distribuição das notas**")
    notas = B.calcular_notas().assign(Função=lambda t: t["grupo"].map({"linha": "Linha", "goleiro": "Goleiro"}))
    fig = px.histogram(notas, x="nota", color="Função", nbins=14, barmode="overlay", opacity=0.75)
    fig.update_xaxes(title="nota")
    fig.update_yaxes(title="atuações")
    st.plotly_chart(estilo_grafico(fig, 300))


def aba_nota(B):
    st.markdown("##### 🔍 Como a nota funciona")
    st.markdown(
        "1. Cada atuação vira um **score** (pontos somados por gols, passes, desarmes, defesas... com os pesos abaixo). "
        "Jogador de linha e goleiro têm fórmulas diferentes.\n"
        "2. O score vira **nota** pela posição dele numa **referência congelada** de jogos já terminados (separada para "
        "linha e goleiro): o jogo no meio da referência vale **6,5** e a nota fica entre **3 e 10**.\n"
        "3. Em cada jogo do jogador, a seção **Por que essa nota?** mostra quanto cada pedaço pôs no score.")

    st.markdown("##### ⚖️ Pesos do score")
    st.dataframe(_tabela_de_pesos(), hide_index=True)
    st.caption("A fórmula **não desconta gol sofrido**: a nota do goleiro mede o que ele defendeu.")

    _calibracao(B)
    _auditoria(B)
