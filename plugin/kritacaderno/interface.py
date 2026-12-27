"""Painel lateral, janela de novo caderno e ações de menu."""
from krita import DockWidget, DockWidgetFactory, DockWidgetFactoryBase, Extension, Krita
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                             QSpinBox, QVBoxLayout, QWidget)

from . import caderno, capas, historico, lista_camadas, navegar, regras, tela_inicial, transicao
from .paginas import Paginas
from .painel_refs import Referencias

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
        doc = caderno.criar(dialogo.nome.text().strip() or "Meu caderno", dialogo.tamanho.currentText(),
                      dialogo.largura.value(), dialogo.altura.value(),
                      dialogo.folhas.value(), dialogo.dpi.currentData())
        # o histórico só fica pronto depois que a visão é ativada
        QTimer.singleShot(1500, lambda: historico.fixar_piso(doc))
    except Exception as erro:
        QMessageBox.critical(None, "Novo caderno", "Não foi possível criar: %s" % erro)
    navegar.atualizar_paineis()


class Painel(DockWidget):
    do_caderno = True

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Caderno")
        conteudo = QWidget()
        layout = QVBoxLayout(conteudo)

        novo = QPushButton("Novo caderno...")
        novo.clicked.connect(novo_caderno)
        self.posicao = QLabel()
        self.anterior = QPushButton("< Anterior")
        self.anterior.clicked.connect(lambda: navegar.virar(-1))
        self.proximo = QPushButton("Próximo >")
        self.proximo.clicked.connect(lambda: navegar.virar(1))
        self.lista = QComboBox()
        self.lista.activated.connect(self.escolher)
        self.sombra = QCheckBox("Sombra da dobra")
        self.sombra.clicked.connect(self.alternar_sombra)

        self.animar = QCheckBox("Animar a virada")
        self.animar.setChecked(transicao.ligada())
        self.animar.clicked.connect(transicao.ligar)

        setas = QHBoxLayout()
        setas.addWidget(self.anterior)
        setas.addWidget(self.proximo)
        layout.addWidget(novo)
        layout.addWidget(self.posicao)
        layout.addLayout(setas)
        layout.addWidget(QLabel("Ir para:"))
        layout.addWidget(self.lista)
        layout.addWidget(self.sombra)
        layout.addWidget(self.animar)
        layout.addStretch()
        self.setWidget(conteudo)
        self.atualizar()
        # o Krita redefine a lista de camadas em várias situações; reaplica o filtro
        self.relogio = QTimer(self)
        self.relogio.timeout.connect(self.sincronizar_camadas)
        self.relogio.start(300)

    def sincronizar_camadas(self):
        janela = self.window()
        ativa = Krita.instance().activeWindow()
        if ativa and ativa.qwindow() == janela:
            doc = Krita.instance().activeDocument()
            tela_inicial.garantir_botao(janela, novo_caderno)
            tela_inicial.organizar_recentes(janela)
            historico.ligar_atalhos()
            if caderno.eh_caderno(doc):
                caderno.arrumar_capas(doc)
                capas.garantir(doc)
            lista_camadas.sincronizar(janela, doc)

    def canvasChanged(self, canvas):
        # o documento ativo só muda depois deste aviso
        QTimer.singleShot(0, self.atualizar)

    def atualizar(self):
        self.sincronizar_camadas()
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
        self.sombra.setChecked(bool(pares) and caderno.sombra_ligada(doc))

    def escolher(self, posicao):
        navegar.ir(self.lista.itemData(posicao))

    def alternar_sombra(self, marcada):
        doc = Krita.instance().activeDocument()
        if caderno.eh_caderno(doc):
            caderno.ligar_sombra(doc, marcada)


class Caderno(Extension):
    def setup(self):
        self.aviso = Krita.instance().notifier()  # guardado para o sinal não se perder
        self.aviso.setActive(True)
        self.aviso.imageSaved.connect(self._salvou)

    def _salvou(self, arquivo):
        for doc in Krita.instance().documents():
            if doc.fileName() == arquivo and caderno.eh_caderno(doc):
                capas.gravar(doc)

    def createActions(self, window):
        for nome, texto, funcao in (
                ("caderno_novo", "Novo caderno...", novo_caderno),
                ("caderno_anterior", "Caderno: par anterior", lambda: navegar.virar(-1)),
                ("caderno_proximo", "Caderno: próximo par", lambda: navegar.virar(1))):
            acao = window.createAction(nome, texto, "tools/scripts")
            acao.triggered.connect(lambda _=False, f=funcao: f())


def registrar():
    app = Krita.instance()
    app.addExtension(Caderno(app))
    app.addDockWidgetFactory(DockWidgetFactory("caderno_painel", DockWidgetFactoryBase.DockRight, Painel))
    app.addDockWidgetFactory(DockWidgetFactory("caderno_paginas", DockWidgetFactoryBase.DockBottom, Paginas))
    app.addDockWidgetFactory(DockWidgetFactory("caderno_referencias", DockWidgetFactoryBase.DockRight,
                                               Referencias))
