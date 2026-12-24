"""Roda o app de verdade (Streamlit headless) e confere o que cada tipo de visitante vê
(pytest tests/test_app_streamlit.py). É pulado se o Streamlit não estiver instalado."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

pytestmark = pytest.mark.skipif(not (RAIZ / "csvs" / "1" / "dados.csv").exists(), reason="sem csvs/1/dados.csv")


@pytest.fixture(autouse=True)
def ambiente(monkeypatch):
    monkeypatch.chdir(RAIZ)
    monkeypatch.setenv("NORLAM_ADMIN_SENHA", "senha-de-teste")
    for chave in ("GITHUB_REPO", "GITHUB_TOKEN"):
        monkeypatch.delenv(chave, raising=False)


def abrir():
    return AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120).run()


def rotulos_da_barra_lateral(at):
    return [e.label for e in at.sidebar.expander]


@pytest.mark.parametrize("escopo", [1, 2, "todas"])
def test_o_app_abre_sem_erro_em_cada_escopo(escopo):
    at = abrir()
    at.sidebar.radio[0].set_value(escopo).run()
    assert not at.exception


def test_visitante_nao_ve_o_painel_de_qualidade_dos_dados():
    at = abrir()
    assert not any("Qualidade" in r for r in rotulos_da_barra_lateral(at))
    assert any("Admin" in r for r in rotulos_da_barra_lateral(at))


def test_admin_entra_e_o_app_continua_sem_erro():
    at = abrir()
    at.sidebar.text_input[0].set_value("senha-de-teste").run()
    assert not at.exception
    assert at.session_state["admin"] is True


def test_senha_errada_nao_entra():
    at = abrir()
    at.sidebar.text_input[0].set_value("errada").run()
    assert not at.session_state["admin"] if "admin" in at.session_state else True
    assert not at.exception


# ---------- páginas (cada uma com endereço próprio) ----------

PAGINAS = ["jogador", "comparar", "times", "campeonato", "partidas", "rankings", "recordes", "graficos_xy"]


@pytest.mark.parametrize("escopo", [1, 2, "todas"])
def test_todas_as_paginas_abrem_sem_erro(escopo):
    at = abrir()
    at.sidebar.radio[0].set_value(escopo).run()
    for pagina in PAGINAS:
        at.switch_page(f"paginas/pg_{pagina}.py").run()
        assert not at.exception, f"erro na página {pagina} (escopo {escopo}): {at.exception}"


def test_so_a_pagina_aberta_roda():
    """Cada página tem os seus widgets: a de Recordes não aparece quando se está em Times."""
    at = abrir()
    at.switch_page("paginas/pg_times.py").run()
    assert not any("recorde" in (s.label or "").lower() for s in at.selectbox)


# ---------- links diretos ----------

def test_link_com_edicao_e_jogador_abre_ja_selecionado():
    from norlam import Base
    nomes = list(Base(1).df["nome_jogador"].unique())
    alvo = nomes[3]

    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120)
    at.query_params["edicao"] = "1"
    at.query_params["jogador"] = alvo
    at.run()

    assert not at.exception
    assert at.sidebar.radio[0].value == 1
    assert at.sidebar.selectbox[-1].value == alvo
    assert at.query_params["jogador"] == alvo and at.query_params["edicao"] == "1"   # o endereço acompanha


def test_link_invalido_e_ignorado():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120)
    at.query_params["edicao"] = "999"
    at.query_params["jogador"] = "Ninguém"
    at.run()
    assert not at.exception
    assert at.sidebar.radio[0].value in (1, 2, "todas")


def test_o_endereco_acompanha_a_escolha():
    at = abrir()
    at.sidebar.radio[0].set_value(1).run()
    assert at.query_params["edicao"] == "1"
    novo = at.sidebar.selectbox[-1].options[2]
    at.sidebar.selectbox[-1].set_value(novo).run()
    assert at.query_params["jogador"] == novo


def test_trocar_de_edicao_com_um_jogador_que_nao_existe_nela_nao_quebra():
    from norlam import Base
    so_na_1 = sorted(set(Base(1).df["nome_jogador"]) - set(Base(2).df["nome_jogador"]))
    if not so_na_1:
        pytest.skip("todos os jogadores da 1ª edição também estão na 2ª")
    at = abrir()
    at.sidebar.radio[0].set_value(1).run()
    at.sidebar.selectbox[-1].set_value(so_na_1[0]).run()
    at.sidebar.radio[0].set_value(2).run()
    assert not at.exception
    assert at.sidebar.selectbox[-1].value != so_na_1[0]


def test_link_de_partida():
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120)
    at.query_params["edicao"] = "1"
    at.run()
    at.switch_page("paginas/pg_partidas.py")
    at.query_params["partida"] = "1-3"
    at.run()
    assert not at.exception
    escolhida = [s for s in at.selectbox if s.label == "Escolha a partida"][0]
    assert escolhida.value == 3                       # em uma edição só, o id do jogo é o número dele
    assert at.query_params["partida"] == "1-3"


# ---------- estado vazio e visual ----------

def test_edicao_comecando_avisa_so_quando_ha_poucos_jogos():
    from norlam import Base
    for escopo in (1, 2, "todas"):
        at = abrir()
        at.sidebar.radio[0].set_value(escopo).run()
        at.switch_page("paginas/pg_rankings.py").run()
        avisos = [i.value for i in at.info if "está começando" in i.value]
        assert bool(avisos) == Base(escopo).edicao_comecando(), escopo


def test_chip_do_bravo_tem_contorno_claro_e_os_outros_nao():
    from ui.componentes import chip_time
    assert "border-color:rgba(255,255,255" in chip_time("Bravo")
    assert "border-color" not in chip_time("Alfa") and "border-color" not in chip_time("Delta")


def test_bravo_nos_graficos_nao_e_preto_puro():
    from ui.config import COR_PLOT
    assert COR_PLOT["Bravo"] not in ("black", "#000000", "#000")


def test_tabelas_rolam_no_celular():
    import re
    fontes = {p: p.read_text(encoding="utf-8") for p in (RAIZ / "ui").glob("*.py")}
    tabelas = [t for texto in fontes.values() for t in re.findall(r"<table[^>]*>", texto)]
    soltas = [p.name for p, texto in fontes.items()
              if re.search(r"""html\(f?["']<table""", texto)]       # tabela sem o <div class='nl-rolagem'>
    assert tabelas and not soltas
