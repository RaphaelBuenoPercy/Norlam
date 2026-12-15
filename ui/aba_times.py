"""Aba Times: classificação, médias coletivas e elenco."""

import pandas as pd
import streamlit as st

from .componentes import barras_confronto, chip_time, grid_cards, html


# =========================================================
# ABA - TIMES
# =========================================================

def _confronto(B):
    """Confronto direto: jogos entre dois times, campanha e participação em cada estatística."""
    st.markdown("##### ⚔️ Confronto entre times")
    times = B.times_disponiveis()
    if len(times) < 2:
        st.info("São precisos pelo menos dois times para o confronto.")
        return

    c1, c2 = st.columns(2)
    ta = c1.selectbox("Time A", times, key="confronto_time_a")
    tb = c2.selectbox("Time B", times, index=1, key="confronto_time_b")

    if ta == tb:
        st.info("Escolha dois times diferentes.")
        return

    r = B.confronto_times(ta, tb)
    if r["resumo"] is None:
        st.info(f"{ta} e {tb} ainda não se enfrentaram.")
        return

    s = r["resumo"]
    html(f"""
    <div class='nl-hero nl-hero-mini'>
      <div>
        <div class='nome'>{chip_time(ta)} × {chip_time(tb)}</div>
        <div class='meta'><span class='nl-chip'>{s['jogos']} jogo(s)</span></div>
        <div class='selo'>{ta}: <b>{s['vitorias_a']}V</b> · {s['empates']}E · {s['vitorias_b']}D
          &nbsp;|&nbsp; {tb}: <b>{s['vitorias_b']}V</b></div>
      </div>
      <div class='nl-nota'>
        <div class='valor'>{s['gols_a']} x {s['gols_b']}</div>
        <div class='rotulo'>GOLS</div>
      </div>
    </div>
    """)

    j = r["jogos"]
    st.dataframe(pd.DataFrame({
        "Ed.": j["edicao"].map(lambda e: f"{int(e)}ª"), "Etapa": j["etapa"],
        "Placar": [f"{ta} {int(a)} x {int(b)} {tb}" for a, b in zip(j["gols_a"], j["gols_b"])],
        "Resultado": j["resultado"].map(lambda x: "Empate" if x == "Empate" else f"Vitória do {x}"),
    }), hide_index=True)

    c = r["coletivo"]
    barras_confronto(ta, tb, [(B.nome_bonito(col), c.loc[ta, col], c.loc[tb, col]) for col in c.columns])
    st.caption("Soma de todos os jogos entre os dois times"
               + (" (todas as edições)." if B.MULTI else ".")
               + " A barra mostra a fatia de cada time; o número é o total do time.")


def aba_times(B):
    # ---------- classificação ----------
    st.markdown("##### 🏁 Classificação")
    modo = st.radio("Jogos considerados", ["Todos os jogos", "Só fase de grupos"], horizontal=True)
    cl = B.classificacao("grupos" if modo == "Só fase de grupos" else None)

    if cl.empty:
        st.info("Ainda não há jogos para a classificação.")
        return

    linhas = ""
    for pos, r in enumerate(cl.itertuples(), start=1):
        classe = "lider" if pos == 1 else ""
        linhas += (
            f"<tr class='{classe}'><td>{pos}</td><td class='esq'>{chip_time(r.time)}</td>"
            f"<td>{r.J}</td><td>{r.V}</td><td>{r.E}</td><td>{r.D}</td>"
            f"<td>{r.GP}</td><td>{r.GC}</td><td>{r.SG:+d}</td><td><b>{r.Pts}</b></td></tr>"
        )
    cab = "".join(f"<th{' class=esq' if t == 'TIME' else ''}>{t}</th>"
                  for t in ["#", "TIME", "J", "V", "E", "D", "GP", "GC", "SG", "PTS"])
    html(f"<table class='nl-tab'><tr>{cab}</tr>{linhas}</table>")
    st.caption("Vitória 3 pts, empate 1. Critérios: pontos, saldo e gols pró."
               + (" Somando todas as edições." if B.MULTI else ""))

    # ---------- comparativo coletivo ----------
    st.markdown("##### 📊 Média por jogo")
    sc = B.stats_coletivas().set_index("time").loc[list(cl["time"])].reset_index()
    colunas = [("gols", "Gols", True, 2), ("gols_sofridos", "Gols sofridos", False, 2),
               ("chutes", "Chutes", True, 1), ("chutes_gol", "Chutes no gol", True, 1),
               ("passes", "Passes", True, 1), ("pct_passes", "% Passes", True, 1),
               ("desarmes", "Desarmes", True, 1), ("posse_ganha", "Posse ganha", True, 1)]
    melhor = {c: (sc[c].max() if maior else sc[c].min()) for c, _, maior, _ in colunas}

    corpo = ""
    for r in sc.to_dict("records"):
        celulas = ""
        for c, _, _, casas in colunas:
            cls = "venc" if r[c] == melhor[c] else ""
            celulas += f"<td class='{cls}'>{r[c]:.{casas}f}</td>"
        corpo += f"<tr><td class='esq'>{chip_time(r['time'])}</td><td>{int(r['jogos'])}</td>{celulas}</tr>"
    cab = "<th class=esq>TIME</th><th>JOGOS</th>" + "".join(f"<th>{t.upper()}</th>" for _, t, _, _ in colunas)
    html(f"<table class='nl-tab'><tr>{cab}</tr>{corpo}</table>")
    st.caption("Soma dos jogadores do time em cada jogo (gols vêm do placar). "
               "Em verde, o melhor time em cada coluna.")

    # ---------- elenco e líderes ----------
    st.divider()
    time = st.selectbox("Time", list(cl["time"]))
    st.markdown(f"##### 👥 Elenco {chip_time(time)}", unsafe_allow_html=True)

    lid = B.lideres_time(time)

    def cartao_lider(rotulo, lider, legenda):
        if lider is None:
            return {"rotulo": rotulo, "valor": "—", "sub": ""}
        return {"rotulo": rotulo, "valor": lider[0], "sub": legenda(lider[1])}

    grid_cards([
        cartao_lider("⚽ Artilheiro", lid["artilheiro"], lambda v: f"{int(v)} gols"),
        cartao_lider("🎯 Garçom", lid["garcom"], lambda v: f"{int(v)} assistências"),
        cartao_lider("⭐ Melhor nota", lid["melhor_nota"], lambda v: f"nota média {v:.2f}"),
    ])

    el = B.elenco_time(time)
    tabela_el = pd.DataFrame({
        "Jogador": el["nome_jogador"], "Pos.": el["posicao"],
        **({"Edições": el["edicoes"]} if B.MULTI else {}),
        "Jogos": el["jogos"], "Nota média": el["nota"].round(2),
        "Gols": el["gols"], "Assist.": el["assists"], "G+A": el["ga"],
    })
    st.dataframe(tabela_el, hide_index=True)
    if B.MULTI:
        st.caption("Números só dos jogos pelo time escolhido.")

    st.divider()
    _confronto(B)
