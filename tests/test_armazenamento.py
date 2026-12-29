"""Testes do armazenamento (disco local e GitHub, com um GitHub de mentira) e das gravações do admin
(pytest tests/test_armazenamento.py)."""

import base64
import json
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from norlam import Base
from norlam.armazenamento import (ArmazenamentoGitHub, ArmazenamentoLocal, ErroArmazenamento,
                                  armazenamento_do_ambiente)


class GitHubFalso:
    """Imita só o que o app usa da API do GitHub: repositório, branch (ref) e conteúdo de arquivos."""

    def __init__(self, token="segredo", falhar_primeiro_put=False):
        self.token, self.falhar_primeiro_put = token, falhar_primeiro_put
        self.branches = {"main": {}}              # branch -> {caminho: (bytes, sha)}
        self.chamadas, self._n = [], 0

    def _sha(self):
        self._n += 1
        return f"sha{self._n}"

    def __call__(self, metodo, url, cabecalhos, dados):
        self.chamadas.append((metodo, url))
        if cabecalhos["Authorization"] != f"Bearer {self.token}":
            return 401, {"message": "Bad credentials"}
        partes = urllib.parse.urlparse(url)
        caminho, consulta = urllib.parse.unquote(partes.path), urllib.parse.parse_qs(partes.query)
        corpo = json.loads(dados) if dados else None

        if caminho == "/repos/dono/repo":
            return 200, {"default_branch": "main"}
        achou = re.fullmatch(r"/repos/dono/repo/git/ref/heads/(.+)", caminho)
        if achou:
            nome = achou.group(1)
            return (200, {"object": {"sha": f"cabeca-{nome}"}}) if nome in self.branches else (404, {"message": "Not Found"})
        if caminho == "/repos/dono/repo/git/refs" and metodo == "POST":
            self.branches[corpo["ref"].split("/")[-1]] = dict(self.branches["main"])
            return 201, {}
        achou = re.fullmatch(r"/repos/dono/repo/contents/(.+)", caminho)
        if not achou:
            return 404, {"message": "Not Found"}
        arquivo = achou.group(1)

        if metodo == "GET":
            branch = self.branches.get(consulta["ref"][0], {})
            if arquivo not in branch:
                dentro = [c for c in branch if c.startswith(arquivo + "/")]          # pasta: lista os arquivos
                if dentro:
                    return 200, [{"name": c.split("/", 1)[1], "type": "file", "path": c} for c in dentro]
                return 404, {"message": "Not Found"}
            conteudo, sha = branch[arquivo]
            return 200, {"content": base64.encodebytes(conteudo).decode(), "sha": sha}

        branch = self.branches.get(corpo["branch"])
        if branch is None:
            return 404, {"message": "Branch not found"}
        existente = branch.get(arquivo)
        if metodo == "PUT":
            if self.falhar_primeiro_put:
                self.falhar_primeiro_put = False
                return 409, {"message": "conflict"}
            if existente and corpo.get("sha") != existente[1]:
                return 409, {"message": "sha does not match"}
            branch[arquivo] = (base64.b64decode(corpo["content"]), self._sha())
            return (200 if existente else 201), {}
        if metodo == "DELETE":
            if not existente or corpo.get("sha") != existente[1]:
                return 409, {"message": "sha does not match"}
            del branch[arquivo]
            return 200, {}
        return 405, {}


def github(falso=None, ttl=60, **k):
    falso = falso or GitHubFalso(**k)
    return ArmazenamentoGitHub("dono/repo", "segredo", "dados", ttl=ttl, transporte=falso), falso


# ---------- GitHub ----------

def test_ler_arquivo_que_nao_existe_nao_cria_branch():
    arm, falso = github()
    assert arm.ler("fotos/1.png") is None
    assert "dados" not in falso.branches and not any(m == "POST" for m, _ in falso.chamadas)


def test_escrever_cria_a_branch_de_dados_e_outra_instancia_le():
    arm, falso = github()
    arm.escrever("selecoes/selecao_ed2.json", b'{"a": 1}', "msg")
    assert "dados" in falso.branches and "main" in falso.branches
    assert "selecoes/selecao_ed2.json" not in falso.branches["main"]            # a branch publicada não é tocada
    outro, _ = github(falso)
    assert outro.ler("selecoes/selecao_ed2.json") == b'{"a": 1}'


def test_sobrescrever_e_apagar():
    arm, falso = github()
    arm.escrever("fotos/7.png", b"v1")
    arm.escrever("fotos/7.png", b"v2")                                       # precisa do sha: não pode dar conflito
    assert github(falso)[0].ler("fotos/7.png") == b"v2"
    assert arm.apagar("fotos/7.png") is True and arm.ler("fotos/7.png") is None
    assert github(falso)[0].ler("fotos/7.png") is None
    assert arm.apagar("fotos/7.png") is False


