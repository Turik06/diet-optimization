"""Запуск из директории проекта: python3 -m diet.web"""

import argparse
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import Infeasible, Limit, Problem, Product, solve
from .examples import cereals, feed, protein, store_lunch
from .geometry import diagram

STATIC = Path(__file__).with_name("static")
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/style.css": ("style.css", "text/css"),
         "/graph.js": ("graph.js", "text/javascript"),
         "/foods.json": ("foods.json", "application/json")}


def calculate(data):
    products = tuple(Product(**p) for p in data["products"])
    limits = {name: Limit(**value) for name, value in data["limits"].items()}
    problem = Problem(products, limits)
    result = solve(problem)
    return {"objective": float(result.objective),
            "diagram": diagram(problem, result, data.get("axes")),
            "amounts": {k: float(v) for k, v in result.amounts.items()},
            "totals": {k: float(v) for k, v in result.totals.items()}}


class Handler(BaseHTTPRequestHandler):
    def send(self, body, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def json(self, data, status=200):
        self.send(json.dumps(data, ensure_ascii=False).encode(), "application/json", status)

    def do_GET(self):
        if self.path == "/examples":
            cases = {"protein": protein(2), "feed": feed(), "cereals": cereals(), "store": store_lunch()}
            self.json({key: asdict(problem) for key, problem in cases.items()})
        elif self.path == "/store.csv":
            self.send((Path(__file__).with_name("data") / "store.csv").read_bytes(), "text/csv")
        elif self.path in FILES:
            name, mime = FILES[self.path]
            self.send((STATIC / name).read_bytes(), mime)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/solve":
            return self.send_error(404)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 2_000_000:
                raise ValueError("Проверьте размер данных")
            self.json(calculate(json.loads(self.rfile.read(length))))
        except Infeasible:
            self.json({"error": "При этих ограничениях решения нет."}, 422)
        except ValueError as error:
            self.json({"error": str(error)}, 400)
        except (KeyError, TypeError, AttributeError, OverflowError):
            self.json({"error": "Проверьте формат задачи."}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    server = ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), Handler)
    print(f"http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()
