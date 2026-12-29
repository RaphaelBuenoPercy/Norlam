# Estrutura do projeto

```
app.py              ponto de entrada (streamlit run app.py): barra lateral, cabeçalho e a navegação
paginas/            uma página por arquivo (pg_*.py, 3 linhas cada): chamam a função de ui/aba_*.py
norlam/             dados e cálculos (não usa Streamlit)
  base.py             classe Base: carrega um escopo (1ª, 2ª edição ou todas) e junta os módulos abaixo
  leitura.py          acha e lê os csv (pasta csvs/<edição>/), padroniza, valida e junta as edições
  validacao.py        regras de conferência dos dados (erro/aviso) -> B.problemas, mostrado na barra lateral
  padronizacao.py     rodada (número + etapa) e jogadores (nome derivado do id_jogador)
  constantes.py       PORCENTAGENS, FASES_MATA, INDICES_RADAR...
  acesso.py           get_jogador, eh_goleiro, colunas, adversário, time de cada jogador
  notas.py            score → nota (pela calibração congelada); consistência; MVP por jogo
  calibracao.py       calibração congelada da nota (norlam/calibracao.json), por edição e por grupo
  estatisticas.py     totais, médias, porcentagens, índices (features), eficiência
  rankings.py         rankings de jogadores
  perfil.py           radar e selos
  splits.py           por fase, por adversário, evolução entre edições
  times.py            classificação, médias coletivas, elenco, líderes
  recordes.py         recordes (jogo único, uma edição, todos os tempos), com filtros
  frivolities.py      curiosidades: junta todas, + placares, goleiros e times
  frivolities_atuacoes.py   curiosidades de um jogo (a maioria é uma linha numa tabela)
  frivolities_carreira.py   curiosidades ao longo do campeonato (somas, médias, nômades)
  partidas.py         lista de partidas e resumo de um jogo (MVP, box score)
  selecoes.py         seleção da rodada (pelas notas) e da edição (votação, salva pelo admin)
  confrontos.py       confronto direto entre dois times (jogos, campanha, números coletivos)
  campeonato.py       uma edição como campeonato: tabela e resultados dos grupos, chaveamento, campeão
  fotos.py            fotos guardadas dos jogadores (fotos/<id_jogador>.png), quem tem foto e o casamento de arquivos com jogadores
  auditoria.py        a nota acompanha o que acontece em campo? (medidas e veredictos em português)
  trofeus.py          troféus por jogador (campeão, craque, artilheiro...), Hall da Fama e quadro de prêmios
  armazenamento.py    onde o admin grava seleção e fotos: disco local ou branch `dados` do GitHub
  textos.py           nome_bonito, cor_nota
ui/                 interface (uma aba por arquivo; cada uma vira uma página)
  links.py            links diretos (?edicao=1&jogador=Gigio, ?partida=1-3): lê do endereço e grava nele
  config.py           cores, categorias dos cartões, listas de porcentagens
  estilo.py           CSS (classes .nl-*)
  componentes.py      peças reutilizadas: cartões, chips, tabela lado a lado, gráficos
  sidebar.py          barra lateral (edição, time, jogador)
  dados.py            carregamento em cache de cada escopo
  aba_*.py            jogador, comparar, times, partidas, rankings, recordes, xy
  secao_selecoes.py   seção "Seleções" (usada na aba Rankings)
  admin.py            modo admin (senha): seleção da edição e fotos guardadas dos jogadores
  aba_campeonato.py   grupos (tabela + resultados) e chaveamento do mata-mata
  aba_hall.py         Hall da Fama (2 por edição), campeões e prêmios de cada edição
  aba_nota.py         página Nota: como a nota funciona, pesos, referência congelada e auditoria
  aba_fotos.py        página Fotos (só admin): foto de qualquer jogador, uma a uma ou várias de uma vez
  selecao_imagem.py   desenha o PNG de uma seleção (jogadores em campo); Pillow, sem Streamlit
  secao_selecoes.py   seção "Seleções" (Rankings): cartões e imagem para baixar
  trofeus_texto.py    texto dos troféus ("Campeão 1ª", "Campeão ×2") usado no perfil e no cartão
  aba_cartao.py       sub-aba Jogador > Cartão (foto opcional, baixar PNG)
  cartao_imagem.py    desenha o PNG do cartão e prepara a foto enviada (Pillow, sem Streamlit)
tests/teste_fumaca.py   roda o app inteiro (sem Streamlit instalado) em ~200 seleções
tests/test_validacao.py testes (pytest) da validação e da padronização
tests/test_notas.py     testes (pytest) da nota: calibração congelada, sem dependência entre jogos
tests/test_selecoes.py  testes (pytest) das seleções e do confronto entre times
tests/test_campeonato_cartao.py  testes (pytest) do campeonato, das fotos e do cartão
congelar_calibracao.py  congela a calibração de uma edição (python congelar_calibracao.py 2)
.streamlit/config.toml  tema escuro
```

