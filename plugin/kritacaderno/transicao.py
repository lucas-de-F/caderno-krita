"""Ilusão de folha virando: anima uma foto da tela por cima do canvas já trocado."""
from krita import Krita
from PyQt5.QtCore import QEasingCurve, QRectF, Qt, QVariantAnimation
from PyQt5.QtGui import QColor, QLinearGradient, QPainter
from PyQt5.QtWidgets import QMdiArea, QWidget

DURACAO_MS = 320


def ligada():
    return Krita.instance().readSetting("caderno", "animar", "true") == "true"


def ligar(valor):
    Krita.instance().writeSetting("caderno", "animar", "true" if valor else "false")


def virar(janela_qt, para_frente, trocar):
    area = janela_qt.findChild(QMdiArea)
    if not ligada() or area is None or area.activeSubWindow() is None:
        trocar()
        return
    foto = area.grab()
    folha = _Folha(area, foto, para_frente)
    folha.show()
    folha.raise_()
    try:
        trocar()
    finally:
        folha.animar()


class _Folha(QWidget):
    """Primeira metade: a página se recolhe até a lombada. Segunda: deita do outro lado."""

    def __init__(self, area, foto, para_frente):
        super().__init__(area)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setGeometry(area.rect())
        self.foto = foto
        self.para_frente = para_frente
        self.passo = 0.0

    def animar(self):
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
        largura, altura = self.width(), self.height()
        meio = largura / 2
        escala = self.foto.devicePixelRatio()
        pintor = QPainter(self)
        if not self.para_frente:  # espelha o desenho para voltar a página
            pintor.translate(largura, 0)
            pintor.scale(-1, 1)

        def pedaco(destino, x, w):
            origem = QRectF(x * escala, 0, w * escala, altura * escala)
            if not self.para_frente:
                x_real = largura - x - w
                origem.moveLeft(x_real * escala)
                pintor.save()
                pintor.translate(destino.center().x(), 0)
                pintor.scale(-1, 1)
                pintor.translate(-destino.center().x(), 0)
                pintor.drawPixmap(destino, self.foto, origem)
                pintor.restore()
            else:
                pintor.drawPixmap(destino, self.foto, origem)

        if self.passo < 0.5:
            restante = meio * (1 - self.passo * 2)
            pedaco(QRectF(0, 0, meio, altura), 0, meio)
            folha = QRectF(meio, 0, restante, altura)
            pedaco(folha, meio, meio)
            self._sombrear(pintor, folha)
        else:
            avanco = meio * (self.passo * 2 - 1)
            sobra = meio - avanco
            pedaco(QRectF(0, 0, sobra, altura), 0, sobra)
            self._sombrear(pintor, QRectF(meio - avanco, 0, min(avanco, 60), altura))

    @staticmethod
    def _sombrear(pintor, area):
        if area.width() < 1:
            return
        degrade = QLinearGradient(area.left(), 0, area.right(), 0)
        degrade.setColorAt(0, QColor(0, 0, 0, 0))
        degrade.setColorAt(1, QColor(0, 0, 0, 70))
        pintor.fillRect(area, degrade)
