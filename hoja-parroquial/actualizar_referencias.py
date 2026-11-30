#!/usr/bin/env python3
"""Actualizar las lecturas a partir de una página de Ciudad Redonda."""

import argparse
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup, NavigableString

from hoja import ROOT

TITULOS = {
    "Primera Lectura": "Primera lectura",
    "Salmo": "Salmo",
    "Segunda Lectura": "Segunda lectura",
    "Evangelio": "Evangelio",
}


def extraer_lecturas(url, fecha):
    date.fromisoformat(fecha)
    parsed = urlparse(url)
    if (parsed.scheme != "https" or parsed.netloc != "www.ciudadredonda.org"
            or not parsed.path.startswith("/events/lecturas-")
            or not parsed.path.rstrip("/").endswith("_" + fecha)
            or parsed.query or parsed.fragment):
        raise ValueError("La URL de Ciudad Redonda debe contener la fecha exacta de la misa.")
    respuesta = requests.get(url, timeout=20, allow_redirects=False)
    respuesta.raise_for_status()
    if respuesta.status_code != 200:
        raise ValueError(f"La fuente respondió con estado {respuesta.status_code}; no se siguió la redirección.")
    soup = BeautifulSoup(respuesta.content, "html.parser")
    resultados = {}
    textos = {}
    for heading in soup.find_all("h2"):
        nombre = heading.get_text(" ", strip=True)
        if nombre not in TITULOS:
            continue
        if nombre in resultados:
            raise ValueError(f"La fuente contiene más de una sección {nombre}.")
        parrafo = heading.find_next_sibling()
        referencia = parrafo.find(["b", "strong"]) if parrafo and parrafo.name == "p" else None
        if referencia is None or not referencia.get_text(" ", strip=True):
            raise ValueError(f"No se encontró la referencia de {nombre}.")
        resultados[nombre] = referencia.get_text(" ", strip=True)
        parrafos = []
        for elemento in parrafo.next_siblings:
            if getattr(elemento, "name", None) == "h2":
                break
            if getattr(elemento, "name", None) != "p":
                continue
            partes = []
            for nodo in elemento.descendants:
                if isinstance(nodo, NavigableString):
                    partes.append(str(nodo))
                elif nodo.name == "br":
                    partes.append("\n")
            lineas = [" ".join(linea.split()) for linea in "".join(partes).splitlines()]
            texto = "\n".join(linea for linea in lineas if linea)
            if texto:
                parrafos.append(texto)
        if not parrafos:
            raise ValueError(f"No se encontró el texto de {nombre}.")
        if nombre != "Salmo":
            cierre = "Palabra del Señor" if nombre == "Evangelio" else "Palabra de Dios"
            if parrafos[-1].strip().rstrip(".") != cierre:
                raise ValueError(f"Falta el cierre de {nombre}; la lectura puede estar incompleta.")
        textos[TITULOS[nombre]] = "\n\n".join(parrafos)
    if set(resultados) != set(TITULOS):
        raise ValueError("La fuente no contiene las cuatro referencias esperadas.")
    return ([{"titulo": titulo, "referencia": resultados[nombre]}
             for nombre, titulo in TITULOS.items()], textos)


def actualizar_datos(datos, url):
    lecturas, textos = extraer_lecturas(url, datos["fecha"])
    return {
        **datos,
        "url_lecturas": url,
        "fecha_referencias": datos["fecha"],
        "lecturas": lecturas,
        "textos_lecturas": textos,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="URL de la celebración para la fecha indicada en datos.json")
    parser.add_argument("--datos", type=Path, default=ROOT / "datos.json")
    args = parser.parse_args()
    datos = json.loads(args.datos.read_text(encoding="utf-8"))
    datos = actualizar_datos(datos, args.url)
    args.datos.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Lecturas actualizadas para {datos['fecha']}; revisa que corresponden a la misa elegida.")


if __name__ == "__main__":
    main()
