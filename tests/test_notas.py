"""Testes da nota: calibração congelada, sem dependência entre jogos (pytest tests/test_notas.py)."""

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base
from norlam.calibracao import Calibracoes, nota_por_referencia

CSV_ED1 = RAIZ / "csvs" / "1" / "dados.csv"
CSV_ED2 = RAIZ / "csvs" / "2" / "dados.csv"
precisa_csv = pytest.mark.skipif(not CSV_ED1.exists(), reason="csvs/1/dados.csv não encontrado")


def test_nota_fica_entre_3_e_10_e_cresce_com_o_score():
    ref = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    notas = nota_por_referencia([-100, 1, 5.5, 10, 100], ref)
    assert notas[0] == 3.0 and notas[-1] == 10.0
    assert 3 < notas[1] < notas[2] < notas[3] < 10          # nem o pior nem o melhor da referência têm 3.0 / 10.0
    assert abs(nota_por_referencia([5.5], ref)[0] - 6.5) < 1e-9   # o jogo do meio da referência vale 6.5


def test_empates_na_referencia_recebem_a_mesma_nota():
    ref = [0, 0, 0, 5, 10]
    a, b = nota_por_referencia([0, 0], ref)
    assert a == b


def test_a_nota_nao_depende_dos_outros_scores():
    ref = np.arange(1, 40)
    sozinho = nota_por_referencia([12.3], ref)[0]
    com_outros = nota_por_referencia([1, 50, 12.3, -4], ref)[2]
    assert sozinho == com_outros


def test_a_calibracao_do_repositorio_e_valida():
    cal = Calibracoes()
    assert cal.valida and cal.origem(1) == 1
    assert cal.origem(2) == 1          # edição sem calibração própria usa a mais próxima congelada
    assert len(cal.referencia(1, "goleiro")) > 0 and len(cal.referencia(1, "linha")) > 0


@precisa_csv
def test_apagar_um_jogo_nao_muda_as_notas_dos_outros(tmp_path, monkeypatch):
    completo = Base(1).calcular_notas().set_index(["id_jogo", "id_jogador"])["nota"]

    pasta = tmp_path / "csvs" / "1"
    pasta.mkdir(parents=True)
    dados = pd.read_csv(CSV_ED1)
    dados[dados["id_jogo"] != 5].to_csv(pasta / "dados.csv", index=False)
    monkeypatch.setenv("NORLAM_CSVS", str(tmp_path / "csvs"))

    sem_jogo = Base(1).calcular_notas().set_index(["id_jogo", "id_jogador"])["nota"]
    assert len(sem_jogo) < len(completo)
    pd.testing.assert_series_equal(sem_jogo, completo.loc[sem_jogo.index])


@precisa_csv
@pytest.mark.skipif(not CSV_ED2.exists(), reason="csvs/2/dados.csv não encontrado")
def test_juntar_edicoes_nao_muda_as_notas_da_primeira():
    so_ed1 = Base(1).calcular_notas().set_index(["id_jogo", "id_jogador"])["nota"]
    todas = Base("todas").calcular_notas()
    ed1_nas_todas = todas[todas["edicao"] == 1].assign(id_jogo=lambda t: t["jogo_num"]).set_index(["id_jogo", "id_jogador"])["nota"]
    pd.testing.assert_series_equal(ed1_nas_todas.sort_index(), so_ed1.sort_index(), check_names=False)


@precisa_csv
def test_goleiro_e_linha_usam_calibracoes_separadas():
    n = Base(1).calcular_notas()
    for grupo, g in n.groupby("grupo"):
        assert 3 < g["nota"].min() and g["nota"].max() < 10   # a própria edição de referência nunca recebe 3.0 nem 10.0
        assert abs(g["nota"].median() - 6.5) < 0.6   # mediana do grupo perto de 6.5, nos dois grupos
