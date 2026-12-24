"""Aba Recordes: marcas em um jogo, em uma edição, de todos os tempos e curiosidades."""

import streamlit as st

from .componentes import aviso_edicao_comecando, chip_time, grid_cards, html, tabela_nl
from .config import CATEGORIAS_FRIVOLITIES, ICONES_FRIVOLITIES

SECOES = ["⚡ Jogo único", "📅 Em uma edição", "🌟 Todos os tempos", "🎲 Frivolities"]
FASES = {"Todas": None, "Grupos": "Grupos", "Mata-Mata": "Mata-Mata"}
MODOS = {"Total": "total", "Média por jogo": "media"}

AVISO_ESCOPO = ("Escopo atual: apenas a edição selecionada. Para ver o histórico completo, "
                "selecione “Todas as edições juntas” na barra lateral.")


def _formatar_valor(B, stat, modo, valor):
    if stat in B.PORCENTAGENS:
        return f"{valor:.1f}%"
    if stat == "nota" or modo == "media":
        return f"{valor:.2f}"
    return f"{int(valor)}"


def _rotulo_stat(B, stat, modo, secao):
    if stat == "nota":
        return "Nota no jogo" if secao == 0 else "Nota média"
    if modo == "media" and stat not in B.PORCENTAGENS:
        return f"{B.nome_bonito(stat)} (média por jogo)"
    return B.nome_bonito(stat)


def _filtros(B, secao):
    """Barra de filtros. As seções aparecem uma de cada vez, então os rótulos não se repetem
    na tela (e os rótulos são diferentes dos de outras abas, por causa dos IDs do Streamlit)."""
    agregado = secao != 0
    opcoes = B.STATS_RECORDE + (list(B.PORCENTAGENS) if agregado else [])

    c1, c2, c3, c4 = st.columns([1.4, 1, 1, 1.1])
    stat = c1.selectbox("Estatística do recorde", opcoes, format_func=B.nome_bonito)
    fase = FASES[c2.selectbox("Fase dos jogos", list(FASES))]
    escolha_time = c3.selectbox("Time (nos jogos)", ["Todos"] + B.times_disponiveis())
    time = None if escolha_time == "Todos" else escolha_time

    # a nota e as porcentagens já são médias; nas demais dá para escolher
    modo = "total"
    if agregado and stat != "nota" and stat not in B.PORCENTAGENS:
        modo = MODOS[c4.radio("Modo", list(MODOS), horizontal=True)]

    # os filtros menos usados ficam recolhidos (no celular a tela fica bem mais limpa)
    with st.expander("Mais filtros: posição, mínimos e quantidade"):
        d1, d2, d3, d4 = st.columns([1.6, 1, 1, 1.1])
        posicoes = d1.multiselect("Posições (vazio = todas)", B.posicoes_disponiveis(fase, time))
        min_jogos = d2.number_input("Mínimo de jogos", min_value=1, max_value=50, value=2, step=1) if agregado else 1
        top_n = int(d3.number_input("Quantos mostrar", min_value=3, max_value=50, value=10, step=1))

        # porcentagem: poucas tentativas distorcem (1 de 1 = 100%), então o recorde exige um mínimo
        min_tentativas = 0
        if agregado and stat in B.PORCENTAGENS:
            min_tentativas = int(d4.number_input("Mínimo de tentativas (porcentagens)", min_value=0,
                                                 max_value=100, value=3, step=1,
                                                 key="recordes_min_tentativas"))

    return {"stat": stat, "modo": modo, "min_jogos": int(min_jogos), "posicoes": posicoes or None,
            "fase": fase, "time": time, "top_n": top_n, "min_tentativas": min_tentativas}


