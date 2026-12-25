"""Seleções: da rodada (automática, pelas notas) e da edição (votação; o admin define)."""

from pathlib import Path

import streamlit as st

from norlam.constantes import TAMANHO_SELECAO_EDICAO_LINHA

from . import cartao_imagem, selecao_imagem
from .admin import eh_admin
from .componentes import chip_time, grid_cards, html

TIPOS = ["Da rodada", "Da edição"]

# arquivos que definem como a imagem sai: se mudarem (deploy novo), o cache das imagens é refeito
ARQUIVOS_DA_IMAGEM = [Path(m.__file__) for m in (cartao_imagem, selecao_imagem)]


def _modificados():
    return tuple(a.stat().st_mtime_ns for a in ARQUIVOS_DA_IMAGEM if a.exists())


@st.cache_data(show_spinner=False)
def _png_selecao(titulo, subtitulo, jogadores, legenda, versao_do_codigo):
    # "versao_do_codigo" faz o cache valer só para o código atual (veja aba_cartao.py)
    return selecao_imagem.gerar_selecao(titulo, subtitulo, jogadores, legenda)


def _foto(B, nome):
    try:
        return B.foto_do_jogador(nome)
    except OSError:      # sem conexão com o GitHub: a imagem sai com as iniciais
        return None


def _imagem(B, sel, titulo, subtitulo, arquivo, chave, estrela=False, legenda=""):
    """Imagem da seleção (campo com os jogadores nas posições) e botão para baixar."""
    melhor = sel["nota"].max() if estrela else None
    jogadores = [{"nome": r["nome_jogador"], "time": r["time"], "posicao": r["posicao"], "grupo": r["grupo"],
                  "nota": float(r["nota"]), "cor_nota": B.cor_nota(r["nota"]), "foto": _foto(B, r["nome_jogador"]),
                  "estrela": melhor is not None and r["nota"] == melhor}
                 for r in sel.to_dict("records")]
    png = _png_selecao(titulo, subtitulo, jogadores, legenda, _modificados())

    st.markdown("##### 🖼️ Imagem para compartilhar")
    st.image(png, width=420)
    st.download_button("⬇️ Baixar imagem da seleção", png, file_name=arquivo, mime="image/png", key=chave)


def _cartoes(sel, rotulo_nota, destacar_melhor=False):
    melhor = sel["nota"].max() if destacar_melhor else None
    itens = []
    for r in sel.to_dict("records"):
        icone = "🧤" if r["grupo"] == "goleiro" else "⚽"
        estrela = "⭐ " if melhor is not None and r["nota"] == melhor else ""
        itens.append({
            "rotulo": f"{icone} {r['posicao']}",
            "valor": f"{estrela}{r['nome_jogador']}",
            "pct": f"{rotulo_nota} {r['nota']:.2f}",
            "sub": f"{chip_time(r['time'])} {int(r['gols'])} gols · {int(r['assists'])} assist.",
        })
    grid_cards(itens)


def _selecao_rodada(B):
    rodadas = B.rodadas_disponiveis()
    if rodadas.empty:
        st.info("Ainda não há rodadas para montar a seleção.")
        return

    i = st.selectbox("Rodada", list(rodadas.index), index=len(rodadas) - 1,
                     format_func=lambda k: rodadas.loc[k, "rotulo"], key="selecao_rodada")
    escolhida = rodadas.loc[i]
    sel = B.selecao_da_rodada(int(escolhida["edicao"]), int(escolhida["rodada"]))

    if sel.empty:
        st.info("Sem jogadores nesta rodada.")
        return

    html(f"<div style='margin:.2rem 0 .4rem'><b>Seleção da rodada</b> · {escolhida['rotulo']}</div>")
    _cartoes(sel, "Nota", destacar_melhor=True)
    st.caption(f"{int(escolhida['jogos'])} jogo(s) na rodada. O goleiro e os 6 jogadores de linha com a "
               "maior nota; a ⭐ é o craque da rodada.")
    _imagem(B, sel, "SELEÇÃO DA RODADA", escolhida["rotulo"], f"selecao_rodada_{int(escolhida['edicao'])}ed_"
            f"{int(escolhida['rodada'])}.png", "selecao_baixar_rodada", estrela=True, legenda="craque da rodada")


def _editor(B, edicao):
    """Só para o admin: escolher os 11 da seleção (id_jogador é o que fica salvo)."""
    jogadores = B.jogadores_da_edicao(edicao)
    nomes = dict(zip(jogadores["id_jogador"], jogadores["nome_jogador"]))
    goleiros = list(jogadores.loc[jogadores["grupo"] == "goleiro", "id_jogador"])
    linha = list(jogadores.loc[jogadores["grupo"] == "linha", "id_jogador"])
    salvo = B.ler_selecao_edicao(edicao) or {"goleiro": None, "linha": []}

    with st.expander("🛠️ Definir a seleção da edição (admin)", expanded=not salvo["linha"]):
        st.caption(f"Salvando em: {B.armazenamento.descricao()}.")
        opcoes_gol = [None] + goleiros
        gol_atual = salvo["goleiro"] if salvo["goleiro"] in goleiros else None
        goleiro = st.selectbox("Goleiro da seleção", opcoes_gol, index=opcoes_gol.index(gol_atual),
                               format_func=lambda i: "— nenhum —" if i is None else nomes[i],
                               key=f"selecao_goleiro_{edicao}")
        escolhidos = st.multiselect(f"Jogadores de linha (até {TAMANHO_SELECAO_EDICAO_LINHA})", linha,
                                    default=[i for i in salvo["linha"] if i in linha],
                                    format_func=lambda i: nomes[i], max_selections=TAMANHO_SELECAO_EDICAO_LINHA,
                                    key=f"selecao_linha_{edicao}")

        if st.button("Salvar seleção", key=f"selecao_salvar_{edicao}"):
            try:
                B.salvar_selecao_edicao(edicao, goleiro, escolhidos)
            except (ValueError, OSError) as erro:
                st.error(f"Não salvei: {erro}")
            else:
                st.success("Seleção salva.")


def _selecao_edicao(B):
    edicoes = sorted(int(e) for e in B.df["edicao"].unique())
    if len(edicoes) > 1:
        edicao = st.selectbox("Edição", edicoes, index=len(edicoes) - 1,
                              format_func=lambda e: f"{e}ª edição", key="selecao_edicao_ed")
    else:
        edicao = edicoes[0]

    if eh_admin():
        _editor(B, edicao)

    sel = B.selecao_da_edicao(edicao)
    if sel is None or sel.empty:
        st.info(f"A seleção da {edicao}ª edição ainda não foi definida"
                + ("." if eh_admin() else ": ela sai depois da votação."))
        return

    html(f"<div style='margin:.2rem 0 .4rem'><b>Seleção da {edicao}ª edição</b></div>")
    _cartoes(sel, "Nota média")
    atualizado = (B.ler_selecao_edicao(edicao) or {}).get("atualizado_em")
    st.caption("Escolhida por votação" + (f" · atualizada em {atualizado}" if atualizado else "")
               + f". Os números são da {edicao}ª edição.")
    _imagem(B, sel, f"SELEÇÃO DA {edicao}ª EDIÇÃO", "Escolhida por votação",
            f"selecao_{edicao}a_edicao.png", "selecao_baixar_edicao")


def secao_selecoes(B):
    st.markdown("##### ⭐ Seleções")
    tipo = st.radio("Tipo de seleção", TIPOS, horizontal=True, key="selecoes_tipo")
    if tipo == TIPOS[0]:
        _selecao_rodada(B)
    else:
        _selecao_edicao(B)
