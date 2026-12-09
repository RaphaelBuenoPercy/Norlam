# Estrutura do projeto

```
app.py              ponto de entrada (streamlit run app.py): só monta a página
norlam/             dados e cálculos (não usa Streamlit)
  base.py             classe Base: carrega um escopo (1ª, 2ª edição ou todas) e junta os módulos abaixo
  leitura.py          acha e lê os csv (pasta csvs/<edição>/) e junta as edições
  constantes.py       PORCENTAGENS, FASES_MATA, INDICES_RADAR...
  acesso.py           get_jogador, eh_goleiro, colunas, adversário, time de cada jogador
  notas.py            score → percentil → nota; consistência; MVP por jogo
  estatisticas.py     totais, médias, porcentagens, índices (features), eficiência
  rankings.py         rankings de jogadores
  perfil.py           radar e selos
  splits.py           por fase, por adversário, evolução entre edições
  times.py            classificação, médias coletivas, elenco, líderes
  recordes.py         recordes (jogo único, uma edição, todos os tempos, com filtros) e curiosidades
  partidas.py         lista de partidas e resumo de um jogo (MVP, box score)
  textos.py           nome_bonito, cor_nota
ui/                 interface (uma aba por arquivo)
  config.py           cores, categorias dos cartões, listas de porcentagens
  estilo.py           CSS (classes .nl-*)
  componentes.py      peças reutilizadas: cartões, chips, tabela lado a lado, gráficos
  sidebar.py          barra lateral (edição, time, jogador)
  dados.py            carregamento em cache de cada escopo
  aba_*.py            jogador, comparar, times, partidas, rankings, recordes, xy
tests/teste_fumaca.py   roda o app inteiro (sem Streamlit instalado) em ~200 seleções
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
- **Novo recorde ou curiosidade**: `norlam/recordes.py` (um recorde novo aceita os mesmos filtros:
  `posicoes`, `fase`, `time`, `top_n`; uma curiosidade nova é um método `_friv_...` somado em
  `frivolities()`, com o ícone em `ICONES_FRIVOLITIES` de `ui/config.py`).
- **Nova aba**: crie `ui/aba_<nome>.py` com `def aba_<nome>(B): ...` (use as peças de
  `ui/componentes.py`), importe em `app.py`, inclua o nome em `st.tabs([...])` e um `with tab_<nome>:`.
- **Nova edição**: crie a pasta com o número dela dentro de `csvs` (ex.: `csvs\3\dados.csv`).
- **Nova porcentagem**: `PORCENTAGENS` (`norlam/constantes.py`); para aparecer nos cartões, `PCT_CARTAO`
  em `ui/config.py`.
- **Cores e CSS**: `ui/config.py` e `ui/estilo.py`.

## Regras do projeto

- A interface recebe a base `B` como **parâmetro** (primeiro argumento de cada função). Não use
  variável global para ela: cada sessão do app pode estar em um escopo diferente.
- `norlam/` não importa Streamlit; `ui/` não calcula estatística (pede à `B`).
- `calcular_notas()` devolve um DataFrame em cache: não modifique o resultado (copie antes).
- O Streamlit desenha todas as abas na mesma execução: dois widgets iguais (mesmo tipo, rótulo e
  opções) em abas diferentes dão `StreamlitDuplicateElementId`. Passe `key="<aba>_<nome>"` (ex.:
  `key="xy_posicao"`) em widgets que possam repetir. O teste de fumaça detecta esse erro.
- Depois de mexer: `python tests/teste_fumaca.py` (precisa dar "N/N cenários ok").

## Refatoração (antes → depois)

`app.py` 1102 linhas → ~65 + 13 arquivos em `ui/` (o maior tem ~220);
`backend.py` 957 linhas → 12 arquivos em `norlam/` (o maior, `recordes.py`, tem 332; os demais, até 165); `edicoes.py` → `norlam/leitura.py`.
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
| Proposto | 5 funções sem nenhum uso no app: `comparar`, `historico_jogos`, `normalizar_liga`, `ranking_geral`, `score_geral` (esta só é chamada pelas outras duas). Mantidas onde estão; apague se não usa fora do app. |
| Proposto | `B.stats` traz, junto das estatísticas, colunas de identificação numéricas (`id_jogo`, `id_jogador`, `rodada`, placares). Inofensivo hoje (o app escolhe as colunas), mas poderia ser restringido. |
