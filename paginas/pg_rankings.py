"""Página rankings: o contexto (base, edição, jogador) vem do app.py."""

import streamlit as st

from ui.aba_rankings import aba_rankings

c = st.session_state["contexto"]
aba_rankings(c["B"], c["escopo"])
