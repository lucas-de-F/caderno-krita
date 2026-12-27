"""Janela flutuante de uma referência: fica sobre o Krita, em qualquer lugar da tela."""
from krita import Krita, ManagedColor
from PyQt5.QtCore import QRect, Qt
from PyQt5.QtGui import QColor, QGuiApplication, QPainter, QPixmap
from PyQt5.QtWidgets import QAbstractButton, QWidget

from . import refregras

# o conta-gotas do Krita só enxerga o canvas; aqui a cor é lida da própria imagem
FERRAMENTA_CONTA_GOTAS = "KritaSelected/KisToolColorSampler"


def _conta_gotas(modificadores):
    """Mesmos gestos do canvas: Ctrl+clique, ou a ferramenta selecionada."""
    if modificadores & Qt.ControlModifier:
        return True
    # quem marca a ferramenta ativa é o botão da caixa de ferramentas, não a ação
    janela = Krita.instance().activeWindow().qwindow()
    return any(botao.isChecked() for botao in
               janela.findChildren(QAbstractButton, FERRAMENTA_CONTA_GOTAS))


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

    def _area_da_imagem(self):
        tamanho = self.imagem.size().scaled(self.size(), Qt.KeepAspectRatio)
        area = QRect(0, 0, tamanho.width(), tamanho.height())
        area.moveCenter(self.rect().center())
        return area

    def mousePressEvent(self, evento):
        self._amostrar(evento)

    def mouseMoveEvent(self, evento):
        self._amostrar(evento)

    def _amostrar(self, evento):
        area = self._area_da_imagem()
        visao = Krita.instance().activeWindow().activeView()
        if (not evento.buttons() & Qt.LeftButton or not _conta_gotas(evento.modifiers())
                or not area.contains(evento.pos()) or visao is None or visao.canvas() is None):
            return
        ponto = evento.pos() - area.topLeft()
        cor = self.imagem.toImage().pixelColor(ponto.x() * self.imagem.width() // area.width(),
                                               ponto.y() * self.imagem.height() // area.height())
        if cor.alpha() == 0:
            return
        cor.setAlpha(255)
        visao.setForeGroundColor(ManagedColor.fromQColor(cor, visao.canvas()))

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.fillRect(self.rect(), QColor(50, 50, 50))
        pintor.setRenderHint(QPainter.SmoothPixmapTransform)
        pintor.drawPixmap(self._area_da_imagem(), self.imagem)

    def closeEvent(self, evento):
        self.ao_fechar()
        super().closeEvent(evento)
