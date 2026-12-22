"""Validação dos dados lançados, feita sempre que os csv são lidos.

Cada problema vira uma linha de um DataFrame (veja COLUNAS_PROBLEMAS). Nada é corrigido
nem bloqueado aqui: o app mostra a lista na barra lateral e quem decide é você.

Níveis:
  erro   valor impossível ou dado contraditório (ex.: passes certos > passes totais)
  aviso  pode ser legítimo (ex.: gols do time diferente do placar, por causa de gol contra)

Para criar uma regra nova: se for "A não pode passar de B", acrescente o par em REGRAS_LINHA;
se envolver várias linhas (um time, um jogo), acrescente uma função `_regras_...` e chame-a
em `validar_edicao`.
"""

import pandas as pd

COLUNAS_PROBLEMAS = ["nivel", "edicao", "id_jogo", "time", "jogador", "mensagem"]

FASES_CONHECIDAS = ("Grupos", "Mata-Mata", "Final")

COLUNAS_ESTATISTICAS = [
    "passes_totais", "passes_certos", "chances_criadas",
    "desarmes", "interceptacoes", "bloqueios",
    "posse_ganha", "posse_perdida",
    "tentativas_defesa", "defesas", "tentativas_defesas_dificies", "defesas_dificies",
    "chutes_tentados", "chutes_no_gol", "boas_chances", "boas_chances_convertidas",
    "dribles_tentados", "dribles", "dribles_sofridos_tentados", "dribles_sofridos",
    "gols", "assists", "pre_ast",
]

COLUNAS_OBRIGATORIAS = (["id_jogo", "fase", "rodada", "placar_time", "placar_adv", "time",
                         "id_jogador", "nome_jogador", "posicao"] + COLUNAS_ESTATISTICAS)

# (nível, "menor", "maior"): o primeiro valor não pode passar do segundo, na mesma linha
REGRAS_LINHA = [
    ("erro", "passes_certos", "passes_totais"),
    ("erro", "chutes_no_gol", "chutes_tentados"),
    ("erro", "boas_chances_convertidas", "boas_chances"),
    ("erro", "dribles", "dribles_tentados"),
    ("erro", "dribles_sofridos", "dribles_sofridos_tentados"),
    ("erro", "defesas", "tentativas_defesa"),
    ("erro", "defesas_dificies", "tentativas_defesas_dificies"),
    ("erro", "tentativas_defesas_dificies", "tentativas_defesa"),
    ("aviso", "gols", "chutes_no_gol"),   # gol sem chute no gol: esqueceu de lançar o chute?
]


def colunas_ausentes(d):
    return [c for c in COLUNAS_OBRIGATORIAS if c not in d.columns]


def _lista(valores):
    return ", ".join(str(v) for v in valores)


