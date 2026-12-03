# =========================================================
# UTILITARIOS
# Trechos soltos: rode so o que precisar (nao rode o arquivo
# inteiro de uma vez, principalmente as partes de exclusao).
# =========================================================

# Edicao em uso (definida no Criacao_base_de_dados.R)
if (!exists("edicao_atual")) edicao_atual <- 2

# Pasta onde ficam os csv (ajuste se mudar de computador)
pasta_dados <- file.path("C:", "Arquivos Rapha", "Futebol", "Norlam")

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
# Gera dados_ed2.csv e dados_times_ed2.csv (o numero e a edicao).
# Os arquivos da 1a edicao (dados.csv e dados_times.csv) nao sao mexidos.
# Antes, rode o Estatisticas_Partidas.R para criar estatisticas_time.
# ---------------------------------------------------------

caminho_jogadores <- file.path(pasta_dados, paste0("dados_ed", edicao_atual, ".csv"))
caminho_times     <- file.path(pasta_dados, paste0("dados_times_ed", edicao_atual, ".csv"))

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
# base_ed1 <- carregar_base(file.path(pasta_dados, "dados.csv"), 1)
# base_ed2 <- carregar_base(file.path(pasta_dados, "dados_ed2.csv"), 2)
# estatisticas_todas <- rbind(base_ed1, base_ed2[, names(base_ed1)])
