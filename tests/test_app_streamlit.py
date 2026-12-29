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

PAGINAS = ["jogador", "comparar", "times", "campeonato", "partidas", "rankings", "recordes", "hall_da_fama",
           "nota", "graficos_xy"]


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


# ---------- troféus e Hall da Fama ----------

def entrar_como_admin(at):
    at.sidebar.text_input[0].set_value("senha-de-teste").run()
    return at


def test_campeao_mostra_trofeu_no_perfil_mesmo_vendo_so_uma_edicao():
    from norlam import Base
    B = Base("todas")
    campeoes = B.premios_por_edicao()[0]["premios"]["campeao"]
    nome = B.df[B.df["id_jogador"] == campeoes[0]]["nome_jogador"].iloc[0]

    at = abrir()
    at.sidebar.radio[0].set_value(2).run()            # a edição escolhida não importa: o troféu é da carreira
    if nome in at.sidebar.selectbox[-1].options:
        at.sidebar.selectbox[-1].set_value(nome).run()
        assert any("nl-trofeu" in m.value and "Campeão" in m.value for m in at.markdown)
    at.sidebar.radio[0].set_value(1).run()
    at.sidebar.selectbox[-1].set_value(nome).run()
    assert not at.exception
    assert any("nl-trofeu" in m.value and "Campeão" in m.value for m in at.markdown)


def test_jogador_sem_trofeu_nao_ganha_faixa_vazia():
    from norlam import Base
    B = Base("todas")
    com_trofeu = set(B.todos_os_trofeus())
    sem = [n for n in B.df["nome_jogador"].unique() if B.id_do_jogador(n) not in com_trofeu]
    if not sem:
        pytest.skip("todo mundo tem troféu nos dados")
    at = abrir()
    at.sidebar.radio[0].set_value("todas").run()
    if sem[0] not in at.sidebar.selectbox[-1].options:
        pytest.skip("jogador sem troféu fora da lista")
    at.sidebar.selectbox[-1].set_value(sem[0]).run()
    assert not any("class='trofeus'" in m.value for m in at.markdown)


def test_hall_da_fama_so_o_admin_edita():
    at = abrir()
    at.switch_page("paginas/pg_hall_da_fama.py").run()
    assert not at.exception
    assert not any("Definir o Hall da Fama" in e.label for e in at.expander)

    entrar_como_admin(at)
    assert not at.exception
    assert any("Definir o Hall da Fama" in e.label for e in at.expander)


def test_hall_da_fama_ignora_a_edicao_da_barra_lateral():
    at = abrir()
    at.switch_page("paginas/pg_hall_da_fama.py").run()
    antes = [m.value for m in at.markdown if "Hall da Fama" in m.value or "Campeão" in m.value]
    at.sidebar.radio[0].set_value(1).run()
    depois = [m.value for m in at.markdown if "Hall da Fama" in m.value or "Campeão" in m.value]
    assert not at.exception and antes == depois


def test_selecao_da_rodada_tem_botao_para_baixar_a_imagem():
    at = abrir()
    at.sidebar.radio[0].set_value(1).run()
    at.switch_page("paginas/pg_rankings.py").run()
    assert not at.exception
    assert len(at.get("download_button")) == 1                 # imagem da seleção da rodada

    at.radio(key="selecoes_tipo").set_value("Da edição").run()
    assert not at.exception
    # sem seleção da edição salva não há imagem para baixar
    assert len(at.get("download_button")) == 0


# ---------- confiança na nota e fotos ----------

def tudo(at):
    return " ".join(m.value for m in at.markdown)


def test_jogo_a_jogo_explica_a_nota():
    at = abrir()
    at.sidebar.radio[0].set_value(1).run()
    assert not at.exception
    assert "Por que essa nota?" in tudo(at)
    assert "A nota" in " ".join(c.value for c in at.caption) and "referência" in " ".join(c.value for c in at.caption)


def test_pagina_nota_mostra_pesos_calibracao_e_auditoria():
    at = abrir()
    at.sidebar.radio[0].set_value(1).run()
    at.switch_page("paginas/pg_nota.py").run()
    assert not at.exception
    texto = tudo(at)
    assert "Como a nota funciona" in texto and "Pesos do score" in texto and "De onde vem a referência" in texto
    assert "A nota acompanha o que acontece em campo?" in texto and "O melhor da partida é do time vencedor?" in texto
    assert any("não desconta gol sofrido" in c.value for c in at.caption)


def test_pagina_de_fotos_so_existe_para_o_admin():
    at = abrir()
    with pytest.raises(ValueError):
        at.switch_page("paginas/pg_fotos.py")                       # visitante: a página nem está no menu

    entrar_como_admin(at)
    at.switch_page("paginas/pg_fotos.py").run()
    assert not at.exception
    assert "Fotos dos jogadores" in tudo(at)
    assert [t.label for t in at.tabs] == ["Uma foto", "Várias de uma vez"]


@pytest.fixture
def csvs_temporarios(tmp_path, monkeypatch):
    """O app lê uma cópia dos csv: as fotos gravadas no teste ficam na pasta temporária."""
    import shutil
    for e in (1, 2):
        origem = RAIZ / "csvs" / str(e) / "dados.csv"
        if origem.exists():
            (tmp_path / "csvs" / str(e)).mkdir(parents=True)
            shutil.copy(origem, tmp_path / "csvs" / str(e) / "dados.csv")
    monkeypatch.setenv("NORLAM_CSVS", str(tmp_path / "csvs"))
    return tmp_path


def test_foto_guardada_aparece_no_perfil_e_sem_foto_vira_iniciais(csvs_temporarios):
    import io
    from PIL import Image
    from norlam import Base
    from ui.cartao_imagem import enquadrar_foto

    saida = io.BytesIO()
    Image.new("RGB", (400, 500), (90, 120, 170)).save(saida, "JPEG")
    Base(1).salvar_foto_jogador("Gigio", enquadrar_foto(saida.getvalue()))

    at = abrir()
    at.sidebar.radio[0].set_value(1).run()
    at.sidebar.selectbox[-1].set_value("Gigio").run()
    assert not at.exception
    assert any("<img class='nl-avatar'" in m.value for m in at.markdown)

    outro = [n for n in at.sidebar.selectbox[-1].options if n != "Gigio"][0]
    at.sidebar.selectbox[-1].set_value(outro).run()
    hero = [m.value for m in at.markdown if "class='nl-hero'" in m.value][0]
    assert "<img class='nl-avatar'" not in hero and "<span class='nl-avatar'" in hero
