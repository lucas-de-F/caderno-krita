"""Painel lateral, janela de novo caderno e ações de menu."""
from krita import DockWidget, DockWidgetFactory, DockWidgetFactoryBase, Extension, Krita
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                             QSpinBox, QVBoxLayout, QWidget)

from . import caderno, regras

PERSONALIZADO = "Personalizado (mm)"


class NovoCaderno(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Novo caderno")
        form = QFormLayout()
        self.nome = QLineEdit("Meu caderno")
        self.tamanho = QComboBox()
        self.tamanho.addItems(list(regras.TAMANHOS_MM) + [PERSONALIZADO])
        self.largura = self._numero(50, 600, 210)
        self.altura = self._numero(50, 600, 297)
        self.folhas = self._numero(2, 100, 16)
        self.folhas.setSingleStep(2)
        self.dpi = QComboBox()
        for dpi in regras.DPIS:
            self.dpi.addItem("%d dpi" % dpi, dpi)
        self.dpi.setCurrentIndex(regras.DPIS.index(regras.DPI_PADRAO))

        form.addRow("Nome:", self.nome)
        form.addRow("Tamanho:", self.tamanho)
        form.addRow("Largura (mm):", self.largura)
        form.addRow("Altura (mm):", self.altura)
        form.addRow("Folhas (número par):", self.folhas)
        form.addRow("Resolução:", self.dpi)

        botoes = QDialogButtonBox()
        botoes.addButton("Criar", QDialogButtonBox.AcceptRole)
        botoes.addButton("Cancelar", QDialogButtonBox.RejectRole)
        botoes.accepted.connect(self.validar)
        botoes.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(botoes)
        self.tamanho.currentTextChanged.connect(self.ajustar_tamanho)
        self.ajustar_tamanho(self.tamanho.currentText())

    @staticmethod
    def _numero(minimo, maximo, valor):
        campo = QSpinBox()
        campo.setRange(minimo, maximo)
        campo.setValue(valor)
        return campo

    def ajustar_tamanho(self, nome):
        personalizado = nome == PERSONALIZADO
        self.largura.setEnabled(personalizado)
        self.altura.setEnabled(personalizado)
        if not personalizado:
            largura, altura = regras.TAMANHOS_MM[nome]
            self.largura.setValue(largura)
            self.altura.setValue(altura)

    def validar(self):
        try:
            regras.validar_folhas(self.folhas.value())
        except ValueError as erro:
            QMessageBox.warning(self, "Novo caderno", str(erro))
            return
        self.accept()


def novo_caderno():
    janela = Krita.instance().activeWindow()
    dialogo = NovoCaderno(janela.qwindow() if janela else None)
    if dialogo.exec_() != QDialog.Accepted:
        return
    try:
        caderno.criar(dialogo.nome.text().strip() or "Meu caderno", dialogo.tamanho.currentText(),
                      dialogo.largura.value(), dialogo.altura.value(),
                      dialogo.folhas.value(), dialogo.dpi.currentData())
    except Exception as erro:
        QMessageBox.critical(None, "Novo caderno", "Não foi possível criar: %s" % erro)
    atualizar_paineis()


def atualizar_paineis():
    for painel in Krita.instance().dockers():
        if isinstance(painel, Painel):
            painel.atualizar()


def virar(passo):
    doc = Krita.instance().activeDocument()
    if caderno.eh_caderno(doc):
        caderno.avancar(doc, passo)
        atualizar_paineis()


class Painel(DockWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Caderno")
        conteudo = QWidget()
        layout = QVBoxLayout(conteudo)

        novo = QPushButton("Novo caderno...")
        novo.clicked.connect(novo_caderno)
        self.posicao = QLabel()
        self.anterior = QPushButton("< Anterior")
        self.anterior.clicked.connect(lambda: virar(-1))
        self.proximo = QPushButton("Próximo >")
        self.proximo.clicked.connect(lambda: virar(1))
        self.lista = QComboBox()
        self.lista.activated.connect(self.escolher)
        self.sombra = QCheckBox("Sombra da dobra")
        self.sombra.clicked.connect(self.alternar_sombra)

        setas = QHBoxLayout()
        setas.addWidget(self.anterior)
        setas.addWidget(self.proximo)
        layout.addWidget(novo)
        layout.addWidget(self.posicao)
        layout.addLayout(setas)
        layout.addWidget(QLabel("Ir para:"))
        layout.addWidget(self.lista)
        layout.addWidget(self.sombra)
        layout.addStretch()
        self.setWidget(conteudo)
        self.atualizar()

    def canvasChanged(self, canvas):
        # o documento ativo só muda depois deste aviso
        QTimer.singleShot(0, self.atualizar)

    def atualizar(self):
        doc = Krita.instance().activeDocument()
        ativo = caderno.eh_caderno(doc)
        pares = caderno.grupos(doc) if ativo else {}
        atual = caderno.par_atual(pares)
        self.lista.clear()
        for indice in sorted(pares):
            self.lista.addItem(pares[indice].name().split(" ", 1)[1], indice)
        self.lista.setCurrentIndex(self.lista.findData(atual))
        self.posicao.setText("Par %d de %d: %s" % (atual + 1, len(pares), self.lista.currentText())
                            if pares else "Nenhum caderno aberto.")
        self.anterior.setEnabled(atual - 1 in pares)
        self.proximo.setEnabled(atual + 1 in pares)
        self.lista.setEnabled(bool(pares))
        self.sombra.setEnabled(bool(pares))
        self.sombra.setChecked(bool(pares) and caderno.sombra_visivel(doc))

    def escolher(self, posicao):
        doc = Krita.instance().activeDocument()
        if caderno.eh_caderno(doc):
            caderno.ir_para(doc, self.lista.itemData(posicao))
            self.atualizar()

    def alternar_sombra(self, marcada):
        doc = Krita.instance().activeDocument()
        if caderno.eh_caderno(doc):
            caderno.mostrar_sombra(doc, marcada)


class Caderno(Extension):
    def setup(self):
        pass

    def createActions(self, window):
        for nome, texto, funcao in (
                ("caderno_novo", "Novo caderno...", novo_caderno),
                ("caderno_anterior", "Caderno: par anterior", lambda: virar(-1)),
                ("caderno_proximo", "Caderno: próximo par", lambda: virar(1))):
            acao = window.createAction(nome, texto, "tools/scripts")
            acao.triggered.connect(lambda _=False, f=funcao: f())


def registrar():
    app = Krita.instance()
    app.addExtension(Caderno(app))
    app.addDockWidgetFactory(DockWidgetFactory("caderno_painel", DockWidgetFactoryBase.DockRight, Painel))
