"""Congela a calibração da nota de uma edição (grava norlam/calibracao.json).

Use quando a edição terminar (ou depois de corrigir dados de uma edição já congelada):

    python congelar_calibracao.py 2
    python congelar_calibracao.py 1 --sobrescrever    # refaz uma edição já congelada
    python congelar_calibracao.py 3 --forcar          # com poucos jogos (calibração instável)
    python congelar_calibracao.py --mostrar           # o que está congelado

Depois de congelar, guarde o calibracao.json junto com o código (ele faz parte do projeto).
"""

import argparse
import sys

from norlam.calibracao import Calibracoes, congelar


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("edicao", type=int, nargs="?", help="número da edição")
    ap.add_argument("--sobrescrever", action="store_true", help="refaz uma calibração já congelada")
    ap.add_argument("--forcar", action="store_true", help="aceita grupos com poucos jogos")
    ap.add_argument("--mostrar", action="store_true", help="lista as calibrações congeladas")
    args = ap.parse_args()

    if args.mostrar or args.edicao is None:
        cal = Calibracoes()
        print(f"versão da fórmula no arquivo: {cal.versao}")
        for ed, dados in sorted(cal.edicoes.items()):
            print(f"{ed}ª edição ({dados.get('criada_em', '?')}): "
                  f"{len(dados['linha'])} jogos de linha, {len(dados['goleiro'])} de goleiro")
        return 0

    try:
        quantos = congelar(args.edicao, sobrescrever=args.sobrescrever, forcar=args.forcar)
    except ValueError as erro:
        print(f"Não congelei: {erro}")
        return 1
    print(f"{args.edicao}ª edição congelada: {quantos['linha']} jogos de linha e {quantos['goleiro']} de goleiro.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
