# 🏆 NorlamScore | Data Hub - Norlam League

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![R](https://img.shields.io/badge/R-276DC3?style=for-the-badge&logo=r&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)

> Hub de dados, estatísticas e scout da **NORLAM LEAGUE**, liga amadora de futebol society de Nova Iguaçu (RJ). 

Este projeto é uma plataforma completa de *Sports Analytics*, inspirada em aplicativos como Sofascore e FotMob. Ele engloba desde a modelagem e estruturação da base de dados dos jogos até o cálculo de métricas avançadas, algoritmos de notas e visualização interativa de desempenho dos jogadores.

---

## 🎯 Objetivo do Projeto

O objetivo do NorlamScore é trazer o rigor analítico do futebol profissional para o cenário amador. Através deste aplicativo, jogadores e times podem analisar suas performances baseadas em dados concretos, comparando métricas defensivas e ofensivas, eficiência de passes, e mapas de estatísticas.

## ✨ Principais Funcionalidades

- **🧮 Algoritmo de Rating Personalizado:** Sistema de notas de 3.0 a 10.0 calculado dinamicamente com base em pesos para diferentes ações (gols, desarmes, eficiência de passes, defesas difíceis), separando métricas para jogadores de linha e goleiros.
- **🏅 Sistema de Badges:** Classificação automática do estilo de jogo do atleta (Ex: *Matador🎯*, *Maestro🧠*, *Controlador🎮*, *Muralha🛡️*, *Driblador⚡*) baseada no percentil de suas estatísticas em relação à liga.
- **📊 Dashboards Individuais:** Visão detalhada por jogador, exibindo totais, médias por jogo e barras de eficiência (ex: % de passes certos, taxa de conversão de gols).
- **🕸️ Gráficos de Radar (Spider Charts):** Comparação *Head-to-Head* entre dois jogadores utilizando `Plotly` para evidenciar pontos fortes e fracos em Criação, Ataque, Defesa, Passe e Drible.
- **📈 Análise XY (Scatter Plots):** Gráficos de dispersão customizáveis para comparar tendências da liga (ex: Criação vs Ataque), identificando facilmente os *outliers* do campeonato.
- **🏆 Rankings da Liga:** Acompanhamento em tempo real dos artilheiros, maiores assistentes, líderes de nota média e MVP (Most Valuable Player) por partida.

## 🛠️ Arquitetura e Tecnologias

O projeto foi construído utilizando uma abordagem híbrida (R e Python):

1. **Coleta e Estruturação de Dados (R):**
   - Scripts (`Adicionando dados.R`, `Criacao_base_de_dados.R`) para inserção manual estruturada do scout de cada partida.
   - Tratamento de duplicatas e manipulação de *dataframes* base relacionais (Jogos, Times, Jogadores, Eventos).
2. **Engenharia de Features e Backend (Python/Pandas):**
   - Arquivo `backend.py` responsável pelas lógicas de negócio: normalização estatística (Z-score/Regressão à média), cálculo avançado de eficiência e algoritmos de pontuação.
3. **Frontend Interativo (Streamlit/Plotly):**
   - O `app.py` consome os dados e gera uma interface web fluida e reativa, renderizando métricas e gráficos interativos.

## 🚀 Como Executar o Projeto Localmente

**Pré-requisitos:** Python 3.8+ instalado.

1. Clone o repositório:
```bash
git clone https://github.com/seu-usuario/norlam-score.git
cd norlam-score
```

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Execute a aplicação:
```bash
streamlit run app.py
```

4. Acesse no navegador em `http://localhost:8501`.

## 📸 Screenshots
*(Adicione aqui algumas imagens ou GIFs do seu app rodando, como o dashboard principal e o gráfico de radar)*

<div align="center">
  <!-- Exemplo: <img src="caminho/para/imagem1.png" width="400"> -->
  <!-- Exemplo: <img src="caminho/para/imagem2.png" width="400"> -->
</div>

## 👨‍💻 Autor

Criado e mantido por **[Seu Nome/Nickname]**. 
Fique à vontade para se conectar comigo no [LinkedIn](https://linkedin.com/in/seu-perfil) ou explorar outros projetos no meu [Portfólio](https://seu-site.com).