"""Botão "Novo caderno" na tela de boas-vindas (ajuste no widget do Krita, fora da API)."""
from krita import Krita
from PyQt5 import sip
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QToolButton

NOME = "cadernoNovoLink"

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
