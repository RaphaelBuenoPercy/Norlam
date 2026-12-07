"""Textos e cores de apresentação."""


class TextosMixin:
    """Textos e cores de apresentação."""

    def cor_nota(self, nota):
        if nota >= 8:
            return "green"
        elif nota >= 6.5:
            return "orange"
        else:
            return "red"

    def nome_bonito(self, col):
        mapa = {
            "passes_totais": "Passes Totais",
            "passes_certos": "Passes Certos",
            "chances_criadas": "Chances Criadas",
            "desarmes": "Desarmes",
            "interceptacoes": "Interceptações",
            "bloqueios": "Bloqueios",
            "posse_ganha": "Posse Ganha",
            "posse_perdida": "Posse Perdida",
            "chutes_tentados": "Chutes Tentados",
            "chutes_no_gol": "Chutes no Gol",
            "boas_chances": "Boas Chances",
            "boas_chances_convertidas": "Boas Chances Convertidas",
            "dribles_tentados": "Dribles Tentados",
            "dribles": "Dribles",
            "dribles_sofridos_tentados": "Tentativas de Dribles Sofridos",
            "dribles_sofridos": "Dribles Sofridos",
            "gols": "Gols",
            "assists": "Assistências",
            "pre_ast": "Pré-Assistências",
            "tentativas_defesa": "Tentativas de Defesa",
            "defesas": "Defesas",
            "tentativas_defesas_dificies": "Tentativas Difíceis",
            "defesas_dificies": "Defesas Difíceis",
            "pct_defesas": "% de Defesas",
            "pct_defesas_dificeis": "% de Defesas Difíceis",
            "eficiencia_goleiro": "Eficiência do Goleiro",
            "pct_passes": "% de Passes Certos",
            "pct_chutes": "% de Chutes no Gol",
            "pct_dribles": "% de Sucesso no Drible",
            "ga": "G+A",
            "ga_pre": "G+A+Pré",
            "pct_conversao": "% de Conversão em Gol",
            "pct_boas_chances": "% de Boas Chances Convertidas",
            "pct_dribles_sofridos": "% de Dribles Sofridos",
            "pct_posse": "% de Posse Ganha",
            "pct_defesas": "% de Defesas",
            "nota": "Nota Média",
            "Ataque": "Ataque",
            "Criação": "Criação",
            "Passe": "Passe",
            "Defesa": "Defesa",
            "Drible": "Drible",
        }

        return mapa.get(col, col)
