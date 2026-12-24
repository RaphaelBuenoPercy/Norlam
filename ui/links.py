"""Links diretos: o endereço do site leva a edição, o jogador e o jogo escolhidos.

Ex.: https://.../jogador?edicao=1&jogador=Gigio   ou   https://.../partidas?edicao=1&partida=1-3
"""

import streamlit as st


def aplicar_uma_vez(chave_estado, parametro, validos, converter=lambda texto: texto):
    """Na primeira execução da sessão, se o endereço traz ?parametro=valor e o valor é válido,
    ele vira o valor inicial do widget `chave_estado`. Depois disso o usuário manda."""
    marca = f"_link_{chave_estado}"
    if st.session_state.get(marca):
        return
    st.session_state[marca] = True

    bruto = st.query_params.get(parametro)
    if bruto is None:
        return
    valor = converter(bruto)
    if valor in validos:
        st.session_state[chave_estado] = valor


def gravar(**parametros):
    """Põe os valores escolhidos no endereço (para copiar e mandar)."""
    for nome, valor in parametros.items():
        texto = "" if valor is None else str(valor)
        if st.query_params.get(nome) != texto:
            st.query_params[nome] = texto
