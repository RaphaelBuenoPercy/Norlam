# =========================================================
# NORLAM - 2ª EDIÇÃO: ENTRADA DOS DADOS DOS JOGOS
#
# Antes de rodar este arquivo, rode Criacao_base_de_dados.R
# (ele cria o data frame vazio "estatisticas_jogos" e define
# a variavel edicao_atual).
#
# Como usar:
#   1) Rode a parte 1 (elencos) e a parte 2 (funcoes) uma vez.
#   2) Para cada jogo, copie o MODELO de cada time (parte 3).
#   3) Preencha id_jogo, fase, rodada e o placar.
#   4) Troque os zeros pelas estatisticas, NA ORDEM dos jogadores
#      (a ordem e a da tabela "elencos"; o goleiro e sempre o 1o).
#   5) Rode adicionar_jogo(novo_jogo). Ele confere erros de
#      digitacao e nao deixa o mesmo jogo entrar duas vezes.
# =========================================================

if (!exists("estatisticas_jogos") || !exists("edicao_atual")) {
  stop("Rode o Criacao_base_de_dados.R antes deste arquivo.")
}

# =========================================================
# PARTE 1 - ELENCOS DA 2ª EDIÇÃO
#
# id_jogador e fixo por pessoa (os mesmos ids da 1ª edição);
# os ids 29 a 34 são jogadores novos.
# Os nomes seguem a grafia da 1ª edição, para o histórico bater:
#   B.Simões = Bernardo Simões   | Gui Simões = Guilherme
#   Matheuzinho = Matheusinho    | L.Marcelo = Luiz Marcelo
#
# ATENÇÃO - confirme:
#   * Goleiro do Delta: assumi o Alan (nenhum do Delta veio marcado
#     como goleiro; o Fernando foi avisado como "na linha").
#   * Posicao: usei a da 1ª edição. Ficaram NA (preencher) os que
#     não tinham posição: Trem Bala, Serpa, Beraldo e Fernando
#     (que era goleiro e agora joga na linha).
# =========================================================

elencos <- data.frame(
  time = rep(c("Alfa", "Bravo", "Charlie", "Delta"), each = 7),
  
  id_jogador = c(
    32, 9, 5, 30, 31, 12, 7,       # Alfa
    33, 18, 25, 16, 19, 20, 21,    # Bravo
    34, 27, 24, 11, 23, 26, 10,    # Charlie
    8, 4, 2, 17, 3, 22, 29         # Delta
  ),
  
  nome_jogador = c(
    "Andrey", "Baroni", "Zachi", "Trem Bala", "Serpa", "L.Marcelo", "Japa",
    "Oliver", "Gigio", "B.Simões", "Alleck", "Gui Simões", "Gustavo", "Matheuzinho",
    "Rafa Rio", "Bezin", "Arnaldo", "Artur", "Gabigol", "Jeffinho", "Granja",
    "Alan", "Renan Delgado", "Percy", "Bebrabo", "Eduardo", "Fernando", "Beraldo"
  ),
  
  posicao = c(
    "GOL", "Fixo", "Atacante", "Meia", "Fixo", "Atacante", "Meia",   # Alfa
    "GOL", "Ala", "Meia", "Fixo", "Meia", "Atacante", "Meia",    # Bravo
    "GOL", "Pivô", "Fixo", "Meia", "Fixo", "Meia", "Fixo",       # Charlie
    "GOL", "Meia", "Atacante", "Meia", "Fixo", "Fixo", "Fixo"    # Delta
  ),
  
  stringsAsFactors = FALSE
)

# Conferir: 7 jogadores por time e 1 goleiro por time
table(elencos$time)
table(elencos$time, elencos$posicao == "GOL")

# =========================================================
# PARTE 2 - FUNCOES DE APOIO
# =========================================================

