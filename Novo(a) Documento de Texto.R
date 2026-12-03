library(shiny)

### -------------------------
### BASE DE DADOS INICIAL
### -------------------------

times <- data.frame(
  id_time = c(1,2,3,4),
  nome_time = c("Alfa","Bravo","Charlie","Delta"),
  stringsAsFactors = FALSE
)

jogadores <- data.frame(
  id_jogador = 1:28,
  nome_jogador = c(
    "Renan Emerique","Percy","Eduardo","Renan Delgado","Zachi","Bruno",
    "Alan","Baroni","Granja","Artur","L.Marcelo","G.Mateus","Nicolas",
    "Vitão","Alleck","Bebrabo","Gigio","Gui Simões","Gustavo","Matheuzinho",
    "Fernando","Gabigol","Arnaldo","B.Simões","Jeffinho","Bezin","Danni"
  ),
  id_time = c(rep(4,6), rep(1,7), rep(2,7), rep(3,7)),
  stringsAsFactors = FALSE
)

jogos <- data.frame(
  id_jogo = c(1,2),
  fase = c("Grupos","Grupos"),
  rodada = c(1,1),
  id_time_casa = c(2,1),
  id_time_fora = c(3,4),
  stringsAsFactors = FALSE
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
                  choices = jogos$id_jogo),
      
      uiOutput("jogadores_ui"),
      
      selectInput("tipo_evento", "Evento:",
                  choices = c("passe",
                              "chute",
                              "desarme",
                              "interceptacao",
                              "bloqueio",
                              "posse_ganha",
                              "posse_perdida",
                              "drible",
                              "gol",
                              "assist")),
      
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
  
  # Atualiza jogadores quando troca jogo
  output$jogadores_ui <- renderUI({
    
    jogo_atual <- jogos[jogos$id_jogo == input$jogo, ]
    
    times_do_jogo <- c(jogo_atual$id_time_casa,
                       jogo_atual$id_time_fora)
    
    jogadores_disponiveis <- jogadores[
      jogadores$id_time %in% times_do_jogo, ]
    
    tagList(
      selectizeInput("realizaram",
                     "Quem realizou:",
                     choices = setNames(jogadores_disponiveis$id_jogador,
                                        jogadores_disponiveis$nome_jogador),
                     multiple = TRUE),
      
      selectizeInput("sofreram",
                     "Quem sofreu:",
                     choices = setNames(jogadores_disponiveis$id_jogador,
                                        jogadores_disponiveis$nome_jogador),
                     multiple = TRUE)
    )
  })
  
  observeEvent(input$registrar, {
    
    novo_id <- ifelse(nrow(eventos_r())==0,
                      1,
                      max(eventos_r()$id_evento)+1)
    
    # Registrar evento
    novo_evento <- data.frame(
      id_evento = novo_id,
      id_jogo = input$jogo,
      minuto = as.numeric(Sys.time()),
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