Os csv ficam em uma pasta por edição: `C:\Arquivos Rapha\Futebol\Norlam\csvs\1\dados.csv`,
`...\csvs\2\dados.csv` etc. (dentro da pasta também vale `dados_ed2.csv`; o `dados_times.csv` é ignorado).
Outra pasta `csvs`: variável de ambiente `NORLAM_CSVS`, ou uma pasta `csvs` ao lado do `app.py`.

## Como adicionar coisas

- **Nova consulta/cálculo** (ex.: ranking de consistência): escolha o arquivo do assunto em
  `norlam/` e crie um método com `self`, usando `self.df` e `self.calcular_notas()`. Ele já fica
  disponível na interface como `B.ranking_consistencia()`. Assunto novo: crie
  `norlam/<assunto>.py` com `class <Assunto>Mixin:` e acrescente na lista de `Base` em `base.py`.
- **Novo recorde**: `norlam/recordes.py` (aceita os mesmos filtros: `posicoes`, `fase`, `time`, `top_n`).
- **Nova curiosidade**: se for "o maior/menor X em um jogo", é só uma linha em `especificacoes`
  de `_friv_atuacoes_tabela` (`norlam/frivolities_atuacoes.py`: chave, título, filtro, ordem, texto
  do valor e do contexto). Outras viram um método `_friv_...` na categoria certa, que devolve cartões
  `self._cartao(chave, categoria, titulo, valor, quem, contexto)`. Depois, o ícone em
  `ICONES_FRIVOLITIES` (`ui/config.py`); uma categoria nova entra em `CATEGORIAS_FRIVOLITIES`.
- **Nova página**: crie `ui/aba_<nome>.py` com `def aba_<nome>(B): ...` (use as peças de
  `ui/componentes.py`), um `paginas/pg_<nome>.py` de 3 linhas (copie um existente; o prefixo `pg_` evita
  repetir o nome de arquivos de `norlam/`) e registre com `st.Page(...)` na lista `PAGINAS` do `app.py`.
  O contexto (`B`, edição, jogador) vem de `st.session_state["contexto"]`.
- **Nova edição**: crie a pasta com o número dela dentro de `csvs` (ex.: `csvs\3\dados.csv`).
- **Nova porcentagem**: `PORCENTAGENS` (`norlam/constantes.py`); para aparecer nos cartões, `PCT_CARTAO`
  em `ui/config.py`.
- **Cores e CSS**: `ui/config.py` e `ui/estilo.py`.

## Dados: chaves e validação

- **O `id_jogador` é a chave da pessoa.** O nome mostrado vem do id (o nome mais usado na edição
  mais recente em que ele aparece), então grafias diferentes entre edições viram o mesmo jogador.
  Nomes iguais com ids diferentes ganham `#id`; quem foi goleiro em uma edição e jogou na linha em
  outra vira `Nome (GOL)` e `Nome`. O resto do app continua agrupando por `nome_jogador`, que
  agora é 1 para 1 com o id.
