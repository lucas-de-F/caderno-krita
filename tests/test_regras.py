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


class Recentes(unittest.TestCase):
    def test_cadernos_em_cima_sem_perder_a_ordem(self):
        self.assertEqual(regras.agrupar_recentes([False, True, False, True]), ([1, 3, 0, 2], 2))

    def test_sem_linha_quando_so_ha_um_grupo(self):
        self.assertEqual(regras.agrupar_recentes([True, True]), ([0, 1], None))
        self.assertEqual(regras.agrupar_recentes([False]), ([0], None))
        self.assertEqual(regras.agrupar_recentes([]), ([], None))


class InserirEApagar(unittest.TestCase):
    def test_insere_so_no_miolo(self):
        self.assertFalse(regras.pode_inserir(8, 0))
        self.assertTrue(regras.pode_inserir(8, 1))
        self.assertTrue(regras.pode_inserir(8, 8))
        self.assertFalse(regras.pode_inserir(8, 9))
        self.assertFalse(regras.pode_inserir(regras.FOLHAS_MAX, 1))

    def test_apaga_duas_duplas_do_miolo(self):
        self.assertEqual(regras.pares_a_apagar(8, 3), [3, 4])
        self.assertEqual(regras.pares_a_apagar(8, 8), [7, 8])

    def test_nao_apaga_capa_nem_o_minimo(self):
        for indice in (0, 1, 9, 10):
            self.assertEqual(regras.pares_a_apagar(8, indice), [], indice)
        self.assertEqual(regras.pares_a_apagar(2, 2), [])


class SalvoNaCapa(unittest.TestCase):
    XML = '<DOC xmlns="http://www.calligra.org/DTD/krita"><layer name="par-00 Capa" visible="%s"/></DOC>'

    def test_capa_aberta_ao_salvar(self):
        self.assertTrue(regras.salvo_na_capa(self.XML % "1"))

    def test_outra_pagina_aberta(self):
        self.assertFalse(regras.salvo_na_capa(self.XML % "0"))


if __name__ == "__main__":
    unittest.main()