def _mostrar(B, resultado, filtros, secao):
    if resultado.empty:
        st.info("Nenhum recorde com esses filtros.")
        return

    stat, modo = filtros["stat"], filtros["modo"]
    rotulo = _rotulo_stat(B, stat, modo, secao)
    valores = [_formatar_valor(B, stat, modo, v) for v in resultado["valor"]]
    primeiro = resultado.iloc[0]
    tem_tent = "tentativas" in resultado.columns   # só nas porcentagens

    def tent(r):
        return [int(r["tentativas"])] if tem_tent else []

    if secao == 0:
        contexto = (f"vs {primeiro['adversario']} · {primeiro['placar']} · {primeiro['edicao']}ª ed · "
                    f"{primeiro['etapa']}")
    elif secao == 1:
        contexto = f"{primeiro['edicao']}ª edição · {primeiro['jogos']} jogos"
    else:
        contexto = f"Edições: {primeiro['edicoes']} · {primeiro['jogos']} jogos"
    if tem_tent:
        contexto += f" · {int(primeiro['tentativas'])} tentativas"

    # destaque do 1º lugar
    html(f"""
    <div class='nl-hero nl-hero-mini'>
      <div>
        <div class='nome'>🥇 {primeiro['jogador']}</div>
        <div class='meta'>{chip_time(primeiro['time'])} <span class='nl-chip'>{contexto}</span></div>
      </div>
      <div class='nl-nota'>
        <div class='valor' style='color:#f1c40f'>{valores[0]}</div>
        <div class='rotulo'>{rotulo.upper()}</div>
      </div>
    </div>
    """)

    # tabela completa
    if secao == 0:
        cabecalhos = ["#", "JOGADOR", "TIME", "ADVERSÁRIO", "PLACAR", "ED.", "ETAPA", rotulo.upper()]
        linhas = [[k, r["jogador"], chip_time(r["time"]), r["adversario"], r["placar"], f"{r['edicao']}ª",
                   r["etapa"], f"<b>{v}</b>"]
                  for k, (r, v) in enumerate(zip(resultado.to_dict("records"), valores), start=1)]
        esquerda = (1, 2, 3)
    elif secao == 1:
        cabecalhos = ["#", "JOGADOR", "EDIÇÃO", "TIME", "JOGOS"] + (["TENTATIVAS"] if tem_tent else []) + [rotulo.upper()]
        linhas = [[k, r["jogador"], f"{r['edicao']}ª", chip_time(r["time"]), r["jogos"], *tent(r), f"<b>{v}</b>"]
                  for k, (r, v) in enumerate(zip(resultado.to_dict("records"), valores), start=1)]
        esquerda = (1, 3)
    else:
        cabecalhos = ["#", "JOGADOR", "TIME", "EDIÇÕES", "JOGOS"] + (["TENTATIVAS"] if tem_tent else []) + [rotulo.upper()]
        linhas = [[k, r["jogador"], chip_time(r["time"]), r["edicoes"], r["jogos"], *tent(r), f"<b>{v}</b>"]
                  for k, (r, v) in enumerate(zip(resultado.to_dict("records"), valores), start=1)]
        esquerda = (1, 2)

    tabela_nl(cabecalhos, linhas, esquerda)


def _frivolities(B):
    cartoes = B.frivolities()

    if not cartoes:
        st.info("Ainda não há dados suficientes para as curiosidades.")
        return

    for categoria, titulo in CATEGORIAS_FRIVOLITIES.items():
        grupo = [c for c in cartoes if c["categoria"] == categoria]
        if not grupo:
            continue
        st.markdown(f"##### {titulo}")
        grid_cards([
            {"rotulo": f"{ICONES_FRIVOLITIES.get(c['chave'], '🎲')} {c['titulo']}",
             "valor": c["valor"], "pct": c["quem"], "sub": c["contexto"]}
            for c in grupo
        ], largo=True)

    st.caption("Curiosidades calculadas sobre os jogos do escopo escolhido na barra lateral"
               + (" (nômades só aparecem juntando as edições)." if not B.MULTI else "."))


def aba_recordes(B):
    aviso_edicao_comecando(B)
    secao_txt = st.radio("Seção", SECOES, horizontal=True, key="recordes_secao")
    secao = SECOES.index(secao_txt)

    if secao == 3:
        _frivolities(B)
        return

    if secao == 2 and not B.MULTI:
        st.caption(AVISO_ESCOPO)

    filtros = _filtros(B, secao)
    comuns = {k: filtros[k] for k in ("posicoes", "fase", "time", "top_n")}

    if secao == 0:
        resultado = B.recordes_jogo_unico(filtros["stat"], **comuns)
    else:
        metodo = B.recordes_edicao if secao == 1 else B.recordes_todos_tempos
        resultado = metodo(filtros["stat"], filtros["modo"], filtros["min_jogos"],
                           min_tentativas=filtros["min_tentativas"], **comuns)

    _mostrar(B, resultado, filtros, secao)