- **`rodada` é sempre número** (1, 2, 3 nos grupos; 4 semifinais; 5 final e 3º lugar) e **`etapa`**
  é o texto para mostrar ("Rodada 1", "Semifinal", "3º lugar", "Final"). Use `etapa` na tela.
  Textos antigos ("Semi", "Final") são convertidos ao ler.
- **A validação roda a cada leitura** e não bloqueia nada: `B.problemas` (DataFrame com nível,
  edição, jogo, time, jogador e mensagem) aparece na barra lateral. Regra nova do tipo "A não pode
  passar de B": uma linha em `REGRAS_LINHA` (`norlam/validacao.py`).

## Campeonato e cartão do jogador

- **Aba Campeonato**: por edição, tabela da fase de grupos, resultados por rodada e chaveamento
  (semifinais → final, com o 3º lugar junto da final). Etapa ainda não jogada aparece como "a definir"
  quando as semifinais já aconteceram; o campeão sai do vencedor da final.
- **Cartão do jogador** (Jogador → 🪪 Cartão): PNG 1080x1350 para WhatsApp/Instagram. O jogador pode
  **enviar uma foto** e escolher o enquadramento (posição horizontal, vertical e zoom); ela é usada só
  naquele cartão, sem ser guardada. Os números do cartão são gols e assistências (defesas e defesas
  difíceis, para goleiro) e as **4 estatísticas em que o jogador aparece melhor na liga**, com a posição
  dele (ex.: "#3 de 24"); só entram estatísticas de acerto (passes certos, não passes tentados). O admin
  pode **guardar** a foto do jogador (`fotos/<id_jogador>.png`, veja *Armazenamento*); a foto
  guardada vale para todas as edições e aparece sozinha nos próximos cartões.
- **Fonte do cartão**: vem em `assets/fonte.ttf` e `assets/fonte-negrito.ttf` (DejaVu Sans, licença em
  `assets/LICENCA-fonte-DejaVu.txt`). **Essa pasta precisa ir para o repositório**: o servidor do Streamlit
  Cloud não tem as fontes do sistema e sem ela os acentos quebram. Para outra fonte, troque esses dois arquivos.

## Seleções e modo admin

- **Seleção da rodada**: automática (1 goleiro + os 6 jogadores de linha de maior nota na rodada).
  A rodada 5 reúne o 3º lugar e a final.
- **Seleção da edição**: **11 jogadores** (1 goleiro + 10 de linha), escolhida por votação; o admin define em
  Rankings → Seleções → "Da edição". Fica salva em `selecoes/selecao_ed<N>.json`, guardando o `id_jogador` de cada
  escolhido (veja *Armazenamento*). Pode ficar com menos de 11 enquanto a votação não termina.
- **Imagem das seleções** (PNG 1080x1350, para baixar): campo com os jogadores nas posições (ataque, meio,
  defesa com os alas nas pontas, goleiro), foto guardada ou iniciais, nota e, na rodada, a ⭐ do craque.
  Linhas com mais de 5 jogadores se dividem em duas.
- **Admin**: senha em `ADMIN_SENHA` no `.streamlit/secrets.toml` (`ADMIN_SENHA = "..."`) ou na variável de
  ambiente `NORLAM_ADMIN_SENHA`; o campo fica na barra lateral ("🔐 Admin"). Sem senha configurada,
  ninguém edita. A tabela "Qualidade dos dados" e os detalhes técnicos do cartão só aparecem para o admin.
- **Confronto entre times**: aba Times (jogos entre os dois, campanha e barras de participação) e
  gráfico de participação por jogo na aba Partidas.

## Confiança na nota

- **Por que essa nota?** Em cada jogo (Jogador → Jogo a jogo) um gráfico mostra quanto cada pedaço da fórmula pôs no
  score (ataque, criação, construção, defesa, drible e penalização; para goleiro, defesas e aproveitamentos), onde o
  score ficou na referência congelada e quantos % dos jogos ele superou (`B.explicar_nota`).
