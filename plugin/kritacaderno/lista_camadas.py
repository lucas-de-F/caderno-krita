"""Faz o painel de camadas do Krita mostrar só o par atual.

A API Python não oferece isso: o ajuste é feito no widget do próprio Krita,
e pode precisar de revisão ao atualizar a versão.
"""
from PyQt5.QtCore import QModelIndex, Qt
from PyQt5.QtWidgets import QDockWidget, QTreeView

from . import caderno


def arvore(janela_qt):
    caixa = janela_qt.findChild(QDockWidget, "KisLayerBox")
    return caixa.findChild(QTreeView, "listLayers") if caixa else None


def sincronizar(janela_qt, doc):
    lista = arvore(janela_qt)
    if lista is None or lista.model() is None:
        return
    raiz = QModelIndex()
    if caderno.eh_caderno(doc):
        pares = caderno.grupos(doc)
        if pares:
            raiz = _linha(lista.model(), pares[caderno.par_atual(pares)].name())
    if lista.rootIndex() != raiz:
        lista.setRootIndex(raiz)
        if raiz.isValid():
            lista.expandAll()


def _linha(modelo, nome):
    for linha in range(modelo.rowCount()):
        indice = modelo.index(linha, 0)
        if indice.data(Qt.DisplayRole) == nome:
            return indice
    return QModelIndex()
