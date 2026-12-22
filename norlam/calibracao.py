"""Calibração congelada da nota.

A nota de um jogo é: score do jogo (fórmula em notas.py) -> posição desse score dentro de uma
distribuição de REFERÊNCIA -> escala de 3 a 10. A referência não é recalculada a cada leitura:
fica salva em calibracao.json, uma por edição e por grupo (jogadores de linha e goleiros têm
scores em escalas diferentes e nunca são comparados entre si). Por isso:

  * a nota de um jogo só depende dos dados dele e da calibração da sua edição: lançar,
    corrigir ou apagar outro jogo não muda nenhuma nota;
  * uma edição nova usa a calibração da edição congelada mais próxima (a anterior, ou a primeira
    seguinte) até ter a sua; para congelar a dela: python congelar_calibracao.py <edição>.

Se mudar os pesos de _scores_linha/_scores_goleiro (notas.py), aumente VERSAO_FORMULA e congele de novo:
enquanto as versões diferirem, o app avisa e mostra notas provisórias.
"""

import json
from datetime import date
from pathlib import Path

import numpy as np

ARQUIVO = Path(__file__).with_name("calibracao.json")

VERSAO_FORMULA = 2       # versão dos pesos de _scores_linha / _scores_goleiro (notas.py)
MIN_REFERENCIA = 15      # mínimo de jogos por grupo para congelar sem --forcar
GRUPOS = ("linha", "goleiro")


def grupo_do_jogo(posicao):
    return "goleiro" if posicao == "GOL" else "linha"


def nota_por_referencia(scores, referencia):
    """Nota (3 a 10) de cada score: posição dele na distribuição de referência.
    Cada jogo da referência ocupa o meio da sua fatia (empates dividem a mesma posição), então
    nem o melhor nem o pior da referência recebem 10.0 ou 3.0 exatos; só um score fora da
    referência recebe. Entre os pontos da referência a nota é interpolada."""
    # scores iguais até a 9ª casa são o mesmo score: sem isso, um jogo que é exatamente um ponto da
    # referência cairia 1e-16 para um lado ou para o outro conforme a ordem das contas
    ref = np.sort(np.round(np.asarray(referencia, dtype=float), 9))
    if ref.size == 0:
        raise ValueError("calibração sem jogos de referência")
    posicao = (np.arange(ref.size) + 0.5) / ref.size
    unicos, inverso = np.unique(ref, return_inverse=True)
    posicao_media = np.bincount(inverso, weights=posicao) / np.bincount(inverso)
    return 3 + 7 * np.interp(np.round(np.asarray(scores, dtype=float), 9), unicos, posicao_media, left=0.0, right=1.0)


class Calibracoes:
    """As calibrações congeladas lidas de calibracao.json."""

    def __init__(self, caminho=ARQUIVO):
        self.caminho = Path(caminho)
        self.versao = None
        self.edicoes = {}
        if self.caminho.is_file():
            try:
                dados = json.loads(self.caminho.read_text(encoding="utf-8"))
            except ValueError:
                dados = {}
            self.versao = dados.get("versao_formula")
            self.edicoes = {int(e): v for e, v in dados.get("edicoes", {}).items()}

    @property
    def valida(self):
        return bool(self.edicoes) and self.versao == VERSAO_FORMULA

    def origem(self, edicao):
        """Edição cuja calibração vale para `edicao` (ela mesma, a anterior mais próxima ou, se não
        houver, a primeira seguinte). None se não há calibração utilizável."""
        if not self.valida:
            return None
        edicao = int(edicao)
        if edicao in self.edicoes:
            return edicao
        congeladas = sorted(self.edicoes)
        anteriores = [e for e in congeladas if e < edicao]
        return anteriores[-1] if anteriores else congeladas[0]

    def referencia(self, edicao, grupo):
        return self.edicoes[int(edicao)][grupo]


def congelar(edicao, sobrescrever=False, forcar=False, caminho=ARQUIVO):
    """Calcula a calibração da edição com os jogos dela e grava em calibracao.json.
    Devolve {grupo: número de jogos}. Recusa sobrescrever uma calibração já congelada
    (sobrescrever=True) e grupos com poucos jogos (forcar=True)."""
    from .base import Base   # import aqui: base -> notas -> calibracao

    caminho = Path(caminho)
    atuais = Calibracoes(caminho)
    desatualizada = atuais.versao not in (None, VERSAO_FORMULA)
    if desatualizada and not sobrescrever:
        raise ValueError(f"{caminho.name} é da versão {atuais.versao} da fórmula e esta é a {VERSAO_FORMULA}. "
                         "Com --sobrescrever o arquivo é refeito só com esta edição; depois congele de novo "
                         "as outras edições que já estavam congeladas.")
    if int(edicao) in atuais.edicoes and not sobrescrever:
        raise ValueError(f"A {edicao}ª edição já está congelada. Congelar de novo muda as notas dela; "
                         "se é isso mesmo que você quer (ex.: depois de corrigir os dados), use --sobrescrever.")

    B = Base(int(edicao))
    if B.df.empty:
        raise ValueError(f"A {edicao}ª edição não tem jogos.")
    scores = B.calcular_scores()
    grupos = B.df["posicao"].map(grupo_do_jogo)

    novo = {"criada_em": date.today().isoformat()}
    quantos = {}
    for grupo in GRUPOS:
        s = scores[grupos == grupo]
        quantos[grupo] = len(s)
        if len(s) == 0 or (len(s) < MIN_REFERENCIA and not forcar):
            raise ValueError(f"A {edicao}ª edição tem só {len(s)} jogos de {grupo}; para uma calibração "
                             f"estável o ideal é {MIN_REFERENCIA}+. Espere mais jogos ou use --forcar.")
        novo[grupo] = [float(v) for v in sorted(s)]

    edicoes = {} if desatualizada else {str(e): v for e, v in atuais.edicoes.items()}
    edicoes[str(int(edicao))] = novo
    conteudo = {"versao_formula": VERSAO_FORMULA, "edicoes": dict(sorted(edicoes.items(), key=lambda kv: int(kv[0])))}
    caminho.write_text(json.dumps(conteudo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return quantos
