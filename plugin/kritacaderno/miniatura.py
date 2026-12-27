"""Prévia de um par, inclusive dos escondidos, montada a partir das camadas."""
from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QColor, QImage, QPainter

ALTURA = 110
MODOS = {"multiply": QPainter.CompositionMode_Multiply, "screen": QPainter.CompositionMode_Screen,
         "overlay": QPainter.CompositionMode_Overlay, "add": QPainter.CompositionMode_Plus}


def gerar(doc, grupo, indice, ultimo, altura=ALTURA):
    escala = altura / doc.height()
    imagem = QImage(max(1, round(doc.width() * escala)), altura, QImage.Format_ARGB32_Premultiplied)
    imagem.fill(QColor(Qt.white))
    pintor = QPainter(imagem)
    pintor.setRenderHint(QPainter.SmoothPixmapTransform)
    _pintar(pintor, grupo, escala)
    meio = imagem.width() // 2
    if 0 < indice < ultimo:
        pintor.setCompositionMode(QPainter.CompositionMode_SourceOver)
        pintor.setOpacity(1)
        pintor.fillRect(meio, 0, 1, altura, QColor(150, 150, 150))
    pintor.end()
    # capa e contracapa aparecem como uma página só
    if indice == 0:
        imagem = imagem.copy(meio, 0, imagem.width() - meio, altura)
    elif indice == ultimo:
        imagem = imagem.copy(0, 0, meio, altura)
    return _emoldurar(imagem)


def _emoldurar(imagem):
    pintor = QPainter(imagem)
    pintor.setPen(QColor(30, 30, 30))
    pintor.drawRect(0, 0, imagem.width() - 1, imagem.height() - 1)
    pintor.end()
    return imagem


def _pintar(pintor, grupo, escala):
    for no in grupo.childNodes():  # de baixo para cima
        if not no.visible():
            continue
        if no.type() == "grouplayer":
            _pintar(pintor, no, escala)
            continue
        area = no.bounds()
        if area.isEmpty() or no.type().endswith("mask"):
            continue
        dados = no.projectionPixelData(area.x(), area.y(), area.width(), area.height())
        parte = QImage(dados, area.width(), area.height(), QImage.Format_ARGB32)
        pintor.setOpacity(no.opacity() / 255)
        pintor.setCompositionMode(MODOS.get(no.blendingMode(), QPainter.CompositionMode_SourceOver))
        pintor.drawImage(QRectF(area.x() * escala, area.y() * escala,
                                area.width() * escala, area.height() * escala), parte)
