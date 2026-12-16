"""Aba Jogador > Cartão: imagem do jogador para compartilhar, com foto opcional."""

import re

import streamlit as st

from .admin import eh_admin
from .cartao_imagem import gerar_cartao, preparar_foto


@st.cache_data(show_spinner=False)
def _png(escopo, jogador, foto, _B):
    # "escopo" só existe para o cache não misturar as edições (a foto entra na chave pelos bytes)
    return gerar_cartao(_B.dados_cartao(jogador), foto)


def _nome_arquivo(jogador):
    limpo = re.sub(r"[^\w]+", "_", jogador, flags=re.UNICODE).strip("_")
    return f"cartao_{limpo or 'jogador'}.png"


def aba_cartao(B, jogador):
    st.markdown("##### 🪪 Cartão do jogador")
    st.caption("Imagem pronta para mandar no WhatsApp ou postar. Os números seguem a edição escolhida "
               "na barra lateral. Você pode enviar uma foto para aparecer no cartão.")

    enviada = st.file_uploader("Foto para o cartão (opcional)", type=["png", "jpg", "jpeg", "webp"],
                               key=f"cartao_foto_{jogador}")

    foto_enviada = None
    if enviada is not None:
        try:
            foto_enviada = preparar_foto(enviada.getvalue())
        except ValueError as erro:
            st.error(str(erro))

    guardada = B.foto_do_jogador(jogador)
    foto = foto_enviada or guardada

    esquerda, direita = st.columns([1, 1])
    with esquerda:
        st.image(_png(B.ESCOPO, jogador, foto, B), width=420)
    with direita:
        st.download_button("⬇️ Baixar cartão (PNG)", _png(B.ESCOPO, jogador, foto, B),
                           file_name=_nome_arquivo(jogador), mime="image/png",
                           key=f"cartao_baixar_{jogador}")
        if foto_enviada:
            st.caption("A foto enviada só aparece neste cartão; ela não fica guardada no site.")
        elif guardada:
            st.caption("Este cartão usa a foto guardada do jogador.")
        else:
            st.caption("Sem foto: o cartão mostra as iniciais do jogador.")

        if eh_admin():
            st.divider()
            st.caption("Admin")
            if foto_enviada and st.button("Guardar como foto do jogador", key=f"cartao_guardar_{jogador}"):
                B.salvar_foto_jogador(jogador, foto_enviada)
                st.success("Foto guardada. Ela passa a aparecer nos cartões deste jogador.")
            if guardada and st.button("Remover a foto guardada", key=f"cartao_remover_{jogador}"):
                B.remover_foto_jogador(jogador)
                st.success("Foto removida.")
