"""Regras das referências. Python puro: não depende do Krita nem do Qt."""
import base64
import binascii
import html
import re

PREFIXO = "caderno/ref/"
LADO_MAX = 2048
BYTES_MAX = 20 * 1024 * 1024  # limite de um download ou data URL


def prefixo_da_dupla(uid):
    return "%s%s/" % (PREFIXO, uid.strip("{}"))


def reduzir(largura, altura, maximo=LADO_MAX):
    """Medidas que cabem em `maximo` no maior lado, sem ampliar."""
    maior = max(largura, altura)
    if maior <= maximo:
        return largura, altura
    return max(1, round(largura * maximo / maior)), max(1, round(altura * maximo / maior))


def enderecos(html_colado, urls, texto):
    """Endereços candidatos a imagem, do mais provável ao menos.

    O <img> do HTML vem primeiro: numa imagem com link, a URL arrastada é a da página.
    """
    candidatos = [html.unescape(src) for src in
                  re.findall(r"""<img\b[^>]*?\ssrc\s*=\s*["']([^"']+)["']""", html_colado or "", re.I)]
    candidatos += list(urls)
    candidatos.append((texto or "").strip())
    validos = []
    for endereco in candidatos:
        if endereco.lower().startswith(("http://", "https://", "data:image/")) and endereco not in validos:
            validos.append(endereco)
    return validos


def dados_de_data_url(endereco):
    """Bytes de um data:image/...;base64,...; None se não der para ler."""
    cabecalho, _, corpo = endereco.partition(",")
    if not cabecalho.lower().endswith(";base64") or len(corpo) > BYTES_MAX * 4 // 3 + 4:
        return None
    try:
        return base64.b64decode(corpo, validate=True)
    except (binascii.Error, ValueError):
        return None
