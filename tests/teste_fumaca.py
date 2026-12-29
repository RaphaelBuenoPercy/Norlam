"""
Teste de fumaça do app: roda o app inteiro com um Streamlit/Plotly de mentira em dezenas de
seleções (edições, jogadores, comparações, times, partidas, rankings e gráfico XY) e confere
que nada quebra e que nenhum "nan"/"None" vaza para a tela.

Como usar (na pasta do app, com os csv ao lado):  python tests/teste_fumaca.py  (ou em partes: ... 1/4)
Não precisa de Streamlit nem Plotly instalados.
"""

import os
import re
import runpy
import sys
import traceback
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

RAIZ = Path(__file__).resolve().parent.parent
os.chdir(RAIZ)
sys.path.insert(0, str(RAIZ))


class Dummy:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __getattr__(self, nome): return lambda *a, **k: Dummy()


class StopApp(Exception):
    pass


class FakeSt(Dummy):
    """Simula o Streamlit: cada widget devolve a opção em `escolhas` (ou a primeira)."""

    def __init__(self, escolhas):
        self.escolhas, self.opcoes, self.html = escolhas, {}, []
        self._ids, self._keys = set(), set()
        self.session_state, self.query_params = {}, {}

    def _registrar(self, tipo, rotulo, *partes, **kwargs):
        """Como o Streamlit: o ID do widget vem do tipo + parâmetros. Dois widgets com o mesmo
        ID (ou a mesma key) na mesma execução dão erro; a saída é passar key= única."""
        key = kwargs.pop("key", None)
        if key is not None:
            if key in self._keys:
                raise RuntimeError(f"StreamlitDuplicateElementKey: key={key!r} repetida ({tipo} {rotulo!r})")
            self._keys.add(key)
        ident = repr((tipo, rotulo, [str(p) for p in partes], key, sorted((a, repr(b)) for a, b in kwargs.items() if a != "format_func")))
        if ident in self._ids:
            raise RuntimeError(f"StreamlitDuplicateElementId: há dois '{tipo}' iguais ({rotulo!r}); passe key= única")
        self._ids.add(ident)

    def tabs(self, rotulos): return [Dummy() for _ in rotulos]

    def Page(self, caminho, **k): return SimpleNamespace(caminho=caminho, **k)

    def navigation(self, paginas, **k):
        """No site só a página aberta roda; no teste rodam todas, para cobrir tudo de uma vez
        (e conferir que dois widgets não repetem o mesmo rótulo)."""
        def rodar_todas():
            for pagina in paginas:
                runpy.run_path(str(RAIZ / pagina.caminho), run_name="__main__")
        return SimpleNamespace(run=rodar_todas)
    def columns(self, spec, **k): return [FakeCol(self) for _ in range(spec if isinstance(spec, int) else len(spec))]

    def _escolher(self, rotulo, opcoes, index=0, format_func=str, tipo="selectbox", **extra):
        opcoes = list(opcoes)
        self._registrar(tipo, rotulo, opcoes, index, **extra)
        self.opcoes.setdefault(rotulo, opcoes)
        [format_func(o) for o in opcoes]            # o format_func de todas as opções tem que funcionar
        if rotulo in self.escolhas and self.escolhas[rotulo] in opcoes:
            return self.escolhas[rotulo]
        return opcoes[index] if opcoes else None

    def selectbox(self, rotulo, opcoes, index=0, format_func=str, **k): return self._escolher(rotulo, opcoes, index, format_func, "selectbox", **k)
    def radio(self, rotulo, opcoes, index=0, format_func=str, **k): return self._escolher(rotulo, opcoes, index, format_func, "radio", **k)
    def multiselect(self, rotulo, opcoes, default=None, format_func=str, **k):
        self._registrar("multiselect", rotulo, list(opcoes), default, **k)
        self.opcoes.setdefault(rotulo, list(opcoes))
        [format_func(o) for o in opcoes]
        return list(self.escolhas[rotulo]) if rotulo in self.escolhas else list(default or [])
    def number_input(self, rotulo, min_value=None, max_value=None, value=0, **k):
        self._registrar("number_input", rotulo, min_value, max_value, value, **k)
        return self.escolhas.get(rotulo, value)
    def text_input(self, rotulo, value="", **k):
        self._registrar("text_input", rotulo, value, **k)
        return self.escolhas.get(rotulo, value)
    def file_uploader(self, rotulo, *a, **k):
        self._registrar("file_uploader", rotulo, *a, **k)
        dados = self.escolhas.get(rotulo)   # nos cenários, os bytes da "foto enviada"
        if k.get("accept_multiple_files"):
            return [] if dados is None else [SimpleNamespace(getvalue=lambda: dados, name=nome) for nome in
                                              self.escolhas.get(rotulo + "|nomes", ["Gigio.jpg"])]
        return None if dados is None else SimpleNamespace(getvalue=lambda: dados)
    def slider(self, rotulo, min_value=0, max_value=100, value=0, *a, **k):
        self._registrar("slider", rotulo, min_value, max_value, value, **k)
        return self.escolhas.get(rotulo, value)
    def checkbox(self, rotulo, value=False, **k):
        self._registrar("checkbox", rotulo, value, **k)
        return self.escolhas.get(rotulo, value)
    def button(self, rotulo, *a, **k):
        self._registrar("button", rotulo, *a, **k)
        return False
    def markdown(self, txt, **k): self.html.append(txt)
    def caption(self, txt, **k): self.html.append("CAP:" + txt)
    def warning(self, txt, **k): self.html.append("WARN:" + txt)
    def info(self, txt, **k): self.html.append("INFO:" + txt)
    def error(self, txt, **k): self.html.append("ERRO:" + txt)
    def title(self, txt, **k): self.html.append("TITLE:" + txt)
    def stop(self): raise StopApp()
    def _decorador(self, *a, **k): return a[0] if a and callable(a[0]) else (lambda f: f)
    cache_data = _decorador

    def cache_resource(self, *a, **k):
        """Como o do Streamlit: uma chamada por argumentos (senão a base de carreira seria refeita a cada uso)."""
        def decorar(f):
            guardado = {}
            def memorizada(*args):
                if args not in guardado:
                    guardado[args] = f(*args)
                return guardado[args]
            return memorizada
        return decorar(a[0]) if a and callable(a[0]) else decorar

    @property
    def sidebar(self): return Dummy()


