"""Janela flutuante de uma referência: fica sobre o Krita, em qualquer lugar da tela."""
from PyQt5.QtCore import QRect, Qt
from PyQt5.QtGui import QColor, QGuiApplication, QPainter, QPixmap
from PyQt5.QtWidgets import QWidget

from . import refregras


class Janelinha(QWidget):
    def __init__(self, pai, imagem, ao_fechar):
        # não recebe o teclado: os atalhos continuam indo para o desenho
        super().__init__(pai, Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setWindowTitle("Referência")
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMinimumSize(80, 80)
        self.imagem = QPixmap.fromImage(imagem)
        self.ao_fechar = ao_fechar

    def posicionar(self, geometria, ponto):
        """Volta ao lugar lembrado; `ponto` (onde foi solta) tem prioridade."""
        if geometria:
            area = QRect(*geometria)
        else:
            area = QRect(0, 0, *refregras.reduzir(self.imagem.width(), self.imagem.height(), 500))
            area.moveCenter(self.parentWidget().geometry().center())
        if ponto:
            area.moveTopLeft(ponto)
        if not any(t.availableGeometry().intersects(area) for t in QGuiApplication.screens()):
            area.moveCenter(self.parentWidget().geometry().center())  # o monitor sumiu
        self.setGeometry(area)

    def geometria(self):
        area = self.geometry()
        return [area.x(), area.y(), area.width(), area.height()]

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.fillRect(self.rect(), QColor(50, 50, 50))
        pintor.setRenderHint(QPainter.SmoothPixmapTransform)
        tamanho = self.imagem.size().scaled(self.size(), Qt.KeepAspectRatio)
        area = QRect(0, 0, tamanho.width(), tamanho.height())
        area.moveCenter(self.rect().center())
        pintor.drawPixmap(area, self.imagem)

    def closeEvent(self, evento):
        self.ao_fechar()
        super().closeEvent(evento)
