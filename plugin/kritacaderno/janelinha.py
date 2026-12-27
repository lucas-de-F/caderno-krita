"""Janela flutuante de uma referência: fica sobre o Krita, em qualquer lugar da tela."""
from krita import Krita, ManagedColor
from PyQt5.QtCore import QRect, Qt, QTimer
from PyQt5.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPixmap
from PyQt5.QtWidgets import QAbstractButton, QApplication, QWidget

from . import refregras

# o conta-gotas do Krita só enxerga o canvas; aqui a cor é lida da própria imagem
FERRAMENTA_CONTA_GOTAS = "KritaSelected/KisToolColorSampler"


def _botoes_conta_gotas():
    janela = Krita.instance().activeWindow().qwindow()
    return janela.findChildren(QAbstractButton, FERRAMENTA_CONTA_GOTAS)


def _cursor_conta_gotas():
    """O ícone da própria ferramenta, com o ponto de clique na ponta, embaixo à esquerda."""
    botoes = _botoes_conta_gotas()
    if botoes and not botoes[0].icon().isNull():
        return QCursor(botoes[0].icon().pixmap(22, 22), 2, 20)
    return QCursor(Qt.CrossCursor)


def _conta_gotas(modificadores):
    """Mesmos gestos do canvas: Ctrl+clique, ou a ferramenta selecionada."""
    if modificadores & Qt.ControlModifier:
        return True
    # quem marca a ferramenta ativa é o botão da caixa de ferramentas, não a ação
    return any(botao.isChecked() for botao in _botoes_conta_gotas())


class Janelinha(QWidget):
    def __init__(self, pai, imagem, ao_fechar):
        # não recebe o teclado: os atalhos continuam indo para o desenho
        super().__init__(pai, Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.setWindowTitle("Referência")
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMinimumSize(80, 80)
        self.imagem = QPixmap.fromImage(imagem)
        self.ao_fechar = ao_fechar
        # sem o teclado, a janela não é avisada do Ctrl: conferimos enquanto o mouse está em cima
        self.vigia = QTimer(self)
        self.vigia.timeout.connect(self._atualizar_cursor)

    def enterEvent(self, evento):
        self._atualizar_cursor()
        self.vigia.start(100)

    def leaveEvent(self, evento):
        self.vigia.stop()
        self.unsetCursor()

    def hideEvent(self, evento):
        self.vigia.stop()
        self.unsetCursor()

    def _atualizar_cursor(self):
        if not _conta_gotas(QApplication.queryKeyboardModifiers()):
            self.unsetCursor()
        elif self.cursor().shape() == Qt.ArrowCursor:  # ainda não trocamos
            self.setCursor(_cursor_conta_gotas())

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
