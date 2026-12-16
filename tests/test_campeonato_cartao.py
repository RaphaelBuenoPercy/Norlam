"""Testes do campeonato (grupos e mata-mata), do cartão do jogador e das fotos
(pytest tests/test_campeonato_cartao.py)."""

import io
import shutil
import sys
from pathlib import Path

import pytest
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base
from ui.cartao_imagem import ALTURA, LARGURA, gerar_cartao, preparar_foto

pytestmark = pytest.mark.skipif(not (RAIZ / "csvs" / "1" / "dados.csv").exists(), reason="sem csvs/1/dados.csv")


@pytest.fixture
def B(tmp_path, monkeypatch):
    """Base da 1ª edição lendo uma cópia dos csv; as fotos são gravadas ao lado (tmp)."""
    pasta = tmp_path / "csvs" / "1"
    pasta.mkdir(parents=True)
    shutil.copy(RAIZ / "csvs" / "1" / "dados.csv", pasta / "dados.csv")
    monkeypatch.setenv("NORLAM_CSVS", str(tmp_path / "csvs"))
    return Base(1)


def foto_de_teste(formato="JPEG", tamanho=(800, 1100)):
    saida = io.BytesIO()
    Image.new("RGB", tamanho, (80, 120, 170)).save(saida, formato)
    return saida.getvalue()


# ---------- campeonato ----------

def test_grupos_tem_tres_rodadas_e_a_tabela_fecha(B):
    c = B.campeonato(1)
    assert [g["rodada"] for g in c["grupos"]] == [1, 2, 3]
    assert all(len(g["jogos"]) == 2 for g in c["grupos"])
    cl = c["classificacao"]
    assert cl["J"].sum() == 12 and cl["GP"].sum() == cl["GC"].sum()


def test_mata_mata_tem_semis_final_e_terceiro_lugar_e_o_campeao_e_o_vencedor_da_final(B):
    c = B.campeonato(1)
    assert [(m["etapa"], len(m["jogos"])) for m in c["mata"]] == [("Semifinal", 2), ("Final", 1), ("3º lugar", 1)]
    final = c["mata"][1]["jogos"].iloc[0]
    assert c["campeao"] == final["vencedor"] and c["campeao"]


def test_classificacao_filtra_por_edicao(B):
    assert B.classificacao("grupos", 1)["J"].sum() == B.classificacao("grupos")["J"].sum()
    assert B.classificacao("grupos", 99).empty


# ---------- foto ----------

def test_preparar_foto_recorta_quadrado_e_recusa_lixo():
    png = preparar_foto(foto_de_teste())
    img = Image.open(io.BytesIO(png))
    assert img.format == "PNG" and img.size[0] == img.size[1]
    with pytest.raises(ValueError, match="imagem"):
        preparar_foto(b"isto nao e uma imagem")
    with pytest.raises(ValueError, match="grande"):
        preparar_foto(b"0" * (9 * 1024 * 1024))


def test_foto_guardada_por_id_e_removida(B):
    assert B.foto_do_jogador("Gigio") is None
    png = preparar_foto(foto_de_teste())
    caminho = B.salvar_foto_jogador("Gigio", png)
    assert caminho.name == f"{B.id_do_jogador('Gigio')}.png"
    assert B.foto_do_jogador("Gigio") == png
    assert B.remover_foto_jogador("Gigio") and B.foto_do_jogador("Gigio") is None
    with pytest.raises(ValueError):
        B.salvar_foto_jogador("Ninguém", png)


# ---------- cartão ----------

def abrir(png):
    img = Image.open(io.BytesIO(png))
    img.load()
    return img


def test_cartao_de_linha_goleiro_e_com_foto_geram_png_do_tamanho_certo(B):
    goleiro = next(p for p in B.df["nome_jogador"].unique() if B.eh_goleiro(p))
    linha = next(p for p in B.df["nome_jogador"].unique() if not B.eh_goleiro(p))
    foto = preparar_foto(foto_de_teste())
    for jogador, f in ((linha, None), (linha, foto), (goleiro, None), (goleiro, foto)):
        img = abrir(gerar_cartao(B.dados_cartao(jogador), f))
        assert img.format == "PNG" and img.size == (LARGURA, ALTURA)


def test_cartao_com_nome_enorme_e_sem_posicao_nao_quebra(B):
    dados = B.dados_cartao(next(p for p in B.df["nome_jogador"].unique() if not B.eh_goleiro(p)))
    dados.update(nome="Fulano de Tal Sobrenome Muito Muito Comprido Junior", posicao="sem posição", selo="")
    assert abrir(gerar_cartao(dados)).size == (LARGURA, ALTURA)


def test_a_foto_muda_a_imagem(B):
    dados = B.dados_cartao(next(p for p in B.df["nome_jogador"].unique() if not B.eh_goleiro(p)))
    assert gerar_cartao(dados) != gerar_cartao(dados, preparar_foto(foto_de_teste()))
