# =========================================================
# UTILITARIOS
# Trechos soltos: rode so o que precisar (nao rode o arquivo
# inteiro de uma vez, principalmente as partes de exclusao).
# =========================================================

# Edicao em uso (definida no Criacao_base_de_dados.R)
if (!exists("edicao_atual")) edicao_atual <- 2

# Pasta onde ficam os csv: uma subpasta por edicao (csvs/1, csvs/2...)
# (ajuste se mudar de computador; o app em Python le dessa mesma pasta)
pasta_csvs <- file.path("C:", "Arquivos Rapha", "Futebol", "Norlam", "csvs")

# ---------------------------------------------------------
# EXCLUIR DUPLICATAS
# (mesmo jogo + mesmo jogador, dentro da mesma edicao)
# ---------------------------------------------------------

estatisticas_jogos <- estatisticas_jogos[
  !duplicated(estatisticas_jogos[, c("edicao", "id_jogo", "nome_jogador")]),
]

# ---------------------------------------------------------
# EXCLUIR LINHA DE UM JOGADOR EM UM JOGO
# (tire o # para usar e ajuste o id_jogo e o nome)
# ---------------------------------------------------------

# estatisticas_jogos <- estatisticas_jogos[
#   !(estatisticas_jogos$edicao == edicao_atual &
#       estatisticas_jogos$id_jogo == 1 &
#       estatisticas_jogos$nome_jogador == "Percy"),
# ]

# ---------------------------------------------------------
# EXCLUIR UM JOGO INTEIRO (os dois times)
# (tire o # para usar e ajuste o id_jogo)
# ---------------------------------------------------------

# estatisticas_jogos <- estatisticas_jogos[
#   !(estatisticas_jogos$edicao == edicao_atual &
#       estatisticas_jogos$id_jogo == 10),
# ]

# ---------------------------------------------------------
# EXPORTAR OS CSV DA EDICAO ATUAL
# Gera csvs/<edicao>/dados.csv e csvs/<edicao>/dados_times.csv
# (ex.: csvs/2/dados.csv). As pastas das outras edicoes nao sao mexidas.
# Antes, rode o Estatisticas_Partidas.R para criar estatisticas_time.
# ---------------------------------------------------------

pasta_edicao <- file.path(pasta_csvs, edicao_atual)
dir.create(pasta_edicao, recursive = TRUE, showWarnings = FALSE)

caminho_jogadores <- file.path(pasta_edicao, "dados.csv")
caminho_times     <- file.path(pasta_edicao, "dados_times.csv")

write.csv(subset(estatisticas_jogos, edicao == edicao_atual),
          caminho_jogadores, row.names = FALSE)
write.csv(subset(estatisticas_time, edicao == edicao_atual),
          caminho_times, row.names = FALSE)

# ---------------------------------------------------------
# CARREGAR OS CSV DE VOLTA (uma edicao ou varias)
# O csv da 1a edicao nao tem a coluna "edicao"; a funcao cria.
# ---------------------------------------------------------

carregar_base <- function(arquivo, edicao) {
  d <- read.csv(arquivo, stringsAsFactors = FALSE)
  if (!"edicao" %in% names(d)) d$edicao <- edicao
  d
}

# Retomar a edicao atual de onde parou:
# estatisticas_jogos <- carregar_base(caminho_jogadores, edicao_atual)

# Juntar as duas edicoes para comparar (use este data frame no lugar de
# estatisticas_jogos; as funcoes de grafico/analise filtram pela edicao):
# base_ed1 <- carregar_base(file.path(pasta_csvs, 1, "dados.csv"), 1)
# base_ed2 <- carregar_base(file.path(pasta_csvs, 2, "dados.csv"), 2)
# estatisticas_todas <- rbind(base_ed1, base_ed2[, names(base_ed1)])