# Confere o bloco de um time antes de entrar na base.
# So avisa (warning); quem decide o que fazer e voce.
validar_bloco <- function(df) {
  
  rotulo <- paste0("Jogo ", df$id_jogo[1], " (", df$time[1], ")")
  
  # (A) valores impossiveis: o "certo" nao pode passar do "total"
  regras <- list(
    c("passes_certos",               "passes_totais"),
    c("chutes_no_gol",               "chutes_tentados"),
    c("boas_chances_convertidas",    "boas_chances"),
    c("dribles",                     "dribles_tentados"),
    c("dribles_sofridos",            "dribles_sofridos_tentados"),
    c("defesas",                     "tentativas_defesa"),
    c("defesas_dificies",            "tentativas_defesas_dificies"),
    c("tentativas_defesas_dificies", "tentativas_defesa")
  )
  
  for (r in regras) {
    erro <- which(df[[r[1]]] > df[[r[2]]])
    if (length(erro) > 0) {
      warning(rotulo, ": ", r[1], " maior que ", r[2], " em: ",
              paste(df$nome_jogador[erro], collapse = ", "), call. = FALSE)
    }
  }
  
  # (B) gol que nao entrou como chute no gol (esqueceu de lancar o chute?)
  erro <- which(df$gols > df$chutes_no_gol)
  if (length(erro) > 0) {
    warning(rotulo, ": gols maior que chutes_no_gol em: ",
            paste(df$nome_jogador[erro], collapse = ", "), call. = FALSE)
  }
  
  # (C) soma dos gols dos jogadores x placar (pode divergir se teve gol contra)
  if (!is.na(df$placar_time[1]) && sum(df$gols) != df$placar_time[1]) {
    warning(rotulo, ": soma dos gols dos jogadores (", sum(df$gols),
            ") diferente do placar (", df$placar_time[1],
            "). Se foi gol contra, pode ignorar.", call. = FALSE)
  }
  
  # (D) jogador sem posicao
  sem_pos <- which(is.na(df$posicao))
  if (length(sem_pos) > 0) {
    warning(rotulo, ": sem posicao: ",
            paste(df$nome_jogador[sem_pos], collapse = ", "), call. = FALSE)
  }
  
  invisible(TRUE)
}

# Valida e adiciona o bloco de um time a base (estatisticas_jogos).
# - nao deixa entrar duas vezes o mesmo jogo/time (pode rodar o script de novo)
# - se o adversario do mesmo jogo ja estiver na base, confere fase, rodada e placar
# - para refazer um jogo: adicionar_jogo(novo_jogo, substituir = TRUE)
adicionar_jogo <- function(novo_jogo, substituir = FALSE) {
  
  if (anyNA(novo_jogo[, c("id_jogo", "rodada", "placar_time", "placar_adv")])) {
    stop("Preencha id_jogo, rodada e o placar (placar_time / placar_adv) antes de adicionar.")
  }
  
  if (!novo_jogo$fase[1] %in% c("Grupos", "Mata-Mata", "Final")) {
    warning("fase = '", novo_jogo$fase[1],
            "' (as usadas ate agora: Grupos, Mata-Mata, Final)", call. = FALSE)
  }
  
  ed <- novo_jogo$edicao[1]
  id <- novo_jogo$id_jogo[1]
  tm <- novo_jogo$time[1]
  
  chave_nova <- paste(ed, id, tm)
  chaves     <- paste(estatisticas_jogos$edicao, estatisticas_jogos$id_jogo,
                      estatisticas_jogos$time)
  
  if (chave_nova %in% chaves) {
    if (!substituir) {
      message("Jogo ", id, " (", tm, ") da edicao ", ed,
              " ja esta na base. Nada foi feito. ",
              "Use substituir = TRUE para refazer.")
      return(invisible(FALSE))
    }
    estatisticas_jogos <<- estatisticas_jogos[chaves != chave_nova, ]
  }
  
  validar_bloco(novo_jogo)
  
  # confere com o adversario, se ele ja foi lancado
  adv <- estatisticas_jogos[estatisticas_jogos$edicao == ed &
                            estatisticas_jogos$id_jogo == id &
                            estatisticas_jogos$time != tm, ]
  if (nrow(adv) > 0) {
    a <- adv[1, ]
    if (a$placar_time != novo_jogo$placar_adv[1] ||
        a$placar_adv  != novo_jogo$placar_time[1]) {
      warning("Placar do jogo ", id, " nao bate com o do adversario (", a$time, ").",
              call. = FALSE)
    }
    if (a$fase != novo_jogo$fase[1] ||
        as.character(a$rodada) != as.character(novo_jogo$rodada[1])) {
      warning("Fase/rodada do jogo ", id, " diferente da do adversario (", a$time, ").",
              call. = FALSE)
    }
  }
  
  estatisticas_jogos <<- rbind(estatisticas_jogos, novo_jogo)
  message("Jogo ", id, " (", tm, ") adicionado. Linhas na base: ", nrow(estatisticas_jogos))
  invisible(TRUE)
}

