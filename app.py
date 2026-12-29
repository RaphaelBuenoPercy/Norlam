"""Norlam - estatísticas do campeonato. Ponto de entrada: streamlit run app.py

Cada página é um arquivo em paginas/ (uma por assunto); o Streamlit roda só a página aberta, e cada
uma tem endereço próprio (/jogador, /times, /campeonato...). A barra lateral e o contexto
(edição, base e jogador escolhidos) ficam aqui e são passados às páginas pelo session_state.
"""

import streamlit as st

from norlam import edicoes_disponiveis
from ui.admin import eh_admin
from ui.estilo import CSS
from ui.sidebar import barra_lateral

# set_page_config precisa ser o primeiro comando do Streamlit
st.set_page_config(page_title="Norlam - Estatísticas", page_icon="⚽", layout="wide")

st.markdown(CSS, unsafe_allow_html=True)

disponiveis = edicoes_disponiveis()

if not disponiveis:
    st.title("📊 Estatísticas do Campeonato")
    st.info("Nenhum csv de edição com jogos foi encontrado na pasta do app. "
            "Exporte os dados pelo Utilitarios.R e copie para cá.")
    st.stop()

# ---------- barra lateral: edição e escolha do jogador ----------
escopo, B, jogador = barra_lateral(disponiveis)
st.session_state["contexto"] = {"escopo": escopo, "B": B, "jogador": jogador, "disponiveis": disponiveis}

# ---------- cabeçalho (igual em todas as páginas) ----------
st.title("📊 Estatísticas do Campeonato")

if B.MULTI:
    eds = ", ".join(f"{e}ª" for e in disponiveis)
    st.caption(f"📚 Todas as edições juntas ({eds}). Os totais somam as edições e a nota de "
               "cada jogo usa a calibração congelada da edição dele. "
               "Quem mudou de time mostra o time mais recente.")
else:
    st.caption(f"🏟️ {B.EDICAO}ª edição")

# ---------- páginas ----------
PAGINAS = [
    st.Page("paginas/pg_jogador.py", title="Jogador", icon="👤", url_path="jogador", default=True),
    st.Page("paginas/pg_comparar.py", title="Comparar", icon="⚔️", url_path="comparar"),
    st.Page("paginas/pg_times.py", title="Times", icon="🏟️", url_path="times"),
    st.Page("paginas/pg_campeonato.py", title="Campeonato", icon="🏁", url_path="campeonato"),
    st.Page("paginas/pg_partidas.py", title="Partidas", icon="📋", url_path="partidas"),
    st.Page("paginas/pg_rankings.py", title="Rankings", icon="🏆", url_path="rankings"),
    st.Page("paginas/pg_recordes.py", title="Recordes", icon="🏅", url_path="recordes"),
    st.Page("paginas/pg_hall_da_fama.py", title="Hall da Fama", icon="🏛️", url_path="hall-da-fama"),
    st.Page("paginas/pg_nota.py", title="Nota", icon="🔍", url_path="nota"),
    st.Page("paginas/pg_graficos_xy.py", title="Gráficos XY", icon="📈", url_path="graficos-xy"),
]

if eh_admin():   # a página de fotos só existe para o admin
    PAGINAS.append(st.Page("paginas/pg_fotos.py", title="Fotos", icon="📸", url_path="fotos"))

st.navigation(PAGINAS, position="top").run()
