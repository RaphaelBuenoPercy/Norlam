"""Testes da validação e da padronização (rode com: python -m pytest tests/test_validacao.py)."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from norlam.padronizacao import converter_numeros, padronizar_rodada, unificar_jogadores
from norlam.validacao import COLUNAS_ESTATISTICAS, validar_edicao


def jogo(id_jogo=1, time="Alfa", adv="Bravo", placar=(1, 0), fase="Grupos", rodada=1, ids=(1, 2), nomes=("A", "B")):
    linhas = []
    for k, (i, n) in enumerate(zip(ids, nomes)):
        linha = {c: 0 for c in COLUNAS_ESTATISTICAS}
        linha.update(edicao=1, id_jogo=id_jogo, fase=fase, rodada=rodada, placar_time=placar[0],
                     placar_adv=placar[1], time=time, id_jogador=i, nome_jogador=n,
                     posicao="GOL" if k == 0 else "Fixo", gols=placar[0] if k == 1 else 0,
                     chutes_no_gol=placar[0] if k == 1 else 0, chutes_tentados=placar[0] if k == 1 else 0)
        linhas.append(linha)
    return pd.DataFrame(linhas)


def preparar(*jogos):
    return padronizar_rodada(converter_numeros(pd.concat(jogos, ignore_index=True)))


def mensagens(d):
    return list(validar_edicao(d)["mensagem"])


def test_dados_corretos_nao_geram_problemas():
    d = preparar(jogo(), jogo(time="Bravo", placar=(0, 1), ids=(3, 4), nomes=("C", "D")))
    assert mensagens(d) == []


def test_certo_maior_que_total_e_erro():
    d = preparar(jogo())
    d.loc[1, "passes_certos"] = 5
    p = validar_edicao(d)
    assert (p["nivel"] == "erro").any() and "passes_certos" in p["mensagem"].iloc[0]


def test_rodada_diferente_entre_os_times():
    d = preparar(jogo(rodada=5), jogo(time="Bravo", placar=(0, 1), rodada=10, ids=(3, 4), nomes=("C", "D")))
    assert any("rodada diferente" in m for m in mensagens(d))


def test_placar_que_nao_bate():
    d = preparar(jogo(placar=(1, 0)), jogo(time="Bravo", placar=(0, 2), ids=(3, 4), nomes=("C", "D")))
    assert any("placar não bate" in m for m in mensagens(d))


def test_mesmo_id_com_nomes_diferentes():
    d = preparar(jogo(nomes=("A", "B")), jogo(id_jogo=2, nomes=("A", "Outro")))
    assert any("nomes diferentes" in m for m in mensagens(d))


def test_unificar_usa_o_nome_da_edicao_mais_recente():
    d1 = jogo(nomes=("Matheusinho", "B"))
    d2 = jogo(nomes=("Matheuzinho", "B")).assign(edicao=2)
    d, avisos = unificar_jogadores(pd.concat([d1, d2], ignore_index=True))
    assert set(d.loc[d["id_jogador"] == 1, "nome_jogador"]) == {"Matheuzinho (GOL)"} or \
           set(d.loc[d["id_jogador"] == 1, "nome_jogador"]) == {"Matheuzinho"}
    assert len(avisos) == 1


def test_mesmo_nome_com_ids_diferentes_nao_se_mistura():
    d, _ = unificar_jogadores(pd.concat([jogo(ids=(1, 2), nomes=("A", "Renan")),
                                         jogo(id_jogo=2, ids=(3, 4), nomes=("C", "Renan"))], ignore_index=True))
    assert set(d.loc[d["id_jogador"].isin([2, 4]), "nome_jogador"]) == {"Renan #2", "Renan #4"}


def test_goleiro_que_virou_jogador_de_linha_vira_dois():
    d1 = jogo(ids=(1, 2), nomes=("Fernando", "B"))
    d2 = jogo(ids=(3, 1), nomes=("C", "Fernando")).assign(edicao=2)
    d, _ = unificar_jogadores(pd.concat([d1, d2], ignore_index=True))
    assert set(d.loc[d["id_jogador"] == 1, "nome_jogador"]) == {"Fernando (GOL)", "Fernando"}


def test_etapas_do_mata_mata():
    semi = [jogo(id_jogo=i, fase="Mata-Mata", rodada=4) for i in (7, 8)]
    terceiro = jogo(id_jogo=9, fase="Mata-Mata", rodada=5)
    final = jogo(id_jogo=10, fase="Final", rodada=5)
    d = preparar(*semi, terceiro, final)
    etapas = d.drop_duplicates("id_jogo").set_index("id_jogo")["etapa"].to_dict()
    assert etapas == {7: "Semifinal", 8: "Semifinal", 9: "3º lugar", 10: "Final"}


def test_rodada_em_texto_vira_numero():
    d = preparar(jogo(id_jogo=1, rodada=3), jogo(id_jogo=2, fase="Mata-Mata", rodada="Semi"),
                 jogo(id_jogo=3, fase="Final", rodada="Final"))
    assert d.drop_duplicates("id_jogo")["rodada"].tolist() == [3, 4, 5]
