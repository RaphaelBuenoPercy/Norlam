"""Fotos dos jogadores (fotos/<id_jogador>.png): aparecem no perfil, no cartão, nas seleções e no Hall da Fama."""

import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import pandas as pd

from .trofeus import sem_sufixo_goleiro

TTL_FOTOS = 600     # segundos: foto muda pouco, então vale ficar em memória (gravar pelo app atualiza na hora)


def normalizar_nome(texto):
    """"Gui Simões" e "gui_simoes" viram "gui simoes" (sem acento, minúsculo, só letras e números)."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


def casar_arquivos_com_jogadores(nomes_de_arquivo, jogadores):
    """Descobre de quem é cada foto pelo nome do arquivo (ex.: "Gui Simões.jpg", "renan_delgado.png").
    jogadores: DataFrame com id_jogador e nome_jogador. Devolve uma lista, na ordem dos arquivos, de
    {"arquivo", "id_jogador" (ou None), "nome_jogador" (ou None), "situacao"}: "ok", "nao_reconhecido"
    ou "repetido" (o mesmo nome em dois jogadores)."""
    por_nome = defaultdict(list)
    for r in jogadores.itertuples():
        por_nome[normalizar_nome(sem_sufixo_goleiro(r.nome_jogador))].append((int(r.id_jogador), r.nome_jogador))

    resultado = []
    for arquivo in nomes_de_arquivo:
        chave = normalizar_nome(Path(arquivo).stem)
        candidatos = por_nome.get(chave) or por_nome.get(re.sub(r"\s+\d+$", "", chave), [])   # "gigio (1)" -> "gigio"
        situacao = "ok" if len(candidatos) == 1 else "repetido" if candidatos else "nao_reconhecido"
        resultado.append({"arquivo": arquivo, "situacao": situacao,
                          "id_jogador": candidatos[0][0] if situacao == "ok" else None,
                          "nome_jogador": candidatos[0][1] if situacao == "ok" else None})
    return resultado


class FotosMixin:
    """A foto é guardada pelo id_jogador, então vale para o jogador em qualquer edição.
    Os bytes já chegam prontos (recortados e reduzidos, veja ui/cartao_imagem.py) e ficam onde o
    armazenamento do app mandar (disco local ou GitHub, veja armazenamento.py). Quem tem foto é
    descoberto por uma listagem só: jogador sem foto não gera consulta nenhuma."""

    def id_do_jogador(self, nome):
        ids = self.df.loc[self.df["nome_jogador"] == nome, "id_jogador"]
        return int(ids.iloc[0]) if not ids.empty else None

    @staticmethod
    def _chave_da_foto(id_jogador):
        return f"fotos/{int(id_jogador)}.png"

    def ids_com_foto(self):
        nomes = self.armazenamento.listar("fotos", ttl=TTL_FOTOS)
        return {int(n[:-4]) for n in nomes if n.endswith(".png") and n[:-4].isdigit()}

    def foto_do_jogador(self, nome):
        """Bytes (PNG) da foto guardada do jogador, ou None."""
        id_ = self.id_do_jogador(nome)
        return None if id_ is None else self.foto_por_id(id_)

    def foto_por_id(self, id_jogador):
        if int(id_jogador) not in self.ids_com_foto():
            return None
        return self.armazenamento.ler(self._chave_da_foto(id_jogador), ttl=TTL_FOTOS)

    def salvar_foto_por_id(self, id_jogador, png, nome=""):
        if int(id_jogador) not in set(self.df["id_jogador"]):
            raise ValueError(f"Jogador desconhecido: id {id_jogador}.")
        chave = self._chave_da_foto(id_jogador)
        self.armazenamento.escrever(chave, png, f"Foto de {nome or id_jogador}")
        return chave

    def remover_foto_por_id(self, id_jogador, nome=""):
        return self.armazenamento.apagar(self._chave_da_foto(id_jogador), f"Remove a foto de {nome or id_jogador}")

    def salvar_foto_jogador(self, nome, png):
        id_ = self.id_do_jogador(nome)
        if id_ is None:
            raise ValueError(f"Jogador desconhecido: {nome!r}")
        return self.salvar_foto_por_id(id_, png, nome)

    def remover_foto_jogador(self, nome):
        id_ = self.id_do_jogador(nome)
        return id_ is not None and self.remover_foto_por_id(id_, nome)

    def jogadores_da_carreira(self):
        """Uma linha por pessoa (id), com o nome, o time e a posição mais recentes e se já tem foto."""
        ordenado = self.df.sort_values(["edicao", "jogo_num"], kind="stable")
        ultimo = ordenado.drop_duplicates("id_jogador", keep="last").set_index("id_jogador")
        posicao = ordenado.groupby("id_jogador")["posicao"].agg(lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "—")
        com_foto = self.ids_com_foto()
        tabela = pd.DataFrame({
            "nome_jogador": ultimo["nome_jogador"].map(sem_sufixo_goleiro),
            "time": ultimo["time"], "posicao": posicao,
        }).reset_index()
        tabela["tem_foto"] = tabela["id_jogador"].isin(com_foto)
        return tabela.sort_values("nome_jogador", key=lambda s: s.str.lower()).reset_index(drop=True)
