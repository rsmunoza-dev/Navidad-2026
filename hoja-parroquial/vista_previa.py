#!/usr/bin/env python3
"""Servir localmente la misma plantilla y datos usados para el PDF."""

import argparse
import re
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from hoja import ROOT, renderizar


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path in ("/", "/plantilla.html"):
            try:
                body = renderizar(vista_previa=True).encode("utf-8")
            except Exception:
                self.send_error(500, "No se pudo renderizar; consulta el registro del servidor")
                raise
            content_type = "text/html; charset=utf-8"
        elif path == "/Hoja_Dominical.pdf":
            try:
                body = (ROOT / "Hoja_Dominical.pdf").read_bytes()
            except FileNotFoundError:
                self.send_error(404, "Genera primero el PDF")
                return
            content_type = "application/pdf"
        elif match := re.fullmatch(r"/historico/(\d{4}-\d{2}-\d{2})/(hoja\.html|hoja\.pdf|hoja\.odg)", path):
            try:
                fecha = date.fromisoformat(match[1])
                if fecha.isoformat() != match[1]:
                    raise ValueError("Fecha no válida")
                body = (ROOT / "historico" / match[1] / match[2]).read_bytes()
            except (ValueError, FileNotFoundError):
                self.send_error(404)
                return
            content_type = {
                "hoja.pdf": "application/pdf",
                "hoja.html": "text/html; charset=utf-8",
                "hoja.odg": "application/vnd.oasis.opendocument.graphics",
            }[match[2]]
        elif path.startswith("/assets/") and Path(path).name == path.removeprefix("/assets/"):
            image = ROOT / path.lstrip("/")
            if image.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
                self.send_error(404)
                return
            try:
                body = image.read_bytes()
            except FileNotFoundError:
                self.send_error(404)
                return
            content_type = {
                ".png": "image/png", ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg", ".webp": "image/webp",
            }[image.suffix.lower()]
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Vista previa disponible en http://{args.host}:{args.port}/plantilla.html", flush=True)
    server.serve_forever()
