"""Fotos dos jogadores para o cartão compartilhável (fotos/<id_jogador>.png)."""


class FotosMixin:
    """A foto é guardada pelo id_jogador, então vale para o jogador em qualquer edição.
    Os bytes já chegam prontos (recortados e reduzidos, veja ui/cartao_imagem.py) e ficam onde o
    armazenamento do app mandar (disco local ou GitHub, veja armazenamento.py)."""

    def id_do_jogador(self, nome):
        ids = self.df.loc[self.df["nome_jogador"] == nome, "id_jogador"]
        return int(ids.iloc[0]) if not ids.empty else None

    def _chave_foto(self, nome):
        id_ = self.id_do_jogador(nome)
        return None if id_ is None else f"fotos/{id_}.png"

    def foto_do_jogador(self, nome):
        """Bytes (PNG) da foto guardada do jogador, ou None."""
        chave = self._chave_foto(nome)
        return None if chave is None else self.armazenamento.ler(chave)

    def salvar_foto_jogador(self, nome, png):
        chave = self._chave_foto(nome)
        if chave is None:
            raise ValueError(f"Jogador desconhecido: {nome!r}")
        self.armazenamento.escrever(chave, png, f"Foto de {nome}")
        return chave

    def remover_foto_jogador(self, nome):
        chave = self._chave_foto(nome)
        return chave is not None and self.armazenamento.apagar(chave, f"Remove a foto de {nome}")
