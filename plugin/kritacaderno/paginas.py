"""Painel inferior: miniaturas dos pares, página atual e setas."""
from krita import DockWidget, Krita
from PyQt5.QtCore import QSize, Qt, QTimer
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtWidgets import (QApplication, QHBoxLayout, QLabel, QListView, QListWidget,
                             QListWidgetItem, QToolButton, QVBoxLayout, QWidget)

from . import caderno, miniatura, navegar


class Paginas(DockWidget):
    do_caderno = True

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Páginas do caderno")
        self.chave = None
        self.pendentes = []
        self.ja_abertos = set()

        conteudo = QWidget()
        layout = QVBoxLayout(conteudo)
        barra = QHBoxLayout()
        self.voltar = self._seta("◀", "Voltar", -1)
        self.posicao = QLabel()
        self.seguir = self._seta("▶", "Avançar", 1)
        barra.addWidget(self.voltar)
        barra.addWidget(self.posicao)
        barra.addWidget(self.seguir)
        barra.addStretch()

        self.lista = QListWidget()
        self.lista.setViewMode(QListView.IconMode)
        self.lista.setFlow(QListView.LeftToRight)
        self.lista.setWrapping(False)
        self.lista.setMovement(QListView.Static)
        self.lista.setIconSize(QSize(170, miniatura.ALTURA))
        self.lista.setGridSize(QSize(188, miniatura.ALTURA + 30))  # um quadro por par, sem sobrepor
        self.lista.setMinimumHeight(miniatura.ALTURA + 45)
        self.lista.itemClicked.connect(lambda item: navegar.ir(item.data(Qt.UserRole)))

        layout.addLayout(barra)
        layout.addWidget(self.lista)
        self.setWidget(conteudo)

        self.fila = QTimer(self)  # uma miniatura por vez, para não travar
        self.fila.timeout.connect(self._proxima_miniatura)
        self.ocioso = QTimer(self)
        self.ocioso.timeout.connect(self._atualizar_par_atual)
        self.ocioso.start(4000)
        self.vigia = QTimer(self)
        self.vigia.timeout.connect(self._conferir_documento)
        self.vigia.start(500)

    def _seta(self, texto, dica, passo):
        botao = QToolButton()
        botao.setText(texto)
        botao.setToolTip(dica)
        botao.clicked.connect(lambda _=False: navegar.virar(passo))
        return botao

    def canvasChanged(self, canvas):
        QTimer.singleShot(0, self._conferir_documento)

    def _documento(self):
        ativa = Krita.instance().activeWindow()
        if not ativa or ativa.qwindow() != self.window():
            return None
        doc = Krita.instance().activeDocument()
        return doc if caderno.eh_caderno(doc) else None

    def _conferir_documento(self):
        doc = self._documento()
        chave = doc.rootNode().uniqueId().toString() if doc else None
        if chave == self.chave:
            return
        self.chave = chave
        self.lista.clear()
        self.pendentes = []
        if doc:
            for indice, grupo in sorted(caderno.grupos(doc).items()):
                item = QListWidgetItem(grupo.name().split(" ", 1)[1].replace("Verso da ", "v. "))
                item.setData(Qt.UserRole, indice)
                self.lista.addItem(item)
                self.pendentes.append(indice)
            self.fila.start(30)
            if chave not in self.ja_abertos:  # abre sozinho uma vez; depois respeita quem fechou
                self.ja_abertos.add(chave)
                self.show()
        self.atualizar()

    def atualizar(self):
        doc = self._documento()
        pares = caderno.grupos(doc) if doc else {}
        atual = caderno.par_atual(pares)
        self.posicao.setText(pares[atual].name().split(" ", 1)[1] if pares else "Nenhum caderno aberto.")
        self.voltar.setEnabled(atual - 1 in pares)
        self.seguir.setEnabled(atual + 1 in pares)
        item = self.lista.item(atual)
        if pares and item:
            self.lista.setCurrentItem(item)
            self.lista.scrollToItem(item)

    def antes_de_sair(self, doc):
        self._desenhar(doc, caderno.par_atual(caderno.grupos(doc)))

    def _proxima_miniatura(self):
        doc = self._documento()
        if not doc or not self.pendentes:
            self.fila.stop()
            return
        self._desenhar(doc, self.pendentes.pop(0))

    def _atualizar_par_atual(self):
        doc = self._documento()
        if doc and self.isVisible() and QApplication.mouseButtons() == Qt.NoButton:
            self._desenhar(doc, caderno.par_atual(caderno.grupos(doc)))

    def _desenhar(self, doc, indice):
        pares = caderno.grupos(doc)
        item = self.lista.item(indice)
        if item and indice in pares:
            imagem = miniatura.gerar(doc, pares[indice], indice, max(pares))
            item.setIcon(QIcon(QPixmap.fromImage(imagem)))