- **Página Nota**: explica a fórmula, mostra a tabela de pesos (vem de `PESOS_LINHA`/`PESOS_GOLEIRO` em
  `norlam/constantes.py`, os mesmos números que a fórmula usa), de onde vem a referência de cada edição e a **auditoria**.
- **Auditoria** (`norlam/auditoria.py`): só mede, não ajusta nada. Mede se o melhor da partida é do time vencedor, se a nota
  média do time acompanha o saldo de gols, a nota por resultado (vitória/empate/derrota), se quem faz gol tem nota maior e
  a relação entre gols sofridos e nota do goleiro. Cada medida vira um veredicto ✅ / 🟡 / ⚠️; com menos de 8 jogos a
  página avisa que são indícios. Os limites dos veredictos estão em `_veredictos`.
- Pesos da fórmula: mexeu em `PESOS_*`? Aumente `VERSAO_FORMULA` (`calibracao.py`) e congele de novo; o teste
  `test_scores_rapidos_batem_com_a_formula_linha_a_linha` protege a fórmula.

## Fotos dos jogadores

- Guardadas por `id_jogador` em `fotos/<id>.png` (512 px, recorte quadrado), no armazenamento do app (veja
  *Armazenamento*). Quem tem foto vem de **uma listagem só** (`ids_com_foto`): jogador sem foto não gera consulta.
- Aparecem em: perfil (Jogador e Comparar), cartão PNG, imagens das seleções, rankings, MVP da partida e Hall da Fama.
  Na página vai uma **miniatura** em JPEG (leve), nunca a foto inteira.
- **Página Fotos (só admin)**: não existe no menu para o visitante. O admin não precisa de aprovação (as permissões são
  combinadas com os jogadores fora do site). "Uma foto": escolhe o jogador, envia, ajusta o enquadramento e salva.
  "Várias de uma vez": o nome do arquivo é o nome do jogador (sem ligar para acento e maiúscula); o app mostra quem foi
  reconhecido antes de salvar.
- O jogador comum continua podendo enviar uma foto só para o próprio cartão, sem guardá-la (Jogador → Cartão).

## Troféus e Hall da Fama

Tudo é guardado e consultado pelo `id_jogador`. O perfil e o cartão mostram os troféus da **carreira inteira**
(todas as edições), qualquer que seja a edição escolhida na barra lateral; troféu repetido vira "Campeão ×2".

- **Calculados dos números, só em edição encerrada (final jogada)**: Campeão (quem jogou pelo time campeão),
  Craque (maior nota média entre jogadores de linha, mínimo de 3 jogos), Melhor goleiro (idem, entre goleiros),
  Artilheiro e Garçom (empate divide o prêmio).
- **Definidos pelo admin**: Seleção da edição e **Hall da Fama** (página própria; **só 2 por edição**, o limite é
  validado em `salvar_hall_da_fama`). O editor mostra o craque e o artilheiro como sugestão.
  Fica em `hall/hall_ed<N>.json` (ids).
- A página Hall da Fama usa sempre a base de todas as edições e mostra também o quadro de prêmios.
- No cartão cabem os troféus em uma fileira; o que não couber vira "+N". Ordem: Hall da Fama, Campeão, Craque,
  Artilheiro, Melhor goleiro, Garçom, Seleção da edição (`TROFEUS` em `norlam/constantes.py`).

## Armazenamento (seleção, hall e fotos)

`norlam/armazenamento.py` decide onde ficam os arquivos que o admin grava pelo app (nomes lógicos
`selecoes/selecao_ed<N>.json`, `hall/hall_ed<N>.json` e `fotos/<id>.png`):

- **Disco local** (padrão, bom para rodar no computador): a seleção na pasta do csv da edição e as fotos em
  `fotos/`, ao lado de `csvs`. No Streamlit Cloud o disco é apagado quando o app reinicia.
