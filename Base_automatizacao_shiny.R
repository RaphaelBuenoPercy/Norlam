times <- data.frame(
  id_time = c(1,2,3,4),
  nome_time = c("Alfa","Bravo","Charlie","Delta"),
  stringsAsFactors = FALSE
)

# ---------------------------------------------------------
# 2ª EDIÇÃO - ELENCOS
# id_jogador é fixo por pessoa (os mesmos ids da 1ª edição);
# os ids 29 a 34 são jogadores novos.
# Nomes na grafia da 1ª edição: B.Simões = Bernardo Simões,
# Gui Simões = Guilherme, Matheuzinho = Matheusinho,
# L.Marcelo = Luiz Marcelo.
# Goleiros: Andrey (Alfa), Oliver (Bravo), Rafa Rio (Charlie)
# e Alan (Delta - confirmar; o Fernando joga na linha).
# ---------------------------------------------------------
jogadores <- data.frame(
  id_jogador = c(
    32, 9, 5, 30, 31, 12, 7,       # Alfa
    33, 18, 25, 16, 19, 20, 21,    # Bravo
    34, 27, 24, 11, 23, 26, 10,    # Charlie
    8, 4, 2, 17, 3, 22, 29         # Delta
  ),
  nome_jogador = c(
    "Andrey","Baroni","Zachi","Trem Bala","Serpa","L.Marcelo","Japa",
    "Oliver","Gigio","B.Simões","Alleck","Gui Simões","Gustavo","Matheuzinho",
    "Rafa Rio","Bezin","Arnaldo","Artur","Gabigol","Jeffinho","Granja",
    "Alan","Renan Delgado","Percy","Bebrabo","Eduardo","Fernando","Beraldo"
  ),
  id_time = c(rep(1,7), rep(2,7), rep(3,7), rep(4,7)),
  stringsAsFactors = FALSE
)

# ---------------------------------------------------------
# 2ª EDIÇÃO - JOGOS   >>> PREENCHER <<<
# Escreva o nome do time (Alfa, Bravo, Charlie ou Delta) em casa/fora
# e o placar. Deixe NA o que ainda não foi definido.
# Assumi o mesmo formato da 1ª edição: 6 jogos de grupos (3 rodadas),
# 2 semifinais, disputa de 3º lugar e final.
# ---------------------------------------------------------
jogos <- data.frame(
  id_jogo = 1:10,
  fase    = c(rep("Grupos", 6), rep("Mata-Mata", 4)),
  rodada  = c(1, 1, 2, 2, 3, 3, "Semi", "Semi", "Terceiro Lugar", "Final"),
  casa    = c(NA, NA, NA, NA, NA, NA, NA, NA, NA, NA),
  fora    = c(NA, NA, NA, NA, NA, NA, NA, NA, NA, NA),
  placar_casa = c(NA, NA, NA, NA, NA, NA, NA, NA, NA, NA),
  placar_fora = c(NA, NA, NA, NA, NA, NA, NA, NA, NA, NA),
  stringsAsFactors = FALSE
)

# converte os nomes dos times em ids (não mexer)
jogos$id_time_casa <- times$id_time[match(jogos$casa, times$nome_time)]
jogos$id_time_fora <- times$id_time[match(jogos$fora, times$nome_time)]

# texto que aparece na lista de jogos
rotulo_jogos <- paste0(
  "Jogo ", jogos$id_jogo, " - ",
  ifelse(is.na(jogos$casa) | is.na(jogos$fora), "a definir",
         paste(jogos$casa, "x", jogos$fora)),
  " (", jogos$rodada, ")"
)

eventos <- data.frame(
  id_evento = integer(),
  id_jogo = integer(),
  minuto = numeric(),
  tipo_evento = character(),
  sucesso = logical(),
  stringsAsFactors = FALSE
)

# (corrigido: esta tabela não existia e a registrar_evento() dava erro)
participantes_evento <- data.frame(
  id_evento = integer(),
  id_jogador = integer(),
  papel = character(),
  stringsAsFactors = FALSE
)

registrar_evento <- function(id_jogo, minuto, tipo_evento,
                             jogadores_realizaram,
                             jogadores_sofreram = NULL,
                             sucesso = TRUE){
  
  novo_id <- ifelse(nrow(eventos)==0,1,max(eventos$id_evento)+1)
  
  # adiciona evento
  eventos <<- rbind(eventos,
                    data.frame(
                      id_evento = novo_id,
                      id_jogo = id_jogo,
                      minuto = minuto,
                      tipo_evento = tipo_evento,
                      sucesso = sucesso
                    ))
  
  # adiciona quem realizou
  for(j in jogadores_realizaram){
    participantes_evento <<- rbind(participantes_evento,
                                   data.frame(
                                     id_evento = novo_id,
                                     id_jogador = j,
                                     papel = "realizou"
                                   ))
  }
  
  # adiciona quem sofreu
  if(!is.null(jogadores_sofreram)){
    for(j in jogadores_sofreram){
      participantes_evento <<- rbind(participantes_evento,
                                     data.frame(
                                       id_evento = novo_id,
                                       id_jogador = j,
                                       papel = "sofreu"
                                     ))
    }
  }
}

# Exemplo de uso (tire o # para testar; id_jogo, minuto, tipo, quem realizou, quem sofreu):
# Gigio (18) dribla Gabigol (23) aos 5,2 min do jogo 1
# registrar_evento(1, 5.20, "drible", 18, 23, sucesso = TRUE)
# registrar_evento(1, 7.30, "posse_ganha", c(18, 23))

library(dplyr)
library(tidyr)

gerar_estatisticas <- function(){
  
  base <- participantes_evento %>%
    filter(papel == "realizou") %>%
    left_join(eventos, by = "id_evento")
  
  estat <- base %>%
    group_by(id_jogo, id_jogador, tipo_evento) %>%
    summarise(total = n(), .groups="drop") %>%
    pivot_wider(names_from = tipo_evento,
                values_from = total,
                values_fill = 0)
  
  estat %>%
    left_join(jogadores, by = "id_jogador") %>%
    left_join(jogos, by = "id_jogo")
}

# estatisticas_jogos <- gerar_estatisticas()
