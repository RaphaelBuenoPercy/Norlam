"""Onde ficam os arquivos que o admin grava pelo app: a seleção da edição e as fotos dos jogadores.

Os arquivos têm um nome lógico ("selecoes/selecao_ed2.json", "hall/hall_ed2.json", "fotos/12.png") e
podem ficar em:

  * disco local (padrão): ao lado dos csv. No Streamlit Cloud o disco é apagado quando o app
    reinicia, então serve para uso no computador;
  * GitHub: numa branch própria do seu repositório (padrão "dados"). Como não é a branch que o
    Streamlit publica, gravar lá não reinicia o app, e o histórico do git vira o backup.

O GitHub é usado quando GITHUB_REPO ("dono/repositorio") e GITHUB_TOKEN estão definidos (nos
Secrets do Streamlit ou como variáveis de ambiente); GITHUB_BRANCH_DADOS muda o nome da branch.
Este módulo não usa Streamlit.
"""

import base64
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache

from .leitura import pasta_da_edicao, pasta_fotos

CHAVES_DE_CONFIGURACAO = ("GITHUB_REPO", "GITHUB_TOKEN", "GITHUB_BRANCH_DADOS")
BRANCH_PADRAO = "dados"
SEGUNDOS_EM_CACHE = 60


class ErroArmazenamento(OSError):
    """Não deu para ler ou gravar (a mensagem já vem em português, pronta para mostrar)."""


# ---------------------------------------------------------
# disco local
# ---------------------------------------------------------

class ArmazenamentoLocal:
    def descricao(self):
        return "disco local (no Streamlit Cloud ele é apagado quando o app reinicia)"

    @staticmethod
    def _caminho(chave):
        tipo, _, nome = chave.partition("/")
        if tipo == "fotos":
            return pasta_fotos() / nome
        achou = None
        if tipo in ("selecoes", "hall"):
            achou = re.fullmatch(r"(?:selecao|hall)_ed(\d+)\.json", nome)
        if achou:                      # seleção e hall ficam na pasta do csv da edição
            pasta = pasta_da_edicao(int(achou.group(1)))
            return None if pasta is None else pasta / nome
        raise ValueError(f"Arquivo desconhecido: {chave!r}")

    def ler(self, chave, ttl=None):
        caminho = self._caminho(chave)
        return caminho.read_bytes() if caminho is not None and caminho.is_file() else None

    def listar(self, prefixo, ttl=None):
        """Nomes dos arquivos de uma pasta lógica ("fotos")."""
        if prefixo != "fotos":
            return set()
        pasta = pasta_fotos()
        return {p.name for p in pasta.iterdir() if p.is_file()} if pasta.is_dir() else set()

    def escrever(self, chave, dados, mensagem=""):
        caminho = self._caminho(chave)
        if caminho is None:
            raise ErroArmazenamento(f"Não encontrei a pasta para gravar {chave}.")
        caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = caminho.with_suffix(caminho.suffix + ".tmp")
        temporario.write_bytes(dados)
        temporario.replace(caminho)    # troca de uma vez: nunca fica um arquivo pela metade

    def apagar(self, chave, mensagem=""):
        caminho = self._caminho(chave)
        if caminho is not None and caminho.is_file():
            caminho.unlink()
            return True
        return False

    def limpar_cache(self):
        pass


# ---------------------------------------------------------
# GitHub (API de conteúdo do repositório, numa branch própria)
# ---------------------------------------------------------

def _http(metodo, url, cabecalhos, dados):
    """(status, json ou None). Só a biblioteca padrão: não precisa instalar nada."""
    pedido = urllib.request.Request(url, data=dados, headers=cabecalhos, method=metodo)
    try:
        with urllib.request.urlopen(pedido, timeout=15) as resposta:
            status, corpo = resposta.status, resposta.read()
    except urllib.error.HTTPError as erro:
        status, corpo = erro.code, erro.read()
    except (urllib.error.URLError, TimeoutError) as erro:
        raise ErroArmazenamento(f"Não consegui falar com o GitHub ({erro}).") from None
    try:
        return status, (json.loads(corpo) if corpo else None)
    except ValueError:
        return status, None


