"""Aba Partidas: resumo de um jogo (placar, MVP, números coletivos e box score)."""

import pandas as pd
import streamlit as st

from . import links
from .componentes import avatar_html, barras_confronto, chip_time, html, tabela_vs
from .config import COR_NOTA


# =========================================================
# ABA - PARTIDAS
# =========================================================

COLETIVO_PARTIDA = [
    ("gols", "Gols", True, 0), ("chutes_tentados", "Chutes", True, 0),
    ("chutes_no_gol", "Chutes no gol", True, 0), ("boas_chances", "Boas chances", True, 0),
    ("chances_criadas", "Chances criadas", True, 0), ("passes_totais", "Passes", True, 0),
    ("pct_passes", "% de passes certos", True, "pct"), ("dribles", "Dribles certos", True, 0),
    ("desarmes", "Desarmes", True, 0), ("interceptacoes", "Interceptações", True, 0),
    ("bloqueios", "Bloqueios", True, 0), ("posse_ganha", "Posse ganha", True, 0),
    ("posse_perdida", "Posse perdida", False, 0), ("defesas", "Defesas do goleiro", True, 0),
]


def aba_partidas(B):
    partidas = B.lista_partidas()
    rotulos = dict(zip(partidas["id_jogo"], partidas["label"]))

    ids = list(partidas["id_jogo"])
    por_link = {f"{p.edicao}-{p.jogo_num}": p.id_jogo for p in partidas.itertuples()}   # "1-3" = 3º jogo da 1ª edição
    if st.session_state.get("partida") not in ids:
        st.session_state.pop("partida", None)
    links.aplicar_uma_vez("partida", "partida", ids, por_link.get)

    id_jogo = st.selectbox("Escolha a partida", ids, format_func=lambda i: rotulos[i], key="partida")
    r = B.resumo_partida(id_jogo)
    if r is not None:
        links.gravar(partida=f"{r['edicao']}-{r['jogo_num']}")

    if r is None:
        st.info("Partida sem dados.")
        return

    ta = r["times"][0]
    tb = r["times"][1] if len(r["times"]) > 1 else None
    gols_b = r["placar"][tb] if tb else "?"
    mvp = r["mvp"]
    cor = COR_NOTA[B.cor_nota(mvp["nota"])]

    # ---------- cabeçalho ----------
    html(f"""
    <div class='nl-hero'>
      <div>
        <div class='nome'>{chip_time(ta)} {r['placar'][ta]} × {gols_b} {chip_time(tb) if tb else ''}</div>
        <div class='meta'><span class='nl-chip'>{r['fase']}</span>
          <span class='nl-chip'>{r['etapa']}</span>
          <span class='nl-chip'>{r['edicao']}ª edição · jogo {r['jogo_num']}</span></div>
        <div class='selo'>⭐ MVP: {avatar_html(B, mvp['nome'], 30)} <b>{mvp['nome']}</b> {chip_time(mvp['time'])}</div>
      </div>
      <div class='nl-nota'>
        <div class='valor' style='color:{cor}'>{mvp['nota']:.2f}</div>
        <div class='rotulo'>NOTA DO MVP</div>
      </div>
    </div>
    """)

    # ---------- comparativo coletivo ----------
    st.markdown("##### ⚔️ Números coletivos")
    if tb is None:
        st.info(f"Só os dados do {ta} foram lançados para este jogo.")
    else:
        c = r["coletivo"]
        linhas = [(rot, c.loc[ta, col], c.loc[tb, col], maior, fmt)
                  for col, rot, maior, fmt in COLETIVO_PARTIDA]
        v = tabela_vs(chip_time(ta), chip_time(tb), linhas)
        st.caption(f"{ta} vence em {v[0]} números · {tb} vence em {v[1]} · empates: {v[2]}")

        st.markdown("##### 📊 Quem teve mais de cada coisa")
        barras_confronto(ta, tb, [(rot, c.loc[ta, col], c.loc[tb, col])
                                  for col, rot, _, fmt in COLETIVO_PARTIDA if fmt != "pct"])
        st.caption("Cada barra mostra a fatia de cada time no total da estatística (o número é o valor do time).")

    # ---------- box score ----------
    st.markdown("##### 📋 Box score (por nota)")
    box = r["box"]
    tabela_box = pd.DataFrame({
        "Jogador": box["nome_jogador"], "Time": box["time"],
        "Pos.": box["posicao"].fillna("—"), "Nota": box["nota"].round(2),
        "Gols": box["gols"], "Assist.": box["assists"], "Chutes": box["chutes_tentados"],
        "% Passes": box["pct_passes"].round(1), "Desarmes": box["desarmes"],
        "Defesas": [d if B.eh_goleiro(n) else None
                    for n, d in zip(box["nome_jogador"], box["defesas"])],
    })
    st.dataframe(tabela_box, hide_index=True)
