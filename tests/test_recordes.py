"""Testes do mínimo de tentativas nos recordes de porcentagem (pytest tests/test_recordes.py)."""

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base

pytestmark = pytest.mark.skipif(not (RAIZ / "csvs" / "1" / "dados.csv").exists(), reason="sem csvs/1/dados.csv")


@pytest.fixture(scope="module")
def B():
    return Base(1)


@pytest.mark.parametrize("metodo", ["recordes_edicao", "recordes_todos_tempos"])
def test_minimo_de_tentativas_filtra_e_mostra_as_tentativas(B, metodo):
    f = getattr(B, metodo)
    sem = f("pct_dribles", min_tentativas=0, top_n=None)
    com = f("pct_dribles", min_tentativas=8, top_n=None)
    assert "tentativas" in com.columns
    assert len(com) < len(sem)                       # quem tentou pouco saiu
    assert (com["tentativas"] >= 8).all()
    assert (sem["tentativas"] < 8).any()             # e havia gente com poucas tentativas no topo possível


def test_so_porcentagem_tem_coluna_de_tentativas(B):
    assert "tentativas" not in B.recordes_edicao("gols").columns
    assert "tentativas" not in B.recordes_todos_tempos("gols", min_tentativas=5).columns


def test_o_primeiro_com_minimo_tem_tentativas_suficientes(B):
    r = B.recordes_edicao("pct_dribles", min_tentativas=10)
    assert r.empty or r["tentativas"].iloc[0] >= 10