- **GitHub**, quando `GITHUB_REPO` ("dono/repositorio") e `GITHUB_TOKEN` (token com *Contents: Read and write*)
  estão nos Secrets ou no ambiente: grava na branch `dados` (`GITHUB_BRANCH_DADOS` muda o nome), criada sozinha na
  primeira gravação. Como não é a branch publicada, o app não reinicia; leituras ficam 60 s em cache.
- Erros do GitHub (token errado, sem permissão, repositório inexistente) chegam à tela do admin como mensagem em
  português; nada é gravado pela metade.

## Nota (calibração congelada)

- A nota de um jogo = score (fórmula em `notas.py`) → posição desse score na **referência congelada**
  da edição do jogo, no grupo dele (**linha** ou **goleiro**, nunca misturados) → escala de 3 a 10.
- A referência fica em `norlam/calibracao.json` (versione junto com o código). **Nenhum outro jogo
  entra na conta**: lançar, corrigir ou apagar jogos não muda nota alguma; juntar edições também não.
- Edição nova sem calibração própria usa a da edição congelada mais próxima (a barra lateral
  mostra qual). Ao terminar a edição: `python congelar_calibracao.py <edição>`. Depois de corrigir
  dados de uma edição já congelada: `python congelar_calibracao.py <edição> --sobrescrever`
  (as notas dela mudam, de propósito).
- Mudou os pesos (`PESOS_*` em `constantes.py`) ou a forma de `_partes_linha`/`_partes_goleiro`? Aumente `VERSAO_FORMULA` (`calibracao.py`) e
  congele todas as edições de novo; até lá o app mostra notas provisórias.
- Radar, selos e evolução comparam goleiros só com goleiros e linha só com linha; com menos de
  `MIN_JOGOS_SELO` jogos o selo é "Em avaliação".

## Regras do projeto

- A interface recebe a base `B` como **parâmetro** (primeiro argumento de cada função). Não use
  variável global para ela: cada sessão do app pode estar em um escopo diferente.
- `norlam/` não importa Streamlit; `ui/` não calcula estatística (pede à `B`).
- `calcular_notas()` devolve um DataFrame em cache: não modifique o resultado (copie antes).
- No site só a página aberta roda, mas o teste de fumaça roda todas juntas: dois widgets iguais (mesmo
  tipo, rótulo e opções) em páginas diferentes dão `StreamlitDuplicateElementId` lá. Passe
  `key="<aba>_<nome>"` (ex.: `key="xy_posicao"`) em widgets que possam repetir.
- Widgets de uma página somem (e voltam ao padrão) quando se sai dela; a barra lateral (edição, time,
  jogador) é a que persiste entre páginas.
- Depois de mexer: `python tests/teste_fumaca.py` (precisa dar "N/N cenários ok") e `python -m pytest tests`.

## Refatoração (antes → depois)

`app.py` 1102 linhas → ~65 + 13 arquivos em `ui/` (o maior tem ~220);
`backend.py` 957 linhas → 15 arquivos em `norlam/` (o maior, `frivolities.py`, tem ~225; os demais, até 165); `edicoes.py` → `norlam/leitura.py`.
Comportamento idêntico ao anterior, comparado em 948 cenários de tela e 4.543 chamadas das
50 funções do backend (3 escopos), antes e depois. A aba Recordes veio depois: as abas antigas
continuaram idênticas nos mesmos 948 cenários.

### Achados

