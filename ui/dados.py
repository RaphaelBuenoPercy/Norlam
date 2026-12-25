"""Carregamento (em cache) dos dados de cada escopo."""

import streamlit as st

from norlam import TODAS, Base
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


def trofeus_do_jogador(B, jogador):
    """Troféus do jogador na carreira inteira (todas as edições), qualquer que seja a edição escolhida na
    barra lateral. Sem conexão com o armazenamento, a página abre sem eles."""
    id_ = B.id_do_jogador(jogador)
    if id_ is None:
        return []
    try:
        return carregar_base(TODAS).trofeus_do_jogador(id_)
    except OSError:
        return []
