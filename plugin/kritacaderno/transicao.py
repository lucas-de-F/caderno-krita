"""Virada de folha: a página gira em torno da lombada, desenhada por cima do canvas."""
import math

from krita import Krita
from PyQt5 import sip
from PyQt5.QtCore import QEasingCurve, QPointF, QRect, QRectF, Qt, QTimer, QVariantAnimation
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPolygonF, QTransform
from PyQt5.QtWidgets import QAbstractScrollArea, QMdiArea, QWidget

from . import caderno

DURACAO_MS = 600
ESPERA_DESENHO_MS = 120  # tempo para o Krita redesenhar o canvas com o novo par
AVANCO = 0.035           # quanto a ponta da folha cresce, como se viesse em direção à tela

_atual = None


def ligada():
    return Krita.instance().readSetting("caderno", "animar", "true") == "true"


def ligar(valor):
    Krita.instance().writeSetting("caderno", "animar", "true" if valor else "false")


def virar(janela_qt, para_frente, trocar):
    global _atual
    if _atual is not None and not sip.isdeleted(_atual):
        _atual.hide()
        _atual.deleteLater()
        _atual = None
    area = janela_qt.findChild(QMdiArea)
    sub = area.activeSubWindow() if area else None
    canvas = sub.findChild(QAbstractScrollArea) if sub else None
    if not ligada() or canvas is None:
        trocar()
        return
    tela = canvas.viewport()
    antes = tela.grab()
    folha = _Folha(area, QRect(tela.mapTo(area, tela.rect().topLeft()), tela.size()), antes, para_frente)
    folha.show()
    folha.raise_()
    _atual = folha
    try:
        trocar()
    finally:
        QTimer.singleShot(ESPERA_DESENHO_MS, lambda: folha.iniciar(tela))


