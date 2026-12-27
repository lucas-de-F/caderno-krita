import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "plugin", "kritacaderno"))

import regras  # noqa: E402


class MontarPares(unittest.TestCase):
    def test_recusa_quantidade_invalida(self):
        for folhas in (0, 1, 17, -2, 2.0):
            with self.assertRaises(ValueError, msg=folhas):
                regras.montar_pares(folhas)

    def test_duas_folhas(self):
        lados = [(p.esquerda, p.direita) for p in regras.montar_pares(2)]
        self.assertEqual(lados, [
            (regras.FORA, regras.CAPA),
            (regras.BLOQUEADO, 1),
            (2, 3),
            (4, regras.BLOQUEADO),
            (regras.CONTRACAPA, regras.FORA),
        ])

    def test_dezesseis_folhas(self):
        pares = regras.montar_pares(16)
        self.assertEqual(len(pares), 19)
        paginas = [lado for p in pares for lado in (p.esquerda, p.direita) if isinstance(lado, int)]
        self.assertEqual(paginas, list(range(1, 33)))


class Medidas(unittest.TestCase):
    def test_a4_em_200_dpi(self):
        self.assertEqual(regras.pagina_em_pixels(210, 297, 200), (1654, 2339))

    def test_recusa_tamanho_zero(self):
        with self.assertRaises(ValueError):
            regras.pagina_em_pixels(0, 297, 200)


class Nomes(unittest.TestCase):
    def test_ida_e_volta(self):
        for par in regras.montar_pares(4):
            self.assertEqual(regras.indice_do_nome(regras.nome_grupo(par)), par.indice)

    def test_ignora_outras_camadas(self):
        for nome in ("papel", "sombra", "par-x", "Camada 1"):
            self.assertIsNone(regras.indice_do_nome(nome))


if __name__ == "__main__":
    unittest.main()