# Lista os jogos ja lancados (um por time)
resumo_base <- function() {
  if (nrow(estatisticas_jogos) == 0) {
    cat("Base vazia.\n")
    return(invisible(NULL))
  }
  print(unique(estatisticas_jogos[, c("edicao", "id_jogo", "fase", "rodada",
                                      "time", "placar_time", "placar_adv")]))
}

# =========================================================
# PARTE 3 - MODELOS PARA COPIAR (um por time)
#
# rodada: 1, 2, 3 (grupos) | 4 (semi) | 5 (3o lugar e final)
# fase:   "Grupos", "Mata-Mata" ou "Final"
# Cada vetor de estatistica tem 7 numeros, na ordem dos jogadores.
# =========================================================

# ---------------------------------------------------------
# MODELO - ALFA
# Ordem: Andrey (GOL), Baroni, Zachi, Trem Bala, Serpa, L.Marcelo, Japa
# ---------------------------------------------------------

novo_jogo <- data.frame(
  edicao = edicao_atual,
  id_jogo = NA,          # <- numero do jogo
  fase = "Grupos",       # <- "Grupos", "Mata-Mata" ou "Final"
  rodada = NA,           # <- 1, 2, 3, 4 ou 5
  placar_time = NA,      # <- gols do Alfa
  placar_adv = NA,       # <- gols do adversario
  time = "Alfa",
  
  id_jogador   = elencos$id_jogador[elencos$time == "Alfa"],
  nome_jogador = elencos$nome_jogador[elencos$time == "Alfa"],
  posicao      = elencos$posicao[elencos$time == "Alfa"],
  passes_totais = c(0, 0, 0, 0, 0, 0, 0),
  passes_certos = c(0, 0, 0, 0, 0, 0, 0),
  chances_criadas = c(0, 0, 0, 0, 0, 0, 0),
  desarmes = c(0, 0, 0, 0, 0, 0, 0),
  interceptacoes = c(0, 0, 0, 0, 0, 0, 0),
  bloqueios = c(0, 0, 0, 0, 0, 0, 0),
  posse_ganha = c(0, 0, 0, 0, 0, 0, 0),
  posse_perdida = c(0, 0, 0, 0, 0, 0, 0),
  tentativas_defesa = c(0, 0, 0, 0, 0, 0, 0),
  defesas = c(0, 0, 0, 0, 0, 0, 0),
  tentativas_defesas_dificies = c(0, 0, 0, 0, 0, 0, 0),
  defesas_dificies = c(0, 0, 0, 0, 0, 0, 0),
  chutes_tentados = c(0, 0, 0, 0, 0, 0, 0),
  chutes_no_gol = c(0, 0, 0, 0, 0, 0, 0),
  boas_chances = c(0, 0, 0, 0, 0, 0, 0),
  boas_chances_convertidas = c(0, 0, 0, 0, 0, 0, 0),
  dribles_tentados = c(0, 0, 0, 0, 0, 0, 0),
  dribles = c(0, 0, 0, 0, 0, 0, 0),
  dribles_sofridos_tentados = c(0, 0, 0, 0, 0, 0, 0),
  dribles_sofridos = c(0, 0, 0, 0, 0, 0, 0),
  gols = c(0, 0, 0, 0, 0, 0, 0),
  assists = c(0, 0, 0, 0, 0, 0, 0),
  pre_ast = c(0, 0, 0, 0, 0, 0, 0),
  stringsAsFactors = FALSE
)

adicionar_jogo(novo_jogo)


# ---------------------------------------------------------
# MODELO - BRAVO
# Ordem: Oliver (GOL), Gigio, B.Simões, Alleck, Gui Simões, Gustavo, Matheuzinho
# ---------------------------------------------------------

