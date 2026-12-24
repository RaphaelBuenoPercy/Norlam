"""Página jogador: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_jogador import aba_jogador

c = st.session_state["contexto"]
aba_jogador(c["B"], c["jogador"])
