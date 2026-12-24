"""Página comparar: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_comparar import aba_comparar

c = st.session_state["contexto"]
aba_comparar(c["B"], c["jogador"])
