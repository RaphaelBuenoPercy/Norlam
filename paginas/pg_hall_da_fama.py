"""Página Hall da Fama: usa sempre a base com todas as edições."""

from norlam import TODAS
from ui.aba_hall import aba_hall
from ui.dados import carregar_base

aba_hall(carregar_base(TODAS))
