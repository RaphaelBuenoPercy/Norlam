"""Testes da nota: calibração congelada, sem dependência entre jogos (pytest tests/test_notas.py)."""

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


# ---------- a fórmula do score não pode mudar sem aumentar VERSAO_FORMULA ----------

def _score_linha_de_referencia(r):
    """A fórmula escrita linha a linha (a versão original do app); calcular_scores() é a versão rápida."""
    passes_eff = r["passes_certos"] / r["passes_totais"] if r["passes_totais"] else 0
    chute_eff = r["chutes_no_gol"] / r["chutes_tentados"] if r["chutes_tentados"] else 0
    conv_gol = r["gols"] / r["chutes_tentados"] if r["chutes_tentados"] else 0
    drible_eff = r["dribles"] / r["dribles_tentados"] if r["dribles_tentados"] else 0
    score = (r["gols"] * 10 + chute_eff * 2 + conv_gol * 5
             + r["assists"] * 5.5 + r["pre_ast"] * 3 + r["chances_criadas"] * 2.5
             + passes_eff * np.log1p(r["passes_totais"]) * 4 - r["posse_perdida"] * 0.9 + r["posse_ganha"] * 0.75
             + r["desarmes"] * 2.5 + r["interceptacoes"] * 3 + r["bloqueios"] * 2
             + drible_eff * np.log1p(r["dribles_tentados"]) * 5.5 - r["dribles_sofridos"] * 2)
    if r["passes_totais"] < 5:
        score *= 0.8
    if passes_eff < 0.6:
        score -= 2
    return score


def _score_goleiro_de_referencia(r):
    def_eff = r["defesas"] / r["tentativas_defesa"] if r["tentativas_defesa"] else 0
    def_dif_eff = r["defesas_dificies"] / r["tentativas_defesas_dificies"] if r["tentativas_defesas_dificies"] else 0
    return r["defesas"] * 2 + r["defesas_dificies"] * 6 + def_eff * 10 + def_dif_eff * 6


@precisa_csv
@pytest.mark.parametrize("edicao", [1, 2])
def test_scores_rapidos_batem_com_a_formula_linha_a_linha(edicao):
    if not (RAIZ / "csvs" / str(edicao) / "dados.csv").exists():
        pytest.skip("csv da edição não encontrado")
    B = Base(edicao)
    esperado = B.df.apply(lambda r: _score_goleiro_de_referencia(r) if r["posicao"] == "GOL"
                          else _score_linha_de_referencia(r), axis=1)
    np.testing.assert_allclose(B.calcular_scores().to_numpy(), esperado.to_numpy(), rtol=1e-12, atol=1e-12)


def test_gols_do_goleiro_nao_mudam_o_score_dele():
    """Versão 2 da fórmula: sem desconto de gols no score do goleiro (e nenhum outro desconto no lugar)."""
    from norlam.calibracao import VERSAO_FORMULA
    assert VERSAO_FORMULA == 2
    B = Base(1)
    goleiros = B.df[B.df["posicao"] == "GOL"]
    com_gols = goleiros.assign(gols=goleiros["gols"] + 3)
    pd.testing.assert_series_equal(B.calcular_scores(goleiros), B.calcular_scores(com_gols))
