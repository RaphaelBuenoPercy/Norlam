"""Constantes do domínio (porcentagens, fases, índices do radar...)."""

# participações em gol (colunas derivadas)
PARTICIPACOES = ["ga", "ga_pre"]


FASES_MATA = ["Mata-Mata", "Final"]   # o mata-mata inclui a final


# ---------------------------------------------------------
# PORCENTAGENS
# chave: (estatística que "deu certo", [estatísticas que formam o total])
# A porcentagem é sempre soma dos acertos / soma das tentativas
# (e não a média das porcentagens de cada jogo).
# ---------------------------------------------------------
PORCENTAGENS = {
    "pct_passes":           ("passes_certos",           ["passes_totais"]),
    "pct_chutes":           ("chutes_no_gol",           ["chutes_tentados"]),
    "pct_conversao":        ("gols",                    ["chutes_tentados"]),
    "pct_boas_chances":     ("boas_chances_convertidas", ["boas_chances"]),
    "pct_dribles":          ("dribles",                 ["dribles_tentados"]),
    "pct_dribles_sofridos": ("dribles_sofridos",        ["dribles_sofridos_tentados"]),
    "pct_posse":            ("posse_ganha",             ["posse_ganha", "posse_perdida"]),
    "pct_defesas":          ("defesas",                 ["tentativas_defesa"]),
    "pct_defesas_dificeis": ("defesas_dificies",        ["tentativas_defesas_dificies"]),
}


INDICES_RADAR = ["Ataque", "Criação", "Passe", "Defesa", "Drible"]

# com menos jogos que isso o selo do jogador é "Em avaliação" (poucos dados para classificar)
MIN_JOGOS_SELO = 3

# com menos jogos lançados que isso o site avisa que "a edição está começando"
MIN_JOGOS_ANALISE = 4


COLUNAS_COLETIVO = ["chutes_tentados", "chutes_no_gol", "boas_chances", "chances_criadas",
                    "passes_totais", "passes_certos", "dribles", "desarmes", "interceptacoes",
                    "bloqueios", "posse_ganha", "posse_perdida", "defesas"]


# estatísticas que entram nos recordes (nota + contagens por jogo)
STATS_RECORDE = [
    "nota", "gols", "assists", "pre_ast", "ga", "ga_pre", "chances_criadas",
    "chutes_tentados", "chutes_no_gol", "passes_certos", "passes_totais", "dribles",
    "desarmes", "interceptacoes", "bloqueios", "posse_ganha", "defesas", "defesas_dificies",
]


def rotulo_etapa(fase, etapa):
    """Texto curto da etapa de um jogo: "Rodada 1 · Grupos", "Semifinal", "3º lugar", "Final"."""
    return f"{etapa} · Grupos" if fase == "Grupos" else etapa


# seleções: da rodada = 1 goleiro + 6 de linha (jogo de 7); da edição = 11 jogadores (1 goleiro + 10 de
# linha), para reconhecer mais gente
TAMANHO_SELECAO_RODADA_LINHA = 6
TAMANHO_SELECAO_EDICAO_LINHA = 10

# ordem das posições de linha na seleção, da defesa para o ataque
ORDEM_POSICOES = ["Fixo", "Ala", "Meia", "Pivô", "Atacante"]


# ---------------------------------------------------------
# CARTÃO DO JOGADOR
# Além dos dois números fixos (gols e assistências; defesas e defesas difíceis para o goleiro),
# o cartão mostra as 4 estatísticas em que o jogador aparece melhor na liga. Só entram
# estatísticas "de acerto" (passes certos, não passes tentados) e que não são ruins de ter muito.
# ---------------------------------------------------------
FIXAS_CARTAO_LINHA = ["gols", "assists"]
FIXAS_CARTAO_GOLEIRO = ["defesas", "defesas_dificies"]

CANDIDATAS_CARTAO_LINHA = ["passes_certos", "chances_criadas", "pre_ast", "desarmes", "interceptacoes",
                           "bloqueios", "posse_ganha", "chutes_no_gol", "boas_chances_convertidas", "dribles"]
CANDIDATAS_CARTAO_GOLEIRO = ["passes_certos", "assists", "pre_ast", "desarmes", "interceptacoes",
                             "bloqueios", "posse_ganha"]

ROTULOS_CARTAO = {
    "gols": "Gols", "assists": "Assistências", "defesas": "Defesas", "defesas_dificies": "Defesas difíceis",
    "passes_certos": "Passes certos", "chances_criadas": "Chances criadas", "pre_ast": "Pré-assistências",
    "desarmes": "Desarmes", "interceptacoes": "Interceptações", "bloqueios": "Bloqueios",
    "posse_ganha": "Posse ganha", "chutes_no_gol": "Chutes no gol",
    "boas_chances_convertidas": "Chances convertidas", "dribles": "Dribles certos",
}


# ---------------------------------------------------------
# TROFÉUS E HALL DA FAMA
# Prêmios de uma edição só existem depois que ela termina (a final foi jogada), menos a seleção da
# edição e o hall da fama, que o admin define.
# ---------------------------------------------------------
TAMANHO_HALL_POR_EDICAO = 2     # só entram 2 jogadores no Hall da Fama por edição
MIN_JOGOS_TROFEU = 3            # mínimo de jogos para disputar craque e melhor goleiro

# chave: (título, emoji, ordem de importância na tela)
TROFEUS = {
    "hall_da_fama": ("Hall da Fama", "🏛️", 0),
    "campeao": ("Campeão", "🏆", 1),
    "craque": ("Craque", "⭐", 2),
    "artilheiro": ("Artilheiro", "👟", 3),
    "melhor_goleiro": ("Melhor goleiro", "🧤", 4),
    "garcom": ("Garçom", "🎯", 5),
    "selecao_edicao": ("Seleção da edição", "🎖️", 6),
}


# ---------------------------------------------------------
# PESOS DO SCORE (nota.py usa estes números; a página "Nota" mostra a mesma tabela)
# Mudou algum peso? Aumente VERSAO_FORMULA em calibracao.py e congele de novo.
# ---------------------------------------------------------
PESOS_LINHA = {
    "gol": 10, "chute_no_alvo": 2, "conversao": 5,                       # ataque
    "assistencia": 5.5, "pre_assistencia": 3, "chance_criada": 2.5,      # criação
    "passe": 4, "posse_perdida": 0.9, "posse_ganha": 0.75,               # construção
    "desarme": 2.5, "interceptacao": 3, "bloqueio": 2,                   # defesa
    "drible": 5.5, "drible_sofrido": 2,                                  # drible
    "penal_poucos_passes": 0.8, "penal_passe_ruim": 2,                   # penalizações
}
LIMITE_POUCOS_PASSES = 5       # menos passes que isso: score x PESOS_LINHA["penal_poucos_passes"]
LIMITE_PASSE_RUIM = 0.6        # aproveitamento de passe abaixo disso: score - PESOS_LINHA["penal_passe_ruim"]

PESOS_GOLEIRO = {"defesa": 2, "defesa_dificil": 6, "aproveitamento": 10, "aproveitamento_dificil": 6}

# nomes dos pedaços do score (para mostrar "por que essa nota?")
ROTULOS_SCORE = {
    "linha": {"ataque": "Ataque", "criacao": "Criação", "construcao": "Construção (passes e posse)",
              "defesa": "Defesa", "drible": "Drible", "penalizacao": "Penalização"},
    "goleiro": {"defesas": "Defesas", "dificeis": "Defesas difíceis", "aproveitamento": "% de defesas",
                "aproveitamento_dificil": "% de defesas difíceis"},
}