class FakeCol(Dummy):
    def __init__(self, st): self._st = st
    def selectbox(self, *a, **k): return self._st.selectbox(*a, **k)
    def radio(self, *a, **k): return self._st.radio(*a, **k)
    def multiselect(self, *a, **k): return self._st.multiselect(*a, **k)
    def number_input(self, *a, **k): return self._st.number_input(*a, **k)
    def checkbox(self, *a, **k): return self._st.checkbox(*a, **k)
    def slider(self, *a, **k): return self._st.slider(*a, **k)


def rodar(escolhas):
    for m in [k for k in sys.modules if k.split(".")[0] in ("app", "norlam", "ui")]:
        sys.modules.pop(m)                          # o app é reexecutado do zero a cada cenário
    os.environ["NORLAM_ADMIN_SENHA"] = "senha-de-teste"   # habilita o modo admin nos cenários
    fake = FakeSt(escolhas)
    px, go, plotly = MagicMock(), MagicMock(), MagicMock()
    plotly.express, plotly.graph_objects = px, go
    sys.modules.update({"streamlit": fake, "plotly": plotly,
                        "plotly.express": px, "plotly.graph_objects": go})
    try:
        runpy.run_path(str(RAIZ / "app.py"), run_name="__main__")
        erro = None
    except StopApp:
        erro = None
    except Exception:
        erro = traceback.format_exc()
    suspeitos = [h[:100] for h in fake.html if re.search(r"\bnan\b|\bNone\b", h)]
    return fake, erro, suspeitos


