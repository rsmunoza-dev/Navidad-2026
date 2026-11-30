#!/usr/bin/env python3
"""Generar la hoja parroquial en PDF a partir de datos.json."""

import argparse
import json
import os
from pathlib import Path

from weasyprint import HTML

from actualizar_referencias import actualizar_datos
from hoja import ROOT, renderizar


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
    args = parser.parse_args()
    if "DATOS_FORMULARIO" in os.environ:
        parser.error("El formulario antiguo no es compatible con esta plantilla; usa --datos.")
    datos = json.loads(args.datos.read_text(encoding="utf-8"))
    datos = actualizar_datos(datos, datos["url_lecturas"])
    html = renderizar(args.datos, datos=datos)
    documento = HTML(string=html, base_url=str(ROOT)).render()
    validar_paginas(documento)
    documento.write_pdf(args.salida)
    args.datos.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PDF generado: {args.salida}")


if __name__ == "__main__":
    main()
