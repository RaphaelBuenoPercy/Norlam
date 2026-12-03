# =========================================================
# GRAFICO DE CONFRONTO ENTRE TIMES (barras proporcionais)
# Compara duas equipes num mesmo jogo, estatistica por
# estatistica, com a barra dividida proporcionalmente.
# =========================================================

# install.packages("ggplot2")  # rode uma vez, se ainda nao tiver
library(ggplot2)

# Edicao analisada (definida no Criacao_base_de_dados.R). As funcoes abaixo
# so olham os jogos dessa edicao, mesmo que a base tenha mais de uma.
if (!exists("edicao_atual")) edicao_atual <- 2
if (!"edicao" %in% names(estatisticas_jogos)) estatisticas_jogos$edicao <- edicao_atual

# --------- Cores por time (ajuste como quiser) ---------
# (se as camisas mudaram na 2a edicao, troque aqui)
cores_time <- c(
  "Alfa"    = "#5E5E5E",
  "Bravo"   = "#000000",
  "Charlie" = "#FF0000",
  "Delta"   = "#378FDA"
)

# --------- Nomes legiveis para cada estatistica (aparecem no grafico) ---------
nomes_metricas <- c(
  chutes_tentados          = "Chutes tentados",
  chutes_no_gol            = "Chutes no gol",
  passes_totais            = "Passes tentados",
  passes_certos            = "Passes certos",
  bloqueios                = "Bloqueios",
  acoes_defensivas         = "Ações defensivas",
  desarmes                 = "Desarmes",
  interceptacoes           = "Interceptações",
  defesas                  = "Defesas",
  chances_criadas          = "Chances criadas",
  dribles_tentados         = "Dribles tentados",
  dribles                  = "Dribles certos",
  gols                     = "Gols",
  assists                  = "Assistências"
)

# --------- Funcao principal ---------
# dados   : data frame (estatisticas_jogos ou estatisticas_time)
# jogo_id : numero do id_jogo que quer comparar
# metrics : vetor com os nomes das colunas que quer mostrar
grafico_confronto <- function(dados, jogo_id, metrics, cores = cores_time, edicao = edicao_atual) {
  
  if (!"edicao" %in% names(dados)) dados$edicao <- edicao
  d <- dados[dados$edicao == edicao & dados$id_jogo == jogo_id, ]
  if (nrow(d) == 0) stop("Sem dados para a edicao ", edicao, ", jogo ", jogo_id)
  
  # cria a metrica derivada "acoes_defensivas" (desarmes + interceptacoes + bloqueios)
  # so calcula se ela foi pedida em metrics, pra nao dar erro quando as colunas nao existirem
  if ("acoes_defensivas" %in% metrics) {
    d$acoes_defensivas <- d$desarmes + d$interceptacoes + d$bloqueios
  }
  
  # soma cada estatistica por time (funciona mesmo se "dados" for
  # por jogador, agrega tudo; se ja for por time, so repete a soma)
  agg <- aggregate(d[, metrics], by = list(time = d$time), FUN = sum)
  
  fase_jogo <- unique(d$fase)[1]
  
  # transforma em formato longo: uma linha por time + estatistica
  longo <- do.call(rbind, lapply(metrics, function(m) {
    data.frame(time = agg$time, metrica = m, valor = agg[[m]])
  }))
  
  # calcula o percentual de cada time dentro de cada estatistica
  totais <- aggregate(valor ~ metrica, longo, sum)
  names(totais)[2] <- "total"
  longo <- merge(longo, totais, by = "metrica")
  longo$pct <- ifelse(longo$total > 0, longo$valor / longo$total * 100, 0)
  
  # troca os nomes tecnicos das colunas por rotulos legiveis no eixo
  longo$metrica_label <- nomes_metricas[as.character(longo$metrica)]
  longo$metrica_label[is.na(longo$metrica_label)] <- as.character(longo$metrica)[is.na(longo$metrica_label)]
  
  # mantem a ordem das estatisticas como foi passada
  rotulos_ordenados <- nomes_metricas[metrics]
  rotulos_ordenados[is.na(rotulos_ordenados)] <- metrics[is.na(rotulos_ordenados)]
  longo$metrica_label <- factor(longo$metrica_label, levels = rev(unname(rotulos_ordenados)))
  
  ggplot(longo, aes(x = metrica_label, y = pct, fill = time)) +
    geom_col(width = 0.65) +
    geom_text(
      aes(label = valor),
      position = position_stack(vjust = 0.5),
      color = "white", fontface = "bold", size = 4
    ) +
    coord_flip() +
    scale_fill_manual(values = cores) +
    labs(x = NULL, y = "Participacao (%)", fill = "Time",
         title = paste0("Edição ", edicao, "  |  Fase: ", fase_jogo, "  |  Jogo ", jogo_id, " - ", paste(unique(agg$time), collapse = " x "))) +
    theme_minimal(base_size = 13) +
    theme(
      panel.grid.major.y = element_blank(),
      panel.grid.minor   = element_blank(),
      legend.position    = "top"
    )
}

