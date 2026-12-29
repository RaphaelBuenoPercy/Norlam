"""
Base de dados de um escopo (uma edição ou todas juntas) com todas as consultas sobre ela.

Cada escopo é uma instância separada: trocar de edição não mexe nos dados das outras.
As consultas ficam em um módulo por assunto (mixins); para criar uma nova, escolha o
módulo do assunto (ou crie outro) e inclua o mixin na lista de Base abaixo.
"""

import os

import pandas as pd

from .acesso import AcessoMixin
from .auditoria import AuditoriaMixin
from .calibracao import Calibracoes
from .constantes import (COLUNAS_COLETIVO, FASES_MATA, INDICES_RADAR,
                         PARTICIPACOES, PORCENTAGENS, STATS_RECORDE)
from .armazenamento import armazenamento_do_ambiente
from .campeonato import CampeonatoMixin
from .confrontos import ConfrontosMixin
from .estatisticas import EstatisticasMixin
from .fotos import FotosMixin
from .frivolities import FrivolitiesMixin
from .frivolities_atuacoes import FrivolitiesAtuacoesMixin
from .frivolities_carreira import FrivolitiesCarreiraMixin
from .leitura import TODAS, carregar_dados_validados
from .notas import NotasMixin
from .partidas import PartidasMixin
from .perfil import PerfilMixin
from .rankings import RankingsMixin
from .recordes import RecordesMixin
from .selecoes import SelecoesMixin
from .splits import SplitsMixin
from .textos import TextosMixin
from .times import TimesMixin
from .trofeus import TrofeusMixin


class Base(AcessoMixin, NotasMixin, RankingsMixin, EstatisticasMixin, PerfilMixin,
           SplitsMixin, TimesMixin, PartidasMixin, RecordesMixin, FrivolitiesMixin,
           FrivolitiesAtuacoesMixin, FrivolitiesCarreiraMixin, SelecoesMixin, ConfrontosMixin, CampeonatoMixin,
           FotosMixin, TrofeusMixin, AuditoriaMixin, TextosMixin):
    """Dados de um escopo: um número de edição (1, 2...) ou "todas"."""

    # constantes acessíveis como B.PORCENTAGENS, B.INDICES_RADAR...
    COLUNAS_COLETIVO = COLUNAS_COLETIVO
    FASES_MATA = FASES_MATA
    INDICES_RADAR = INDICES_RADAR
    PARTICIPACOES = PARTICIPACOES
    PORCENTAGENS = PORCENTAGENS
    STATS_RECORDE = STATS_RECORDE

    def __init__(self, escopo=None, armazenamento=None):
        # sem escopo, vale a variável de ambiente NORLAM_EDICAO (um número ou "todas");
        # sem ela, a 2ª edição
        if escopo is None:
            escopo = os.environ.get("NORLAM_EDICAO", "2")

        self.ESCOPO = TODAS if str(escopo).lower() in ("todas", "todos", "all") else int(escopo)
        self.EDICAO = None if self.ESCOPO == TODAS else self.ESCOPO   # None = todas as edições
        self.MULTI = self.ESCOPO == TODAS

        # caches (o df não muda enquanto o app está no ar)
        # onde o admin grava a seleção da edição e as fotos (disco local ou GitHub)
        self.armazenamento = armazenamento or armazenamento_do_ambiente()

        self._notas = None              # calcular_notas
        self._goleiros = None           # eh_goleiro
        self._percentis = None          # radar e selos
        self._posicao_efetiva = None    # recordes
        self._premios = None            # troféus calculados dos números
        self.calibracoes = Calibracoes()   # calibração congelada da nota (calibracao.json)

        # self.problemas: o que a validação achou nos csv (DataFrame; vazio = tudo certo)
        self.df, self.problemas = carregar_dados_validados(self.ESCOPO)

        # participações em gol (colunas derivadas)
        self.df["ga"] = self.df["gols"] + self.df["assists"]
        self.df["ga_pre"] = self.df["gols"] + self.df["assists"] + self.df["pre_ast"]

        self.adicionar_adversario()

        # time de cada jogador (cores e rankings "do time")
        self.mapa_times, self.historico_times = ({}, {}) if self.df.empty else self.montar_mapas_de_times()

        # (com a base vazia o app mostra um aviso, então não calcula nada aqui)
        self.features = pd.DataFrame() if self.df.empty else self.features_por_jogador()
        self.stats = pd.DataFrame() if self.df.empty else self.stats_por_jogo()
        self.tabela_pct, self.tentativas_pct = (
            (pd.DataFrame(), pd.DataFrame()) if self.df.empty else self.tabela_porcentagens()
        )
