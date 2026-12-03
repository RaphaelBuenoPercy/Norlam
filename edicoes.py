"""
Leitura dos csv de cada edição (usado pelo backend.py e pelo app.py).

Para cadastrar uma nova edição, é só acrescentar uma linha em ARQUIVOS_EDICAO.
Os csv são os exportados pelo Utilitarios.R e ficam na pasta do app.
"""

from pathlib import Path

import pandas as pd

ARQUIVOS_EDICAO = {
    1: "dados.csv",
    2: "dados_ed2.csv",
}

# valor usado no lugar do número da edição para "todas as edições juntas"
TODAS = "todas"


def _localizar(arquivo):
    # procura na pasta de onde o app foi iniciado e, depois, ao lado deste arquivo
    caminho = Path(arquivo)
    if not caminho.exists():
        caminho = Path(__file__).parent / arquivo
    return caminho if caminho.exists() else None


def _ler(edicao):
    arquivo = ARQUIVOS_EDICAO.get(edicao)

    if arquivo is None:
        raise ValueError(
            f"Edição {edicao} não cadastrada. Adicione o csv em ARQUIVOS_EDICAO."
        )

    caminho = _localizar(arquivo)
    if caminho is None:
        raise FileNotFoundError(
            f"Não encontrei '{arquivo}' (edição {edicao}). "
            "Copie o csv exportado pelo Utilitarios.R para a pasta do app."
        )

    dados = pd.read_csv(caminho)

    # o csv da 1ª edição não tem a coluna "edicao"
    if "edicao" not in dados.columns:
        dados["edicao"] = edicao

    return dados


def edicoes_disponiveis():
    """Edições que têm csv na pasta e pelo menos um jogo lançado."""
    ok = []
    for edicao, arquivo in sorted(ARQUIVOS_EDICAO.items()):
        caminho = _localizar(arquivo)
        if caminho is not None and len(pd.read_csv(caminho, nrows=1)) > 0:
            ok.append(edicao)
    return ok


def _separar_goleiros(d):
    """Quem jogou de goleiro numa edição e na linha em outra vira dois jogadores
    ("Nome (GOL)" e "Nome"), para as estatísticas não se misturarem."""
    gol = d["posicao"] == "GOL"
    resumo = d.assign(_gol=gol).groupby("nome_jogador")["_gol"].agg(["any", "all"])
    nos_dois_papeis = resumo.index[resumo["any"] & ~resumo["all"]]

    marca = gol & d["nome_jogador"].isin(nos_dois_papeis)
    d.loc[marca, "nome_jogador"] = d.loc[marca, "nome_jogador"] + " (GOL)"
    return d


def carregar_dados(escopo):
    """escopo: número da edição (1, 2...) ou TODAS."""
    if escopo == TODAS:
        partes = [_ler(e) for e in edicoes_disponiveis()]
        if not partes:
            raise FileNotFoundError(
                "Nenhum csv de edição encontrado. "
                "Copie os csv exportados pelo Utilitarios.R para a pasta do app."
            )
        d = pd.concat(partes, ignore_index=True)
        d = _separar_goleiros(d)
    else:
        d = _ler(int(escopo))

    # número do jogo dentro da edição (para exibir)
    d["jogo_num"] = d["id_jogo"]

    # juntando edições, o id_jogo recomeça em 1 a cada edição: deixa único
    if escopo == TODAS:
        d["id_jogo"] = d["edicao"] * 100 + d["jogo_num"]

    return d
