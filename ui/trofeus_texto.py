"""Texto dos troféus (usado no perfil e no cartão). Sem Streamlit nem Pillow."""


def agrupar_trofeus(trofeus):
    """[(título, emoji, [edições])] na ordem de importância: um troféu repetido vira uma linha só."""
    grupos = {}
    for t in trofeus:
        grupos.setdefault(t["chave"], (t["titulo"], t["emoji"], []))[2].append(t["edicao"])
    return list(grupos.values())


def rotulo_trofeu(titulo, edicoes):
    """"Campeão 1ª" ou, se foi mais de uma vez, "Campeão ×2"."""
    return f"{titulo} {edicoes[0]}ª" if len(edicoes) == 1 else f"{titulo} ×{len(edicoes)}"
