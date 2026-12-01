"""Datos y renderizado compartidos entre la vista previa y el PDF."""

import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parent
DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")
env = Environment(
    loader=FileSystemLoader(ROOT),
    autoescape=select_autoescape(("html",)),
    undefined=StrictUndefined,
)


def cargar_datos(path, datos=None):
    if datos is None:
        with Path(path).open(encoding="utf-8") as file:
            datos = json.load(file)
    else:
        datos = dict(datos)
    fecha = date.fromisoformat(datos["fecha"])
    if datos["fecha"] != fecha.isoformat():
        raise ValueError("La fecha debe tener el formato AAAA-MM-DD.")
    if datos["fecha_referencias"] != fecha.isoformat():
        raise ValueError("Las referencias no corresponden a la fecha de la misa.")
    url = urlparse(datos["url_lecturas"])
    if (url.scheme != "https" or url.netloc != "www.ciudadredonda.org"
            or not url.path.startswith("/events/lecturas-")
            or not url.path.rstrip("/").endswith("_" + fecha.isoformat())
            or url.query or url.fragment):
        raise ValueError("La URL de las lecturas debe ser de Ciudad Redonda y corresponder a la fecha.")
    nombres = ["Primera lectura", "Salmo", "Segunda lectura", "Evangelio"]
    lecturas = datos["lecturas"]
    if [lectura["titulo"] for lectura in lecturas] != nombres or not all(
        lectura["referencia"].strip() for lectura in lecturas
    ):
        raise ValueError("Se necesitan las cuatro referencias en el orden litúrgico.")
    textos = datos["textos_lecturas"]
    if any(not isinstance(textos.get(nombre), str) or not textos[nombre].strip() for nombre in nombres):
        raise ValueError("Falta el texto de alguna lectura; actualiza las lecturas de Ciudad Redonda.")
    fecha_corta = f"{fecha.day} de {MESES[fecha.month - 1]}"
    datos["fecha_larga"] = f"{fecha_corta} de {fecha.year}"
    datos["titulo_misa"] = f"{DIAS[fecha.weekday()]} {fecha_corta}"
    archivo_cantos = datos.get("archivo_cantos", "cantos-original.json")
    if not isinstance(archivo_cantos, str) or Path(archivo_cantos).name != archivo_cantos or not archivo_cantos.endswith(".json"):
        raise ValueError("El archivo de cantos debe ser un JSON de la carpeta de la hoja.")
    with (ROOT / archivo_cantos).open(encoding="utf-8") as file:
        datos["cantos_original"] = json.load(file)
    for clave in ("entrada", "kyrie", "gloria", "aleluya", "ofertorio", "santo",
                  "cordero", "comunion", "salida"):
        pieza = datos["cantos_original"][clave]
        if not pieza["titulo"].strip() or not pieza["estrofas"]:
            raise ValueError(f"El canto {clave} está vacío.")
    return datos


def renderizar(path=ROOT / "datos.json", vista_previa=False, datos=None):
    contexto = cargar_datos(path, datos)
    carpeta = ROOT / "historico" / contexto["fecha"]
    return env.get_template("plantilla.html").render(
        **contexto, vista_previa=vista_previa,
        pdf_disponible=(ROOT / "Hoja_Dominical.pdf").is_file(),
        historico_disponible=(carpeta / "hoja.html").is_file() and (carpeta / "hoja.pdf").is_file(),
        odg_disponible=(carpeta / "hoja.odg").is_file(),
    )
