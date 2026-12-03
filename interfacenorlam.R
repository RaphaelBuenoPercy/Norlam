library(shiny)

### -------------------------
### BASE DE DADOS INICIAL (2ª EDIÇÃO)
### -------------------------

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

eventos <- data.frame()
participantes_evento <- data.frame()

### -------------------------
### UI
### -------------------------

ui <- fluidPage(
  
  titlePanel("Scout do Campeonato"),
  
  sidebarLayout(
    
    sidebarPanel(
      
      selectInput("jogo", "Selecionar Jogo:",
                  choices = setNames(jogos$id_jogo, rotulo_jogos)),
      
      uiOutput("jogadores_ui"),
      
      numericInput(
        "minuto",
        "Minuto:",
        value = 1,
        min = 0,
        max = 50,
        step = 1
      ),
      
      selectInput("tipo_evento", "Evento:",
                  choices = c(
                    # Passe
                    "passe",
                    "chance_criada",
                    
                    # Defesa
                    "desarme",
                    "interceptacao",
                    "bloqueio",
                    
                    # Posse
                    "posse_ganha",
                    "posse_perdida",
                    
                    # Goleiro
                    "tentativa_defesa",
                    "tentativa_defesa_dificil",
                    
                    # Chutes
                    "chute",
                    "chute_no_gol",
                    "boa_chance",
                    "boa_chance_convertida",
                    
                    # Drible
                    "drible",
                    
                    # Participação direta
                    "gol",
                    "assist",
                    "pre_assist"
                  )
      ),
      
      checkboxInput("sucesso", "Sucesso?", TRUE),
      
      actionButton("registrar", "Registrar Evento", 
                   class = "btn-primary")
    ),
    
    
    mainPanel(
      h4("Eventos Registrados"),
      tableOutput("tabela_eventos")
    )
  )
)

### -------------------------
### SERVER
### -------------------------

server <- function(input, output, session) {
  
  eventos_r <- reactiveVal(data.frame(
    id_evento = integer(),
    id_jogo = integer(),
    minuto = numeric(),
    tipo_evento = character(),
    sucesso = logical()
  ))
  
  participantes_r <- reactiveVal(data.frame(
    id_evento = integer(),
    id_jogador = integer(),
    papel = character()
  ))
  
  registrar_evento <- function(df, id_realizou, id_sofreu = NULL, evento, sucesso = NA) {
    
    # índice do jogador que realizou
    i <- which(df$id_jogador == id_realizou)
    
    if(evento == "boa_chance") {
      
      df$boas_chances[i] <- df$boas_chances[i] + 1
      
      if(sucesso == TRUE) {
        df$boas_chances_convertidas[i] <- df$boas_chances_convertidas[i] + 1
        df$gols[i] <- df$gols[i] + 1
        df$chutes_tentados[i] <- df$chutes_tentados[i] + 1
        df$chutes_no_gol[i] <- df$chutes_no_gol[i] + 1
      }
      
    }
    
    if(evento == "gol") {
      df$gols[i] <- df$gols[i] + 1
      df$chutes_tentados[i] <- df$chutes_tentados[i] + 1
      df$chutes_no_gol[i] <- df$chutes_no_gol[i] + 1
    }
    
    if(evento == "assist") {
      df$assists[i] <- df$assists[i] + 1
      df$passes_totais[i] <- df$passes_totais[i] + 1
      df$passes_certos[i] <- df$passes_certos[i] + 1
    }
    
    if(evento == "pre_ast") {
      df$pre_ast[i] <- df$pre_ast[i] + 1
      df$passes_totais[i] <- df$passes_totais[i] + 1
      df$passes_certos[i] <- df$passes_certos[i] + 1
    }
    
    if(evento == "drible") {
      
      df$dribles_tentados[i] <- df$dribles_tentados[i] + 1
      
      if(sucesso == TRUE) {
        df$dribles[i] <- df$dribles[i] + 1
      }
      
      if(!is.null(id_sofreu)) {
        
        j <- which(df$id_jogador == id_sofreu)
        
        df$dribles_sofridos_tentados[j] <- df$dribles_sofridos_tentados[j] + 1
        
        if(sucesso == TRUE) {
          df$dribles_sofridos[j] <- df$dribles_sofridos[j] + 1
        }
      }
    }
    
    return(df)
  }
  
  # Atualiza jogadores quando troca jogo
  output$jogadores_ui <- renderUI({
    
    jogo_atual <- jogos[jogos$id_jogo == input$jogo, ]
    
    times_do_jogo <- c(jogo_atual$id_time_casa,
                       jogo_atual$id_time_fora)
    
    # Enquanto os confrontos não forem preenchidos em "jogos",
    # mostra os jogadores dos 4 times
    if (length(times_do_jogo) == 0 || anyNA(times_do_jogo)) {
      jogadores_disponiveis <- jogadores
    } else {
      jogadores_disponiveis <- jogadores[
        jogadores$id_time %in% times_do_jogo, ]
    }
    
    # "Nome (Time)" - os jogadores trocaram de time na 2ª edição
    nome_com_time <- paste0(
      jogadores_disponiveis$nome_jogador, " (",
      times$nome_time[match(jogadores_disponiveis$id_time, times$id_time)], ")"
    )
    
    tagList(
      selectizeInput("realizaram",
                     "Quem realizou:",
                     choices = setNames(jogadores_disponiveis$id_jogador,
                                        nome_com_time),
                     multiple = TRUE),
      
      selectizeInput("sofreram",
                     "Quem sofreu:",
                     choices = setNames(jogadores_disponiveis$id_jogador,
                                        nome_com_time),
                     multiple = TRUE)
    )
  })
  
  observeEvent(input$registrar, {
    
    novo_id <- ifelse(nrow(eventos_r())==0,
                      1,
                      max(eventos_r()$id_evento)+1)
    
    # Registrar evento
    # (corrigido: havia uma virgula duplicada depois de minuto, que dava erro)
    novo_evento <- data.frame(
      id_evento = novo_id,
      id_jogo = input$jogo,
      minuto = input$minuto,
      tipo_evento = input$tipo_evento,
      sucesso = input$sucesso
    )
    
    eventos_r(rbind(eventos_r(), novo_evento))
    
    # Quem realizou
    if(!is.null(input$realizaram)){
      for(j in input$realizaram){
        participantes_r(rbind(participantes_r(),
                              data.frame(
                                id_evento = novo_id,
                                id_jogador = as.numeric(j),
                                papel = "realizou"
                              )))
      }
    }
    
    # Quem sofreu
    if(!is.null(input$sofreram)){
      for(j in input$sofreram){
        participantes_r(rbind(participantes_r(),
                              data.frame(
                                id_evento = novo_id,
                                id_jogador = as.numeric(j),
                                papel = "sofreu"
                              )))
      }
    }
    
  })
  
  output$tabela_eventos <- renderTable({
    eventos_r()
  })
  
}

shinyApp(ui, server)
