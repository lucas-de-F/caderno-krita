"""Operações do caderno sobre um documento do Krita."""
import json

from krita import Krita
from PyQt5.QtCore import QByteArray, QTimer
from PyQt5.QtGui import QColor, QImage, QLinearGradient, QPainter

from . import regras

ANOTACAO = "caderno/meta"
CAMADAS = ("cor", "sketch", "arte-final")  # de baixo para cima
CAMADA_INICIAL = "sketch"
SOMBRA = "sombra da dobra"
CINZA_BLOQUEADO = (205, 205, 205)
CINZA_FORA = (90, 90, 90)


def criar(nome, tamanho, largura_mm, altura_mm, folhas, dpi):
    pares = regras.montar_pares(folhas)
    largura, altura = regras.pagina_em_pixels(largura_mm, altura_mm, dpi)
    app = Krita.instance()
    doc = app.createDocument(largura * 2, altura, nome, "RGBA", "U8", "", float(dpi))
    raiz = doc.rootNode()
    for no in raiz.childNodes():
        no.remove()

    papel = _camada(doc, raiz, "papel")
    _preencher(papel, (255, 255, 255), 0, largura * 2, altura)
    papel.setLocked(True)

    primeiro = None
    for par in pares:
        grupo = doc.createGroupLayer(regras.nome_grupo(par))
        raiz.addChildNode(grupo, None)
        for nome_camada in CAMADAS:
            _camada(doc, grupo, nome_camada)
        _bloquear_lados(doc, grupo, par, largura, altura)
        grupo.setVisible(par.indice == 0)
        primeiro = primeiro or grupo

    _sombra(doc, raiz, largura, altura)

    meta = {"versao": 1, "tamanho": tamanho, "largura_mm": largura_mm,
            "altura_mm": altura_mm, "dpi": dpi, "folhas": folhas}
    doc.setAnnotation(ANOTACAO, "Caderno", QByteArray(json.dumps(meta).encode("utf-8")))

    janela = app.activeWindow()
    visao = janela.addView(doc)

    def ativar():
        # o Krita só ativa camada no documento da visão em foco
        janela.showView(visao)
        doc.setActiveNode(_filho(primeiro, CAMADA_INICIAL))

    QTimer.singleShot(500, ativar)  # a visão não está pronta imediatamente
    doc.refreshProjection()
    return doc


def eh_caderno(doc):
    return doc is not None and ANOTACAO in doc.annotationTypes()


def grupos(doc):
    """Grupos dos pares, indexados pela ordem de leitura."""
    achados = {}
    for no in doc.rootNode().childNodes():
        indice = regras.indice_do_nome(no.name())
        if indice is not None and no.type() == "grouplayer":
            achados[indice] = no
    return achados


def par_atual(pares):
    return next((i for i in sorted(pares) if pares[i].visible()), 0)


def ir_para(doc, destino):
    pares = grupos(doc)
    if destino not in pares:
        return
    doc.waitForDone()  # não troca de par com um traço ainda sendo processado
    ativo = doc.activeNode()
    nome = ativo.name() if ativo and ativo.name() in CAMADAS else CAMADA_INICIAL
    for indice, grupo in pares.items():
        if grupo.visible() != (indice == destino):
            grupo.setVisible(indice == destino)
    alvo = _filho(pares[destino], nome)
    if alvo:
        doc.setActiveNode(alvo)
    doc.refreshProjection()  # sem isto a tela não atualiza


def avancar(doc, passo):
    ir_para(doc, par_atual(grupos(doc)) + passo)


def sombra_visivel(doc):
    no = _filho(doc.rootNode(), SOMBRA)
    return bool(no and no.visible())


def mostrar_sombra(doc, visivel):
    no = _filho(doc.rootNode(), SOMBRA)
    if no:
        no.setVisible(visivel)
        doc.refreshProjection()


def _camada(doc, pai, nome):
    no = doc.createNode(nome, "paintlayer")
    pai.addChildNode(no, None)
    return no


def _filho(pai, nome):
    return next((no for no in pai.childNodes() if no.name() == nome), None)


def _preencher(no, rgb, x, largura, altura):
    r, g, b = rgb
    no.setPixelData(QByteArray(bytes((b, g, r, 255)) * (largura * altura)), x, 0, largura, altura)


def _bloquear_lados(doc, grupo, par, largura, altura):
    cores = {regras.BLOQUEADO: CINZA_BLOQUEADO, regras.FORA: CINZA_FORA}
    lados = [(x, cores[lado]) for x, lado in ((0, par.esquerda), (largura, par.direita)) if lado in cores]
    if not lados:
        return
    bloqueio = _camada(doc, grupo, "bloqueado")
    for x, cor in lados:
        _preencher(bloqueio, cor, x, largura, altura)
    bloqueio.setLocked(True)


def _sombra(doc, raiz, largura, altura):
    """Degradê estreito sobre a dobra, para dar profundidade."""
    faixa = max(2, round(largura * 0.12))
    imagem = QImage(faixa, altura, QImage.Format_ARGB32)
    imagem.fill(0)
    degrade = QLinearGradient(0, 0, faixa, 0)
    for posicao, alfa in ((0.0, 0), (0.4, 30), (0.5, 90), (0.6, 30), (1.0, 0)):
        degrade.setColorAt(posicao, QColor(0, 0, 0, alfa))
    pintor = QPainter(imagem)
    pintor.fillRect(imagem.rect(), degrade)
    pintor.end()
    ponteiro = imagem.constBits()
    ponteiro.setsize(imagem.sizeInBytes())

    no = _camada(doc, raiz, SOMBRA)
    no.setPixelData(QByteArray(bytes(ponteiro)), largura - faixa // 2, 0, faixa, altura)
    no.setLocked(True)
