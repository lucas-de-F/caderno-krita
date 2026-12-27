"""Transforma o que foi colado ou arrastado em imagens, baixando se vier só o link."""
from PyQt5.QtCore import QUrl
from PyQt5.QtGui import QImage
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest

from . import refregras

_rede = None


def aceita(mime):
    return mime.hasImage() or mime.hasUrls() or mime.hasHtml() or mime.hasText()


def receber(mime, entregar, falhar):
    """Chama `entregar(imagem)` para cada imagem; `falhar(motivo)` se não houver nenhuma."""
    locais = [u.toLocalFile() for u in mime.urls() if u.isLocalFile()]
    if locais:
        imagens = [i for i in map(QImage, locais) if not i.isNull()]
        for imagem in imagens:
            entregar(imagem)
        if not imagens:
            falhar("O arquivo não é uma imagem que o Krita saiba ler.")
        return
    if mime.hasImage():
        imagem = QImage(mime.imageData())
        if not imagem.isNull():
            entregar(imagem)
            return
    _tentar(refregras.enderecos(mime.html() if mime.hasHtml() else "",
                                [bytes(u.toEncoded()).decode("ascii") for u in mime.urls()],
                                mime.text()),
            entregar, falhar)


def _tentar(candidatos, entregar, falhar):
    if not candidatos:
        falhar("Nenhuma imagem encontrada no que foi colado ou arrastado.")
        return
    endereco, resto = candidatos[0], candidatos[1:]

    def conferir(dados):
        imagem = QImage.fromData(dados) if dados else QImage()
        if imagem.isNull():
            _tentar(resto, entregar, falhar)
        else:
            entregar(imagem)

    if endereco.lower().startswith("data:"):
        conferir(refregras.dados_de_data_url(endereco))
    else:
        _baixar(endereco, conferir)


def _baixar(endereco, ao_terminar):
    global _rede
    _rede = _rede or QNetworkAccessManager()
    pedido = QNetworkRequest(QUrl(endereco))
    pedido.setAttribute(QNetworkRequest.RedirectPolicyAttribute,
                        QNetworkRequest.NoLessSafeRedirectPolicy)
    pedido.setTransferTimeout(20000)
    resposta = _rede.get(pedido)

    def limitar(recebido, total):
        if max(recebido, total) > refregras.BYTES_MAX:
            resposta.abort()

    def terminar():
        ok = resposta.error() == resposta.NoError
        ao_terminar(bytes(resposta.readAll()) if ok else None)
        resposta.deleteLater()

    resposta.downloadProgress.connect(limitar)
    resposta.finished.connect(terminar)
