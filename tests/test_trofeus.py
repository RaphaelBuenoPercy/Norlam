"""Testes dos troféus, do Hall da Fama e das imagens (seleção e cartão com troféus)
(pytest tests/test_trofeus.py)."""

import io
import shutil
import sys
from pathlib import Path

import pytest
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base
from ui import cartao_imagem, selecao_imagem
from ui.trofeus_texto import agrupar_trofeus, rotulo_trofeu

pytestmark = pytest.mark.skipif(not (RAIZ / "csvs" / "1" / "dados.csv").exists(), reason="sem csvs/1/dados.csv")


@pytest.fixture
def B(tmp_path, monkeypatch):
    """Base de todas as edições lendo uma cópia dos csv (seleção e hall são gravados ao lado)."""
    for e in (1, 2):
        origem = RAIZ / "csvs" / str(e) / "dados.csv"
        if origem.exists():
            (tmp_path / "csvs" / str(e)).mkdir(parents=True)
            shutil.copy(origem, tmp_path / "csvs" / str(e) / "dados.csv")
    monkeypatch.setenv("NORLAM_CSVS", str(tmp_path / "csvs"))
    return Base("todas")


def nomes_com(B, chave, edicao):
    premio = next(p for p in B.premios_por_edicao() if p["edicao"] == edicao)["premios"][chave]
    return premio


# ---------- prêmios ----------

def test_so_edicao_encerrada_tem_premios(B):
    encerradas = {p["edicao"] for p in B.premios_por_edicao()}
    assert 1 in encerradas                                   # a 1ª tem final
    for e in sorted(set(B.df["edicao"]) - encerradas):       # as sem final não distribuem nada
        assert all(t["edicao"] != e for lista in B.todos_os_trofeus().values() for t in lista)


def test_campeao_e_quem_jogou_pelo_time_campeao(B):
    p = next(p for p in B.premios_por_edicao() if p["edicao"] == 1)
    jogou = set(B.df[(B.df["edicao"] == 1) & (B.df["time"] == p["campeao"])]["id_jogador"])
    assert set(p["premios"]["campeao"]) == jogou


def test_craque_e_de_linha_e_melhor_goleiro_e_de_goleiro(B):
    p = next(p for p in B.premios_por_edicao() if p["edicao"] == 1)["premios"]
    jog = B.jogadores_da_edicao(1).set_index("id_jogador")
    assert all(jog.loc[i, "grupo"] == "linha" for i in p["craque"])
    assert all(jog.loc[i, "grupo"] == "goleiro" for i in p["melhor_goleiro"])
    assert all(jog.loc[i, "jogos"] >= 3 for i in p["craque"] + p["melhor_goleiro"])
    gols = jog["gols"]
    assert all(gols[i] == gols.max() for i in p["artilheiro"])
    assert all(jog["assists"][i] == jog["assists"].max() for i in p["garcom"])


def test_trofeus_do_jogador_em_ordem_de_importancia(B):
    p = next(p for p in B.premios_por_edicao() if p["edicao"] == 1)["premios"]
    ids = [i for i in p["campeao"] if i in p["artilheiro"]]
    assert ids, "esperava o artilheiro no time campeão"
    chaves = [t["chave"] for t in B.trofeus_do_jogador(ids[0])]
    assert chaves.index("campeao") < chaves.index("artilheiro")
    assert all({"titulo", "emoji", "edicao"} <= set(t) for t in B.trofeus_do_jogador(ids[0]))
    assert B.trofeus_do_jogador(99999) == []


# ---------- Hall da Fama ----------

def test_hall_da_fama_so_aceita_2_por_edicao(B):
    ids = [int(i) for i in B.jogadores_da_edicao(1)["id_jogador"].iloc[:3]]
    with pytest.raises(ValueError, match="Só entram 2"):
        B.salvar_hall_da_fama(1, ids)
    with pytest.raises(ValueError, match="repetido"):
        B.salvar_hall_da_fama(1, [ids[0], ids[0]])
    with pytest.raises(ValueError, match="não jogou"):
        B.salvar_hall_da_fama(1, [99999])
    assert B.ler_hall_da_fama(1) is None and B.hall_da_fama().empty        # nada foi gravado


def test_hall_da_fama_grava_le_e_vira_trofeu(B):
    ids = [int(i) for i in B.jogadores_da_edicao(1)["id_jogador"].iloc[:2]]
    assert B.salvar_hall_da_fama(1, ids) == "hall/hall_ed1.json"
    assert B.ler_hall_da_fama(1) == ids

    hall = B.hall_da_fama()
    assert list(hall["edicao"]) == [1, 1] and set(hall["id_jogador"]) == set(ids)
    for i in ids:
        assert B.trofeus_do_jogador(i)[0]["chave"] == "hall_da_fama"       # o mais importante vem primeiro

    B.salvar_hall_da_fama(1, ids[:1])                                       # dá para trocar
    assert [t["chave"] for t in B.trofeus_do_jogador(ids[1])].count("hall_da_fama") == 0


def test_selecao_da_edicao_vira_trofeu(B):
    jog = B.jogadores_da_edicao(1)
    gol = int(jog[jog["grupo"] == "goleiro"]["id_jogador"].iloc[0])
    linha = [int(i) for i in jog[jog["grupo"] == "linha"]["id_jogador"].iloc[:10]]
    B.salvar_selecao_edicao(1, gol, linha)
    for i in [gol] + linha:
        assert "selecao_edicao" in [t["chave"] for t in B.trofeus_do_jogador(i)]


