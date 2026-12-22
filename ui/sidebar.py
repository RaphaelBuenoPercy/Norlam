"""Barra lateral: escolha da edição (ou todas juntas), do time e do jogador."""

import pandas as pd
import streamlit as st

from norlam import TODAS

from .admin import eh_admin, painel_admin
from .componentes import lista_jogadores, rotulo_jogador
from .dados import carregar_base


def rotulo_escopo(escopo):
    return "📚 Todas as edições juntas" if escopo == TODAS else f"🏟️ {escopo}ª edição"


def painel_qualidade(B):
    """Resultado da validação dos csv: erros (valores impossíveis) e avisos (podem ser legítimos)."""
    p = B.problemas
    if p.empty:
        st.caption("✅ Dados sem inconsistências")
        return

    erros = int((p["nivel"] == "erro").sum())
    with st.expander(f"⚠️ Qualidade dos dados: {erros} erro(s), {len(p) - erros} aviso(s)"):
        tabela = p.assign(nivel=p["nivel"].map({"erro": "🔴 erro", "aviso": "🟡 aviso"})).rename(columns={
            "nivel": "Nível", "edicao": "Ed.", "id_jogo": "Jogo", "time": "Time",
            "jogador": "Jogador", "mensagem": "Problema"})
        for coluna in ("Ed.", "Jogo"):   # números inteiros ou vazios (o Streamlit não aceita misturar com texto)
            tabela[coluna] = pd.to_numeric(tabela[coluna]).astype("Int64").astype(str).replace("<NA>", "")
        st.dataframe(tabela.fillna(""), hide_index=True)
        st.caption("Corrija no csv (ou nos scripts em R) e clique em Recarregar dados. "
                   "Os avisos podem ser legítimos (ex.: gol contra).")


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
        if eh_admin():   # os erros de lançamento são para quem lança, não para o público
            painel_qualidade(B)
        st.caption(B.descricao_calibracao())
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

        painel_admin()

    return escopo, B, jogador
