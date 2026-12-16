"""
Leitura dos csv de cada edição.

Os csv (exportados pelo Utilitarios.R) ficam em uma pasta por edição:

    csvs/1/dados.csv      csvs/2/dados.csv      csvs/3/dados.csv ...

A pasta "csvs" é procurada, nesta ordem, em: variável de ambiente NORLAM_CSVS, pasta onde o
app foi iniciado, pasta do app e PASTA_CSVS_PADRAO. Uma edição nova é só criar a pasta com o
número dela (3, 4...). Também vale o formato antigo: dados.csv (1ª) e dados_ed2.csv (2ª...)
soltos na pasta do app.

Ao ler, cada edição é padronizada (padronizacao.py) e validada (validacao.py). Os problemas
encontrados não impedem o app de abrir: voltam junto com os dados (carregar_dados_validados).
"""

import os
import re
import warnings
from pathlib import Path

import pandas as pd

from .padronizacao import converter_numeros, padronizar_rodada, unificar_jogadores
from .validacao import colunas_ausentes, juntar_problemas, validar_edicao

# onde ficam as pastas 1, 2... com os csv de cada edição
PASTA_CSVS_PADRAO = r"C:\Arquivos Rapha\Futebol\Norlam\csvs"

# valor usado no lugar do número da edição para "todas as edições juntas"
TODAS = "todas"

_PASTA_DO_APP = Path(__file__).resolve().parent.parent


def pastas_csvs():
    """Pastas "csvs" que existem, na ordem de busca."""
    candidatas = [Path.cwd() / "csvs", _PASTA_DO_APP / "csvs", Path(PASTA_CSVS_PADRAO)]
    if os.environ.get("NORLAM_CSVS"):
        candidatas.insert(0, Path(os.environ["NORLAM_CSVS"]))
    return [p for p in dict.fromkeys(candidatas) if p.is_dir()]


def _csv_da_pasta(pasta, edicao):
    """csv dos jogadores dentro da pasta da edição (o dados_times*.csv não é este)."""
    for nome in ("dados.csv", f"dados_ed{edicao}.csv"):
        if (pasta / nome).is_file():
            return pasta / nome

    # nome diferente: vale se houver um único csv que não seja o de times
    unicos = [p for p in pasta.glob("*.csv") if "times" not in p.name.lower()]
    return unicos[0] if len(unicos) == 1 else None


def _nome_antigo(edicao):
    return "dados.csv" if edicao == 1 else f"dados_ed{edicao}.csv"


def _localizar(edicao):
    """Caminho do csv da edição, ou None."""
    for raiz in pastas_csvs():
        pasta = raiz / str(edicao)
        if pasta.is_dir():
            caminho = _csv_da_pasta(pasta, edicao)
            if caminho:
                return caminho
            warnings.warn(f"A pasta {pasta} existe, mas não achei o csv dos jogadores "
                          f"(dados.csv ou dados_ed{edicao}.csv).")

    # formato antigo: csv solto na pasta de onde o app foi iniciado ou na pasta do app
    for pasta in (Path.cwd(), _PASTA_DO_APP):
        if (pasta / _nome_antigo(edicao)).is_file():
            return pasta / _nome_antigo(edicao)

    return None


def _edicoes_encontradas():
    """Números de edição que têm pasta (csvs/<n>) ou csv solto no formato antigo."""
    numeros = set()
    for raiz in pastas_csvs():
        numeros |= {int(p.name) for p in raiz.iterdir() if p.is_dir() and p.name.isdigit()}

    for pasta in (Path.cwd(), _PASTA_DO_APP):
        for arquivo in pasta.glob("dados*.csv"):
            if arquivo.name == "dados.csv":
                numeros.add(1)
            achou = re.fullmatch(r"dados_ed(\d+)\.csv", arquivo.name)
            if achou:
                numeros.add(int(achou.group(1)))

    return sorted(numeros)


def _ler(edicao):
    caminho = _localizar(edicao)

    if caminho is None:
        procuradas = [str(p) for p in pastas_csvs()] or [PASTA_CSVS_PADRAO]
        raise FileNotFoundError(
            f"Não encontrei o csv da edição {edicao}. Procurei em "
            f"{', '.join(str(Path(p) / str(edicao)) for p in procuradas)} "
            "(arquivo dados.csv). Use a variável de ambiente NORLAM_CSVS para indicar "
            "outra pasta csvs."
        )

    dados = pd.read_csv(caminho)

    # o csv da 1ª edição não tem a coluna "edicao"
    if "edicao" not in dados.columns:
        dados["edicao"] = edicao

    faltando = colunas_ausentes(dados)
    if faltando:
        raise ValueError(f"O csv da edição {edicao} ({caminho}) não tem as colunas: {', '.join(faltando)}.")

    # tipos e rodada (número + etapa) padronizados, uma edição por vez
    return padronizar_rodada(converter_numeros(dados))


def pasta_fotos():
    """Pasta das fotos dos jogadores (fotos/<id_jogador>.png), ao lado da pasta csvs."""
    raizes = pastas_csvs()
    return (raizes[0].parent if raizes else _PASTA_DO_APP) / "fotos"


def pasta_da_edicao(edicao):
    """Pasta onde está o csv da edição (nela ficam também os arquivos da edição, como a seleção)."""
    caminho = _localizar(edicao)
    return None if caminho is None else caminho.parent


def edicoes_disponiveis():
    """Edições que têm csv e pelo menos um jogo lançado."""
    ok = []
    for edicao in _edicoes_encontradas():
        caminho = _localizar(edicao)
        if caminho is not None and len(pd.read_csv(caminho, nrows=1)) > 0:
            ok.append(edicao)
    return ok


def carregar_dados_validados(escopo):
    """escopo: número da edição (1, 2...) ou TODAS. Devolve (dados, problemas)."""
    if escopo == TODAS:
        edicoes = edicoes_disponiveis()
        if not edicoes:
            raise FileNotFoundError(
                "Nenhum csv de edição encontrado. "
                "Copie os csv exportados pelo Utilitarios.R para a pasta do app."
            )
    else:
        edicoes = [int(escopo)]

    partes = [_ler(e) for e in edicoes]
    # a validação olha cada edição como foi lançada (antes de os nomes serem unificados pelo id)
    problemas = [validar_edicao(p) for p in partes]

    d, avisos_nomes = unificar_jogadores(pd.concat(partes, ignore_index=True))
    problemas.append(avisos_nomes)
    d = d.drop(columns="rodada_original")

    # número do jogo dentro da edição (para exibir)
    d["jogo_num"] = d["id_jogo"]

    # juntando edições, o id_jogo recomeça em 1 a cada edição: deixa único
    if escopo == TODAS:
        d["id_jogo"] = d["edicao"] * 100 + d["jogo_num"]

    return d, juntar_problemas(problemas)


def carregar_dados(escopo):
    """Só os dados (veja carregar_dados_validados para receber também os problemas)."""
    return carregar_dados_validados(escopo)[0]