def test_leitura_fica_em_cache_e_a_gravacao_atualiza_o_cache():
    arm, falso = github(ttl=60)
    arm.escrever("fotos/1.png", b"x")
    antes = len(falso.chamadas)
    assert arm.ler("fotos/1.png") == b"x" and arm.ler("fotos/1.png") == b"x"
    assert len(falso.chamadas) == antes                                      # nenhuma ida à API
    sem_cache, _ = github(falso, ttl=0)
    sem_cache.ler("fotos/1.png")
    sem_cache.ler("fotos/1.png")
    assert sum(1 for m, u in falso.chamadas[antes:] if m == "GET") == 2


def test_conflito_na_gravacao_tenta_de_novo():
    arm, falso = github(falhar_primeiro_put=True)
    arm.escrever("fotos/2.png", b"ok")
    assert github(falso)[0].ler("fotos/2.png") == b"ok"


def test_token_errado_da_mensagem_clara():
    arm, _ = github(GitHubFalso(token="outro"))
    with pytest.raises(ErroArmazenamento, match="token"):
        arm.ler("fotos/1.png")
    with pytest.raises(OSError):        # a interface captura OSError
        arm.escrever("fotos/1.png", b"x")


def test_repositorio_mal_escrito():
    with pytest.raises(ValueError, match="dono/repositorio"):
        ArmazenamentoGitHub("so-o-nome", "t")


def test_a_escolha_do_armazenamento_vem_da_configuracao(monkeypatch):
    for chave in ("GITHUB_REPO", "GITHUB_TOKEN", "GITHUB_BRANCH_DADOS"):
        monkeypatch.delenv(chave, raising=False)
    assert isinstance(armazenamento_do_ambiente(), ArmazenamentoLocal)
    assert isinstance(armazenamento_do_ambiente({"GITHUB_REPO": "dono/repo"}), ArmazenamentoLocal)   # falta o token
    gh = armazenamento_do_ambiente({"GITHUB_REPO": "dono/repo", "GITHUB_TOKEN": "t"})
    assert isinstance(gh, ArmazenamentoGitHub) and gh.branch == "dados"
    monkeypatch.setenv("GITHUB_REPO", "dono/repo")
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    monkeypatch.setenv("GITHUB_BRANCH_DADOS", "meus-dados")
    assert armazenamento_do_ambiente().branch == "meus-dados"
    assert armazenamento_do_ambiente() is armazenamento_do_ambiente()     # uma instância só (cache compartilhado)


# ---------- seleção e fotos usando o armazenamento ----------

@pytest.fixture
def B(tmp_path, monkeypatch):
    if not (RAIZ / "csvs" / "1" / "dados.csv").exists():
        pytest.skip("sem csvs/1/dados.csv")
    pasta = tmp_path / "csvs" / "1"
    pasta.mkdir(parents=True)
    shutil.copy(RAIZ / "csvs" / "1" / "dados.csv", pasta / "dados.csv")
    monkeypatch.setenv("NORLAM_CSVS", str(tmp_path / "csvs"))
    arm, falso = github()
    base = Base(1, armazenamento=arm)
    base.falso = falso
    return base


def test_selecao_da_edicao_vai_para_o_github_e_nao_para_o_disco(B, tmp_path):
    jog = B.jogadores_da_edicao(1)
    gol = int(jog[jog["grupo"] == "goleiro"]["id_jogador"].iloc[0])
    linha = [int(i) for i in jog[jog["grupo"] == "linha"]["id_jogador"].iloc[:10]]
    assert B.salvar_selecao_edicao(1, gol, linha) == "selecoes/selecao_ed1.json"

    assert "selecoes/selecao_ed1.json" in B.falso.branches["dados"]
    assert not list(tmp_path.rglob("selecao_ed1.json"))                       # nada no disco local
    sel = B.selecao_da_edicao(1)
    assert len(sel) == 11 and set(sel["id_jogador"]) == {gol, *linha}


def test_foto_do_jogador_vai_para_o_github(B):
    assert B.foto_do_jogador("Gigio") is None
    B.salvar_foto_jogador("Gigio", b"png-de-mentira")
    assert B.falso.branches["dados"][f"fotos/{B.id_do_jogador('Gigio')}.png"][0] == b"png-de-mentira"
    assert B.foto_do_jogador("Gigio") == b"png-de-mentira"
    assert B.remover_foto_jogador("Gigio") and B.foto_do_jogador("Gigio") is None


def test_erro_do_github_ao_salvar_nao_grava_nada_e_levanta_oserror(B):
    B.armazenamento.token = "token-errado"
    jog = B.jogadores_da_edicao(1)
    with pytest.raises(OSError):
        B.salvar_selecao_edicao(1, None, [int(jog[jog["grupo"] == "linha"]["id_jogador"].iloc[0])])
    assert B.falso.branches == {"main": {}}
