"""Testes das fotos dos jogadores: listagem, cadastro pelo admin e casamento pelo nome do arquivo
(pytest tests/test_fotos.py)."""

import io
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base
from norlam.armazenamento import ArmazenamentoGitHub
from norlam.fotos import casar_arquivos_com_jogadores, normalizar_nome
from ui.cartao_imagem import miniatura_jpeg

from test_armazenamento import GitHubFalso


def jogadores(*pares):
    return pd.DataFrame(pares, columns=["id_jogador", "nome_jogador"])


# ---------- nome do arquivo -> jogador ----------

def test_normalizar_nome():
    assert normalizar_nome("Gui Simões") == normalizar_nome("gui_simoes") == "gui simoes"
    assert normalizar_nome("L.Marcelo") == "l marcelo"


def test_casar_arquivos_pelo_nome_sem_ligar_para_acento_caixa_e_extensao():
    jog = jogadores((1, "Gigio"), (2, "Gui Simões"), (3, "Fernando (GOL)"))
    r = casar_arquivos_com_jogadores(["GIGIO.JPG", "gui_simoes.png", "Fernando.webp", "gigio (1).jpg"], jog)
    assert [(x["id_jogador"], x["situacao"]) for x in r] == [(1, "ok"), (2, "ok"), (3, "ok"), (1, "ok")]


def test_casar_arquivos_nome_desconhecido_e_repetido():
    jog = jogadores((1, "Renan"), (2, "Renan"), (3, "Gigio"))
    r = casar_arquivos_com_jogadores(["Renan.jpg", "Ninguem.jpg"], jog)
    assert [x["situacao"] for x in r] == ["repetido", "nao_reconhecido"]
    assert all(x["id_jogador"] is None for x in r)


# ---------- guardar e achar fotos ----------

@pytest.fixture
def B(tmp_path, monkeypatch):
    if not (RAIZ / "csvs" / "1" / "dados.csv").exists():
        pytest.skip("sem csvs/1/dados.csv")
    for e in (1, 2):
        origem = RAIZ / "csvs" / str(e) / "dados.csv"
        if origem.exists():
            (tmp_path / "csvs" / str(e)).mkdir(parents=True)
            shutil.copy(origem, tmp_path / "csvs" / str(e) / "dados.csv")
    monkeypatch.setenv("NORLAM_CSVS", str(tmp_path / "csvs"))
    return Base("todas")


def foto():
    saida = io.BytesIO()
    Image.new("RGB", (400, 300), (90, 120, 170)).save(saida, "PNG")
    return saida.getvalue()


def test_jogadores_da_carreira_uma_linha_por_pessoa_sem_sufixo(B):
    t = B.jogadores_da_carreira()
    assert t["id_jogador"].is_unique and not t["nome_jogador"].str.contains(r"\(GOL\)").any()
    assert set(t.columns) == {"id_jogador", "nome_jogador", "time", "posicao", "tem_foto"} and not t["tem_foto"].any()


def test_salvar_por_id_aparece_na_listagem_e_na_carreira(B):
    id_ = B.id_do_jogador("Gigio")
    assert B.ids_com_foto() == set() and B.foto_por_id(id_) is None
    assert B.salvar_foto_por_id(id_, foto(), "Gigio") == f"fotos/{id_}.png"
    assert B.ids_com_foto() == {id_} and B.foto_por_id(id_) == foto() == B.foto_do_jogador("Gigio")
    assert B.jogadores_da_carreira().set_index("id_jogador").loc[id_, "tem_foto"]
    assert B.remover_foto_por_id(id_, "Gigio") and B.foto_por_id(id_) is None


def test_foto_de_jogador_desconhecido_e_recusada(B):
    with pytest.raises(ValueError, match="desconhecido"):
        B.salvar_foto_por_id(987654, foto())


def test_jogador_sem_foto_nao_gera_chamada_ao_github(B):
    gh = GitHubFalso()
    B.armazenamento = ArmazenamentoGitHub("dono/repo", "segredo", "dados", transporte=gh)
    nomes = list(B.df["nome_jogador"].unique())[:12]
    for nome in nomes:
        assert B.foto_do_jogador(nome) is None
    chamadas = [(m, u) for m, u in gh.chamadas if "/contents/" in u]
    assert len(chamadas) == 1                         # só a listagem da pasta, não uma consulta por jogador


def test_com_github_a_foto_vai_para_a_branch_de_dados(B):
    gh = GitHubFalso()
    B.armazenamento = ArmazenamentoGitHub("dono/repo", "segredo", "dados", transporte=gh)
    id_ = B.id_do_jogador("Gigio")
    B.salvar_foto_por_id(id_, foto(), "Gigio")
    assert gh.branches["dados"][f"fotos/{id_}.png"][0] == foto()
    assert B.ids_com_foto() == {id_}                  # a listagem em cache foi atualizada pela gravação
    assert B.foto_por_id(id_) == foto()


# ---------- miniatura ----------

def test_miniatura_e_pequena_e_quadrada():
    mini = miniatura_jpeg(foto(), 96)
    img = Image.open(io.BytesIO(mini))
    assert img.format == "JPEG" and img.size == (96, 96) and len(mini) < len(foto())
