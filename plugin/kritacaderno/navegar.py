"""Troca de par, usada pelos painéis e pelos atalhos."""
from krita import Krita

from . import caderno, transicao


def ir(destino):
    doc = Krita.instance().activeDocument()
    if not caderno.eh_caderno(doc):
        return
    pares = caderno.grupos(doc)
    origem = caderno.par_atual(pares)
    if destino == origem or destino not in pares:
        return
    for painel in _paineis():
        if hasattr(painel, "antes_de_sair"):
            painel.antes_de_sair(doc)

    def trocar():
        caderno.ir_para(doc, destino)
        atualizar_paineis()

    if abs(destino - origem) == 1:
        transicao.virar(Krita.instance().activeWindow().qwindow(), destino > origem, trocar)
    else:
        trocar()


def virar(passo):
    doc = Krita.instance().activeDocument()
    if caderno.eh_caderno(doc):
        ir(caderno.par_atual(caderno.grupos(doc)) + passo)


def atualizar_paineis():
    for painel in _paineis():
        painel.atualizar()


def _paineis():
    return [p for p in Krita.instance().dockers() if getattr(p, "do_caderno", False)]
