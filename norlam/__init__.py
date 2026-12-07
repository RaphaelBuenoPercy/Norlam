"""Norlam: dados e análises do campeonato (não depende do Streamlit)."""

from .base import Base
from .leitura import PASTA_CSVS_PADRAO, TODAS, edicoes_disponiveis

__all__ = ["Base", "PASTA_CSVS_PADRAO", "TODAS", "edicoes_disponiveis"]
