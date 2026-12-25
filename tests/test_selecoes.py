"""Testes das seleções (rodada e edição) e do confronto entre times (pytest tests/test_selecoes.py)."""

import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base

pytestmark = pytest.mark.skipif(not (RAIZ / "csvs" / "1" / "dados.csv").exists(), reason="sem csvs/1/dados.csv")


@pytest.fixture
def B(tmp_path, monkeypatch):
    """Base da 1ª edição lendo uma cópia dos csv (a seleção é gravada ao lado do csv)."""
    pasta = tmp_path / "csvs" / "1"
    pasta.mkdir(parents=True)
    shutil.copy(RAIZ / "csvs" / "1" / "dados.csv", pasta / "dados.csv")
    monkeypatch.setenv("NORLAM_CSVS", str(tmp_path / "csvs"))
    return Base(1)


def test_selecao_da_rodada_tem_um_goleiro_e_ate_seis_de_linha(B):
    for _, r in B.rodadas_disponiveis().iterrows():
        sel = B.selecao_da_rodada(r["edicao"], r["rodada"])
        assert (sel["grupo"] == "goleiro").sum() == 1
        assert (sel["grupo"] == "linha").sum() == 6
        linha = sel[sel["grupo"] == "linha"]["nota"]
        assert linha.is_monotonic_decreasing


def test_rodada_5_junta_terceiro_lugar_e_final(B):
    rotulos = B.rodadas_disponiveis().set_index("rodada")["rotulo"]
    assert "3º lugar" in rotulos[5] and "Final" in rotulos[5]


def test_selecao_da_edicao_salva_e_le_pelo_id(B):
    assert B.selecao_da_edicao(1) is None
    jog = B.jogadores_da_edicao(1)
    gol = int(jog[jog["grupo"] == "goleiro"]["id_jogador"].iloc[0])
    linha = [int(i) for i in jog[jog["grupo"] == "linha"]["id_jogador"].iloc[:10]]

    chave = B.salvar_selecao_edicao(1, gol, linha)
    assert chave == "selecoes/selecao_ed1.json" and B.armazenamento.ler(chave) is not None

    sel = B.selecao_da_edicao(1)
    assert len(sel) == 11 and sel["grupo"].iloc[0] == "goleiro"
    assert set(sel["id_jogador"]) == {gol, *linha}
    assert B.ler_selecao_edicao(1)["atualizado_em"]


def test_selecao_da_edicao_recusa_ids_errados(B):
    jog = B.jogadores_da_edicao(1)
    gol = int(jog[jog["grupo"] == "goleiro"]["id_jogador"].iloc[0])
    linha = [int(i) for i in jog[jog["grupo"] == "linha"]["id_jogador"].iloc[:11]]
    with pytest.raises(ValueError, match="no máximo"):
        B.salvar_selecao_edicao(1, gol, linha)                 # 11 de linha (+ goleiro = 12)
    with pytest.raises(ValueError, match="goleiro"):
        B.salvar_selecao_edicao(1, linha[0], linha[1:3])       # um jogador de linha no gol
    with pytest.raises(ValueError, match="linha"):
        B.salvar_selecao_edicao(1, None, [gol])                # goleiro entre os de linha
    with pytest.raises(ValueError, match="repetido"):
        B.salvar_selecao_edicao(1, None, [linha[0], linha[0]])
    with pytest.raises(ValueError):
        B.salvar_selecao_edicao(1, None, [99999])
    assert B.ler_selecao_edicao(1) is None                      # nada foi gravado


def test_confronto_entre_times(B):
    r = B.confronto_times("Bravo", "Charlie")
    s = r["resumo"]
    assert s["jogos"] == len(r["jogos"]) == s["vitorias_a"] + s["empates"] + s["vitorias_b"]
    assert s["gols_a"] == int(r["jogos"]["gols_a"].sum()) == int(r["coletivo"].loc["Bravo", "gols"])
    # o mesmo confronto visto do outro lado dá os números espelhados
    inverso = B.confronto_times("Charlie", "Bravo")["resumo"]
    assert (inverso["vitorias_a"], inverso["gols_a"]) == (s["vitorias_b"], s["gols_b"])


def test_confronto_com_o_mesmo_time_ou_sem_jogos_e_vazio(B):
    assert B.confronto_times("Bravo", "Bravo")["resumo"] is None
    assert B.confronto_times("Bravo", "Inexistente")["resumo"] is None
