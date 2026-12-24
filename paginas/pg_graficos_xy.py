"""Página graficos xy: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_xy import aba_xy

c = st.session_state["contexto"]
aba_xy(c["B"], c["escopo"], c["disponiveis"])