def _retangulo_da_pagina(foto):
    """Área ocupada pelo caderno na foto: o que difere da cor de fundo do canvas."""
    imagem = foto.toImage()
    fundo = caderno.cor_de_fundo()

    def pagina(x, y):
        c = imagem.pixelColor(x, y)
        return max(abs(c.red() - fundo[0]), abs(c.green() - fundo[1]), abs(c.blue() - fundo[2])) > 6

    largura, altura = imagem.width(), imagem.height()
    linhas = range(0, altura, max(1, altura // 40))
    colunas = range(0, largura, max(1, largura // 60))
    xs = [x for x in range(0, largura, 2) if sum(pagina(x, y) for y in linhas) > len(linhas) * 0.25]
    ys = [y for y in range(0, altura, 2) if sum(pagina(x, y) for x in colunas) > len(colunas) * 0.15]
    if not xs or not ys:
        return QRectF()
    escala = foto.devicePixelRatio()
    return QRectF(xs[0] / escala, ys[0] / escala, (xs[-1] - xs[0] + 2) / escala, (ys[-1] - ys[0] + 2) / escala)


class _Folha(QWidget):
    def __init__(self, area, geometria, antes, para_frente):
        super().__init__(area)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(geometria)
        self.antes = antes
        self.depois = None
        self.pagina = QRectF()
        self.lado = 1 if para_frente else -1  # de que lado da lombada a folha sai
        self.passo = 0.0

    def iniciar(self, tela):
        if sip.isdeleted(self):
            return
        self.depois = tela.grab()
        # união dos dois: numa capa, metade da tela é da cor do fundo
        self.pagina = _retangulo_da_pagina(self.antes).united(_retangulo_da_pagina(self.depois))
        if self.pagina.width() < 40:
            self.pagina = QRectF(self.rect())
        self.animacao = QVariantAnimation(self)
        self.animacao.setStartValue(0.0)
        self.animacao.setEndValue(1.0)
        self.animacao.setDuration(DURACAO_MS)
        self.animacao.setEasingCurve(QEasingCurve.InOutSine)
        self.animacao.valueChanged.connect(self._avancar)
        self.animacao.finished.connect(self.deleteLater)
        self.animacao.start()

    def _avancar(self, valor):
        self.passo = valor
        self.update()

    def paintEvent(self, _evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.SmoothPixmapTransform)
        pintor.setRenderHint(QPainter.Antialiasing)
        if self.depois is None:  # ainda esperando o novo par: segura a imagem antiga
            pintor.drawPixmap(0, 0, self.antes)
            return

        lado = self.lado
        meia = self.pagina.width() / 2
        lombada = self.pagina.center().x()
        angulo = self.passo * math.pi
        largura = meia * abs(math.cos(angulo))
        altura_extra = self.pagina.height() * AVANCO * math.sin(angulo)

        # páginas paradas: do lado de onde a folha sai já está a nova; do outro, ainda a antiga
        self._metade(pintor, self.depois, lado)
        self._metade(pintor, self.antes, -lado)

        na_frente = self.passo < 0.5
        lado_folha = lado if na_frente else -lado
        self._sombra_projetada(pintor, lado_folha, largura, math.sin(angulo))
        self._folha_girando(pintor, self.antes if na_frente else self.depois,
                            lado_folha, lombada, meia, largura, altura_extra, math.sin(angulo))

    def _retangulo_metade(self, lado):
        meia = self.pagina.width() / 2
        x = self.pagina.center().x() if lado > 0 else self.pagina.left()
        return QRectF(x, self.pagina.top(), meia, self.pagina.height())

    @staticmethod
    def _origem(foto, retangulo):
        e = foto.devicePixelRatio()
        return QRectF(retangulo.x() * e, retangulo.y() * e, retangulo.width() * e, retangulo.height() * e)

    def _metade(self, pintor, foto, lado):
        r = self._retangulo_metade(lado)
        pintor.drawPixmap(r, foto, self._origem(foto, r))

    def _folha_girando(self, pintor, foto, lado, lombada, meia, largura, extra, inclinacao):
        if largura < 1:
            return
        topo, base = self.pagina.top(), self.pagina.bottom()
        ponta = lombada + lado * largura
        r = self._retangulo_metade(lado)
        # cantos da folha: a borda da lombada fica fixa, a ponta cresce
        if lado > 0:
            quad = [QPointF(lombada, topo), QPointF(ponta, topo - extra),
                    QPointF(ponta, base + extra), QPointF(lombada, base)]
        else:
            quad = [QPointF(ponta, topo - extra), QPointF(lombada, topo),
                    QPointF(lombada, base), QPointF(ponta, base + extra)]
        origem = QPolygonF([QPointF(0, 0), QPointF(meia, 0), QPointF(meia, r.height()), QPointF(0, r.height())])
        perspectiva = QTransform()
        if not QTransform.quadToQuad(origem, QPolygonF(quad), perspectiva):
            return
        pintor.save()
        pintor.setTransform(perspectiva)
        alvo = QRectF(0, 0, meia, r.height())
        pintor.drawPixmap(alvo, foto, self._origem(foto, r))
        # a folha escurece perto da lombada enquanto está em pé
        x_lombada, x_ponta = (0, meia) if lado > 0 else (meia, 0)
        luz = QLinearGradient(x_lombada, 0, x_ponta, 0)
        luz.setColorAt(0, QColor(0, 0, 0, int(90 * inclinacao)))
        luz.setColorAt(1, QColor(0, 0, 0, int(15 * inclinacao)))
        pintor.fillRect(alvo, luz)
        pintor.restore()

    def _sombra_projetada(self, pintor, lado, largura, inclinacao):
        """Sombra da folha sobre a página parada, logo além da ponta."""
        alcance = self.pagina.width() * 0.04 * inclinacao
        if alcance < 1:
            return
        ponta = self.pagina.center().x() + lado * largura
        degrade = QLinearGradient(ponta, 0, ponta + lado * alcance, 0)
        degrade.setColorAt(0, QColor(0, 0, 0, int(70 * inclinacao)))
        degrade.setColorAt(1, QColor(0, 0, 0, 0))
        x = ponta if lado > 0 else ponta - alcance
        pintor.fillRect(QRectF(x, self.pagina.top(), alcance, self.pagina.height()), degrade)
