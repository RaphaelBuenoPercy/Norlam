"""Página Hall da Fama: os 2 jogadores de cada edição, os campeões e os prêmios de cada edição."""

import base64
import html as _html

import streamlit as st

from norlam.constantes import TAMANHO_HALL_POR_EDICAO
from norlam.trofeus import sem_sufixo_goleiro

from .admin import eh_admin
from .componentes import chip_time, html, tabela_nl
from .config import CORES_CHIP


def _foto(B, nome):
    try:
        return B.foto_do_jogador(nome)
    except OSError:
        return None


def _iniciais(nome):
    partes = [p for p in sem_sufixo_goleiro(nome).replace(".", " ").split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def _cartao(B, jogador):
    nome = sem_sufixo_goleiro(jogador["nome_jogador"])
    foto = _foto(B, jogador["nome_jogador"])
    if foto:
        imagem = f"<img class='foto' src='data:image/png;base64,{base64.b64encode(foto).decode()}' alt=''>"
    else:
        fundo, texto = CORES_CHIP.get(jogador["time"], ("#555555", "#FFFFFF"))
        imagem = f"<div class='iniciais' style='background:{fundo};color:{texto}'>{_iniciais(nome)}</div>"
    return (f"<div class='nl-hall-card'>{imagem}<div>"
            f"<div class='nome'>🏛️ {_html.escape(nome)}</div>"
            f"<div>{chip_time(jogador['time'])}<span class='nl-chip'>{jogador['posicao']}</span></div>"
            f"<div class='sub'>nota média {jogador['nota']:.2f} · {int(jogador['gols'])} gols · "
            f"{int(jogador['assists'])} assist. · {int(jogador['jogos'])} jogos</div></div></div>")


def _editor(B, edicao):
    """Só para o admin: escolher quem entra no Hall da Fama da edição (no máximo 2)."""
    jogadores = B.jogadores_da_edicao(edicao)
    nomes = dict(zip(jogadores["id_jogador"], jogadores["nome_jogador"].map(sem_sufixo_goleiro)))
    salvo = B.ler_hall_da_fama(edicao) or []

    with st.expander(f"🛠️ Definir o Hall da Fama da {edicao}ª edição (admin)", expanded=not salvo):
        st.caption(f"Salvando em: {B.armazenamento.descricao()}.")
        sugestao = B.sugestao_hall_da_fama(edicao)
        if sugestao["craque"] or sugestao["artilheiro"]:
            st.caption("Pelos números: craque " + (", ".join(nomes[i] for i in sugestao["craque"]) or "—")
                       + " · artilheiro " + (", ".join(nomes[i] for i in sugestao["artilheiro"]) or "—") + ".")
        escolhidos = st.multiselect(f"Quem entra (até {TAMANHO_HALL_POR_EDICAO})", list(nomes),
                                    default=[i for i in salvo if i in nomes], format_func=lambda i: nomes[i],
                                    max_selections=TAMANHO_HALL_POR_EDICAO, key=f"hall_{edicao}")
        if st.button("Salvar Hall da Fama", key=f"hall_salvar_{edicao}"):
            try:
                B.salvar_hall_da_fama(edicao, escolhidos)
            except (ValueError, OSError) as erro:
                st.error(f"Não salvei: {erro}")
            else:
                st.success("Hall da Fama salvo.")


def aba_hall(B):
    """B: base com todas as edições (o Hall da Fama é a história inteira, qualquer que seja a edição escolhida)."""
    st.markdown("##### 🏛️ Hall da Fama")
    st.caption(f"Entram {TAMANHO_HALL_POR_EDICAO} jogadores por edição. Este quadro mostra todas as edições, "
               "independente da escolhida na barra lateral.")

    edicoes = sorted((int(e) for e in B.df["edicao"].unique()), reverse=True)
    encerradas = {p["edicao"]: p["campeao"] for p in B.premios_por_edicao()}

    if eh_admin():
        for edicao in edicoes:
            _editor(B, edicao)

    hall = B.hall_da_fama()
    if hall.empty:
        st.info("O Hall da Fama ainda está vazio: os 2 de cada edição são definidos depois da votação.")
    for edicao in edicoes:
        membros = hall[hall["edicao"] == edicao].to_dict("records")
        if not membros and edicao not in encerradas:
            continue
        campeao = f" · 🏆 Campeão: {chip_time(encerradas[edicao])}" if edicao in encerradas else " · em andamento"
        st.markdown(f"**{edicao}ª edição**{campeao}", unsafe_allow_html=True)
        if membros:
            html("<div class='nl-hall'>" + "".join(_cartao(B, m) for m in membros) + "</div>")
        else:
            st.caption("Ainda não definido.")

    quadro = B.quadro_de_premios()
    if not quadro.empty:
        st.markdown("##### 🏆 Prêmios por edição")
        linhas = [[f"{int(r['edicao'])}ª", chip_time(r["campeao"]), r["craque"] or "—", r["artilheiro"] or "—",
                   r["garcom"] or "—", r["melhor_goleiro"] or "—"]
                  for r in quadro.sort_values("edicao", ascending=False).to_dict("records")]
        tabela_nl(["ED.", "CAMPEÃO", "CRAQUE", "ARTILHEIRO", "GARÇOM", "MELHOR GOLEIRO"], linhas, esquerda=(1, 2, 3, 4, 5))
        st.caption("Craque e melhor goleiro: maior nota média (mínimo de 3 jogos). Artilheiro e garçom: "
                   "mais gols e mais assistências. Empates dividem o prêmio. Só edições com a final jogada.")