def cenarios():
    from norlam import edicoes_disponiveis, TODAS
    eds = edicoes_disponiveis()
    escopos = list(reversed(eds)) + ([TODAS] if len(eds) > 1 else [])
    lista = []
    for escopo in escopos:
        base = {"Dados exibidos": escopo}
        fake, erro, _ = rodar(base)
        if erro:
            lista.append((f"{escopo}|padrão", base)); continue
        jogadores, partidas = fake.opcoes["Jogador"], fake.opcoes["Escolha a partida"]
        lista.append((f"{escopo}|padrão", base))
        lista += [(f"{escopo}|jogador {p}", {**base, "Jogador": p}) for p in jogadores[::4]]
        if len(jogadores) > 3:
            lista += [(f"{escopo}|comparar", {**base, "Jogador": jogadores[0], "Jogador B": jogadores[3]})]
        lista += [(f"{escopo}|times {m}", {**base, "Jogos considerados": m}) for m in ("Todos os jogos", "Só fase de grupos")]
        lista += [(f"{escopo}|partida {i}", {**base, "Escolha a partida": i}) for i in (partidas[0], partidas[-1])]
        for pos in ("Jogadores de linha", "Goleiros"):
            fr, _, _ = rodar({**base, "Posição": pos})
            lista += [(f"{escopo}|ranking {pos} {s}", {**base, "Posição": pos, "Estatística": s}) for s in fr.opcoes["Estatística"]]
        for fase in ("Ambas", "Só fase de grupos", "Só mata-mata"):
            lista.append((f"{escopo}|xy {fase}", {**base, "Fase": fase}))
        lista.append((f"{escopo}|xy goleiros", {**base, "Posição": "Goleiros"}))

        # aba Recordes: cada seção, estatísticas, fases, modos e filtros
        secoes = fake.opcoes["Seção"]
        lista.append((f"{escopo}|recordes frivolities", {**base, "Seção": secoes[3]}))
        for fase in ("Todas", "Grupos", "Mata-Mata"):
            for stat in ("nota", "gols", "defesas", "passes_totais"):
                lista.append((f"{escopo}|recorde jogo {stat} {fase}", {**base, "Seção": secoes[0],
                              "Estatística do recorde": stat, "Fase dos jogos": fase}))
        for secao in (secoes[1], secoes[2]):
            for stat in ("gols", "pct_passes", "nota", "desarmes", "pct_defesas"):
                for modo in ("Total", "Média por jogo"):
                    lista.append((f"{escopo}|{secao} {stat} {modo}", {**base, "Seção": secao,
                                  "Estatística do recorde": stat, "Modo": modo}))
        times = fake.opcoes["Time (nos jogos)"][1:]
        lista.append((f"{escopo}|recorde filtrado", {**base, "Seção": secoes[1], "Estatística do recorde": "ga",
                      "Time (nos jogos)": times[0], "Fase dos jogos": "Grupos",
                      "Posições (vazio = todas)": fake.opcoes["Posições (vazio = todas)"][:1]}))
        # rankings: quantos mostrar; seleções; comparar por média/total; confronto entre times
        lista.append((f"{escopo}|ranking 30", {**base, "Mostrar no ranking": 30}))
        rodadas = fake.opcoes["Rodada"]
        for k in (rodadas[0], rodadas[-1]):
            lista.append((f"{escopo}|selecao rodada {k}", {**base, "Rodada": k}))
        lista.append((f"{escopo}|selecao edicao", {**base, "Tipo de seleção": "Da edição"}))
        lista.append((f"{escopo}|selecao edicao admin", {**base, "Tipo de seleção": "Da edição",
                      "Senha de admin": "senha-de-teste"}))
        lista.append((f"{escopo}|comparar total", {**base, "Valores da tabela": "Total"}))
        nomes_times = fake.opcoes["Time A"]
        lista.append((f"{escopo}|confronto", {**base, "Time A": nomes_times[0], "Time B": nomes_times[-1]}))
        lista.append((f"{escopo}|confronto igual", {**base, "Time A": nomes_times[0], "Time B": nomes_times[0]}))

        for secao in (secoes[1], secoes[2]):
            lista.append((f"{escopo}|{secao} min tentativas", {**base, "Seção": secao,
                          "Estatística do recorde": "pct_dribles", "Mínimo de tentativas (porcentagens)": 8}))
        lista.append((f"{escopo}|xy minimos", {**base, "Eixo X": "pct_passes", "Eixo Y": "pct_dribles",
                      "Mínimo de tentativas (eixo X)": 20, "Mínimo de tentativas (eixo Y)": 6}))
        lista.append((f"{escopo}|xy mesma porcentagem", {**base, "Eixo X": "pct_passes", "Eixo Y": "pct_passes",
                      "Mínimo de tentativas (eixo X)": 5, "Mínimo de tentativas (eixo Y)": 40}))

        # campeonato (por edição) e cartão do jogador (linha e goleiro, com o admin logado)
        lista.append((f"{escopo}|campeonato", base))
        if escopo == TODAS:
            for ed in fake.opcoes["Edição do campeonato"]:
                lista.append((f"{escopo}|campeonato ed {ed}", {**base, "Edição do campeonato": ed}))
        from norlam import Base
        goleiros = [p for p in jogadores if Base(escopo).eh_goleiro(p)]
        lista += [(f"{escopo}|cartao goleiro {p}", {**base, "Jogador": p}) for p in goleiros[:2]]
        lista.append((f"{escopo}|cartao admin", {**base, "Senha de admin": "senha-de-teste"}))
        import io
        from PIL import Image
        foto = io.BytesIO()
        Image.new("RGB", (900, 1300), (90, 120, 170)).save(foto, "JPEG")
        lista.append((f"{escopo}|cartao com foto", {**base, "Foto para o cartão (opcional)": foto.getvalue(),
                      "Senha de admin": "senha-de-teste", "Posição horizontal": 20, "Posição vertical": 80, "Zoom": 2.0}))

        # Hall da Fama (sempre com todas as edições) e seleção da edição com o admin logado
        lista.append((f"{escopo}|hall", base))
        lista.append((f"{escopo}|hall admin", {**base, "Senha de admin": "senha-de-teste"}))

        # página Nota e a área de fotos do admin (uma foto e várias de uma vez)
        lista.append((f"{escopo}|nota", base))
        lista.append((f"{escopo}|fotos admin", {**base, "Senha de admin": "senha-de-teste"}))
        lista.append((f"{escopo}|fotos admin com envio", {**base, "Senha de admin": "senha-de-teste",
                      "Nova foto": foto.getvalue(), "Fotos": foto.getvalue(),
                      "Fotos|nomes": ["Gigio.jpg", "Ninguém.png", "gui_simoes.png"]}))

        lista.append((f"{escopo}|recorde sem resultado", {**base, "Seção": secoes[0], "Estatística do recorde": "gols",
                      "Posições (vazio = todas)": ["GOL"], "Fase dos jogos": "Mata-Mata"}))
    return lista


if __name__ == "__main__":
    lista = cenarios()
    # python tests/teste_fumaca.py 2/4  roda só a 2ª de 4 partes (útil quando o teste inteiro demora)
    if len(sys.argv) > 1:
        parte, total = (int(x) for x in sys.argv[1].split("/"))
        lista = lista[parte - 1::total]
    falhas = 0
    for nome, escolhas in lista:
        _, erro, suspeitos = rodar(escolhas)
        if erro or suspeitos:
            falhas += 1
            print(f"FALHOU: {nome}")
            if erro: print("   ", erro.strip().splitlines()[-1])
            for s in suspeitos[:2]: print("    nan/None na tela:", s)
    print(f"{len(lista) - falhas}/{len(lista)} cenários ok")
    sys.exit(1 if falhas else 0)
