"""Página Fotos (só para o admin): usa sempre a base com todas as edições."""

from norlam import TODAS
from ui.aba_fotos import aba_fotos
from ui.dados import carregar_base

aba_fotos(carregar_base(TODAS))
