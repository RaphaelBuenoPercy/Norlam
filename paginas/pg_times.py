"""Página times: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_times import aba_times

c = st.session_state["contexto"]
aba_times(c["B"])
