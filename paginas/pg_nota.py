"""Página Nota: o contexto (base, edição) vem do app.py."""

import streamlit as st

from ui.aba_nota import aba_nota

c = st.session_state["contexto"]
aba_nota(c["B"])
