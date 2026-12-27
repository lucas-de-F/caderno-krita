"""Onde as imagens de referência ficam guardadas. Nunca viram camadas.

As da dupla são anotações dentro do .kra, presas ao ID do grupo (o número muda ao
inserir páginas). As fixas são arquivos numa pasta do usuário, comuns a todos os cadernos.
"""
import json
import os
import time

from PyQt5.QtCore import QBuffer, QByteArray, QIODevice, QStandardPaths, Qt
from PyQt5.QtGui import QImage

from . import refregras

PASTA = os.path.join(os.environ.get("APPDATA") or
                     QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation),
                     "krita", "caderno-referencias")
FIXA = "fixa/"


def preparar(imagem):
    """PNG reduzido, pronto para guardar."""
    largura, altura = refregras.reduzir(imagem.width(), imagem.height())
    if (largura, altura) != (imagem.width(), imagem.height()):
        imagem = imagem.scaled(largura, altura, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    saida = QByteArray()
    buffer = QBuffer(saida)
    buffer.open(QIODevice.WriteOnly)
    imagem.save(buffer, "PNG")
    buffer.close()
    return bytes(saida)


def _nome():
    return "%020d" % time.time_ns()


def da_dupla(doc, uid):
    """Chaves das referências da dupla, na ordem em que foram adicionadas."""
    prefixo = refregras.prefixo_da_dupla(uid)
    return sorted(t for t in doc.annotationTypes() if t.startswith(prefixo))


def fixas():
    if not os.path.isdir(PASTA):
        return []
    return [FIXA + n for n in sorted(os.listdir(PASTA)) if n.endswith(".png")]


def adicionar_na_dupla(doc, uid, imagem):
    doc.setAnnotation(refregras.prefixo_da_dupla(uid) + _nome(), "Referência",
                      QByteArray(preparar(imagem)))
    doc.setModified(True)


def adicionar_fixa(imagem):
    os.makedirs(PASTA, exist_ok=True)
    with open(os.path.join(PASTA, _nome() + ".png"), "wb") as arquivo:
        arquivo.write(preparar(imagem))


def ler(doc, chave):
    if chave.startswith(FIXA):
        with open(os.path.join(PASTA, chave[len(FIXA):]), "rb") as arquivo:
            return QImage.fromData(arquivo.read())
    return QImage.fromData(doc.annotation(chave))


def remover(doc, chave):
    if chave.startswith(FIXA):
        os.remove(os.path.join(PASTA, chave[len(FIXA):]))
    else:
        doc.removeAnnotation(chave)
        doc.setModified(True)


def ler_posicoes():
    try:
        with open(os.path.join(PASTA, "posicoes.json"), encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except (OSError, ValueError):
        return {}


def gravar_posicoes(posicoes):
    os.makedirs(PASTA, exist_ok=True)
    with open(os.path.join(PASTA, "posicoes.json"), "w", encoding="utf-8") as arquivo:
        json.dump(posicoes, arquivo)
