"""Painel inferior: miniaturas dos pares, inserir e apagar páginas."""
from krita import DockWidget, Krita
from PyQt5 import sip
from PyQt5.QtCore import QSize, Qt, QTimer
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMenu, QMessageBox, QScrollArea,
                             QToolButton, QVBoxLayout, QWidget)

from . import caderno, historico, miniatura, navegar, regras


class Paginas(DockWidget):
    do_caderno = True

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Páginas do caderno")
        self.chave = None
        self.pendentes = []
        self.ja_abertos = set()
        self.botoes = []  # um por par, na ordem
        self.icones = {}  # grupo do par -> miniatura, para não piscar ao remontar

        conteudo = QWidget()
        layout = QVBoxLayout(conteudo)
        barra = QHBoxLayout()
        self.voltar = self._seta("◀", "Voltar", -1)
        self.posicao = QLabel()
        # largura fixa: as setas não mudam de lugar quando o nome muda
        self.posicao.setFixedWidth(230)
        self.posicao.setAlignment(Qt.AlignCenter)
        self.seguir = self._seta("▶", "Avançar", 1)
        barra.addWidget(self.voltar)
        barra.addWidget(self.posicao)
        barra.addWidget(self.seguir)
        barra.addStretch()

        self.rolagem = QScrollArea()
        self.rolagem.setWidgetResizable(True)
        self.rolagem.setMinimumHeight(miniatura.ALTURA + 55)

        layout.addLayout(barra)
        layout.addWidget(self.rolagem)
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
        uid = doc.rootNode().uniqueId().toString() if doc else None
        # inclui a ordem e os nomes: desfazer e refazer também mudam a faixa
        chave = (uid, tuple((g.uniqueId().toString(), g.name())
                            for _, g in sorted(caderno.grupos(doc).items()))) if doc else None
        if chave == self.chave:
            return
        self.chave = chave
        self._montar(doc)
        if doc and uid not in self.ja_abertos:  # abre sozinho uma vez; depois respeita quem fechou
            self.ja_abertos.add(uid)
            self.show()
        self.atualizar()

    def _montar(self, doc):
        barra = self.rolagem.horizontalScrollBar()
        posicao_rolagem = barra.value()
        faixa = QWidget()
        linha = QHBoxLayout(faixa)
        linha.setSpacing(4)
        self.botoes = []
        self.pendentes = []
        pares = caderno.grupos(doc) if doc else {}
        total = caderno.folhas(doc) if doc else 0
        for indice, grupo in sorted(pares.items()):
            botao = self._pagina(indice, grupo.name().split(" ", 1)[1].replace("Verso da ", "v. "))
            linha.addWidget(botao)
            self.botoes.append(botao)
            icone = self.icones.get(grupo.uniqueId().toString())
            if icone:
                botao.setIcon(icone)
            # as que faltam vão primeiro; as demais são só redesenhadas depois
            self.pendentes.insert(0 if not icone else len(self.pendentes), indice)
            if regras.pode_inserir(total, indice):
                linha.addWidget(self._mais(indice))
        linha.addStretch()
        self.rolagem.setWidget(faixa)  # descarta a faixa anterior
        faixa.adjustSize()  # sem o tamanho calculado, a rolagem volta para o início
        barra.setValue(posicao_rolagem)
        if pares:
            self.fila.start(30)

    def _pagina(self, indice, rotulo):
        botao = QToolButton()
        botao.setText(rotulo)
        botao.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        botao.setIconSize(QSize(170, miniatura.ALTURA))
        botao.setCheckable(True)
        botao.setAutoRaise(True)
        botao.clicked.connect(lambda _=False: self._abrir(indice))
        botao.setContextMenuPolicy(Qt.CustomContextMenu)
        botao.customContextMenuRequested.connect(lambda ponto: self._menu(botao, ponto, indice))
        return botao

    def _mais(self, depois):
        botao = QToolButton()
        botao.setText("+")
        botao.setToolTip("Inserir 4 páginas em branco aqui")
        botao.setAutoRaise(True)
        botao.clicked.connect(lambda _=False: self.inserir(depois))
        return botao

    def _abrir(self, indice):
        navegar.ir(indice)
        self.atualizar()  # clicar no par já aberto não o desmarca

    def _menu(self, botao, ponto, indice):
        doc = self._documento()
        if not doc:
            return
        saem = regras.pares_a_apagar(caderno.folhas(doc), indice)
        menu = QMenu(self)
        if saem:
            menu.addAction("Apagar páginas…").triggered.connect(lambda _=False: self.confirmar_apagar(indice))
        else:
            menu.addAction("Estas páginas não podem ser apagadas").setEnabled(False)
        menu.exec_(botao.mapToGlobal(ponto))

    def inserir(self, depois):
        doc = self._documento()
        if doc and historico.operacao(doc, lambda: caderno.inserir(doc, depois)):
            navegar.atualizar_paineis()
            self._conferir_documento()

    def confirmar_apagar(self, indice):
        doc = self._documento()
        if not doc:
            return
        saem = regras.pares_a_apagar(caderno.folhas(doc), indice)
        pares = caderno.grupos(doc)
        nomes = " e ".join(pares[i].name().split(" ", 1)[1] for i in saem)
        resposta = QMessageBox.question(
            self, "Apagar páginas",
            "Apagar %s (4 páginas)?\n\nO caderno precisa continuar múltiplo de 4, por isso saem duas duplas. "
            "Ctrl+Z desfaz enquanto o caderno estiver aberto." % nomes,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if resposta == QMessageBox.Yes and historico.operacao(doc, lambda: caderno.apagar(doc, indice)):
            navegar.atualizar_paineis()
            self._conferir_documento()

    def atualizar(self):
        doc = self._documento()
        pares = caderno.grupos(doc) if doc else {}
        atual = caderno.par_atual(pares)
        self.posicao.setText(pares[atual].name().split(" ", 1)[1] if pares else "Nenhum caderno aberto.")
        self.voltar.setEnabled(atual - 1 in pares)
        self.seguir.setEnabled(atual + 1 in pares)
        for indice, botao in enumerate(self.botoes):
            botao.setChecked(indice == atual)
        if pares and atual < len(self.botoes):
            botao = self.botoes[atual]
            QTimer.singleShot(0, lambda: self._mostrar(botao))

    def _mostrar(self, botao):
        if not sip.isdeleted(botao):
            self.rolagem.ensureWidgetVisible(botao)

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
        if indice < len(self.botoes) and indice in pares:
            imagem = miniatura.gerar(doc, pares[indice], indice, max(pares))
            icone = QIcon(QPixmap.fromImage(imagem))
            self.icones[pares[indice].uniqueId().toString()] = icone
            self.botoes[indice].setIcon(icone)
