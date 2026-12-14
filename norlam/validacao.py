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
    for linha in d.to_dict("records"):
        vazias = [c for c in COLUNAS_ESTATISTICAS + ["placar_time", "placar_adv"]
                  if pd.isna(linha[c])]
        if vazias:
            add("erro", f"campo vazio ou inválido: {_lista(vazias)}", **dono(linha))
        if pd.isna(linha["rodada"]):
            add("erro", f"rodada não reconhecida: {linha.get('rodada_original')!r}", **dono(linha))
        negativas = [c for c in COLUNAS_ESTATISTICAS if linha[c] < 0]
        if negativas:
            add("erro", f"valor negativo: {_lista(negativas)}", **dono(linha))

        for nivel, menor, maior in REGRAS_LINHA:
            if linha[menor] > linha[maior]:
                add(nivel, f"{menor} ({linha[menor]:g}) maior que {maior} ({linha[maior]:g})",
                    **dono(linha))

        if pd.isna(linha["posicao"]):
            add("aviso", "jogador sem posição", **dono(linha))
        elif linha["posicao"] != "GOL" and linha["tentativas_defesa"] > 0:
            add("aviso", f"jogador de linha ({linha['posicao']}) com tentativas de defesa "
                         f"({linha['tentativas_defesa']:g}): estava no gol?", **dono(linha))

    for linha in d[~d["fase"].isin(FASES_CONHECIDAS)].drop_duplicates(["id_jogo", "fase"]).to_dict("records"):
        add("aviso", f"fase desconhecida: {linha['fase']!r} (esperado: {_lista(FASES_CONHECIDAS)})",
            edicao=linha["edicao"], id_jogo=linha["id_jogo"])

    # ---------- jogadores: o id é a chave ----------
    repetidas = d[d.duplicated(["id_jogo", "id_jogador"], keep=False)]
    for linha in repetidas.drop_duplicates(["id_jogo", "id_jogador"]).to_dict("records"):
        add("erro", f"id_jogador {linha['id_jogador']} lançado mais de uma vez no jogo", **dono(linha))

    for id_, g in d.groupby("id_jogador"):
        nomes = g.groupby("nome_jogador")["id_jogo"].agg(lambda s: sorted(set(s)))
        if len(nomes) > 1:
            partes = " e ".join(f"'{n}' (jogo {_lista(j)})" for n, j in nomes.items())
            add("erro", f"id_jogador {id_} aparece com nomes diferentes: {partes}. "
                        "O app vai usar o nome mais frequente; confira o id.",
                edicao=g["edicao"].iloc[0], jogador=nomes.index[0])

    for nome, g in d.groupby("nome_jogador"):
        ids = sorted(g["id_jogador"].dropna().unique())
        if len(ids) > 1:
            add("aviso", f"o nome '{nome}' é usado por ids diferentes ({_lista(ids)}): "
                         "são pessoas diferentes?", edicao=g["edicao"].iloc[0], jogador=nome)

    # ---------- um time em um jogo ----------
    for (id_jogo, time), g in d.groupby(["id_jogo", "time"]):
        ed = g["edicao"].iloc[0]
        base = dict(edicao=ed, id_jogo=id_jogo, time=time)
        if g["placar_time"].nunique() > 1 or g["placar_adv"].nunique() > 1:
            add("erro", "placar diferente entre as linhas do mesmo time", **base)
        gols, placar = g["gols"].sum(), g["placar_time"].iloc[0]
        if pd.notna(placar) and gols != placar:
            add("aviso", f"soma dos gols dos jogadores ({gols:g}) diferente do placar ({placar:g}). "
                         "Se foi gol contra, pode ignorar.", **base)
        goleiros = int((g["posicao"] == "GOL").sum())
        if goleiros != 1:
            add("aviso", f"{goleiros} goleiros lançados (esperado: 1)", **base)

    # ---------- um jogo inteiro ----------
    for id_jogo, g in d.groupby("id_jogo"):
        ed = g["edicao"].iloc[0]
        times = list(dict.fromkeys(g["time"]))
        base = dict(edicao=ed, id_jogo=id_jogo)

        if len(times) > 2:
            add("erro", f"{len(times)} times no mesmo jogo: {_lista(times)}", **base)
            continue
        if len(times) == 1:
            add("aviso", f"só o time {times[0]} foi lançado neste jogo", **base)
            continue

        a, b = (g[g["time"] == t].iloc[0] for t in times)
        if a["placar_time"] != b["placar_adv"] or a["placar_adv"] != b["placar_time"]:
            add("erro", f"placar não bate: {times[0]} {a['placar_time']:g} x {a['placar_adv']:g} "
                        f"mas {times[1]} {b['placar_time']:g} x {b['placar_adv']:g}", **base)
        for coluna in ("fase", "rodada"):
            valores = g.groupby("time")[coluna].agg(lambda s: s.iloc[0])
            if valores.nunique(dropna=False) > 1:
                add("erro", f"{coluna} diferente entre os times: "
                            + ", ".join(f"{t} = {v}" for t, v in valores.items()), **base)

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
