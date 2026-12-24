"""Página partidas: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_partidas import aba_partidas

c = st.session_state["contexto"]
aba_partidas(c["B"])