class ArmazenamentoGitHub:
    API = "https://api.github.com"

    def __init__(self, repositorio, token, branch=BRANCH_PADRAO, ttl=SEGUNDOS_EM_CACHE, transporte=None):
        if repositorio.count("/") != 1:
            raise ValueError('GITHUB_REPO precisa ser "dono/repositorio".')
        self.repositorio, self.token, self.branch, self.ttl = repositorio, token, branch, ttl
        self._transporte = transporte or _http
        self._cache = {}              # chave -> (instante, bytes ou None)
        self._branch_existe = False

    def descricao(self):
        return f"GitHub ({self.repositorio}, branch {self.branch})"

    # ---------- chamadas ----------

    def _api(self, metodo, caminho, corpo=None):
        cabecalhos = {"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                      "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "norlam-app"}
        dados = None
        if corpo is not None:
            dados = json.dumps(corpo).encode("utf-8")
            cabecalhos["Content-Type"] = "application/json"
        return self._transporte(metodo, self.API + caminho, cabecalhos, dados)

    def _erro(self, status, resposta):
        if status == 401:
            return ErroArmazenamento("O token do GitHub é inválido ou expirou (confira GITHUB_TOKEN).")
        if status == 403:
            return ErroArmazenamento("O token do GitHub não tem permissão: ele precisa de "
                                     "Contents (leitura e escrita) neste repositório.")
        if status == 404:
            return ErroArmazenamento("Repositório não encontrado: confira GITHUB_REPO e se o token "
                                     "tem acesso a ele.")
        detalhe = (resposta or {}).get("message", "") if isinstance(resposta, dict) else ""
        return ErroArmazenamento(f"O GitHub respondeu {status}. {detalhe}".strip())

    def _caminho_conteudo(self, chave):
        return f"/repos/{self.repositorio}/contents/{urllib.parse.quote(chave)}"

    def _ler_remoto(self, chave):
        """(bytes, sha) do arquivo na branch, ou (None, None) se não existe."""
        status, resposta = self._api("GET", f"{self._caminho_conteudo(chave)}?ref={urllib.parse.quote(self.branch)}")
        if status == 404:
            return None, None
        if status != 200 or not isinstance(resposta, dict):
            raise self._erro(status, resposta)
        if resposta.get("content") is None:
            raise ErroArmazenamento(f"{chave} é grande demais para ler pela API (limite de 1 MB).")
        return base64.b64decode(resposta["content"]), resposta["sha"]

    def _garantir_branch(self):
        """Cria a branch de dados (a partir da branch principal) se ela ainda não existe."""
        if self._branch_existe:
            return
        status, resposta = self._api("GET", f"/repos/{self.repositorio}/git/ref/heads/{urllib.parse.quote(self.branch)}")
        if status == 404:
            status, repo = self._api("GET", f"/repos/{self.repositorio}")
            if status != 200:
                raise self._erro(status, repo)
            status, base = self._api("GET", f"/repos/{self.repositorio}/git/ref/heads/{repo['default_branch']}")
            if status != 200:
                raise self._erro(status, base)
            status, resposta = self._api("POST", f"/repos/{self.repositorio}/git/refs",
                                         {"ref": f"refs/heads/{self.branch}", "sha": base["object"]["sha"]})
            if status not in (200, 201):
                raise self._erro(status, resposta)
        elif status != 200:
            raise self._erro(status, resposta)
        self._branch_existe = True

    # ---------- interface comum ----------

    def _em_cache(self, chave, ttl):
        guardado = self._cache.get(chave)
        if guardado and time.monotonic() - guardado[0] < (self.ttl if ttl is None else ttl):
            return guardado
        return None

    def ler(self, chave, ttl=None):
        """Bytes do arquivo (ou None). `ttl`: quantos segundos valem a cópia em memória (padrão: self.ttl)."""
        guardado = self._em_cache(chave, ttl)
        if guardado:
            return guardado[1]
        dados, _ = self._ler_remoto(chave)
        self._cache[chave] = (time.monotonic(), dados)
        return dados

    def listar(self, prefixo, ttl=None):
        """Nomes dos arquivos de uma pasta da branch de dados (uma chamada só, em vez de uma por arquivo)."""
        chave = ("listar", prefixo)
        guardado = self._em_cache(chave, ttl)
        if guardado:
            return guardado[1]
        status, resposta = self._api("GET", f"{self._caminho_conteudo(prefixo)}?ref={urllib.parse.quote(self.branch)}")
        if status == 404:
            nomes = set()
        elif status == 200 and isinstance(resposta, list):
            nomes = {item["name"] for item in resposta if item.get("type") == "file"}
        else:
            raise self._erro(status, resposta)
        self._cache[chave] = (time.monotonic(), nomes)
        return nomes

    def _esquecer_pasta(self, chave):
        self._cache.pop(("listar", chave.rpartition("/")[0]), None)

    def escrever(self, chave, dados, mensagem=""):
        self._garantir_branch()
        for tentativa in range(2):
            _, sha = self._ler_remoto(chave)
            corpo = {"message": mensagem or f"Atualiza {chave} pelo app", "branch": self.branch,
                     "content": base64.b64encode(dados).decode("ascii")}
            if sha:
                corpo["sha"] = sha
            status, resposta = self._api("PUT", self._caminho_conteudo(chave), corpo)
            if status in (200, 201):
                self._cache[chave] = (time.monotonic(), dados)
                self._esquecer_pasta(chave)
                return
            if status in (409, 422) and tentativa == 0:    # alguém gravou no meio: lê o sha de novo
                continue
            raise self._erro(status, resposta)

    def apagar(self, chave, mensagem=""):
        _, sha = self._ler_remoto(chave)
        if sha is None:
            self._cache[chave] = (time.monotonic(), None)
            return False
        status, resposta = self._api("DELETE", self._caminho_conteudo(chave), {
            "message": mensagem or f"Remove {chave} pelo app", "sha": sha, "branch": self.branch})
        if status != 200:
            raise self._erro(status, resposta)
        self._cache[chave] = (time.monotonic(), None)
        self._esquecer_pasta(chave)
        return True

    def limpar_cache(self):
        self._cache.clear()


# ---------------------------------------------------------
# escolha
# ---------------------------------------------------------

_LOCAL = ArmazenamentoLocal()


@lru_cache(maxsize=None)
def _github(repositorio, token, branch):
    return ArmazenamentoGitHub(repositorio, token, branch)     # uma instância só: o cache é compartilhado


def armazenamento_do_ambiente(config=None):
    """GitHub se GITHUB_REPO e GITHUB_TOKEN estiverem definidos (em `config`, um dict, ou nas
    variáveis de ambiente); senão, o disco local."""
    valores = {k: os.environ.get(k) for k in CHAVES_DE_CONFIGURACAO}
    valores.update({k: v for k, v in (config or {}).items() if v})
    if valores["GITHUB_REPO"] and valores["GITHUB_TOKEN"]:
        return _github(str(valores["GITHUB_REPO"]).strip(), str(valores["GITHUB_TOKEN"]).strip(),
                       str(valores["GITHUB_BRANCH_DADOS"] or BRANCH_PADRAO).strip())
    return _LOCAL
