"""Testes das medidas de confiança na nota: explicação por jogo, pesos e auditoria
(pytest tests/test_confianca.py)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base
from norlam.auditoria import MIN_JOGOS_CONFIAVEL, AuditoriaMixin, _pearson
from norlam.constantes import PESOS_GOLEIRO, PESOS_LINHA, ROTULOS_SCORE

pytestmark = pytest.mark.skipif(not (RAIZ / "csvs" / "1" / "dados.csv").exists(), reason="sem csvs/1/dados.csv")


@pytest.fixture(scope="module")
def B():
    return Base(1)


# ---------- por que essa nota? ----------

def test_os_pedacos_somam_o_score_de_todos_os_jogos(B):
    notas = B.calcular_notas()
    partes = B.decompor_scores(notas)
    np.testing.assert_allclose(partes.sum(axis=1).to_numpy(), notas["score"].to_numpy(), atol=1e-9)


def test_jogador_de_linha_nao_tem_pedaco_de_goleiro_e_vice_versa(B):
    notas = B.calcular_notas()
    partes = B.decompor_scores(notas)
    gol = notas["posicao"] == "GOL"
    assert (partes.loc[gol, list(ROTULOS_SCORE["linha"])] == 0).all().all()
    assert (partes.loc[~gol, list(ROTULOS_SCORE["goleiro"])] == 0).all().all()


def test_explicar_nota_de_linha_e_de_goleiro(B):
    notas = B.calcular_notas()
    for posicao_gol in (False, True):
        linha = notas[(notas["posicao"] == "GOL") == posicao_gol].iloc[0]
        e = B.explicar_nota(int(linha["id_jogo"]), linha["nome_jogador"])
        assert e["grupo"] == ("goleiro" if posicao_gol else "linha")
        assert [r for r, _ in e["componentes"]] == list(ROTULOS_SCORE[e["grupo"]].values())
        assert sum(v for _, v in e["componentes"]) == pytest.approx(e["score"], abs=1e-9)
        assert 3 <= e["nota"] <= 10 and 0 <= e["percentil"] <= 1
        assert e["calibracao_edicao"] == 1 and e["n_referencia"] > 0


def test_explicar_nota_de_quem_nao_jogou_e_none(B):
    assert B.explicar_nota(999, "Ninguém") is None


def test_penalizacao_aparece_quando_o_jogador_passou_pouco_ou_mal(B):
    notas = B.calcular_notas()
    partes = B.decompor_scores(notas)
    pouco = (notas["posicao"] != "GOL") & (notas["passes_totais"] < 5)
    if pouco.any():
        assert (partes.loc[pouco, "penalizacao"] <= 0).all()
    sem = (notas["posicao"] != "GOL") & (notas["passes_totais"] >= 5) & (notas["passes_certos"] / notas["passes_totais"].replace(0, np.nan) >= 0.6)
    assert (partes.loc[sem, "penalizacao"].abs() < 1e-9).all()


def test_os_pesos_das_constantes_sao_os_da_formula():
    """A página Nota mostra estes números: se a fórmula mudar, VERSAO_FORMULA muda junto (veja test_notas)."""
    assert PESOS_LINHA["gol"] == 10 and PESOS_LINHA["assistencia"] == 5.5 and PESOS_GOLEIRO["defesa_dificil"] == 6
    assert "gols" not in PESOS_GOLEIRO and "gol_sofrido" not in PESOS_GOLEIRO      # sem desconto de gol


# ---------- auditoria ----------

def test_auditoria_tem_as_medidas_e_os_veredictos(B):
    a = B.auditoria_da_nota()
    assert a["jogos"] > 0 and set(a["por_resultado"]["grupo"]) <= {"linha", "goleiro"}
    assert a["mvp"]["jogos"] >= a["mvp"]["do_vencedor"] >= 0
    assert {"n", "r"} <= set(a["corr_saldo"]) and {"com_gol", "sem_gol"} <= set(a["gols"])
    assert a["distribuicao"]["atuacoes"].sum() == len(B.calcular_notas()[B.calcular_notas()["adversario"].notna()])
    assert a["veredictos"] and all(v["nivel"] in ("ok", "info", "atencao") for v in a["veredictos"])


def test_pearson():
    assert _pearson([1, 2, 3, 4], [2, 4, 6, 8]) == pytest.approx(1.0)
    assert _pearson([1, 2, 3, 4], [8, 6, 4, 2]) == pytest.approx(-1.0)
    assert _pearson([1, 2], [1, 2]) is None                  # poucos pontos
    assert _pearson([1, 1, 1], [1, 2, 3]) is None            # sem variação


def dados_de_auditoria(**mudancas):
    base = {"jogos": 20, "por_resultado": pd.DataFrame(
                {"grupo": ["linha"] * 3, "resultado": ["Vitória", "Empate", "Derrota"], "nota_media": [7.5, 6.5, 5.5], "atuacoes": [30, 5, 30]}),
            "mvp": {"jogos": 15, "do_vencedor": 12, "pct": 0.8}, "corr_saldo": {"n": 40, "r": 0.6},
            "goleiro": {"n": 20, "r_gols_sofridos": 0.0, "r_defesas": 0.5},
            "gols": {"com_gol": 8.0, "sem_gol": 6.0, "com_assist": 7.5, "sem_assist": 6.2}}
    base.update(mudancas)
    return base


def niveis(a):
    return {v["titulo"]: v["nivel"] for v in AuditoriaMixin._veredictos(a)}


def test_veredictos_ok_quando_a_nota_acompanha_o_resultado():
    n = niveis(dados_de_auditoria())
    assert n["O melhor da partida é do time vencedor?"] == "ok" and n["A nota do time acompanha o saldo de gols?"] == "ok"
    assert "Poucos jogos" not in n


def test_veredictos_atencao_quando_nao_acompanha():
    a = dados_de_auditoria(mvp={"jogos": 10, "do_vencedor": 3, "pct": 0.3}, corr_saldo={"n": 30, "r": 0.05})
    n = niveis(a)
    assert n["O melhor da partida é do time vencedor?"] == "atencao"
    assert n["A nota do time acompanha o saldo de gols?"] == "atencao"


def test_goleiro_que_sofre_mais_gols_e_nota_maior_vira_atencao_e_diz_que_nao_ha_desconto():
    a = dados_de_auditoria(goleiro={"n": 12, "r_gols_sofridos": 0.7, "r_defesas": 0.9})
    v = [x for x in AuditoriaMixin._veredictos(a) if x["titulo"].startswith("Goleiros")][0]
    assert v["nivel"] == "atencao" and "não desconta gol sofrido" in v["texto"]


def test_poucos_jogos_avisa():
    a = dados_de_auditoria(jogos=MIN_JOGOS_CONFIAVEL - 1)
    assert niveis(a)["Poucos jogos"] == "info"
