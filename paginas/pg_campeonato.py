"""Página campeonato: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_campeonato import aba_campeonato

c = st.session_state["contexto"]
aba_campeonato(c["B"])
