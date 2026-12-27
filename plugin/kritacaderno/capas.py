"""Capas dos cadernos para a tela inicial.

A prévia que o Krita faz de um .kra é a dupla que estava aberta ao salvar. Guardamos
à parte uma imagem só da capa, sem mexer no arquivo do caderno.
"""
import hashlib
import os
import zipfile

from PyQt5.QtCore import QStandardPaths, Qt
from PyQt5.QtGui import QColor, QImage, QPainter

from . import caderno, miniatura

PASTA = os.path.join(os.environ.get("APPDATA") or
                     QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation),
                     "krita", "caderno-capas")
ALTURA = 400
_SO_NA_NUVEM = 0x1000 | 0x400000  # ler um arquivo assim faria o OneDrive baixá-lo

_tipos = {}  # caminho -> (data de alteração, é caderno)


def eh_arquivo_de_caderno(caminho):
    try:
        dados = os.stat(caminho)
        if getattr(dados, "st_file_attributes", 0) & _SO_NA_NUVEM:
            return os.path.exists(arquivo_da_capa(caminho))
        visto = _tipos.get(caminho)
        if not visto or visto[0] != dados.st_mtime:
            with zipfile.ZipFile(caminho) as pacote:
                achou = any(n.endswith("annotations/" + caderno.ANOTACAO) for n in pacote.namelist())
            visto = _tipos[caminho] = (dados.st_mtime, achou)
        return visto[1]
    except (OSError, zipfile.BadZipFile):
        return False


def arquivo_da_capa(caminho):
    chave = os.path.normcase(os.path.abspath(caminho)).encode("utf-8")
    return os.path.join(PASTA, hashlib.sha1(chave).hexdigest() + ".png")


def gravar(doc):
    pares = caderno.grupos(doc)
    if not doc.fileName() or 0 not in pares:
        return
    os.makedirs(PASTA, exist_ok=True)
    miniatura.gerar(doc, pares[0], 0, max(pares), ALTURA).save(arquivo_da_capa(doc.fileName()), "PNG")


def garantir(doc):
    """Cadernos salvos antes de haver capa a ganham ao serem abertos."""
    if doc.fileName() and not os.path.exists(arquivo_da_capa(doc.fileName())):
        gravar(doc)


def ler(caminho):
    """A capa guardada; uma página em branco enquanto o caderno não foi aberto."""
    imagem = QImage(arquivo_da_capa(caminho))
    if imagem.isNull():
        imagem = QImage(round(ALTURA * 0.707), ALTURA, QImage.Format_ARGB32)
        imagem.fill(QColor(Qt.white))
        pintor = QPainter(imagem)
        pintor.setPen(QColor(30, 30, 30))
        pintor.drawRect(0, 0, imagem.width() - 1, imagem.height() - 1)
        pintor.end()
    return imagem
