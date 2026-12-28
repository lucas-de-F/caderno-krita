"""Ajustes na tela de boas-vindas (nos widgets do Krita, fora da API).

Botão "Novo caderno" e recentes separados: cadernos (com a capa) em cima, avulsos embaixo,
cada grupo com o seu título.
"""
import os

from krita import Krita
from PyQt5 import sip
from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QIcon, QPixmap, QStandardItem
from PyQt5.QtWidgets import QFrame, QLabel, QListView, QToolButton, QVBoxLayout, QWidget

from . import capas, regras

NOME = "cadernoNovoLink"
DIVISORIA = Qt.UserRole + 700   # marca o item que é só a linha
ICONE = Qt.UserRole + 701       # capa que pusemos no item, para repor se o Krita trocar

# A busca do Qt por nome não encontra o botão nesta tela; guardamos a referência.
_botoes = []


def garantir_botao(janela_qt, ao_clicar):
    _botoes[:] = [b for b in _botoes if not sip.isdeleted(b)]
    if any(b.window() == janela_qt for b in _botoes):
        return
    abrir = janela_qt.findChild(QToolButton, "openFileLink")
    if abrir is None:
        return
    layout = abrir.parentWidget().layout()
    linha = _linha_de(layout, abrir)
    if linha < 0 or not hasattr(layout, "insertWidget"):
        return
    # o pai vem no construtor: sem ele o Python destrói o botão ao sair da função
    botao = QToolButton(abrir.parentWidget())
    botao.setObjectName(NOME)
    botao.setText("Novo caderno")
    botao.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
    botao.setAutoRaise(True)
    botao.setIcon(Krita.instance().icon("document-new"))
    botao.setIconSize(abrir.iconSize())
    botao.setStyleSheet(abrir.styleSheet())
    botao.setFont(abrir.font())
    botao.setCursor(Qt.PointingHandCursor)
    botao.clicked.connect(lambda _=False: ao_clicar())
    layout.insertWidget(linha + 1, botao, 0, Qt.AlignLeft)
    botao.show()
    _botoes.append(botao)


def _linha_de(layout, widget):
    """Posição, no layout principal, do item que contém o widget (direto ou aninhado)."""
    for i in range(layout.count() if layout else 0):
        item = layout.itemAt(i)
        if item.widget() is widget or (item.layout() and _linha_de(item.layout(), widget) >= 0):
            return i
    return -1


def organizar_recentes(janela_qt):
    """Reordena a própria lista do Krita, então abrir e remover continuam sendo dele."""
    lista = janela_qt.findChild(QListView, "recentDocumentsListView")
    if lista is None or not lista.isVisible():
        return
    modelo = lista.model()
    if modelo is None or not hasattr(modelo, "takeRow"):
        return
    linhas = [i for i in range(modelo.rowCount()) if not modelo.item(i).data(DIVISORIA)]
    caminhos = [modelo.item(i).toolTip() for i in linhas]
    cadernos = [capas.eh_arquivo_de_caderno(c) for c in caminhos]
    ordem, divisoria = regras.agrupar_recentes(cadernos)
    desejado = [caminhos[i] for i in ordem]
    if divisoria is not None:
        desejado.insert(divisoria, None)
    atual = [None if modelo.item(i).data(DIVISORIA) else modelo.item(i).toolTip()
             for i in range(modelo.rowCount())]
    if atual != desejado:
        _reordenar(modelo, ordem, divisoria)
    titulo = janela_qt.findChild(QLabel, "recentDocumentsLabel")
    if titulo:
        texto = "Cadernos recentes" if any(cadernos) else "Imagens recentes"
        if titulo.text() != texto:
            titulo.setText(texto)
    for i in range(modelo.rowCount()):
        item = modelo.item(i)
        if item.data(DIVISORIA):
            _ajustar_linha(lista, modelo, item, titulo)
        elif capas.eh_arquivo_de_caderno(item.toolTip()):
            _por_capa(item)


def _reordenar(modelo, ordem, divisoria):
    for i in reversed(range(modelo.rowCount())):
        if modelo.item(i).data(DIVISORIA):
            modelo.removeRow(i)
    retiradas = [modelo.takeRow(0) for _ in range(modelo.rowCount())]
    for posicao in ordem:
        modelo.appendRow(retiradas[posicao])
    if divisoria is not None:
        linha = QStandardItem()
        linha.setData(True, DIVISORIA)
        linha.setFlags(Qt.NoItemFlags)
        modelo.insertRow(divisoria, linha)


def _divisoria(titulo):
    """A linha e, abaixo dela, o título dos avulsos, com a mesma aparência do título do Krita."""
    caixa = QWidget()
    layout = QVBoxLayout(caixa)
    layout.setContentsMargins(0, 6, 0, 4)
    traco = QFrame()
    traco.setFrameShape(QFrame.HLine)
    traco.setFrameShadow(QFrame.Plain)
    layout.addWidget(traco)
    if titulo:
        rotulo = QLabel("Imagens recentes")
        rotulo.setFont(titulo.font())
        rotulo.setStyleSheet(titulo.styleSheet())
        layout.addWidget(rotulo)
    return caixa


def _ajustar_linha(lista, modelo, item, titulo):
    indice = modelo.indexFromItem(item)
    caixa = lista.indexWidget(indice)
    novo = caixa is None
    if novo:
        caixa = _divisoria(titulo)
        lista.setIndexWidget(indice, caixa)
    # da largura da lista, a divisória ocupa uma fileira sozinha
    tamanho = QSize(lista.viewport().width() - 2 * lista.spacing() - 2, caixa.sizeHint().height())
    refazer = novo or item.sizeHint() != tamanho
    if lista.uniformItemSizes():
        lista.setUniformItemSizes(False)  # senão a linha fica do tamanho de uma miniatura
        refazer = True
    if refazer:
        item.setSizeHint(tamanho)
    if refazer:
        lista.doItemsLayout()  # o Qt não reposiciona os itens só porque um mudou de tamanho


def _por_capa(item):
    caminho = item.toolTip()
    arquivo = capas.arquivo_da_capa(caminho)
    versao = "%s %s" % tuple(os.path.getmtime(a) if os.path.exists(a) else 0
                             for a in (arquivo, caminho))
    posta = item.data(ICONE)
    if posta and posta[0] == versao and posta[1] == str(item.icon().cacheKey()):
        return
    icone = QIcon(QPixmap.fromImage(capas.ler(caminho)))
    item.setIcon(icone)
    item.setData([versao, str(item.icon().cacheKey())], ICONE)
