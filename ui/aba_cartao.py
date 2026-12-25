"""Aba Jogador > Cartão: imagem do jogador para compartilhar, com foto opcional e enquadramento."""

import re
from datetime import datetime
from pathlib import Path

import streamlit as st

from norlam import constantes, perfil

from . import cartao_imagem
from .admin import eh_admin
from .cartao_imagem import descricao_fonte, enquadrar_foto, gerar_cartao, normalizar_foto
from .dados import trofeus_do_jogador

# arquivos que definem como o cartão sai: se mudarem (deploy novo), o cache do cartão é refeito
ARQUIVOS_DO_CARTAO = [Path(m.__file__) for m in (cartao_imagem, perfil, constantes)]


def _modificados():
    return tuple(a.stat().st_mtime_ns for a in ARQUIVOS_DO_CARTAO if a.exists())


@st.cache_data(show_spinner=False)
def _png(escopo, jogador, foto, trofeus, versao_do_codigo, _B):
    # "escopo" só existe para o cache não misturar as edições (a foto e os troféus entram na chave pelo
    # conteúdo); "versao_do_codigo" faz o cache valer só para o código atual: o Streamlit não enxerga
    # mudanças em outros arquivos (cartao_imagem.py, perfil.py) e serviria a imagem antiga.
    return gerar_cartao({**_B.dados_cartao(jogador), "trofeus": [dict(t) for t in trofeus]}, foto)


def _nome_arquivo(jogador):
    limpo = re.sub(r"[^\w]+", "_", jogador, flags=re.UNICODE).strip("_")
    return f"cartao_{limpo or 'jogador'}.png"


def aba_cartao(B, jogador):
    st.markdown("##### 🪪 Cartão do jogador")
    st.caption("Imagem pronta para mandar no WhatsApp ou postar. Os números seguem a edição escolhida "
               "na barra lateral. Você pode enviar uma foto e ajustar o enquadramento.")

    enviada = st.file_uploader("Foto para o cartão (opcional)", type=["png", "jpg", "jpeg", "webp"],
                               key=f"cartao_foto_{jogador}")

    base_enviada = None
    if enviada is not None:
        try:
            base_enviada = normalizar_foto(enviada.getvalue())
        except ValueError as erro:
            st.error(str(erro))

    guardada = B.foto_do_jogador(jogador)
    origem = base_enviada or guardada

    foto = None
    if origem:
        # a foto é recortada em quadrado: estes controles dizem qual parte dela aparece
        c1, c2, c3 = st.columns(3)
        horizontal = c1.slider("Posição horizontal", 0, 100, 50, key=f"cartao_h_{jogador}",
                               help="0 = esquerda da foto, 100 = direita")
        vertical = c2.slider("Posição vertical", 0, 100, 50, key=f"cartao_v_{jogador}",
                             help="0 = topo da foto, 100 = base")
        zoom = c3.slider("Zoom", 1.0, 3.0, 1.0, 0.1, key=f"cartao_zoom_{jogador}")
        foto = enquadrar_foto(origem, horizontal, vertical, zoom)

    png = _png(B.ESCOPO, jogador, foto, tuple(tuple(sorted(t.items())) for t in trofeus_do_jogador(B, jogador)),
               _modificados(), B)

    esquerda, direita = st.columns([1, 1])
    with esquerda:
        st.image(png, width=420)
    with direita:
        st.download_button("⬇️ Baixar cartão (PNG)", png, file_name=_nome_arquivo(jogador),
                           mime="image/png", key=f"cartao_baixar_{jogador}")
        if base_enviada:
            st.caption("A foto enviada só aparece neste cartão; ela não fica guardada no site.")
        elif guardada:
            st.caption("Este cartão usa a foto guardada do jogador.")
        else:
            st.caption("Sem foto: o cartão mostra as iniciais do jogador.")

        if eh_admin():
            st.divider()
            st.caption("Admin")
            atualizado = max(_modificados(), default=0) / 1e9
            st.caption(f"Código do cartão atualizado em "
                       f"{datetime.fromtimestamp(atualizado).strftime('%d/%m/%Y %H:%M')} (horário do servidor). "
                       f"Fonte: {descricao_fonte()}. Fotos guardadas em: {B.armazenamento.descricao()}.")
            if base_enviada and st.button("Guardar como foto do jogador", key=f"cartao_guardar_{jogador}"):
                try:
                    B.salvar_foto_jogador(jogador, foto)   # guarda o enquadramento escolhido
                except (ValueError, OSError) as erro:
                    st.error(f"Não guardei a foto: {erro}")
                else:
                    st.success("Foto guardada. Ela passa a aparecer nos cartões deste jogador.")
            if guardada and st.button("Remover a foto guardada", key=f"cartao_remover_{jogador}"):
                try:
                    B.remover_foto_jogador(jogador)
                except (ValueError, OSError) as erro:
                    st.error(f"Não removi a foto: {erro}")
                else:
                    st.success("Foto removida.")
