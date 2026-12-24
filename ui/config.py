"""Cores, categorias e listas usadas pela interface."""

# =========================================================
# CONFIGURAÇÕES VISUAIS
# =========================================================

# Cores dos times (chips e gráficos). Se as camisas mudaram, troque aqui.
CORES_CHIP = {
    "Alfa":    ("#E8E8E8", "#111111"),   # (fundo, texto)
    "Bravo":   ("#111111", "#FFFFFF"),
    "Charlie": ("#E53935", "#FFFFFF"),
    "Delta":   ("#1E88E5", "#FFFFFF"),
}

# o Bravo é preto na camisa, mas preto puro some no tema escuro: nos gráficos vai de grafite (com contorno branco)
COR_PLOT = {"Alfa": "white", "Bravo": "#3A3F47", "Charlie": "red", "Delta": "blue"}

COR_NOTA = {"green": "#2ecc71", "orange": "#f39c12", "red": "#e74c3c"}

# nas comparações, nestas estatísticas quem tem MENOS é quem está melhor
MENOR_MELHOR = {"posse_perdida", "dribles_sofridos", "pct_dribles_sofridos"}

# como os números aparecem agrupados na aba "Jogador"
CATEGORIAS_LINHA = {
    "⚽ Ataque": ["gols", "chutes_tentados", "chutes_no_gol",
                 "boas_chances", "boas_chances_convertidas"],
    "🤝 Participações em gol": ["ga", "ga_pre"],
    "🎯 Criação e passe": ["assists", "pre_ast", "chances_criadas",
                          "passes_totais", "passes_certos"],
    "🛡️ Defesa": ["desarmes", "interceptacoes", "bloqueios"],
    "🔄 Posse": ["posse_ganha", "posse_perdida"],
    "⚡ Dribles": ["dribles_tentados", "dribles",
                  "dribles_sofridos_tentados", "dribles_sofridos"],
}

CATEGORIAS_GOLEIRO = {
    "🧤 Goleiro": ["tentativas_defesa", "defesas",
                  "tentativas_defesas_dificies", "defesas_dificies"],
    "🎯 Distribuição": ["passes_totais", "passes_certos", "assists", "pre_ast"],
    "🛡️ Defesa e posse": ["desarmes", "interceptacoes", "bloqueios",
                         "posse_ganha", "posse_perdida"],
}

# Porcentagem que aparece no cartão de cada estatística:
# coluna -> (porcentagem do backend, legenda). A conta fica em backend.PORCENTAGENS.
PCT_CARTAO = {
    "passes_certos":            ("pct_passes", "de acerto"),
    "chutes_no_gol":            ("pct_chutes", "dos chutes"),
    "gols":                     ("pct_conversao", "de conversão"),
    "boas_chances_convertidas": ("pct_boas_chances", "convertidas"),
    "dribles":                  ("pct_dribles", "de acerto"),
    "dribles_sofridos":         ("pct_dribles_sofridos", "das tentativas"),
    "posse_ganha":              ("pct_posse", "da posse"),
    "defesas":                  ("pct_defesas", "das tentativas"),
    "defesas_dificies":         ("pct_defesas_dificeis", "das difíceis"),
}

# porcentagens disponíveis na comparação e nos gráficos
PCT_LINHA = ["pct_passes", "pct_chutes", "pct_conversao", "pct_boas_chances",
             "pct_dribles", "pct_dribles_sofridos", "pct_posse"]

PCT_GOLEIRO = ["pct_defesas", "pct_defesas_dificeis", "pct_passes", "pct_posse"]


# curiosidades: categoria (vem de B.frivolities()) -> título da seção, na ordem da tela
CATEGORIAS_FRIVOLITIES = {
    "jogos": "🎮 Jogos e placares",
    "atuacoes": "⭐ Atuações em um jogo",
    "carreira": "📆 Ao longo do campeonato",
    "goleiros": "🧤 Goleiros",
    "times": "🏟️ Times",
}

# ícone de cada curiosidade (chave vinda de B.frivolities())
ICONES_FRIVOLITIES = {
    "maior_goleada": "💥", "mais_gols": "🎆", "empate_animado": "🤝", "jogo_truncado": "🧊",
    "sufoco": "😰",
    "jogou_sozinho": "🦸", "ganhou_no_susto": "😅", "carregou_piano": "🎹", "pe_descalibrado": "🦶",
    "garcom_raiz": "🍽️", "ladrao_de_bolas": "🥷", "perdeu_ate_chinelo": "🩴", "maestro": "🎼",
    "relojoeiro": "⌚", "dono_do_drible": "🪄", "bambi": "🦌", "sniper": "🎯",
    "garcom_do_garcom": "🔁", "garcom_azarado": "🥀", "dia_para_esquecer": "🌧️",
    "rei_mata_mata": "👑", "leao_grupos": "🦁", "nomades": "🧳", "gol_de_honra": "🎖️",
    "sem_sorte": "🍀", "matador_frio": "🧊", "mr_regularidade": "📏", "montanha_russa": "🎢",
    "decisivo": "🔥",
    "paredao": "🧱", "milagre": "🙏", "mao_de_deus": "🧤", "peneira": "🕳️",
    "defesa_de_ferro": "🛡️", "ataque_de_fogo": "🚀", "chutou_e_nada": "🥅", "contra_ataque": "⚡",
}
