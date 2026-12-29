# 🏆 NorlamScore | Data Hub - Norlam League

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![R](https://img.shields.io/badge/R-276DC3?style=for-the-badge&logo=r&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)

> Hub de dados, estatísticas e scout da **NORLAM LEAGUE**, liga amadora de futebol society de Nova Iguaçu (RJ).
> App online: **https://norlamleague.streamlit.app**

Plataforma de *Sports Analytics* inspirada em Sofascore e FotMob: do lançamento do scout de cada partida até
notas, rankings, recordes e cartões de jogador para compartilhar.

## ✨ O que o app tem

| Página | O que mostra |
|---|---|
| 👤 **Jogador** | Visão geral com a posição do jogador na liga em cada estatística, eficiência, jogo a jogo, splits (grupos x mata-mata, por adversário, evolução entre edições) o **🪪 Cartão compartilhável** (com foto opcional) e os **troféus** da carreira |
| ⚔️ **Comparar** | Dois jogadores lado a lado (média por jogo ou total) com radar |
| 🏟️ **Times** | Classificação, médias coletivas, elenco e **confronto entre dois times** |
| 🏁 **Campeonato** | Tabela e resultados da fase de grupos, chaveamento do mata-mata e campeão |
| 📋 **Partidas** | Resumo do jogo: placar, MVP, números coletivos, gráfico de participação e box score |
| 🏆 **Rankings** | Destaques, **seleção da rodada** (automática, 7 jogadores) e **seleção da edição** (por votação, 11 jogadores), com **imagem para baixar**, e ranking por estatística |
| 🏅 **Recordes** | Em um jogo, em uma edição e de todos os tempos (com mínimo de tentativas nas porcentagens), mais as curiosidades (*frivolities*) |
| 🔍 **Nota** | Como a nota funciona: pesos, referência congelada, distribuição e **auditoria** (a nota acompanha o resultado?) |
| 🏛️ **Hall da Fama** | Os 2 jogadores de cada edição, os campeões e os prêmios (craque, artilheiro, garçom, melhor goleiro) |
| 📈 **Gráficos XY** | Dispersão entre duas estatísticas, com mínimo de tentativas separado para cada eixo |
| 📸 **Fotos** *(só admin)* | Cadastrar a foto de qualquer jogador, uma a uma ou várias de uma vez |

Dá para ver uma edição por vez ou **todas as edições juntas**.

**Links diretos:** o endereço do navegador leva a página, a edição e o jogador escolhidos, é só copiar e mandar no WhatsApp:
`/jogador?edicao=1&jogador=Gigio` ou `/partidas?edicao=1&partida=1-3` (3º jogo da 1ª edição).
No celular as tabelas rolam para o lado e os filtros menos usados ficam recolhidos.

## 🧮 Como a nota funciona

- Em cada jogo, a seção **Por que essa nota?** mostra quanto cada pedaço da fórmula pôs no score.
- A nota vai de um **score** por jogo (pesos diferentes para jogador de linha e goleiro) para uma escala de 3 a 10.
- A conversão usa uma **calibração congelada por edição** (`norlam/calibracao.json`): a nota de um jogo só depende
  dos dados dele. Lançar, corrigir ou apagar outro jogo nunca muda a nota. Jogador de linha e goleiro têm calibrações separadas.
- Edição nova sem calibração própria usa a da edição congelada mais próxima. Ao terminar a edição:
  `python congelar_calibracao.py <edição>` (e `--sobrescrever` para refazer depois de corrigir dados).
- Mudou os pesos da fórmula? Aumente `VERSAO_FORMULA` em `norlam/calibracao.py` e congele todas as edições de novo.
- Selos (Matador, Maestro, Controlador, Muralha, Driblador, Completo) e radar comparam goleiro só com goleiro e linha só
  com linha. Com menos de 3 jogos o selo é "Em avaliação".

## ✅ Qualidade dos dados

- Cada csv é conferido ao ser lido (valor impossível, placar que não bate, rodada diferente entre os times, id com
  dois nomes...). O resultado aparece na barra lateral, em "Qualidade dos dados"; nada é corrigido sozinho.
- O jogador é identificado pelo **`id_jogador`** (o nome mostrado vem do id), então grafias diferentes entre edições
  viram a mesma pessoa.
- `rodada` é sempre número e `etapa` é o texto (Rodada 1, Semifinal, 3º lugar, Final).

## 🛠️ Arquitetura

- **Entrada dos dados (R):** `Criacao_base_de_dados.R` → `Adicionando_dados_ed2.R` (ou o da edição) →
  `Estatisticas_Partidas.R` → `Utilitarios.R`, que exporta `csvs/<edição>/dados.csv`.
- **Cálculos (Python/Pandas):** pacote `norlam/` (sem Streamlit): leitura, validação, notas, rankings, recordes, times...
- **Interface (Streamlit/Plotly):** `app.py`, `paginas/` e `ui/` (uma página por assunto, cada uma com endereço próprio). O cartão do jogador é desenhado com Pillow.

O mapa completo, as regras do projeto e como adicionar páginas, recordes e curiosidades estão em [`ESTRUTURA.md`](ESTRUTURA.md).

## 🚀 Executar localmente

Requer **Python 3.11 ou mais novo**.

```bash
git clone <url-do-repositório>
cd <pasta-do-repositório>
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Abra `http://localhost:8501`. Os csv ficam em `csvs/<edição>/dados.csv` (por exemplo `csvs/1/dados.csv`); para usar
outra pasta, defina a variável de ambiente `NORLAM_CSVS`. Uma edição nova é só criar a pasta com o número dela.

### Testes

```bash
pip install -r requirements-dev.txt
python -m pytest tests               # notas, validação, seleções, campeonato, cartão, recordes
python tests/teste_fumaca.py         # roda o app inteiro em centenas de seleções (precisa dar "N/N cenários ok")
```

## ☁️ Publicar no Streamlit Community Cloud

1. O repositório precisa ter `app.py`, `requirements.txt`, as pastas `norlam/`, `ui/`, `csvs/` e **`assets/`**
   (fonte do cartão; sem ela os acentos quebram) e o arquivo `norlam/calibracao.json`.
2. Em *Advanced settings*, use Python 3.11 ou mais novo.
3. Em *Secrets*, defina a senha do modo admin e o acesso ao GitHub (veja abaixo):
   `ADMIN_SENHA = "sua-senha"`.
4. Depois de subir mudanças, use *Manage app → Reboot app* se algo parecer desatualizado.

### Guardar a seleção e as fotos (GitHub)

O disco do Cloud é temporário: o que o admin salva pelo app (a **seleção da edição** e as **fotos dos jogadores**)
sumiria quando o app reinicia. Para não perder, o app grava numa branch própria do seu repositório (padrão `dados`).
Como não é a branch que o Streamlit publica, gravar lá **não reinicia o app**, e o histórico do git é o backup.

1. No GitHub: *Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token*.
   Em *Repository access* escolha só este repositório; em *Permissions → Repository permissions*, **Contents: Read and write**.
2. No Streamlit Cloud: *Manage app → Settings → Secrets*, acrescente (veja `.streamlit/secrets.toml.example`):

```toml
ADMIN_SENHA = "sua-senha"
GITHUB_REPO = "seu-usuario/nome-do-repositorio"
GITHUB_TOKEN = "github_pat_..."
# GITHUB_BRANCH_DADOS = "dados"     # opcional: nome da branch
```

3. Pronto: no primeiro salvamento o app cria a branch `dados`, com `selecoes/selecao_ed<N>.json`, `hall/hall_ed<N>.json` e `fotos/<id>.png`.
   O painel de admin mostra onde está salvando ("GitHub (…, branch dados)" ou "disco local").

O token fica só nos Secrets (nunca no repositório). Se o repositório é público, as fotos guardadas também são públicas.
Sem `GITHUB_REPO` e `GITHUB_TOKEN`, o app usa o disco local (bom para rodar no seu computador).

## 🔐 Modo admin

Quem tem a senha (`ADMIN_SENHA` em `.streamlit/secrets.toml` ou a variável `NORLAM_ADMIN_SENHA`) define a **seleção da
edição** (escolhida por votação) e guarda a **foto de cada jogador** para o cartão. Sem senha configurada, ninguém edita.
A tabela "Qualidade dos dados" (erros de lançamento) e os detalhes técnicos do cartão também só aparecem para o admin.

**Fotos:** o admin guarda a foto de qualquer jogador na página 📸 Fotos, sem fluxo de aprovação (as permissões são
combinadas com os jogadores fora do site). A foto aparece no perfil, no cartão, nas seleções, nos rankings e no Hall da Fama.

## 👨‍💻 Autor

Criado e mantido por **Raphael** ([@RaphaelBuenoPercy](https://github.com/RaphaelBuenoPercy)).
