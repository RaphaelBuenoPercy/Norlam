# =========================================================
# CRIACAO DA BASE DE DADOS
# Cria o data frame vazio com as estatisticas por jogador
# em cada jogo. Rode este script primeiro, a cada edicao.
# =========================================================

# Edicao que esta sendo populada (1, 2, 3...).
# Os outros scripts usam esta variavel, entao ajuste so aqui.
edicao_atual <- 2

# Criando um data frame vazio para estatísticas por jogador em cada jogo

estatisticas_jogos <- data.frame(
  
  # Edição (o id_jogo recomeça em 1 a cada edição, então a chave do jogo
  # é edicao + id_jogo)
  edicao         = integer(),
  
  # Identificação do jogo
  id_jogo        = integer(),
  fase           = character(),  
  rodada         = integer(),   # sempre numero: 1, 2, 3 (grupos), 4 (semi), 5 (3o lugar e final)
  placar_time    = integer(),
  placar_adv     = integer(),
  
  # Identificação do jogador e time
  # (id_jogador é fixo por pessoa, em todas as edições)
  id_jogador     = integer(),
  nome_jogador   = character(),
  time           = character(),
  posicao        = character(),
  
  # Passes
  passes_totais   = integer(),
  passes_certos   = integer(),
  chances_criadas = integer(),
  
  # Defesa
  desarmes        = integer(),
  interceptacoes  = integer(),
  bloqueios       = integer(),
  
  # Posse
  posse_ganha     = integer(),
  posse_perdida   = integer(),
  
  # Goleiro
  tentativas_defesa     = integer(),
  defesas   = integer(),
  tentativas_defesas_dificies     = integer(),
  defesas_dificies   = integer(),

  # Chutes
  chutes_tentados          = integer(),
  chutes_no_gol            = integer(),
  boas_chances             = integer(),
  boas_chances_convertidas = integer(),
  
  # Dribles
  dribles_tentados          = integer(),
  dribles                   = integer(),
  dribles_sofridos_tentados = integer(),
  dribles_sofridos          = integer(),
  
  # Participações
  gols    = integer(),
  assists = integer(),
  pre_ast = integer(),

  stringsAsFactors = FALSE
)

# Visualizar estrutura
str(estatisticas_jogos)
