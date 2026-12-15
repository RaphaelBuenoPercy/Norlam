"""Acesso de administrador: só quem tem a senha edita a seleção da edição.

A senha vem de ADMIN_SENHA em .streamlit/secrets.toml ou da variável de ambiente
NORLAM_ADMIN_SENHA. Sem senha configurada, ninguém consegue entrar como admin."""

import hmac
import os

import streamlit as st


def senha_configurada():
    try:
        senha = st.secrets.get("ADMIN_SENHA")
    except Exception:   # sem secrets.toml o Streamlit levanta erro ao consultar
        senha = None
    return str(senha) if senha else os.environ.get("NORLAM_ADMIN_SENHA", "")


def eh_admin():
    return bool(st.session_state.get("admin"))


def painel_admin():
    """Campo de senha na barra lateral."""
    with st.expander("🔐 Admin"):
        if eh_admin():
            st.caption("Você está no modo admin.")
            if st.button("Sair do modo admin", key="admin_sair"):
                st.session_state["admin"] = False
                st.rerun()
            return

        senha = senha_configurada()
        if not senha:
            st.caption("Para habilitar, defina ADMIN_SENHA em .streamlit/secrets.toml "
                       "(ou a variável de ambiente NORLAM_ADMIN_SENHA).")
            return

        digitada = st.text_input("Senha de admin", type="password", key="admin_senha")
        if digitada and hmac.compare_digest(digitada.encode(), senha.encode()):
            st.session_state["admin"] = True
            st.rerun()
        elif digitada:
            st.error("Senha incorreta.")