novo_jogo <- data.frame(
  edicao = edicao_atual,
  id_jogo = NA,          # <- numero do jogo
  fase = "Grupos",       # <- "Grupos", "Mata-Mata" ou "Final"
  rodada = NA,           # <- 1, 2, 3, 4 ou 5
  placar_time = NA,      # <- gols do Bravo
  placar_adv = NA,       # <- gols do adversario
  time = "Bravo",
  
  id_jogador   = elencos$id_jogador[elencos$time == "Bravo"],
  nome_jogador = elencos$nome_jogador[elencos$time == "Bravo"],
  posicao      = elencos$posicao[elencos$time == "Bravo"],
  passes_totais = c(0, 0, 0, 0, 0, 0, 0),
  passes_certos = c(0, 0, 0, 0, 0, 0, 0),
  chances_criadas = c(0, 0, 0, 0, 0, 0, 0),
  desarmes = c(0, 0, 0, 0, 0, 0, 0),
  interceptacoes = c(0, 0, 0, 0, 0, 0, 0),
  bloqueios = c(0, 0, 0, 0, 0, 0, 0),
  posse_ganha = c(0, 0, 0, 0, 0, 0, 0),
  posse_perdida = c(0, 0, 0, 0, 0, 0, 0),
  tentativas_defesa = c(0, 0, 0, 0, 0, 0, 0),
  defesas = c(0, 0, 0, 0, 0, 0, 0),
  tentativas_defesas_dificies = c(0, 0, 0, 0, 0, 0, 0),
  defesas_dificies = c(0, 0, 0, 0, 0, 0, 0),
  chutes_tentados = c(0, 0, 0, 0, 0, 0, 0),
  chutes_no_gol = c(0, 0, 0, 0, 0, 0, 0),
  boas_chances = c(0, 0, 0, 0, 0, 0, 0),
  boas_chances_convertidas = c(0, 0, 0, 0, 0, 0, 0),
  dribles_tentados = c(0, 0, 0, 0, 0, 0, 0),
  dribles = c(0, 0, 0, 0, 0, 0, 0),
  dribles_sofridos_tentados = c(0, 0, 0, 0, 0, 0, 0),
  dribles_sofridos = c(0, 0, 0, 0, 0, 0, 0),
  gols = c(0, 0, 0, 0, 0, 0, 0),
  assists = c(0, 0, 0, 0, 0, 0, 0),
  pre_ast = c(0, 0, 0, 0, 0, 0, 0),
  stringsAsFactors = FALSE
)

adicionar_jogo(novo_jogo)


# ---------------------------------------------------------
# MODELO - CHARLIE
# Ordem: Rafa Rio (GOL), Bezin, Arnaldo, Artur, Gabigol, Jeffinho, Granja
# ---------------------------------------------------------

novo_jogo <- data.frame(
  edicao = edicao_atual,
  id_jogo = 12,          # <- numero do jogo
  fase = "Grupos",       # <- "Grupos", "Mata-Mata" ou "Final"
  rodada = 1,           # <- 1, 2, 3, 4 ou 5
  placar_time = 0,      # <- gols do Charlie
  placar_adv = 10,       # <- gols do adversario
  time = "Charlie",
  
  id_jogador   = elencos$id_jogador[elencos$time == "Charlie"],
  nome_jogador = elencos$nome_jogador[elencos$time == "Charlie"],
  posicao      = elencos$posicao[elencos$time == "Charlie"],
  passes_totais = c(30, 20, 18, 13, 33, 13, 10),
  passes_certos = c(25, 14, 13, 9, 25, 11, 9),
  chances_criadas = c(1, 1, 1, 0, 2, 0, 0),
  desarmes = c(0, 1, 0, 1, 2, 0, 1),
  interceptacoes = c(1, 1, 4, 1, 0, 0, 0),
  bloqueios = c(2, 3, 2, 7, 3, 5, 7),
  posse_ganha = c(2, 3, 4, 4, 5, 3, 4),
  posse_perdida = c(4, 13, 6, 3, 7, 3, 1),
  tentativas_defesa = c(13, 0, 0, 0, 0, 0, 0),
  defesas = c(9, 0, 0, 0, 0, 0, 0),
  tentativas_defesas_dificies = c(8, 0, 0, 0, 0, 0, 0),
  defesas_dificies = c(4, 0, 0, 0, 0, 0, 0),
  chutes_tentados = c(0, 6, 5, 2, 10, 2, 0),
  chutes_no_gol = c(0, 3, 1, 0, 5, 1, 0),
  boas_chances = c(0, 2, 2, 1, 2, 1, 0),
  boas_chances_convertidas = c(0, 0, 0, 0, 0, 0, 0),
  dribles_tentados = c(0, 8, 1, 1, 1, 0, 0),
  dribles = c(0, 3, 0, 1, 0, 0, 0),
  dribles_sofridos_tentados = c(0, 3, 7, 6, 3, 3, 4),
  dribles_sofridos = c(0, 2, 7, 3, 1, 3, 2),
  gols = c(0, 0, 0, 0, 0, 0, 0),
  assists = c(0, 0, 0, 0, 0, 0, 0),
  pre_ast = c(0, 0, 0, 0, 0, 0, 0),
  stringsAsFactors = FALSE
)

