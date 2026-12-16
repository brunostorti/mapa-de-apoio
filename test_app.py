import io
import json
import threading
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from app import ROOT, create_server, load_catalog

class Pipeline(unittest.TestCase):
    def test_counts(self):
        rows, issues = load_catalog(ROOT / "catalogo.csv")
        self.assertEqual((len(rows), len(issues)), (5, 3))

    def test_reasons(self):
        _, issues = load_catalog(ROOT / "catalogo.csv")
        self.assertEqual([i["motivo"] for i in issues],
                         ["unidade_repetida", "id_repetido", "registro_invalido"])

    def test_bad_header(self):
        source = Mock()
        source.open.return_value = io.StringIO("coluna_errada\nvalor\n")
        with self.assertRaises(ValueError):
            load_catalog(source)

class HTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(0)
        cls.worker = threading.Thread(target=cls.server.serve_forever)
        cls.worker.start()
        cls.base = "http://127.0.0.1:" + str(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def get(self, path):
        with urlopen(self.base + path, timeout=3) as res:
            return json.load(res)

    def test_home(self):
        with urlopen(self.base + "/", timeout=3) as res:
            self.assertIn("text/html", res.headers["Content-Type"])
            self.assertIn("DADOS FICTÍCIOS", res.read().decode())

    def test_search_without_accents(self):
        res = self.get("/api/servicos?" + urlencode({"municipio":"santo andre","categoria":"alimentacao","q":"aurora"}))
        self.assertTrue(res["demo"])
        self.assertEqual([x["id"] for x in res["resultados"]], ["apoio-01"])

    def test_empty_results(self):
        self.assertEqual(self.get("/api/servicos?q=impossivel")["total"], 0)

    def test_quality(self):
        res = self.get("/api/qualidade")
        self.assertEqual((res["aprovados"], res["descartados"]), (5,3))

    def test_invalid_filters(self):
        for query in ("q=x&q=y", "extra=1", "q=" + "x"*101):
            with self.subTest(query=query), self.assertRaises(HTTPError) as caught:
                self.get("/api/servicos?" + query)
            self.assertEqual(caught.exception.code, 400)

    def test_unknown_route(self):
        with self.assertRaises(HTTPError) as caught:
            self.get("/nao-existe")
        self.assertEqual(caught.exception.code, 404)

if __name__ == "__main__":
    unittest.main()