def test_quadro_de_premios_tem_os_nomes(B):
    q = B.quadro_de_premios()
    assert list(q.columns) == ["edicao", "campeao", "craque", "artilheiro", "garcom", "melhor_goleiro"]
    assert q["craque"].iloc[0] and "(GOL)" not in q["melhor_goleiro"].iloc[0]


# ---------- texto dos troféus ----------

def test_trofeus_repetidos_viram_uma_linha():
    trofeus = [{"chave": "campeao", "titulo": "Campeão", "emoji": "🏆", "edicao": 1},
               {"chave": "campeao", "titulo": "Campeão", "emoji": "🏆", "edicao": 3},
               {"chave": "craque", "titulo": "Craque", "emoji": "⭐", "edicao": 1}]
    grupos = agrupar_trofeus(trofeus)
    assert [rotulo_trofeu(t, e) for t, _, e in grupos] == ["Campeão ×2", "Craque 1ª"]


# ---------- imagens ----------

def aberta(png):
    img = Image.open(io.BytesIO(png))
    img.load()
    return img


def item(nome, posicao, grupo="linha", nota=7.0, foto=None, estrela=False, time="Bravo"):
    return {"nome": nome, "time": time, "posicao": posicao, "grupo": grupo, "nota": nota,
            "cor_nota": "orange", "foto": foto, "estrela": estrela}


def foto_png():
    saida = io.BytesIO()
    Image.new("RGB", (300, 300), (90, 120, 170)).save(saida, "PNG")
    return saida.getvalue()


def test_imagem_da_selecao_de_11_e_de_7():
    onze = ([item("Goleiro", "GOL", "goleiro")] + [item(f"Fixo {i}", "Fixo", nota=7 + i / 10) for i in range(3)]
            + [item(f"Ala {i}", "Ala") for i in range(2)] + [item(f"Meia {i}", "Meia") for i in range(3)]
            + [item("Pivô", "Pivô"), item("Atacante", "Atacante")])
    assert len(onze) == 11
    for jogadores in (onze, onze[:7]):
        img = aberta(selecao_imagem.gerar_selecao("SELEÇÃO", "teste", jogadores, "craque"))
        assert img.format == "PNG" and img.size == (selecao_imagem.LARGURA, selecao_imagem.ALTURA)


def test_imagem_da_selecao_com_fotos_estrela_e_posicoes_desequilibradas():
    jogadores = [item("Goleiro", "GOL", "goleiro", foto=foto_png())] + [
        item(f"Meia {i}", "Meia", nota=6 + i / 5, foto=foto_png() if i % 2 else None, estrela=i == 9) for i in range(10)]
    assert aberta(selecao_imagem.gerar_selecao("SELEÇÃO DA 2ª EDIÇÃO", "Escolhida por votação", jogadores,
                                               "craque")).size == (selecao_imagem.LARGURA, selecao_imagem.ALTURA)
    assert aberta(selecao_imagem.gerar_selecao("VAZIA", "sem ninguém", [])).size[0] == selecao_imagem.LARGURA


def test_linhas_do_campo_tem_no_maximo_5_um_goleiro_e_alas_nas_pontas():
    jogadores = ([item("G", "GOL", "goleiro")] + [item(f"M{i}", "Meia") for i in range(8)]
                 + [item("Ala1", "Ala"), item("Ala2", "Ala"), item("F1", "Fixo"), item("F2", "Fixo")])
    linhas = selecao_imagem.montar_linhas(jogadores)
    assert all(len(l) <= selecao_imagem.POR_LINHA_MAX for l in linhas)
    assert [j["nome"] for j in linhas[-1]] == ["G"] and sum(len(l) for l in linhas) == len(jogadores)
    defesa = next(l for l in linhas if any(j["posicao"] == "Ala" for j in l))
    assert defesa[0]["posicao"] == "Ala" and defesa[-1]["posicao"] == "Ala"


def test_cartao_com_troféus_muda_a_imagem_e_aguenta_muitos():
    dados = cartao_imagem_dados()
    todos = [{"chave": c, "titulo": t, "emoji": "x", "edicao": e} for c, t, e in
             [("hall_da_fama", "Hall da Fama", 1), ("campeao", "Campeão", 1), ("campeao", "Campeão", 3),
              ("craque", "Craque", 1), ("artilheiro", "Artilheiro", 2), ("melhor_goleiro", "Melhor goleiro", 2),
              ("garcom", "Garçom", 3), ("selecao_edicao", "Seleção da edição", 1)]]
    sem = cartao_imagem.gerar_cartao({**dados, "trofeus": []})
    com = cartao_imagem.gerar_cartao({**dados, "trofeus": todos[:2]})
    muitos = cartao_imagem.gerar_cartao({**dados, "trofeus": todos})
    assert sem != com != muitos
    assert aberta(muitos).size == (cartao_imagem.LARGURA, cartao_imagem.ALTURA)


def cartao_imagem_dados():
    base = Base(1)
    nome = next(p for p in base.df["nome_jogador"].unique() if not base.eh_goleiro(p))
    return base.dados_cartao(nome)
