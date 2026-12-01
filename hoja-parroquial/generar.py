#!/usr/bin/env python3
"""Generar la hoja parroquial en PDF a partir de datos.json."""

import argparse
import base64
import json
import mimetypes
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from weasyprint import HTML

from actualizar_referencias import actualizar_datos
from hoja import ROOT, cargar_datos, renderizar

HISTORICO = ROOT / "historico"


def convertir_a_odg(pdf):
    ejecutable = shutil.which("soffice")
    if not ejecutable:
        raise RuntimeError("Para generar ODG instala LibreOffice Draw y su importador de PDF (soffice).")
    with tempfile.TemporaryDirectory(prefix="hoja-odg-") as temporal:
        carpeta = Path(temporal)
        archivo_pdf = carpeta / "hoja.pdf"
        archivo_pdf.write_bytes(pdf)
        perfil = (carpeta / "perfil").as_uri()
        try:
            resultado = subprocess.run(
                [ejecutable, f"-env:UserInstallation={perfil}", "--headless",
                 "--convert-to", "odg:draw8", "--outdir", str(carpeta), str(archivo_pdf)],
                capture_output=True, text=True, timeout=180, check=True,
            )
        except subprocess.CalledProcessError as error:
            raise RuntimeError(f"LibreOffice no pudo generar el ODG: {error.stderr or error.stdout}") from error
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("La generación del ODG agotó el tiempo de espera.") from error
        archivo_odg = carpeta / "hoja.odg"
        if not archivo_odg.is_file():
            raise RuntimeError(f"LibreOffice no produjo el ODG: {resultado.stderr or resultado.stdout}")
        contenido = archivo_odg.read_bytes()
        with zipfile.ZipFile(archivo_odg) as archivo:
            if archivo.read("mimetype") != b"application/vnd.oasis.opendocument.graphics":
                raise ValueError("LibreOffice no generó un documento ODG válido.")
            raiz = ElementTree.fromstring(archivo.read("content.xml"))
        ns = {
            "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
            "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
        }
        if len(raiz.findall(".//draw:page", ns)) != 2 or not raiz.findall(".//draw:text-box//text:p", ns):
            raise ValueError("El ODG no contiene dos páginas con texto editable.")
        return contenido


def html_autonomo(html):
    """Conservar los recursos locales dentro del HTML de cada fecha."""
    cache = {}

    def incluir(ruta):
        if ruta not in cache:
            nombre = ruta.removeprefix("assets/")
            if not ruta.startswith("assets/") or Path(nombre).name != nombre:
                raise ValueError(f"Ruta de recurso no admitida en el histórico: {ruta}")
            archivo = ROOT / ruta
            tipo, _ = mimetypes.guess_type(archivo.name)
            if tipo not in ("image/png", "image/jpeg", "image/webp", "image/svg+xml"):
                raise ValueError(f"Tipo de recurso no admitido en el histórico: {ruta}")
            contenido = base64.b64encode(archivo.read_bytes()).decode("ascii")
            cache[ruta] = f"data:{tipo};base64,{contenido}"
        return cache[ruta]

    html = re.sub(
        r'(?P<prefix>\bsrc\s*=\s*")(?P<ruta>assets/[^"]+)(?P<suffix>")',
        lambda match: match["prefix"] + incluir(match["ruta"]) + match["suffix"],
        html,
    )
    return re.sub(
        r'(?P<prefix>url\(["\']?)(?P<ruta>assets/[^)"\']+)(?P<suffix>["\']?\))',
        lambda match: match["prefix"] + incluir(match["ruta"]) + match["suffix"],
        html,
    )


def escribir_atomico(ruta, contenido):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    permisos = stat.S_IMODE(ruta.stat().st_mode) if ruta.exists() else 0o644
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(dir=ruta.parent, delete=False) as archivo:
            temporal = Path(archivo.name)
            os.fchmod(archivo.fileno(), permisos)
            archivo.write(contenido)
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()


def validar_paginas(documento):
    if len(documento.pages) != 2:
        raise ValueError(f"Se esperaban dos páginas A4; se generaron {len(documento.pages)}.")
    for pagina in documento.pages:
        def comprobar(caja):
            elemento = getattr(caja, "element", None)
            clases = elemento.get("class", "").split() if elemento is not None else []
            if (("interior__columna" in clases or "interior__tira" in clases)
                    and getattr(caja, "children", None)
                    and caja.position_y + caja.height > pagina.height - 15):
                raise ValueError("El contenido del interior no cabe en la hoja; reduce el texto antes de imprimir.")
            for hija in getattr(caja, "children", ()):
                comprobar(hija)
        comprobar(pagina._page_box)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datos", type=Path, default=ROOT / "datos.json")
    parser.add_argument("--salida", type=Path, default=ROOT / "Hoja_Dominical.pdf")
    parser.add_argument("--odg", action="store_true", help="Generar también un ODG editable con LibreOffice Draw.")
    args = parser.parse_args()
    if "DATOS_FORMULARIO" in os.environ:
        parser.error("El formulario antiguo no es compatible con esta plantilla; usa --datos.")
    datos = json.loads(args.datos.read_text(encoding="utf-8"))
    datos = actualizar_datos(datos, datos["url_lecturas"])
    fecha = cargar_datos(args.datos, datos)["fecha"]
    carpeta = HISTORICO / fecha
    if (carpeta / "hoja.odg").exists() and not args.odg:
        parser.error("Ya existe un ODG para esta fecha. Usa --odg para actualizarlo junto al HTML y al PDF.")
    html = renderizar(args.datos, datos=datos)
    html_historico = html_autonomo(html).encode("utf-8")
    documento = HTML(string=html, base_url=str(ROOT)).render()
    validar_paginas(documento)
    pdf = documento.write_pdf()
    odg = convertir_a_odg(pdf) if args.odg else None
    escribir_atomico(carpeta / "hoja.html", html_historico)
    escribir_atomico(carpeta / "hoja.pdf", pdf)
    if odg is not None:
        escribir_atomico(carpeta / "hoja.odg", odg)
    escribir_atomico(args.salida, pdf)
    escribir_atomico(args.datos, (json.dumps(datos, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(f"PDF generado: {args.salida}")
    print(f"Histórico actualizado: {carpeta / 'hoja.html'} y {carpeta / 'hoja.pdf'}")
    if odg is not None:
        print(f"ODG editable generado: {carpeta / 'hoja.odg'}")


if __name__ == "__main__":
    main()