adicionar_jogo(novo_jogo)


# ---------------------------------------------------------
# MODELO - DELTA
# Ordem: Alan (GOL), Renan Delgado, Percy, Bebrabo, Eduardo, Fernando, Beraldo
# ---------------------------------------------------------

novo_jogo <- data.frame(
  edicao = edicao_atual,
  id_jogo = 12,          # <- numero do jogo
  fase = "Grupos",       # <- "Grupos", "Mata-Mata" ou "Final"
  rodada = 1,            # <- 1, 2, 3, 4 ou 5
  placar_time = 10,      # <- gols do Delta
  placar_adv = 0,        # <- gols do adversario
  time = "Delta",
  
  id_jogador   = elencos$id_jogador[elencos$time == "Delta"],
  nome_jogador = elencos$nome_jogador[elencos$time == "Delta"],
  posicao      = elencos$posicao[elencos$time == "Delta"],
  passes_totais = c(34, 22, 15, 30, 22, 15, 11),
  passes_certos = c(28, 18, 13, 26, 20, 9, 9),
  chances_criadas = c(0, 1, 4, 2, 1, 0, 0),
  desarmes = c(0, 1, 0, 3, 6, 1, 0),
  interceptacoes = c(1, 3, 1, 3, 5, 1, 2),
  bloqueios = c(1, 8, 4, 5, 5, 4, 5),
  posse_ganha = c(2, 8, 3, 7, 9, 5, 2),
  posse_perdida = c(4, 2, 5, 5, 2, 9, 2),
  tentativas_defesa = c(10, 0, 0, 0, 0, 0, 0),
  defesas = c(10, 0, 0, 0, 0, 0, 0),
  tentativas_defesas_dificies = c(6, 0, 0, 0, 0, 0, 0),
  defesas_dificies = c(6, 0, 0, 0, 0, 0, 0),
  chutes_tentados = c(0, 5, 8, 9, 1, 6, 2),
  chutes_no_gol = c(0, 1, 7, 7, 1, 3, 2),
  boas_chances = c(0, 1, 5, 0, 0, 2, 1),
  boas_chances_convertidas = c(0, 0, 2, 0, 0, 0, 1),
  dribles_tentados = c(0, 1, 8, 6, 3, 12, 0),
  dribles = c(0, 1, 6, 4, 3, 7, 0),
  dribles_sofridos_tentados = c(0, 5, 0, 0, 3, 0, 2),
  dribles_sofridos = c(0, 3, 0, 0, 0, 0, 1),
  gols = c(0, 0, 3, 4, 0, 2, 1),
  assists = c(0, 1, 3, 3, 0, 0, 0),
  pre_ast = c(0, 0, 0, 0, 0, 0, 0),
  stringsAsFactors = FALSE
)

adicionar_jogo(novo_jogo)


# =========================================================
# DEPOIS DE LANCAR OS JOGOS
#   resumo_base()   -> confere o que ja entrou
#   Estatisticas_Partidas.R -> estatisticas por time em cada jogo
#   Utilitarios.R   -> corrigir/excluir linhas e exportar os csv
# =========================================================
