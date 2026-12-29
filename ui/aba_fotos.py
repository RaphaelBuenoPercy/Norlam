"""Página Fotos (só para o admin): cadastrar, trocar e remover a foto de qualquer jogador.

O admin não precisa de aprovação para guardar uma foto (as permissões são combinadas com os jogadores
fora do site). A foto guardada aparece no perfil, no cartão, nas seleções, nos rankings e no Hall da Fama.
"""

import pandas as pd
import streamlit as st

from norlam.fotos import casar_arquivos_com_jogadores

from .admin import eh_admin
from .cartao_imagem import enquadrar_foto, normalizar_foto

FORMATOS = ["png", "jpg", "jpeg", "webp"]
SITUACOES = {"ok": "✅ vai salvar", "nao_reconhecido": "⚠️ nome não reconhecido", "repetido": "⚠️ nome repetido"}


def _marca(tem_foto):
    return "✅" if tem_foto else "⬜"


def _uma_foto(B, jogadores):
    por_id = jogadores.set_index("id_jogador")
    ids = list(por_id.index)
    id_ = st.selectbox("Jogador", ids, key="fotos_jogador",
                       format_func=lambda i: f"{_marca(por_id.loc[i, 'tem_foto'])} {por_id.loc[i, 'nome_jogador']}")
    nome = por_id.loc[id_, "nome_jogador"]

    atual = B.foto_por_id(id_)
    esquerda, direita = st.columns([1, 2])
    with esquerda:
        if atual:
            st.image(atual, width=150, caption="foto guardada")
        else:
            st.caption("Ainda sem foto.")

    with direita:
        enviada = st.file_uploader("Nova foto", type=FORMATOS, key=f"fotos_up_{id_}")
        if enviada is None:
            return
        try:
            base = normalizar_foto(enviada.getvalue())
        except ValueError as erro:
            st.error(str(erro))
            return

        c1, c2, c3 = st.columns(3)
        h = c1.slider("Posição horizontal", 0, 100, 50, key=f"fotos_h_{id_}")
        v = c2.slider("Posição vertical", 0, 100, 50, key=f"fotos_v_{id_}")
        z = c3.slider("Zoom", 1.0, 3.0, 1.0, 0.1, key=f"fotos_z_{id_}")
        recorte = enquadrar_foto(base, h, v, z)
        st.image(recorte, width=200, caption="como vai ficar")

        if st.button(f"Salvar a foto de {nome}", key=f"fotos_salvar_{id_}"):
            try:
                B.salvar_foto_por_id(id_, recorte, nome)
            except (ValueError, OSError) as erro:
                st.error(f"Não salvei: {erro}")
            else:
                st.success("Foto salva. Ela já aparece no perfil, no cartão e nas seleções.")

    if atual and st.button(f"Remover a foto de {nome}", key=f"fotos_remover_{id_}"):
        try:
            B.remover_foto_por_id(id_, nome)
        except (ValueError, OSError) as erro:
            st.error(f"Não removi: {erro}")
        else:
            st.success("Foto removida.")


def _varias_de_uma_vez(B, jogadores):
    st.caption("Envie várias fotos juntas. O **nome do arquivo** é o nome do jogador (ex.: `Gigio.jpg`, "
               "`gui_simoes.png`; maiúsculas e acentos não importam). As fotos são recortadas no centro: depois, "
               "se alguma ficar ruim, ajuste na aba \"Uma foto\".")
    arquivos = st.file_uploader("Fotos", type=FORMATOS, accept_multiple_files=True, key="fotos_varias") or []
    if not arquivos:
        return

    casadas = casar_arquivos_com_jogadores([a.name for a in arquivos], jogadores)
    tem_foto = dict(zip(jogadores["id_jogador"], jogadores["tem_foto"]))
    st.dataframe(pd.DataFrame([{
        "Arquivo": c["arquivo"], "Jogador": c["nome_jogador"] or "—",
        "Situação": SITUACOES[c["situacao"]] + (" (troca a foto atual)" if c["situacao"] == "ok" and tem_foto[c["id_jogador"]] else ""),
    } for c in casadas]), hide_index=True)

    vertical = st.slider("Altura do recorte (menor = mais para o topo)", 0, 100, 35, key="fotos_varias_v",
                         help="Em foto de rosto, um valor menor que 50 costuma pegar melhor a cabeça.")
    reconhecidas = [(a, c) for a, c in zip(arquivos, casadas) if c["situacao"] == "ok"]
    if reconhecidas and st.button(f"Salvar as {len(reconhecidas)} fotos reconhecidas", key="fotos_varias_salvar"):
        progresso, salvas, falhas = st.progress(0.0), 0, []
        for k, (arquivo, c) in enumerate(reconhecidas, start=1):
            try:
                recorte = enquadrar_foto(normalizar_foto(arquivo.getvalue()), 50, vertical, 1.0)
                B.salvar_foto_por_id(c["id_jogador"], recorte, c["nome_jogador"])
                salvas += 1
            except (ValueError, OSError) as erro:
                falhas.append(f"{c['nome_jogador']}: {erro}")
            progresso.progress(k / len(reconhecidas))
        st.success(f"{salvas} foto(s) salva(s).")
        for falha in falhas:
            st.error(falha)


def aba_fotos(B):
    """B: base com todas as edições (as fotos valem para a carreira do jogador)."""
    if not eh_admin():
        st.info("Esta área é só para o admin: entre pelo campo 🔐 Admin da barra lateral.")
        return

    st.markdown("##### 📸 Fotos dos jogadores")
    jogadores = B.jogadores_da_carreira()
    com = int(jogadores["tem_foto"].sum())
    st.progress(com / len(jogadores) if len(jogadores) else 0.0, text=f"{com} de {len(jogadores)} jogadores com foto")
    st.caption(f"Salvando em: {B.armazenamento.descricao()}. A foto guardada aparece no perfil, no cartão, "
               "nas seleções, nos rankings e no Hall da Fama.")

    sem = jogadores[~jogadores["tem_foto"]]["nome_jogador"].tolist()
    if sem:
        with st.expander(f"Quem ainda não tem foto ({len(sem)})"):
            st.write(", ".join(sem))

    uma, varias = st.tabs(["Uma foto", "Várias de uma vez"])
    with uma:
        _uma_foto(B, jogadores)
    with varias:
        _varias_de_uma_vez(B, jogadores)
