"""Regras do caderno. Python puro: não depende do Krita nem do Qt."""
from collections import namedtuple
from xml.etree import ElementTree

TAMANHOS_MM = {
    "A4": (210, 297),
    "A5": (148, 210),
    "B5 (mangá/doujin)": (182, 257),
}
DPI_PADRAO = 200
DPIS = (200, 300)
FOLHAS_MAX = 100
FOLHAS_POR_VEZ = 2  # 4 páginas: mantém o caderno múltiplo de 4

# Tipos de lado, além dos números de página
CAPA = "capa"
CONTRACAPA = "contracapa"
BLOQUEADO = "bloqueado"  # parte de dentro da capa ou da contracapa
FORA = "fora"            # caderno fechado: não há página deste lado

Par = namedtuple("Par", "indice rotulo esquerda direita")


def agrupar_recentes(eh_caderno):
    """Nova ordem dos recentes: cadernos antes, avulsos depois, cada grupo na ordem que tinha.

    Devolve as posições antigas e onde entra a linha divisória (None se há um grupo só).
    """
    cadernos = [i for i, e in enumerate(eh_caderno) if e]
    avulsos = [i for i, e in enumerate(eh_caderno) if not e]
    divisoria = len(cadernos) if cadernos and avulsos else None
    return cadernos + avulsos, divisoria


def validar_folhas(folhas):
    """Folhas em número par, para dobrar como caderno (páginas múltiplas de 4)."""
    if not isinstance(folhas, int) or folhas < 2 or folhas % 2:
        raise ValueError("A quantidade de folhas precisa ser um número par, a partir de 2.")


def montar_pares(folhas):
    """Lista o que aparece em cada abertura do caderno, na ordem de leitura."""
    validar_folhas(folhas)
    paginas = folhas * 2
    lados = [(FORA, CAPA), (BLOQUEADO, 1)]
    lados += [(p, p + 1) for p in range(2, paginas, 2)]
    lados += [(paginas, BLOQUEADO), (CONTRACAPA, FORA)]
    return [Par(i, _rotulo(e, d), e, d) for i, (e, d) in enumerate(lados)]


def _rotulo(esquerda, direita):
    if direita == CAPA:
        return "Capa"
    if esquerda == CONTRACAPA:
        return "Contracapa"
    if esquerda == BLOQUEADO:
        return "Verso da capa | pág. %d" % direita
    if direita == BLOQUEADO:
        return "pág. %d | Verso da contracapa" % esquerda
    return "págs. %d | %d" % (esquerda, direita)


def pagina_em_pixels(largura_mm, altura_mm, dpi):
    if largura_mm <= 0 or altura_mm <= 0 or dpi <= 0:
        raise ValueError("Tamanho e resolução precisam ser positivos.")
    return (round(largura_mm / 25.4 * dpi), round(altura_mm / 25.4 * dpi))


def nome_grupo(par):
    return "par-%02d %s" % (par.indice, par.rotulo)


def salvo_na_capa(maindoc):
    """Se o .kra foi salvo com a capa aberta; aí a imagem final dentro dele a mostra."""
    return any(indice_do_nome(no.get("name", "")) == 0 and no.get("visible") == "1"
               for no in ElementTree.fromstring(maindoc).iter())


def indice_do_nome(nome):
    """Índice do par a partir do nome do grupo; None se não for um par."""
    partes = nome.split(" ", 1)[0].split("-")
    if len(partes) == 2 and partes[0] == "par" and partes[1].isdigit():
        return int(partes[1])
    return None


def pode_inserir(folhas, depois):
    """Só dentro do miolo: a capa e a contracapa continuam coladas à primeira e à última página."""
    return 1 <= depois <= folhas and folhas + FOLHAS_POR_VEZ <= FOLHAS_MAX


def pares_a_apagar(folhas, indice):
    """Os dois pares do miolo que saem ao apagar este; lista vazia se não for permitido."""
    ultimo = folhas  # o miolo vai do par 2 ao par `folhas`
    if not 2 <= indice <= ultimo or folhas - FOLHAS_POR_VEZ < 2:
        return []
    return [indice, indice + 1] if indice < ultimo else [indice - 1, indice]