# =========================================================
# ANALISE DA COMPETICAO INTEIRA
# Cruza todos os jogos e compara os times entre si:
# total, saldo (diferenca) e quantidade de jogos em que
# cada time teve mais que o adversario em cada estatistica.
# =========================================================

# --------- Nomes legiveis para cada estatistica ---------
nomes_metricas <- c(
  chutes_tentados          = "Chutes tentados",
  chutes_no_gol            = "Chutes no gol",
  passes_totais            = "Passes tentados",
  passes_certos            = "Passes certos",
  chances_criadas          = "Chances criadas",
  bloqueios                = "Bloqueios",
  desarmes                 = "Desarmes",
  interceptacoes           = "Interceptações",
  acoes_defensivas         = "Ações defensivas",
  defesas                  = "Defesas",
  posse_ganha               = "Posse ganha",
  posse_perdida              = "Posse perdida",
  boas_chances              = "Boas chances",
  boas_chances_convertidas  = "Boas chances convertidas",
  dribles_tentados          = "Dribles tentados",
  dribles                   = "Dribles certos",
  gols                      = "Gols",
  assists                   = "Assistências"
)

# --------- Colunas que serao somadas por time em cada jogo ---------
colunas_soma <- c(
  "passes_totais", "passes_certos", "chances_criadas",
  "desarmes", "interceptacoes", "bloqueios",
  "posse_ganha", "posse_perdida",
  "tentativas_defesa", "defesas",
  "chutes_tentados", "chutes_no_gol",
  "boas_chances", "boas_chances_convertidas",
  "dribles_tentados", "dribles",
  "gols", "assists", "pre_ast"
)

# --------- Monta a base "time por jogo" (soma dos jogadores) ---------
base <- estatisticas_jogos
base$acoes_defensivas <- base$desarmes + base$interceptacoes + base$bloqueios

time_jogo <- aggregate(
  base[, c(colunas_soma, "acoes_defensivas")],
  by = base[, c("edicao", "id_jogo", "time")],
  FUN = sum, na.rm = TRUE
)

# --------- Cruza cada time com o adversario do mesmo jogo ---------
confronto <- merge(time_jogo, time_jogo, by = c("edicao", "id_jogo"), suffixes = c("", "_adv"))
confronto <- confronto[confronto$time != confronto$time_adv, ]

# --------- Funcao: analisa uma estatistica na competicao inteira ---------
analisar_estatistica <- function(metrica,
                                 dados_confronto = confronto[confronto$edicao == edicao_atual, ]) {
  
  col_time <- metrica
  col_adv  <- paste0(metrica, "_adv")
  
  d <- dados_confronto
  d$saldo   <- d[[col_time]] - d[[col_adv]]
  d$venceu  <- d[[col_time]] > d[[col_adv]]
  d$perdeu  <- d[[col_time]] < d[[col_adv]]
  
  total       <- aggregate(list(total = d[[col_time]]), by = list(time = d$time), FUN = sum)
  saldo_total <- aggregate(list(saldo = d$saldo), by = list(time = d$time), FUN = sum)
  jogos_mais  <- aggregate(list(jogos_com_mais = d$venceu), by = list(time = d$time), FUN = sum)
  jogos_menos <- aggregate(list(jogos_com_menos = d$perdeu), by = list(time = d$time), FUN = sum)
  
  resumo <- Reduce(function(x, y) merge(x, y, by = "time"),
                   list(total, saldo_total, jogos_mais, jogos_menos))
  
  resumo <- resumo[order(-resumo$total), ]
  resumo
}

