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
