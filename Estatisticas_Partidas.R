# =========================================================
# ESTATISTICAS POR TIME EM CADA JOGO
# Soma as estatisticas de todos os jogadores de um time,
# em cada jogo, e calcula as porcentagens de aproveitamento.
# =========================================================

# Se a base ja estiver carregada na sessao (estatisticas_jogos),
# nao precisa reler o csv. Caso contrario, descomente a linha abaixo:
# estatisticas_jogos <- read.csv("dados_ed2.csv", stringsAsFactors = FALSE)

# Colunas que identificam o jogo/time
colunas_grupo <- c("edicao", "id_jogo", "fase", "rodada", "time")

# Colunas numericas que devem ser somadas por time
colunas_soma <- c(
  "passes_totais", "passes_certos", "chances_criadas",
  "desarmes", "interceptacoes", "bloqueios",
  "posse_ganha", "posse_perdida",
  "tentativas_defesa", "defesas",
  "tentativas_defesas_dificies", "defesas_dificies",
  "chutes_tentados", "chutes_no_gol",
  "boas_chances", "boas_chances_convertidas",
  "dribles_tentados", "dribles",
  "dribles_sofridos_tentados", "dribles_sofridos",
  "gols", "assists", "pre_ast"
)

# Agrega (soma) as estatisticas de todos os jogadores de cada time, por jogo
estatisticas_time <- aggregate(
  estatisticas_jogos[, colunas_soma],
  by = estatisticas_jogos[, colunas_grupo],
  FUN = sum,
  na.rm = TRUE
)

# Adiciona o placar do jogo (um valor por edicao + id_jogo + time)
placar <- unique(estatisticas_jogos[, c("edicao", "id_jogo", "time", "placar_time", "placar_adv")])
estatisticas_time <- merge(estatisticas_time, placar, by = c("edicao", "id_jogo", "time"))

# --------- Funcao auxiliar para calcular % com protecao contra divisao por 0 ---------
pct <- function(certo, total) {
  ifelse(total > 0, round(certo / total * 100, 1), NA)
}

# --------- Porcentagens de aproveitamento ---------
estatisticas_time$passes_pct              <- pct(estatisticas_time$passes_certos, estatisticas_time$passes_totais)
estatisticas_time$chutes_no_gol_pct       <- pct(estatisticas_time$chutes_no_gol, estatisticas_time$chutes_tentados)
estatisticas_time$boas_chances_pct        <- pct(estatisticas_time$boas_chances_convertidas, estatisticas_time$boas_chances)
estatisticas_time$dribles_pct             <- pct(estatisticas_time$dribles, estatisticas_time$dribles_tentados)
estatisticas_time$dribles_sofridos_pct    <- pct(estatisticas_time$dribles_sofridos, estatisticas_time$dribles_sofridos_tentados)
estatisticas_time$defesas_pct             <- pct(estatisticas_time$defesas, estatisticas_time$tentativas_defesa)
estatisticas_time$defesas_dificies_pct    <- pct(estatisticas_time$defesas_dificies, estatisticas_time$tentativas_defesas_dificies)

# Reordena colunas: identificacao -> placar -> stats -> percentuais
estatisticas_time <- estatisticas_time[order(estatisticas_time$edicao, estatisticas_time$id_jogo, estatisticas_time$time), ]

# Visualizar resultado
View(estatisticas_time)

# --------- Exemplo: ver so o jogo 1 ---------
# subset(estatisticas_time, edicao == 2 & id_jogo == 1)

# --------- Exportar para csv ---------
# Ajuste o caminho abaixo conforme seu computador
# caminho <- file.path("C:", "Arquivos Rapha", "Futebol", "Nolarm", "estatisticas_por_time.csv")
# write.csv(estatisticas_time, caminho, row.names = FALSE)