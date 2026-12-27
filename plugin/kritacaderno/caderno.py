"""Operações do caderno sobre um documento do Krita."""
import json
import re

from krita import Krita
from PyQt5.QtCore import QByteArray, QTimer
from PyQt5.QtGui import QColor, QImage, QLinearGradient, QPainter

from . import regras

ANOTACAO = "caderno/meta"
CAMADAS = ("cor", "sketch", "arte-final")  # de baixo para cima
CAMADA_INICIAL = "sketch"
SOMBRA = "sombra da dobra"
CINZA_BLOQUEADO = (205, 205, 205)

_ultima_ativa = {}  # (documento, par) -> camada; vale enquanto o Krita está aberto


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
    _filho(raiz, SOMBRA).setVisible(False)  # o caderno abre na capa

    meta = {"versao": 1, "tamanho": tamanho, "largura_mm": largura_mm,
            "altura_mm": altura_mm, "dpi": dpi, "folhas": folhas, "sombra": True}
    _gravar_meta(doc, meta)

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
    chave = doc.rootNode().uniqueId().toString()
    origem = par_atual(pares)
    ativo = doc.activeNode()
    if ativo:
        _ultima_ativa[chave, origem] = ativo.uniqueId()
    for indice, grupo in pares.items():
        if grupo.visible() != (indice == destino):
            grupo.setVisible(indice == destino)
    alvo = _camada_para_ativar(pares[destino], _ultima_ativa.get((chave, destino)),
                               ativo.name() if ativo else CAMADA_INICIAL)
    if alvo:
        doc.setActiveNode(alvo)
    _ajustar_sombra(doc, pares, destino)
    doc.refreshProjection()  # sem isto a tela não atualiza


def _camada_para_ativar(grupo, lembrada, nome_anterior):
    """A última usada neste par; senão a de mesmo nome, o sketch ou a do topo."""
    livres = [no for no in _descendentes(grupo) if not no.locked()]
    for criterio in (lambda no: no.uniqueId() == lembrada,
                     lambda no: no.name() == nome_anterior,
                     lambda no: no.name() == CAMADA_INICIAL):
        achada = next((no for no in livres if criterio(no)), None)
        if achada:
            return achada
    return livres[-1] if livres else None


def _descendentes(no):
    for filho in no.childNodes():
        yield filho
        yield from _descendentes(filho)


def avancar(doc, passo):
    ir_para(doc, par_atual(grupos(doc)) + passo)


def sombra_ligada(doc):
    return _ler_meta(doc).get("sombra", True)


def ligar_sombra(doc, ligada):
    meta = _ler_meta(doc)
    meta["sombra"] = ligada
    _gravar_meta(doc, meta)
    pares = grupos(doc)
    _ajustar_sombra(doc, pares, par_atual(pares))
    doc.refreshProjection()


def arrumar_capas(doc):
    """Sem sombra nas capas e com o lado vazio na cor do fundo. Vale para cadernos antigos."""
    pares = grupos(doc)
    if not pares:
        return
    mudou = _ajustar_sombra(doc, pares, par_atual(pares))
    r, g, b = cor_de_fundo()
    for indice, x in ((0, 0), (max(pares), doc.width() // 2)):
        bloqueio = _filho(pares[indice], "bloqueado")
        if bloqueio and bytes(bloqueio.pixelData(x, 0, 1, 1)) != bytes((b, g, r, 255)):
            bloqueio.setLocked(False)
            _preencher(bloqueio, (r, g, b), x, doc.width() // 2, doc.height())
            bloqueio.setLocked(True)
            mudou = True
    if mudou:
        doc.refreshProjection()


def cor_de_fundo():
    """Cor em volta da tela do Krita, para o lado vazio das capas sumir nela."""
    texto = Krita.instance().readSetting("", "canvasBorderColor", "")
    numeros = [int(n) for n in re.findall(r"\d+", texto)]
    return tuple(numeros[:3]) if len(numeros) >= 3 else (128, 128, 128)


def _ajustar_sombra(doc, pares, atual):
    no = _filho(doc.rootNode(), SOMBRA)
    visivel = sombra_ligada(doc) and 0 < atual < max(pares)
    if not no or no.visible() == visivel:
        return False
    no.setVisible(visivel)
    return True


def _ler_meta(doc):
    return json.loads(bytes(doc.annotation(ANOTACAO)).decode("utf-8"))


def _gravar_meta(doc, meta):
    doc.setAnnotation(ANOTACAO, "Caderno", QByteArray(json.dumps(meta).encode("utf-8")))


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
    cores = {regras.BLOQUEADO: CINZA_BLOQUEADO, regras.FORA: cor_de_fundo()}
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
