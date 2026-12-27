"""Faz um Ctrl+Z / Ctrl+Y desfazer ou refazer uma operação de páginas inteira.

O Krita registra a inclusão e a remoção de páginas camada por camada, e não guarda os
nomes dos grupos. Aqui anotamos onde cada operação começa e termina no histórico; ao
desfazer ou refazer para dentro desse trecho, seguimos até a ponta e restauramos o caderno.
A posição é lida do painel "Histórico de desfazimento", fora da API do Krita.
"""
from krita import Krita
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QDockWidget, QListView

from . import caderno, navegar

_documentos = {}  # uid do documento -> {"piso": (posição, textos), "ops": [...]}
_ligadas = []     # ações já conectadas, uma vez por janela
_andando = False
ESPERA_MS = 30


def ligar_atalhos():
    app = Krita.instance()
    for nome, depois in (("edit_undo", _apos_desfazer), ("edit_redo", _apos_refazer)):
        acao = app.action(nome)
        if acao is not None and acao not in _ligadas:
            _ligadas.append(acao)
            acao.triggered.connect(lambda _=False, f=depois: _agendar(f))


def _agendar(funcao):
    # o Krita conecta o desfazer dele depois de nós: só conferimos quando o passo já aconteceu
    if not _andando:  # os passos que nós mesmos damos não contam
        QTimer.singleShot(0, funcao)


def fixar_piso(doc):
    """Depois de criado, o Ctrl+Z não pode desmontar o próprio caderno."""
    leitura = _ler()
    if leitura:
        _estado(doc)["piso"] = (leitura[1] - 1, _textos(1, leitura[1] - 1))


def operacao(doc, executar):
    """Executa uma mudança de páginas e anota o trecho que ela ocupa no histórico."""
    antes, inicio = _retrato(doc), _ler()
    if not executar():
        return False
    fim = _ler()
    if inicio and fim:
        ini, ultimo = inicio[0], fim[1] - 1
        estado = _estado(doc)
        estado["ops"] = [op for op in estado["ops"] if op["fim"] <= ini]  # o refazer antigo morreu
        estado["ops"].append({"ini": ini, "fim": ultimo, "textos": _textos(ini + 1, ultimo),
                              "antes": antes, "depois": _retrato(doc)})
    return True


def _apos_desfazer():
    _conferir(desfazendo=True)


def _apos_refazer():
    _conferir(desfazendo=False)


def _conferir(desfazendo):
    doc = Krita.instance().activeDocument()
    if _andando or not caderno.eh_caderno(doc):
        return
    estado = _documentos.get(_uid(doc))
    leitura = _ler()
    if not estado or not leitura:
        return
    atual = leitura[0]
    piso = _piso_atual(estado)
    if desfazendo and atual < piso:
        _andar(doc, "edit_redo", piso)
        return
    for op in reversed(estado["ops"]):
        alcancou = op["ini"] <= atual < op["fim"] if desfazendo else op["ini"] < atual <= op["fim"]
        if alcancou and _textos(op["ini"] + 1, op["fim"]) == op["textos"]:
            retrato = op["antes" if desfazendo else "depois"]
            _andar(doc, "edit_undo" if desfazendo else "edit_redo", op["ini" if desfazendo else "fim"],
                   lambda: _restaurar(doc, retrato))
            return


def _andar(doc, acao, destino, ao_chegar=None):
    """Um passo por vez: o Krita ignora o pedido enquanto ainda processa o anterior."""
    global _andando
    _andando = True
    tentativas = [0]

    def passo():
        global _andando
        leitura = _ler()
        tentativas[0] += 1
        if leitura and leitura[0] != destino and tentativas[0] < 600:
            doc.waitForDone()
            Krita.instance().action(acao).trigger()
            QTimer.singleShot(ESPERA_MS, passo)
            return
        try:
            if ao_chegar and leitura and leitura[0] == destino:
                ao_chegar()
        finally:
            _andando = False

    QTimer.singleShot(ESPERA_MS, passo)


def _piso_atual(estado):
    """A posição da criação; recua se o Krita já descartou passos antigos do histórico."""
    if "piso" not in estado:
        return 0
    posicao, textos = estado["piso"]
    atuais = _textos(1, posicao)
    for descartados in range(posicao):
        resto = textos[descartados:]
        if atuais[:len(resto)] == resto:
            return len(resto)
    return 0


def _retrato(doc):
    pares = caderno.grupos(doc)
    return {"folhas": caderno.folhas(doc),
            "nomes": {g.uniqueId().toString(): g.name() for g in pares.values()},
            "visivel": pares[caderno.par_atual(pares)].uniqueId().toString()}


def _restaurar(doc, retrato):
    doc.waitForDone()
    caderno.restaurar(doc, retrato)
    navegar.atualizar_paineis()


def _estado(doc):
    return _documentos.setdefault(_uid(doc), {"ops": []})


def _uid(doc):
    return doc.rootNode().uniqueId().toString()


def _visao():
    janela = Krita.instance().activeWindow()
    caixa = janela.qwindow().findChild(QDockWidget, "History") if janela else None
    return caixa.findChild(QListView) if caixa else None


def _ler():
    """(posição atual, quantidade de linhas); a linha 0 é o estado vazio."""
    visao = _visao()
    if visao is None or visao.model() is None:
        return None
    return visao.currentIndex().row(), visao.model().rowCount()


def _textos(primeira, ultima):
    visao = _visao()
    if visao is None:
        return []
    modelo = visao.model()
    return [modelo.index(i, 0).data(Qt.DisplayRole) for i in range(primeira, ultima + 1)]
