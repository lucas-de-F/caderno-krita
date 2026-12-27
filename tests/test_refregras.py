import base64
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "plugin", "kritacaderno"))

import refregras  # noqa: E402


class Chaves(unittest.TestCase):
    def test_prefixo_usa_o_id_sem_chaves_e_nao_mistura_duplas(self):
        self.assertEqual(refregras.prefixo_da_dupla("{ab-1}"), "caderno/ref/ab-1/")
        self.assertFalse(refregras.prefixo_da_dupla("{ab-10}").startswith(
            refregras.prefixo_da_dupla("{ab-1}")))


class Reduzir(unittest.TestCase):
    def test_so_reduz(self):
        self.assertEqual(refregras.reduzir(800, 600), (800, 600))
        self.assertEqual(refregras.reduzir(4096, 2048), (2048, 1024))
        self.assertEqual(refregras.reduzir(100000, 1), (2048, 1))


class Enderecos(unittest.TestCase):
    def test_img_do_html_vem_antes_do_link(self):
        achados = refregras.enderecos('<a href="x"><img alt="a" src="https://s/i.png?a=1&amp;b=2"></a>',
                                      ["https://s/pagina"], "https://s/pagina")
        self.assertEqual(achados, ["https://s/i.png?a=1&b=2", "https://s/pagina"])

    def test_recusa_outros_esquemas(self):
        self.assertEqual(refregras.enderecos("", ["file:///c:/x", "ftp://s/a"], "texto"), [])

    def test_data_url(self):
        url = "data:image/png;base64," + base64.b64encode(b"abc").decode()
        self.assertEqual(refregras.dados_de_data_url(url), b"abc")
        self.assertIsNone(refregras.dados_de_data_url("data:image/png;base64,@@@"))
        self.assertIsNone(refregras.dados_de_data_url("data:image/svg+xml,<svg/>"))


if __name__ == "__main__":
    unittest.main()
