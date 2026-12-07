"""Carregamento (em cache) dos dados de cada escopo."""

import streamlit as st

from norlam import Base


@st.cache_resource(show_spinner="Carregando dados...")
def carregar_base(escopo):
    """Carrega os dados do escopo (1, 2... ou TODAS). Cada escopo tem a sua própria
    base, então trocar de edição não mexe nos dados das outras."""
    return Base(escopo)
