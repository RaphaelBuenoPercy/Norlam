"""Carregamento (em cache) dos dados de cada escopo."""

import streamlit as st

from norlam import Base
from norlam.armazenamento import CHAVES_DE_CONFIGURACAO, armazenamento_do_ambiente


def _segredos():
    """GITHUB_REPO, GITHUB_TOKEN e GITHUB_BRANCH_DADOS dos Secrets do Streamlit (se existirem)."""
    try:
        return {chave: st.secrets.get(chave) for chave in CHAVES_DE_CONFIGURACAO}
    except Exception:   # sem secrets.toml o Streamlit levanta erro ao consultar
        return {}


@st.cache_resource(show_spinner="Carregando dados...")
def carregar_base(escopo):
    """Carrega os dados do escopo (1, 2... ou TODAS). Cada escopo tem a sua própria
    base, então trocar de edição não mexe nos dados das outras."""
    return Base(escopo, armazenamento=armazenamento_do_ambiente(_segredos()))
