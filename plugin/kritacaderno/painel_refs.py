"""Painel de referências: em cima as da dupla atual, embaixo as de sempre."""
from krita import DockWidget, Krita
from PyQt5.QtCore import QEvent, QSize, Qt, QTimer
from PyQt5.QtGui import QIcon, QImage, QKeySequence, QPixmap
from PyQt5.QtWidgets import (QAbstractItemView, QApplication, QFileDialog, QHBoxLayout, QLabel,
                             QListView, QListWidget, QListWidgetItem, QMenu, QMessageBox,
                             QSplitter, QToolButton, QVBoxLayout, QWidget)

from . import caderno, receber, referencias, refregras
from .janelinha import Janelinha

MINIATURA_MAX = 400


class Lista(QListWidget):
    """Miniaturas que aceitam colar e arrastar; clicar ou puxar para fora abre a janelinha."""

    def __init__(self, painel, fixa):
        super().__init__()
        self.painel = painel
        self.fixa = fixa
        self.pressionado = None
        self.setViewMode(QListView.IconMode)
        self.setResizeMode(QListView.Adjust)
        self.setMovement(QListView.Static)
        self.setSpacing(3)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)

    def startDrag(self, acoes):
        pass  # soltar uma imagem na tela a transformaria em camada

    def resizeEvent(self, evento):
        lado = max(64, min(MINIATURA_MAX, self.viewport().width() // 2 - 12))
        self.setIconSize(QSize(lado, lado))
        super().resizeEvent(evento)

    def event(self, evento):
        # reserva Ctrl+V e Delete antes que o Krita os aplique ao desenho
        if evento.type() == QEvent.ShortcutOverride and (
                evento.matches(QKeySequence.Paste) or evento.key() == Qt.Key_Delete):
            evento.accept()
            return True
        return super().event(evento)

    def keyPressEvent(self, evento):
        if evento.matches(QKeySequence.Paste):
            self.painel.adicionar(QApplication.clipboard().mimeData(), self.fixa)
        elif evento.key() == Qt.Key_Delete:
            if self.currentItem():
                self.painel.remover(self.currentItem().data(Qt.UserRole))
        else:
            super().keyPressEvent(evento)

    def dragEnterEvent(self, evento):
        if evento.source() is None or not isinstance(evento.source(), Lista):
            if receber.aceita(evento.mimeData()):
                evento.setDropAction(Qt.CopyAction)  # nunca mover o arquivo de origem
                evento.accept()

    def dragMoveEvent(self, evento):
        self.dragEnterEvent(evento)

    def dropEvent(self, evento):
        self.dragEnterEvent(evento)
        if evento.isAccepted():
            self.painel.adicionar(evento.mimeData(), self.fixa)

    def mousePressEvent(self, evento):
        self.pressionado = self.itemAt(evento.pos()) if evento.button() == Qt.LeftButton else None
        super().mousePressEvent(evento)

    def mouseReleaseEvent(self, evento):
        item, self.pressionado = self.pressionado, None
        super().mouseReleaseEvent(evento)
        if item is None:
            return
        if not self.viewport().rect().contains(evento.pos()):
            self.painel.abrir(item.data(Qt.UserRole), evento.globalPos())
        elif self.itemAt(evento.pos()) is item:
            self.painel.abrir(item.data(Qt.UserRole))

    def menu(self, ponto):
        item = self.itemAt(ponto)
        menu = QMenu(self)
        if item:
            chave = item.data(Qt.UserRole)
            menu.addAction("Abrir").triggered.connect(lambda _=False: self.painel.abrir(chave))
            menu.addAction("Remover…").triggered.connect(lambda _=False: self.painel.remover(chave))
        menu.addAction("Colar").triggered.connect(lambda _=False: self.painel.adicionar(
            QApplication.clipboard().mimeData(), self.fixa))
        menu.exec_(self.viewport().mapToGlobal(ponto))


class Referencias(DockWidget):
    do_caderno = True

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Referências")
        self.chave = None
        self.ja_abertos = set()
        self.janelas = {}  # chave da imagem -> Janelinha aberta
        self.posicoes = referencias.ler_posicoes()

        self.divisor = QSplitter(Qt.Vertical)
        self.divisor.setChildrenCollapsible(False)
        self.titulo, self.da_dupla, self.mais_dupla = self._secao("Desta página", False)
        _, self.fixas, _ = self._secao("Sempre visíveis", True)
        self.aviso = QLabel()
        self.aviso.setWordWrap(True)
        self.aviso.hide()

        conteudo = QWidget()
        layout = QVBoxLayout(conteudo)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(self.divisor)
        layout.addWidget(self.aviso)
        self.setWidget(conteudo)

        self.vigia = QTimer(self)
        self.vigia.timeout.connect(self.atualizar)
        self.vigia.start(500)

    def _secao(self, texto, fixa):
        caixa = QWidget()
        layout = QVBoxLayout(caixa)
        layout.setContentsMargins(0, 0, 0, 0)
        barra = QHBoxLayout()
        titulo = QLabel(texto)
        mais = QToolButton()
        mais.setText("+")
        mais.setToolTip("Adicionar imagens do computador")
        barra.addWidget(titulo)
        barra.addStretch()
        barra.addWidget(mais)
        lista = Lista(self, fixa)
        lista.setToolTip("Arraste imagens para cá ou clique aqui e use Ctrl+V")
        mais.clicked.connect(lambda _=False: self.escolher_arquivos(fixa))
        layout.addLayout(barra)
        layout.addWidget(lista)
        self.divisor.addWidget(caixa)
        return titulo, lista, mais

    def canvasChanged(self, canvas):
        QTimer.singleShot(0, self.atualizar)

    def _contexto(self):
        """(documento, ID do grupo da dupla visível); (None, None) sem caderno."""
        doc = Krita.instance().activeDocument()
        if not caderno.eh_caderno(doc):
            return None, None
        pares = caderno.grupos(doc)
        if not pares:
            return None, None
        return doc, pares[caderno.par_atual(pares)].uniqueId().toString()

    def atualizar(self):
        doc, uid = self._contexto()
        dupla = referencias.da_dupla(doc, uid) if doc else []
        fixas = referencias.fixas()
        chave = (doc.rootNode().uniqueId().toString() if doc else None, uid,
                 tuple(dupla), tuple(fixas))
        if chave == self.chave:
            return
        self.chave = chave
        if doc and chave[0] not in self.ja_abertos:  # abre sozinho uma vez; depois respeita quem fechou
            self.ja_abertos.add(chave[0])
            self.show()
        self.da_dupla.setEnabled(bool(doc))
        self.mais_dupla.setEnabled(bool(doc))
        self.titulo.setText("Desta página" if doc else "Desta página (abra um caderno)")
        self._preencher(self.da_dupla, doc, dupla)
        self._preencher(self.fixas, doc, fixas)
        prefixo = refregras.prefixo_da_dupla(uid) if uid else None
        for nome, janela in self.janelas.items():
            janela.setVisible(nome.startswith(referencias.FIXA) or
                              bool(prefixo and nome.startswith(prefixo)))

    def _preencher(self, lista, doc, chaves):
        lista.clear()
        for chave in chaves:
            imagem = referencias.ler(doc, chave)
            if imagem.isNull():
                continue
            if max(imagem.width(), imagem.height()) > MINIATURA_MAX:
                imagem = imagem.scaled(MINIATURA_MAX, MINIATURA_MAX, Qt.KeepAspectRatio,
                                       Qt.SmoothTransformation)
            item = QListWidgetItem(QIcon(QPixmap.fromImage(imagem)), "")
            item.setData(Qt.UserRole, chave)
            lista.addItem(item)

    def escolher_arquivos(self, fixa):
        doc, uid = self._contexto()
        caminhos, _ = QFileDialog.getOpenFileNames(
            self, "Imagens de referência", "",
            "Imagens (*.png *.jpg *.jpeg *.bmp *.gif *.webp)")
        for caminho in caminhos:
            imagem = QImage(caminho)
            if not imagem.isNull():
                self._guardar(imagem, None if fixa else self._destino(doc, uid))

    def adicionar(self, mime, fixa):
        doc, uid = self._contexto()
        if not fixa and not doc:
            return
        # o download termina depois: a imagem vai para a dupla em que foi solta
        destino = None if fixa else self._destino(doc, uid)
        self.aviso.hide()
        receber.receber(mime, lambda imagem: self._guardar(imagem, destino), self._avisar)

    @staticmethod
    def _destino(doc, uid):
        return (doc.rootNode().uniqueId().toString(), uid) if doc else None

    def _guardar(self, imagem, destino):
        if destino is None:
            referencias.adicionar_fixa(imagem)
        else:
            doc = next((d for d in Krita.instance().documents()
                        if d.rootNode().uniqueId().toString() == destino[0]), None)
            if doc is None:
                self._avisar("O caderno foi fechado antes de a imagem chegar.")
                return
            referencias.adicionar_na_dupla(doc, destino[1], imagem)
        self.atualizar()

    def _avisar(self, texto):
        self.aviso.setText(texto)
        self.aviso.show()
        QTimer.singleShot(8000, self.aviso.hide)

    def abrir(self, chave, ponto=None):
        janela = self.janelas.get(chave)
        if janela is None:
            doc, _ = self._contexto()
            imagem = referencias.ler(doc, chave)
            if imagem.isNull():
                return
            janela = Janelinha(self.parentWidget(), imagem, lambda: self._fechou(chave))
            janela.posicionar(self.posicoes.get(chave), ponto)
            self.janelas[chave] = janela
        elif ponto:
            janela.move(ponto)
        janela.show()
        janela.raise_()

    def _fechou(self, chave):
        janela = self.janelas.pop(chave, None)
        if janela:
            self.posicoes[chave] = janela.geometria()
            referencias.gravar_posicoes(self.posicoes)
            janela.deleteLater()

    def remover(self, chave):
        pergunta = QMessageBox.question(
            self, "Remover referência", "Remover esta imagem? Não dá para desfazer com Ctrl+Z.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if pergunta != QMessageBox.Yes:
            return
        doc, _ = self._contexto()
        if chave in self.janelas:
            self.janelas[chave].close()
        referencias.remover(doc, chave)
        self.posicoes.pop(chave, None)
        referencias.gravar_posicoes(self.posicoes)
        self.atualizar()
