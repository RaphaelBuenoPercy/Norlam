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
from ui.cartao_imagem import ALTURA, LARGURA, enquadrar_foto, gerar_cartao, normalizar_foto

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

def test_normalizar_foto_nao_recorta_e_recusa_lixo():
    base = normalizar_foto(foto_de_teste(tamanho=(3000, 4000)))
    img = Image.open(io.BytesIO(base))
    assert max(img.size) == 1280 and img.size[0] / img.size[1] == pytest.approx(0.75, abs=0.01)   # só reduz
    with pytest.raises(ValueError, match="imagem"):
        normalizar_foto(b"isto nao e uma imagem")
    with pytest.raises(ValueError, match="grande"):
        normalizar_foto(b"0" * (9 * 1024 * 1024))


def foto_com_faixas():
    """Foto 400x800: topo vermelho, meio verde, base azul (para ver qual parte o enquadramento pega)."""
    img = Image.new("RGB", (400, 800))
    for y in range(800):
        cor = (220, 30, 30) if y < 266 else (30, 200, 30) if y < 533 else (30, 30, 220)
        for x in range(400):
            img.putpixel((x, y), cor)
    saida = io.BytesIO()
    img.save(saida, "PNG")
    return saida.getvalue()


def cor_do_centro(png):
    img = Image.open(io.BytesIO(png)).convert("RGB")
    return img.getpixel((img.width // 2, img.height // 2))


def test_enquadrar_foto_escolhe_a_parte_da_foto():
    foto = foto_com_faixas()
    quadrado = Image.open(io.BytesIO(enquadrar_foto(foto)))
    assert quadrado.size[0] == quadrado.size[1] and quadrado.format == "PNG"
    topo, meio, base = (cor_do_centro(enquadrar_foto(foto, 50, v)) for v in (0, 50, 100))
    assert topo[0] > 200 and meio[1] > 150 and base[2] > 200       # vermelho, verde, azul
    # zoom 4 no topo: só o vermelho (o recorte vira 100x100 no topo da foto)
    assert all(p[0] > 200 for p in (Image.open(io.BytesIO(enquadrar_foto(foto, 50, 0, 4))).convert("RGB").getpixel(q)
                                     for q in ((5, 5), (500, 500), (250, 450))))
    with pytest.raises(ValueError):
        enquadrar_foto(b"lixo")


def test_foto_guardada_por_id_e_removida(B):
    assert B.foto_do_jogador("Gigio") is None
    png = enquadrar_foto(foto_de_teste())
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
    foto = enquadrar_foto(foto_de_teste())
    for jogador, f in ((linha, None), (linha, foto), (goleiro, None), (goleiro, foto)):
        img = abrir(gerar_cartao(B.dados_cartao(jogador), f))
        assert img.format == "PNG" and img.size == (LARGURA, ALTURA)


def test_cartao_com_nome_enorme_e_sem_posicao_nao_quebra(B):
    dados = B.dados_cartao(next(p for p in B.df["nome_jogador"].unique() if not B.eh_goleiro(p)))
    dados.update(nome="Fulano de Tal Sobrenome Muito Muito Comprido Junior", posicao="sem posição", selo="")
    assert abrir(gerar_cartao(dados)).size == (LARGURA, ALTURA)


def test_a_foto_muda_a_imagem(B):
    dados = B.dados_cartao(next(p for p in B.df["nome_jogador"].unique() if not B.eh_goleiro(p)))
    assert gerar_cartao(dados) != gerar_cartao(dados, enquadrar_foto(foto_de_teste()))


# ---------- números do cartão ----------

def test_destaques_tem_os_fixos_e_so_estatisticas_de_acerto(B):
    for nome in B.df["nome_jogador"].unique():
        d = B.destaques_cartao(nome)
        colunas = [i["coluna"] for i in d]
        fixos = ["defesas", "defesas_dificies"] if B.eh_goleiro(nome) else ["gols", "assists"]
        assert colunas[:2] == fixos and len(d) <= 6
        proibidas = {"passes_totais", "chutes_tentados", "boas_chances", "dribles_tentados", "tentativa_defesa",
                     "tentativas_defesa", "posse_perdida", "dribles_sofridos", "dribles_sofridos_tentados", "ga", "ga_pre"}
        assert not proibidas & set(colunas)


def test_destaques_vem_do_melhor_para_o_pior_e_com_posicao_na_liga(B):
    d = B.destaques_cartao("Gigio")[2:]
    posicoes = [i["posicao"] for i in d]
    assert posicoes == sorted(posicoes) and all(p >= 1 for p in posicoes) and all(i["de"] > 1 for i in d)
    assert all(i["valor"] > 0 for i in d)        # estatística zerada não entra como destaque


def test_o_cartao_nao_tem_mais_o_texto_de_3_a_10():
    import inspect
    from ui import cartao_imagem
    assert "de 3 a 10" not in inspect.getsource(cartao_imagem)


def test_sem_fonte_ttf_o_texto_sai_sem_acento_e_nao_quebra(B, monkeypatch):
    from ui import cartao_imagem as ci
    monkeypatch.setattr(ci, "_caminho_fonte", lambda negrito=False: None)
    ci._fonte.cache_clear()
    try:
        assert ci._t("1ª edição · MÉDIA — Interceptações") == "1a edicao - MEDIA - Interceptacoes"
        nome = next(p for p in B.df["nome_jogador"].unique() if not B.eh_goleiro(p))
        assert abrir(gerar_cartao(B.dados_cartao(nome))).size == (LARGURA, ALTURA)
    finally:
        ci._fonte.cache_clear()
