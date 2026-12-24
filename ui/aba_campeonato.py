"""Aba Campeonato: tabela e resultados dos grupos, chaveamento do mata-mata e campeão."""

import streamlit as st

from .componentes import aviso_edicao_comecando, chip_time, html, jogo_html, tabela_classificacao


def _grupos(c):
    cl = c["classificacao"]
    if cl.empty:
        st.info("Ainda não há jogos da fase de grupos.")
        return
    tabela_classificacao(cl)
    st.caption("Vitória 3 pts, empate 1. Critérios: pontos, saldo e gols pró.")

    st.markdown("##### 📋 Resultados dos grupos")
    for g in c["grupos"]:
        st.markdown(f"**{g['etapa']}**")
        html("<div class='nl-jogos'>" + "".join(jogo_html(j, f"Jogo {j['jogo_num']}")
                                                for j in g["jogos"].to_dict("records")) + "</div>")


def _coluna(titulo, jogos, a_definir="a definir"):
    if jogos.empty:
        cartoes = f"<div class='nl-jogo pendente'>{a_definir}</div>"
    else:
        cartoes = "".join(jogo_html(j, f"Jogo {j['jogo_num']}") for j in jogos.to_dict("records"))
    return f"<div class='titulo'>{titulo.upper()}</div>{cartoes}"


def _mata_mata(c):
    etapas = c["mata"]
    if not etapas:
        st.info("O mata-mata ainda não começou.")
        return

    principais = [e for e in etapas if e["etapa"] != "3º lugar"]
    terceiro = next((e for e in etapas if e["etapa"] == "3º lugar"), None)

    colunas = ""
    for e in principais:
        extra = ""
        if e["etapa"] == "Final" and terceiro is not None:
            extra = "<div style='height:.6rem'></div>" + _coluna("3º lugar", terceiro["jogos"])
        colunas += f"<div class='coluna'>{_coluna(e['etapa'], e['jogos'])}{extra}</div>"
    html(f"<div class='nl-chave'>{colunas}</div>")


def aba_campeonato(B):
    edicoes = sorted(int(e) for e in B.df["edicao"].unique())
    if len(edicoes) > 1:
        edicao = st.selectbox("Edição do campeonato", edicoes, index=len(edicoes) - 1,
                              format_func=lambda e: f"{e}ª edição", key="campeonato_edicao")
    else:
        edicao = edicoes[0]

    aviso_edicao_comecando(B)
    c = B.campeonato(edicao)

    if c["campeao"]:
        html(f"""
        <div class='nl-hero nl-hero-mini'>
          <div>
            <div class='nome'>🏆 Campeão da {edicao}ª edição</div>
            <div class='meta'>{chip_time(c['campeao'])}</div>
          </div>
        </div>
        """)

    st.markdown("##### 🏁 Fase de grupos")
    _grupos(c)

    st.markdown("##### 🥇 Mata-mata")
    _mata_mata(c)
