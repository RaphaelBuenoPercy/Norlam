"""Fotos dos jogadores para o cartão compartilhável (fotos/<id_jogador>.png)."""

from .leitura import pasta_fotos


class FotosMixin:
    """A foto é guardada pelo id_jogador, então vale para o jogador em qualquer edição.
    Os bytes já chegam prontos (recortados e reduzidos, veja ui/cartao_imagem.py)."""

    def id_do_jogador(self, nome):
        ids = self.df.loc[self.df["nome_jogador"] == nome, "id_jogador"]
        return int(ids.iloc[0]) if not ids.empty else None

    def _arquivo_foto(self, nome):
        id_ = self.id_do_jogador(nome)
        return None if id_ is None else pasta_fotos() / f"{id_}.png"

    def foto_do_jogador(self, nome):
        """Bytes (PNG) da foto guardada do jogador, ou None."""
        caminho = self._arquivo_foto(nome)
        return caminho.read_bytes() if caminho is not None and caminho.is_file() else None

    def salvar_foto_jogador(self, nome, png):
        caminho = self._arquivo_foto(nome)
        if caminho is None:
            raise ValueError(f"Jogador desconhecido: {nome!r}")
        caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = caminho.with_suffix(".tmp")
        temporario.write_bytes(png)
        temporario.replace(caminho)
        return caminho

    def remover_foto_jogador(self, nome):
        caminho = self._arquivo_foto(nome)
        if caminho is not None and caminho.is_file():
            caminho.unlink()
            return True
        return False
