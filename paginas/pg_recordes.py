"""Página recordes: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_recordes import aba_recordes

c = st.session_state["contexto"]
aba_recordes(c["B"])
