"""Catálogo sintético, somente para uso local."""
import csv
import json
import re
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
FIELDS = ("id", "nome", "categoria", "municipio", "modalidade", "origem")
CATEGORIES = {"alimentacao": "Alimentação", "formacao": "Formação", "orientacao": "Orientação"}
MODES = {"presencial": "Presencial", "remoto": "Remoto", "hibrido": "Híbrido"}
DISCLAIMER = "Demonstração com dados fictícios. Não localiza serviços reais."

def compact(value):
    return " ".join((value or "").split())

def normal(value):
    return "".join(c for c in unicodedata.normalize("NFKD", compact(value).casefold())
                   if not unicodedata.combining(c))

def load_catalog(path):
    catalog, issues, ids, keys = [], [], set(), set()
    with path.open(encoding="utf-8-sig", newline="") as fd:
        reader = csv.DictReader(fd)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Cabeçalho divergente do contrato do CSV")
        for raw in reader:
            row = {key: compact(raw.get(key)) for key in FIELDS}
            category = CATEGORIES.get(normal(row["categoria"]))
            mode = MODES.get(normal(row["modalidade"]))
            key = tuple(normal(v) for v in (row["nome"], category, row["municipio"], mode))
            reason = None
            if None in raw or not all(row.values()) or not re.fullmatch(r"apoio-\d{2,6}", row["id"]):
                reason = "registro_invalido"
            elif not category or not mode:
                reason = "classificacao_invalida"
            elif row["id"] in ids:
                reason = "id_repetido"
            elif key in keys:
                reason = "unidade_repetida"
            if reason:
                issues.append({"linha": reader.line_num, "motivo": reason})
                continue
            row.update(categoria=category, modalidade=mode)
            ids.add(row["id"])
            keys.add(key)
            catalog.append(row)
    return sorted(catalog, key=lambda row: (normal(row["nome"]), row["id"])), issues

def search(catalog, city="", category="", query=""):
    terms = normal(query).split()
    return [
        r for r in catalog
        if (not city or normal(r["municipio"]) == normal(city))
        and (not category or normal(r["categoria"]) == normal(category))
        and all(t in normal(" ".join(r[k] for k in ("nome","municipio","categoria","modalidade")))
                for t in terms)
    ]

def create_server(port=8000, path=ROOT / "catalogo.csv"):
    rows, issues = load_catalog(path)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass  # Evita gravar consultas do usuário.

        def send(self, code, body, mime="application/json"):
            raw = (json.dumps(body, ensure_ascii=False) if mime == "application/json" else body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == "/":
                return self.send(200, (ROOT / "index.html").read_text(encoding="utf-8"), "text/html")
            if url.path == "/api/qualidade":
                return self.send(200, {"demo": True, "aprovados": len(rows), "descartados": len(issues), "problemas": issues})
            if url.path != "/api/servicos":
                return self.send(404, {"erro": "rota_inexistente"})
            try:
                params = parse_qs(url.query, keep_blank_values=True, max_num_fields=3)
                if any(key not in {"municipio","categoria","q"} or len(vals) != 1 or len(vals[0]) > 100
                       for key, vals in params.items()):
                    raise ValueError
            except ValueError:
                return self.send(400, {"erro": "filtros_invalidos"})
            results = search(rows, params.get("municipio", [""])[0], params.get("categoria", [""])[0], params.get("q", [""])[0])
            return self.send(200, {"demo": True, "aviso": DISCLAIMER, "total": len(results), "resultados": results})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)

if __name__ == "__main__":
    with create_server() as server:
        print("Mapa de Apoio: http://127.0.0.1:8000")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
