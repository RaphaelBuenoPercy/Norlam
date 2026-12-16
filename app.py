"""Norlam - estatísticas do campeonato. Ponto de entrada: streamlit run app.py"""

import streamlit as st

from norlam import edicoes_disponiveis
from ui.aba_campeonato import aba_campeonato
from ui.aba_comparar import aba_comparar
from ui.aba_jogador import aba_jogador
from ui.aba_partidas import aba_partidas
from ui.aba_rankings import aba_rankings
from ui.aba_recordes import aba_recordes
from ui.aba_times import aba_times
from ui.aba_xy import aba_xy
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

# ---------- conteúdo ----------
st.title("📊 Estatísticas do Campeonato")

if B.MULTI:
    eds = ", ".join(f"{e}ª" for e in disponiveis)
    st.caption(f"📚 Todas as edições juntas ({eds}). Os totais somam as edições e a nota de "
               "cada jogo usa a calibração congelada da edição dele. "
               "Quem mudou de time mostra o time mais recente.")
else:
    st.caption(f"🏟️ {B.EDICAO}ª edição")

(tab_jogador, tab_comparar, tab_times, tab_campeonato, tab_partidas,
 tab_rankings, tab_recordes, tab_xy) = st.tabs(
    ["👤 Jogador", "⚔️ Comparar", "🏟️ Times", "🏁 Campeonato", "📋 Partidas", "🏆 Rankings",
     "🏅 Recordes", "📈 Gráficos XY"]
)

with tab_jogador:
    aba_jogador(B, jogador)

with tab_comparar:
    aba_comparar(B, jogador)

with tab_times:
    aba_times(B)

with tab_campeonato:
    aba_campeonato(B)

with tab_partidas:
    aba_partidas(B)

with tab_rankings:
    aba_rankings(B, escopo)

with tab_recordes:
    aba_recordes(B)

with tab_xy:
    aba_xy(B, escopo, disponiveis)