# --------- Funcao: imprime o resumo de uma estatistica em texto ---------
imprimir_analise <- function(metrica) {
  
  nome <- ifelse(metrica %in% names(nomes_metricas), nomes_metricas[[metrica]], metrica)
  resumo <- analisar_estatistica(metrica)
  
  time_mais_total  <- resumo$time[resumo$total == max(resumo$total)]
  time_menos_total <- resumo$time[resumo$total == min(resumo$total)]
  time_saldo_pos   <- resumo$time[resumo$saldo == max(resumo$saldo)]
  time_saldo_neg   <- resumo$time[resumo$saldo == min(resumo$saldo)]
  time_mais_jogos  <- resumo$time[resumo$jogos_com_mais == max(resumo$jogos_com_mais)]
  time_menos_jogos <- resumo$time[resumo$jogos_com_mais == min(resumo$jogos_com_mais)]
  
  cat("=====", nome, "=====\n")
  cat("Time que MAIS teve no total:", paste(time_mais_total, collapse = ", "),
      "(", max(resumo$total), ")\n")
  cat("Time que MENOS teve no total:", paste(time_menos_total, collapse = ", "),
      "(", min(resumo$total), ")\n")
  cat("Maior diferença POSITIVA (saldo):", paste(time_saldo_pos, collapse = ", "),
      "(", ifelse(max(resumo$saldo) > 0, "+", ""), max(resumo$saldo), ")\n")
  cat("Maior diferença NEGATIVA (saldo):", paste(time_saldo_neg, collapse = ", "),
      "(", min(resumo$saldo), ")\n")
  cat("Time com MAIS jogos tendo mais que o adversário:", paste(time_mais_jogos, collapse = ", "),
      "(", max(resumo$jogos_com_mais), "jogos )\n")
  cat("Time com MENOS jogos tendo mais que o adversário:", paste(time_menos_jogos, collapse = ", "),
      "(", min(resumo$jogos_com_mais), "jogos )\n")
  cat("\n")
  
  invisible(resumo)
}

# --------- Analisa varias estatisticas de uma vez ---------
analisar_competicao <- function(metricas) {
  resultados <- list()
  for (m in metricas) {
    resultados[[m]] <- imprimir_analise(m)
  }
  invisible(resultados)
}

# --------- Exemplo de uso: roda para todas as estatisticas principais ---------
metricas_principais <- c(
  "chutes_tentados", "chutes_no_gol", "passes_totais", "passes_certos",
  "chances_criadas", "bloqueios", "acoes_defensivas", "defesas",
  "dribles", "gols", "assists"
)

analisar_competicao(metricas_principais)

# --------- Exemplo: ver a tabela completa de uma estatistica so ---------
# View(analisar_estatistica("gols"))

# --------- Exemplo de uso ---------
metricas_escolhidas <- c(
  "passes_totais", "passes_certos", "chutes_tentados", "chutes_no_gol",
  "chances_criadas", "gols", "dribles_tentados", "dribles", "acoes_defensivas", "defesas"
)

grafico_confronto(estatisticas_jogos, jogo_id = 1, metrics = metricas_escolhidas)  # troque pelo id do jogo

# --------- Outro exemplo: so chutes ---------
# grafico_confronto(estatisticas_jogos, jogo_id = 3, metrics = c("chutes_tentados", "chutes_no_gol"))

# --------- Salvar como imagem ---------
# ggsave("confronto_jogo1.png", width = 8, height = 5, dpi = 150)