def validar_edicao(d):
    """Confere os dados de UMA edição (a coluna `rodada` já padronizada).
    Devolve um DataFrame de problemas (vazio quando está tudo certo)."""
    problemas = []

    def add(nivel, mensagem, edicao=None, id_jogo=None, time=None, jogador=None):
        problemas.append({"nivel": nivel, "edicao": edicao, "id_jogo": id_jogo,
                          "time": time, "jogador": jogador, "mensagem": mensagem})

    def dono(linha):
        return dict(edicao=linha["edicao"], id_jogo=linha["id_jogo"], time=linha["time"],
                    jogador=linha["nome_jogador"])

    if d.empty:
        return pd.DataFrame(columns=COLUNAS_PROBLEMAS)

    # ---------- uma linha (jogador em um jogo) ----------
    # cada regra é uma máscara sobre a tabela inteira; só as linhas com problema viram mensagem
    def linhas(mascara):
        return d[mascara].to_dict("records") if mascara.any() else []

    colunas_numericas = COLUNAS_ESTATISTICAS + ["placar_time", "placar_adv"]
    vazias = d[colunas_numericas].isna()
    for posicao_, linha in zip(vazias.index[vazias.any(axis=1)], linhas(vazias.any(axis=1))):
        add("erro", f"campo vazio ou inválido: {_lista(vazias.columns[vazias.loc[posicao_]])}", **dono(linha))

    for linha in linhas(d["rodada"].isna()):
        add("erro", f"rodada não reconhecida: {linha.get('rodada_original')!r}", **dono(linha))

    negativas = d[COLUNAS_ESTATISTICAS] < 0
    for posicao_, linha in zip(negativas.index[negativas.any(axis=1)], linhas(negativas.any(axis=1))):
        add("erro", f"valor negativo: {_lista(negativas.columns[negativas.loc[posicao_]])}", **dono(linha))

    for nivel, menor, maior in REGRAS_LINHA:
        for linha in linhas(d[menor] > d[maior]):
            add(nivel, f"{menor} ({linha[menor]:g}) maior que {maior} ({linha[maior]:g})", **dono(linha))

    for linha in linhas(d["posicao"].isna()):
        add("aviso", "jogador sem posição", **dono(linha))
    for linha in linhas((d["posicao"].notna()) & (d["posicao"] != "GOL") & (d["tentativas_defesa"] > 0)):
        add("aviso", f"jogador de linha ({linha['posicao']}) com tentativas de defesa "
                     f"({linha['tentativas_defesa']:g}): estava no gol?", **dono(linha))

    for linha in d[~d["fase"].isin(FASES_CONHECIDAS)].drop_duplicates(["id_jogo", "fase"]).to_dict("records"):
        add("aviso", f"fase desconhecida: {linha['fase']!r} (esperado: {_lista(FASES_CONHECIDAS)})",
            edicao=linha["edicao"], id_jogo=linha["id_jogo"])

    # ---------- jogadores: o id é a chave ----------
    repetidas = d[d.duplicated(["id_jogo", "id_jogador"], keep=False)]
    for linha in repetidas.drop_duplicates(["id_jogo", "id_jogador"]).to_dict("records"):
        add("erro", f"id_jogador {linha['id_jogador']} lançado mais de uma vez no jogo", **dono(linha))

    n_nomes = d.groupby("id_jogador")["nome_jogador"].nunique()
    for id_ in n_nomes.index[n_nomes > 1]:
        g = d[d["id_jogador"] == id_]
        nomes = g.groupby("nome_jogador")["id_jogo"].agg(lambda s: sorted(set(s)))
        partes = " e ".join(f"'{n}' (jogo {_lista(j)})" for n, j in nomes.items())
        add("erro", f"id_jogador {id_} aparece com nomes diferentes: {partes}. "
                    "O app vai usar o nome mais frequente; confira o id.",
            edicao=g["edicao"].iloc[0], jogador=nomes.index[0])

    n_ids = d.groupby("nome_jogador")["id_jogador"].nunique()
    for nome in n_ids.index[n_ids > 1]:
        g = d[d["nome_jogador"] == nome]
        ids = sorted(g["id_jogador"].dropna().unique())
        add("aviso", f"o nome '{nome}' é usado por ids diferentes ({_lista(ids)}): "
                     "são pessoas diferentes?", edicao=g["edicao"].iloc[0], jogador=nome)

    # ---------- um time em um jogo ----------
    blocos = d.assign(_goleiro=(d["posicao"] == "GOL")).groupby(["id_jogo", "time"]).agg(
        edicao=("edicao", "first"), placar=("placar_time", "first"), n_placar=("placar_time", "nunique"),
        n_adv=("placar_adv", "nunique"), gols=("gols", "sum"), goleiros=("_goleiro", "sum"))

    def blocos_com(mascara):
        for (id_jogo, time), b in blocos[mascara].iterrows():
            yield b, dict(edicao=b["edicao"], id_jogo=id_jogo, time=time)

    for b, base in blocos_com((blocos["n_placar"] > 1) | (blocos["n_adv"] > 1)):
        add("erro", "placar diferente entre as linhas do mesmo time", **base)
    for b, base in blocos_com(blocos["placar"].notna() & (blocos["gols"] != blocos["placar"])):
        add("aviso", f"soma dos gols dos jogadores ({b['gols']:g}) diferente do placar ({b['placar']:g}). "
                     "Se foi gol contra, pode ignorar.", **base)
    for b, base in blocos_com(blocos["goleiros"] != 1):
        add("aviso", f"{int(b['goleiros'])} goleiros lançados (esperado: 1)", **base)

    # ---------- um jogo inteiro ----------
    n_times = d.groupby("id_jogo")["time"].nunique()
    edicao_do_jogo = d.drop_duplicates("id_jogo").set_index("id_jogo")["edicao"]
    for id_jogo in n_times.index[n_times > 2]:
        times = list(dict.fromkeys(d.loc[d["id_jogo"] == id_jogo, "time"]))
        add("erro", f"{len(times)} times no mesmo jogo: {_lista(times)}", edicao=edicao_do_jogo[id_jogo], id_jogo=id_jogo)
    for id_jogo in n_times.index[n_times == 1]:
        time = d.loc[d["id_jogo"] == id_jogo, "time"].iloc[0]
        add("aviso", f"só o time {time} foi lançado neste jogo", edicao=edicao_do_jogo[id_jogo], id_jogo=id_jogo)

    # jogos com dois times: a primeira linha de cada time (na ordem em que foram lançados)
    primeiras = d[d["id_jogo"].isin(n_times.index[n_times == 2])].drop_duplicates(["id_jogo", "time"])
    a = primeiras.groupby("id_jogo").nth(0).set_index("id_jogo")
    b = primeiras.groupby("id_jogo").nth(1).set_index("id_jogo")
    nao_bate = ~((a["placar_time"] == b["placar_adv"]) & (a["placar_adv"] == b["placar_time"]))
    for id_jogo in a.index[nao_bate]:
        x, y = a.loc[id_jogo], b.loc[id_jogo]
        add("erro", f"placar não bate: {x['time']} {x['placar_time']:g} x {x['placar_adv']:g} "
                    f"mas {y['time']} {y['placar_time']:g} x {y['placar_adv']:g}",
            edicao=x["edicao"], id_jogo=id_jogo)
    for coluna in ("fase", "rodada"):
        diferente = ~((a[coluna] == b[coluna]) | (a[coluna].isna() & b[coluna].isna()))
        for id_jogo in a.index[diferente]:
            valores = sorted([(a.loc[id_jogo, "time"], a.loc[id_jogo, coluna]),
                              (b.loc[id_jogo, "time"], b.loc[id_jogo, coluna])])
            add("erro", f"{coluna} diferente entre os times: " + ", ".join(f"{t} = {v}" for t, v in valores),
                edicao=a.loc[id_jogo, "edicao"], id_jogo=id_jogo)

    if not problemas:
        return pd.DataFrame(columns=COLUNAS_PROBLEMAS)
    return pd.DataFrame(problemas)[COLUNAS_PROBLEMAS]


def juntar_problemas(lista):
    """Junta as listas de problemas (erros primeiro, depois por edição e jogo)."""
    lista = [p for p in lista if p is not None and not p.empty]
    if not lista:
        return pd.DataFrame(columns=COLUNAS_PROBLEMAS)
    todos = pd.concat(lista, ignore_index=True)
    todos["_ordem"] = (todos["nivel"] != "erro").astype(int)
    return (todos.sort_values(["_ordem", "edicao", "id_jogo"], kind="stable", na_position="first")
            .drop(columns="_ordem").reset_index(drop=True))
