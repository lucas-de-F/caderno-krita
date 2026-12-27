"""Virada de folha: a página gira em torno da lombada, desenhada por cima do canvas."""
import math

from krita import Krita
from PyQt5 import sip
from PyQt5.QtCore import QEasingCurve, QPointF, QRect, QRectF, Qt, QTimer, QVariantAnimation
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPolygonF, QTransform
from PyQt5.QtWidgets import QAbstractScrollArea, QMdiArea, QWidget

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
    visao = Krita.instance().activeWindow().activeView()
    doc = visao.document()
    folha = _Folha(area, QRect(tela.mapTo(area, tela.rect().topLeft()), tela.size()), tela.grab(),
                   para_frente, _imagem_para_tela(visao), doc.width(), doc.height())
    folha.show()
    folha.raise_()
    _atual = folha
    try:
        trocar()
    finally:
        QTimer.singleShot(ESPERA_DESENHO_MS, lambda: folha.iniciar(tela))


def _imagem_para_tela(visao):
    """De pixels do documento para pontos do canvas: inclui zoom, deslocamento, rotação e espelho."""
    para_imagem, _ = visao.flakeToImageTransform().inverted()
    return para_imagem * visao.flakeToCanvasTransform()


def _quad(x0, x1, y0, y1, extra_esquerda=0.0, extra_direita=0.0):
    return QPolygonF([QPointF(x0, y0 - extra_esquerda), QPointF(x1, y0 - extra_direita),
                      QPointF(x1, y1 + extra_direita), QPointF(x0, y1 + extra_esquerda)])


class _Folha(QWidget):
    """Desenha em pixels do documento e leva o resultado à tela pela transformação do canvas."""

    def __init__(self, area, geometria, antes, para_frente, para_tela, largura, altura):
        super().__init__(area)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(geometria)
        self.antes = antes
        self.depois = None
        self.para_tela = para_tela
        self.largura = largura
        self.altura = altura
        self.lado = 1 if para_frente else -1  # de que lado da lombada a folha sai
        self.passo = 0.0

    def iniciar(self, tela):
        if sip.isdeleted(self):
            return
        self.depois = tela.grab()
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
        angulo = self.passo * math.pi
        largura = self.largura / 2 * abs(math.cos(angulo))

        # páginas paradas: do lado de onde a folha sai já está a nova; do outro, ainda a antiga
        self._metade(pintor, self.depois, lado)
        self._metade(pintor, self.antes, -lado)

        na_frente = self.passo < 0.5
        lado_folha = lado if na_frente else -lado
        self._sombra_projetada(pintor, lado_folha, largura, math.sin(angulo))
        self._folha_girando(pintor, self.antes if na_frente else self.depois,
                            lado_folha, largura, math.sin(angulo))

    def _pagina_na_tela(self, lado):
        lombada = self.largura / 2
        x0, x1 = sorted((lombada, lombada + lado * lombada))
        return self.para_tela.map(_quad(x0, x1, 0, self.altura))

    @staticmethod
    def _recortar(pintor, poligono):
        caminho = QPainterPath()
        caminho.addPolygon(poligono)
        pintor.setClipPath(caminho)

    def _metade(self, pintor, foto, lado):
        pintor.save()
        self._recortar(pintor, self._pagina_na_tela(lado))
        pintor.drawPixmap(0, 0, foto)
        pintor.restore()

    def _folha_girando(self, pintor, foto, lado, largura, inclinacao):
        if largura < 1:
            return
        lombada = self.largura / 2
        ponta = lombada + lado * largura
        extra = self.altura * AVANCO * inclinacao
        # a borda da lombada fica fixa, a ponta cresce
        if lado > 0:
            destino = _quad(lombada, ponta, 0, self.altura, 0, extra)
        else:
            destino = _quad(ponta, lombada, 0, self.altura, extra, 0)
        origem = self._pagina_na_tela(lado)
        perspectiva = QTransform()
        if not QTransform.quadToQuad(origem, self.para_tela.map(destino), perspectiva):
            return
        pintor.save()
        pintor.setTransform(perspectiva)
        self._recortar(pintor, origem)
        # com zoom, parte da página está fora da foto: ali a folha é papel em branco
        pintor.fillRect(origem.boundingRect(), Qt.white)
        pintor.drawPixmap(0, 0, foto)
        # a folha escurece perto da lombada enquanto está em pé
        meio = self.altura / 2
        luz = QLinearGradient(self.para_tela.map(QPointF(lombada, meio)),
                              self.para_tela.map(QPointF(lombada + lado * lombada, meio)))
        luz.setColorAt(0, QColor(0, 0, 0, int(90 * inclinacao)))
        luz.setColorAt(1, QColor(0, 0, 0, int(15 * inclinacao)))
        pintor.fillRect(origem.boundingRect(), luz)
        pintor.restore()

    def _sombra_projetada(self, pintor, lado, largura, inclinacao):
        """Sombra da folha sobre a página parada, logo além da ponta."""
        alcance = self.largura * 0.04 * inclinacao
        if alcance < 1:
            return
        ponta = self.largura / 2 + lado * largura
        degrade = QLinearGradient(ponta, 0, ponta + lado * alcance, 0)
        degrade.setColorAt(0, QColor(0, 0, 0, int(70 * inclinacao)))
        degrade.setColorAt(1, QColor(0, 0, 0, 0))
        x = ponta if lado > 0 else ponta - alcance
        area = QRectF(x, 0, alcance, self.altura).intersected(QRectF(0, 0, self.largura, self.altura))
        pintor.save()
        pintor.setTransform(self.para_tela)
        pintor.fillRect(area, degrade)
        pintor.restore()