| Situação | Item |
|---|---|
| Feito | Backend deixou de ser um módulo com variáveis globais executado uma vez por escopo (impedia dividir o arquivo): virou a classe `Base`, uma por escopo, com um módulo por assunto. |
| Feito | `B` deixou de ser global do script: passa por parâmetro. |
| Feito | `matplotlib` removido (importado e nunca usado; ~435 ms de import; provado com import bloqueado). |
| Feito | Resíduos: `sys.path.insert` e reexportações sem uso, `import numpy` local redundante, função `nome_bonito` do app (só repassava `B.nome_bonito`), lista de jogadores duplicada (sidebar e comparar). |
| Feito | As 5 funções sem uso (`comparar`, `historico_jogos`, `normalizar_liga`, `ranking_geral`, `score_geral`) e outras duas (`percentil`, `carregar_dados`) foram removidas; também saíram o `global df` e a chave repetida de `pct_defesas` em `nome_bonito`. |
| Proposto | `B.stats` traz, junto das estatísticas, colunas de identificação numéricas (`id_jogo`, `id_jogador`, `rodada`, placares). Inofensivo hoje (o app escolhe as colunas), mas poderia ser restringido. |

## Desempenho

Medido com 6 edições (689 linhas) e conferido contra a versão anterior: 140 blocos de resultado
(notas, rankings, radar, selos, recordes, curiosidades, cartões, campeonato, lista de problemas...)
em 4 escopos saíram idênticos.

- `eh_goleiro` consulta um conjunto montado uma vez (antes varria a tabela a cada chamada; era chamada
  centenas de vezes por tela).
- O percentil do radar e dos selos é calculado uma vez por base (`_percentis_radar`), não a cada jogador.
- O score da nota é calculado para todos os jogos de uma vez (`calcular_scores`), sem `apply` linha a linha.
  `tests/test_notas.py` confere esse cálculo contra a fórmula escrita linha a linha: mexeu nos pesos, aumente
  `VERSAO_FORMULA` (`calibracao.py`) e congele de novo.
- A validação dos csv usa máscaras e agregações (só as linhas com problema viram mensagem).
- `ranking_nota`, `notas_por_jogo`, `adicionar_adversario` e a posição efetiva dos recordes não repetem
  filtros por jogador/jogo.

## Versões

`requirements.txt` fixa as versões testadas (o app foi executado com elas, inclusive com o Streamlit de
verdade). `requirements-dev.txt` acrescenta o pytest. Pede Python 3.11 ou mais novo.

## Arquivos antigos

`backend.py` e `edicoes.py` (raiz do repositório) foram substituídos por `norlam/` e não são mais
importados por nada; `__pycache__/` não deve ir para o repositório (veja o `.gitignore`).

## Fórmula da nota: versões

- **Versão 2**: saiu o desconto `gols * 2` do score do goleiro (eram os gols que o próprio goleiro marcou).
  Nenhum outro desconto entrou no lugar. Nenhum goleiro tinha marcado gol, então nenhuma nota mudou.
- **Versão 1**: fórmula original.

## Navegação e visual

- **Páginas, não abas** (`st.navigation`, menu no topo): o Streamlit roda só a página aberta (mais rápido) e
  cada uma tem endereço próprio (`/jogador`, `/times`, `/campeonato`, `/graficos-xy`...).
- **Links diretos**: o endereço leva a edição (`?edicao=1`, `2` ou `todas`), o jogador (`?jogador=Gigio`) e, em
  Partidas, o jogo (`?partida=1-3` = 3º jogo da 1ª edição). Valores inválidos são ignorados. Link serve só como
  valor inicial: depois quem manda é a escolha na tela, e o endereço acompanha.
- **Contraste do Bravo**: chips de cor escura ganham contorno claro (`chip_time`); nos gráficos o Bravo é
  grafite com contorno branco (`COR_PLOT` em `ui/config.py`).
- **Celular**: tabelas largas rolam para o lado (`.nl-rolagem`), cartões e chaveamento se reorganizam (`@media`
  em `ui/estilo.py`) e os filtros menos usados dos Recordes ficam recolhidos.
- **Edição começando**: com menos de `MIN_JOGOS_ANALISE` (4) jogos lançados, Times, Campeonato, Rankings,
  Recordes e Gráficos XY mostram um aviso no topo (`aviso_edicao_comecando`).

