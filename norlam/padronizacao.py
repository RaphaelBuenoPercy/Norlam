"""Padronização dos dados lidos: a rodada (número + etapa) e os jogadores (o id é a chave)."""

import pandas as pd

from .validacao import COLUNAS_ESTATISTICAS, COLUNAS_PROBLEMAS

# ---------------------------------------------------------
# RODADA
# `rodada` passa a ser sempre um número (1, 2, 3 nos grupos; 4 semifinais; 5 final e 3º lugar)
# e `etapa` é o nome para mostrar: "Rodada 1", "Semifinal", "3º lugar", "Final".
# Textos antigos ("Semi", "Terceiro Lugar", "Final") viram o número da rodada seguinte
# à última da fase de grupos.
# ---------------------------------------------------------
TEXTOS_SEMI = {"semi", "semis", "semifinal", "semifinais"}
TEXTOS_FINAIS = {"terceiro lugar", "terceiro", "3o lugar", "3º lugar", "final"}

NOMES_MATA_MATA = {2: "Semifinal", 4: "Quartas de final", 8: "Oitavas de final"}


def _numero_da_rodada(valor, ultima_de_grupos):
    if pd.isna(valor):
        return float("nan")
    texto = str(valor).strip().lower()
    try:
        return int(float(texto))
    except ValueError:
        pass
    if texto in TEXTOS_SEMI:
        return ultima_de_grupos + 1
    if texto in TEXTOS_FINAIS:
        return ultima_de_grupos + 2
    return float("nan")


def _etapa(edicao, fase, rodada, finais, jogos_na_rodada):
    if pd.isna(rodada):
        return "Rodada ?"
    rodada = int(rodada)
    if fase == "Grupos":
        return f"Rodada {rodada}"
    if fase == "Final":
        return "Final"
    if (edicao, rodada) in finais:   # mesma rodada da final, mas não é a final
        return "3º lugar"
    return NOMES_MATA_MATA.get(jogos_na_rodada.get((edicao, fase, rodada), 0), "Mata-Mata")


def padronizar_rodada(d):
    """Cria a coluna `etapa`, deixa `rodada` numérica e guarda o valor lido em `rodada_original`
    (usado só na validação). Chame com os dados de uma edição por vez."""
    d = d.copy()
    d["rodada_original"] = d["rodada"]

    numeros = pd.to_numeric(d["rodada"], errors="coerce")
    ultima_de_grupos = int(numeros[d["fase"] == "Grupos"].max()) if (d["fase"] == "Grupos").any() else 3
    d["rodada"] = [_numero_da_rodada(v, ultima_de_grupos) for v in d["rodada"]]

    jogos = d.drop_duplicates(["edicao", "id_jogo"])
    jogos_na_rodada = jogos.groupby(["edicao", "fase", "rodada"]).size().to_dict()
    finais = {(e, r) for e, f, r in zip(jogos["edicao"], jogos["fase"], jogos["rodada"])
              if f == "Final" and pd.notna(r)}

    d["etapa"] = [_etapa(e, f, r, finais, jogos_na_rodada)
                  for e, f, r in zip(d["edicao"], d["fase"], d["rodada"])]

    if d["rodada"].notna().all():
        d["rodada"] = d["rodada"].astype(int)
    return d


# ---------------------------------------------------------
# JOGADORES
# O id_jogador é fixo por pessoa. O nome mostrado no app vem do id: o nome mais usado na
# edição mais recente em que a pessoa aparece. Assim "Matheusinho" e "Matheuzinho" viram
# o mesmo jogador, e nomes iguais com ids diferentes continuam sendo duas pessoas.
# ---------------------------------------------------------

def unificar_jogadores(d):
    """Devolve (dados, problemas). O nome de cada jogador passa a ser derivado do id:
    - o mesmo id com nomes diferentes (entre edições) usa um nome só;
    - ids diferentes com o mesmo nome ganham "#id" para não se misturarem;
    - quem foi goleiro em uma edição e jogou na linha em outra vira dois: "Nome (GOL)" e "Nome"."""
    d = d.copy()
    problemas = []
    if d.empty:
        return d, pd.DataFrame(columns=COLUNAS_PROBLEMAS)

    por_nome = (d.groupby(["id_jogador", "nome_jogador"])
                .agg(ultima=("edicao", "max"), jogos=("edicao", "size")).reset_index()
                .sort_values(["id_jogador", "ultima", "jogos"], ascending=[True, False, False]))
    canonico = por_nome.drop_duplicates("id_jogador").set_index("id_jogador")["nome_jogador"]

    # ids diferentes com o mesmo nome: desambigua
    repetidos = canonico[canonico.duplicated(keep=False)]
    for nome, ids in repetidos.groupby(repetidos).groups.items():
        for id_ in ids:
            canonico[id_] = f"{nome} #{id_}"

    # nome diferente entre edições (dentro de uma edição, a validação já avisa)
    por_edicao = d.groupby(["id_jogador", "edicao"])["nome_jogador"].agg(lambda s: set(s))
    for (id_, ed), nomes in por_edicao.items():
        if len(nomes) == 1 and next(iter(nomes)) != canonico[id_].split(" #")[0]:
            problemas.append({
                "nivel": "aviso", "edicao": ed, "id_jogo": None, "time": None, "jogador": canonico[id_],
                "mensagem": f"id_jogador {id_} se chama '{next(iter(nomes))}' na {ed}ª edição; "
                            f"o app usa '{canonico[id_]}'."})

    d["nome_jogador"] = d["id_jogador"].map(canonico)

    gol = d["posicao"] == "GOL"
    papeis = d.assign(_gol=gol).groupby("id_jogador")["_gol"].agg(["any", "all"])
    nos_dois_papeis = papeis.index[papeis["any"] & ~papeis["all"]]
    marca = gol & d["id_jogador"].isin(nos_dois_papeis)
    d.loc[marca, "nome_jogador"] = d.loc[marca, "nome_jogador"] + " (GOL)"

    return d, (pd.DataFrame(problemas)[COLUNAS_PROBLEMAS] if problemas
               else pd.DataFrame(columns=COLUNAS_PROBLEMAS))


def converter_numeros(d):
    """Estatísticas e placares viram número (o que não for número fica vazio e a validação avisa)."""
    d = d.copy()
    for coluna in COLUNAS_ESTATISTICAS + ["placar_time", "placar_adv", "id_jogador", "id_jogo"]:
        if coluna in d.columns:
            d[coluna] = pd.to_numeric(d[coluna], errors="coerce")
    return d
