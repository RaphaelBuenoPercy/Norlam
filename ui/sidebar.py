"""Barra lateral: escolha da edição (ou todas juntas), do time e do jogador."""

import streamlit as st

from norlam import TODAS

from .componentes import lista_jogadores, rotulo_jogador
from .dados import carregar_base


def rotulo_escopo(escopo):
    return "📚 Todas as edições juntas" if escopo == TODAS else f"🏟️ {escopo}ª edição"


def barra_lateral(disponiveis):
    """Desenha a barra lateral e devolve (escopo, base, jogador) escolhidos."""
    # mais recente primeiro; "todas juntas" só aparece com 2 ou mais edições
    opcoes_escopo = list(reversed(disponiveis))
    if len(disponiveis) > 1:
        opcoes_escopo.append(TODAS)

    with st.sidebar:
        st.markdown("## ⚽ Norlam")

        escopo = st.radio("Dados exibidos", opcoes_escopo, format_func=rotulo_escopo)

        try:
            B = carregar_base(escopo)
        except Exception as erro:
            st.error(f"Não consegui carregar os dados: {erro}")
            st.stop()

        if B.df.empty:
            st.info("A base desta edição ainda está vazia.")
            st.stop()

        jogadores_lista = lista_jogadores(B)
        times_lista = sorted({t.capitalize() for t in B.mapa_times.values()})
        n_jogos = B.df[["edicao", "jogo_num"]].drop_duplicates().shape[0]

        st.caption(f"{n_jogos} jogos · {len(jogadores_lista)} jogadores")
        st.divider()

        time_filtro = st.selectbox("Time", ["Todos"] + times_lista)

        opcoes_jogador = [
            p for p in jogadores_lista
            if time_filtro == "Todos" or B.mapa_times.get(p) == time_filtro.lower()
        ]
        jogador = st.selectbox("Jogador", opcoes_jogador,
                               format_func=lambda p: rotulo_jogador(B, p))

        st.caption("O jogador escolhido aqui aparece na aba **Jogador** "
                   "e já vem selecionado na aba **Comparar**.")

        st.divider()
        if st.button("🔄 Recarregar dados"):
            # use depois de copiar um csv novo para a pasta
            st.cache_resource.clear()
            st.cache_data.clear()
            st.rerun()

    return escopo, B, jogador
