import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.request import urlopen

from weasyprint import HTML
from weasyprint.formatting_structure.boxes import TextBox

from actualizar_referencias import actualizar_datos, extraer_lecturas
from generar import convertir_a_odg, html_autonomo, main, validar_paginas
from hoja import ROOT, cargar_datos, renderizar
from vista_previa import Handler, ThreadingHTTPServer


class HojaTest(unittest.TestCase):
    def setUp(self):
        self.datos = json.loads((ROOT / "datos.json").read_text(encoding="utf-8"))
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "datos.json"
        self.addCleanup(self.tmp.cleanup)

    def escribir(self):
        self.path.write_text(json.dumps(self.datos, ensure_ascii=False), encoding="utf-8")

    def test_fecha_y_referencias_de_navidad(self):
        self.escribir()
        datos = cargar_datos(self.path)
        self.assertEqual(datos["titulo_misa"], "Viernes 25 de diciembre")
        self.assertEqual(datos["fecha_larga"], "25 de diciembre de 2026")
        self.assertEqual(len(datos["lecturas"]), 4)
        self.assertTrue(all(datos["textos_lecturas"].values()))

    def test_rechaza_referencias_de_otra_fecha(self):
        self.datos["fecha"] = "2026-12-27"
        self.escribir()
        with self.assertRaisesRegex(ValueError, "referencias"):
            cargar_datos(self.path)

    def test_rechaza_url_de_otra_fecha(self):
        self.datos["url_lecturas"] = self.datos["url_lecturas"].replace("2026-12-25", "2026-12-27")
        self.escribir()
        with self.assertRaisesRegex(ValueError, "URL"):
            cargar_datos(self.path)

    def test_rechaza_fecha_sin_guiones(self):
        self.datos["fecha"] = "20261225"
        self.escribir()
        with self.assertRaisesRegex(ValueError, "AAAA-MM-DD"):
            cargar_datos(self.path)

    def test_escapa_texto_en_plantilla(self):
        self.datos["solemnidad"] = "<script>alert(1)</script>"
        self.escribir()
        html = renderizar(self.path)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_cantos_estan_conectados(self):
        self.escribir()
        html = renderizar(self.path)
        self.assertIn("Venid fieles todos, entonando himnos", html)
        self.assertNotIn("Falta el canto:", html)

    def test_rechaza_contenido_que_desborda(self):
        self.datos["textos_lecturas"]["Primera lectura"] = "Mucho texto " * 3000
        self.escribir()
        documento = HTML(string=renderizar(self.path), base_url=str(ROOT)).render()
        with self.assertRaisesRegex(ValueError, "no cabe|Se esperaban dos páginas"):
            validar_paginas(documento)

    def test_fuente_extrae_lecturas_completas(self):
        response = Mock(status_code=200)
        response.content = """
          <h2>Primera Lectura</h2><p><b>Isaías 52, 7-10</b></p><p>Primer verso<br>Segundo verso</p><p>Palabra de Dios</p>
          <h2>Salmo</h2><p><b>Salmo 97</b></p><p>R/. <i>Respuesta</i></p><p>Verso</p>
          <h2>Segunda Lectura</h2><p><b>Hebreos 1, 1-6</b></p><p>Segunda lectura</p><p>Palabra de Dios</p>
          <h2>Evangelio</h2><p><b>Juan 1, 1-18</b></p><p>Evangelio</p><p>Palabra del Señor</p>
        """.encode()
        with patch("actualizar_referencias.requests.get", return_value=response):
            lecturas, textos = extraer_lecturas(self.datos["url_lecturas"], "2026-12-25")
        self.assertEqual(len(lecturas), 4)
        self.assertEqual(lecturas[0]["referencia"], "Isaías 52, 7-10")
        self.assertEqual(textos["Primera lectura"], "Primer verso\nSegundo verso\n\nPalabra de Dios")
        self.assertEqual(textos["Salmo"], "R/. Respuesta\n\nVerso")
        self.assertTrue(textos["Evangelio"].endswith("Palabra del Señor"))

    def test_fuente_rechaza_fecha_incorrecta_antes_de_conectar(self):
        with patch("actualizar_referencias.requests.get") as get:
            with self.assertRaisesRegex(ValueError, "fecha exacta"):
                extraer_lecturas(self.datos["url_lecturas"], "2026-12-27")
            get.assert_not_called()

    def test_no_actualiza_si_la_fuente_esta_incompleta(self):
        response = Mock(status_code=200, content=b"<h2>Primera Lectura</h2><p><b>Isaiah</b></p><p>Incompleto</p>")
        antes = json.dumps(self.datos)
        with patch("actualizar_referencias.requests.get", return_value=response):
            with self.assertRaisesRegex(ValueError, "cierre"):
                actualizar_datos(self.datos, self.datos["url_lecturas"])
        self.assertEqual(json.dumps(self.datos), antes)

    def test_rechaza_textos_ausentes(self):
        del self.datos["textos_lecturas"]["Evangelio"]
        self.escribir()
        with self.assertRaisesRegex(ValueError, "Falta el texto"):
            cargar_datos(self.path)

    def test_pdf_con_lecturas_completas_en_dos_paginas(self):
        self.escribir()
        documento = HTML(string=renderizar(self.path), base_url=str(ROOT)).render()
        validar_paginas(documento)
        self.assertEqual(len(documento.pages), 2)

        def texto_cajas(caja):
            if isinstance(caja, TextBox):
                return caja.text
            return "".join(texto_cajas(hija) for hija in getattr(caja, "children", ()))

        comparadas = []

        def comprobar(caja):
            elemento = getattr(caja, "element", None)
            clases = elemento.get("class", "").split() if elemento is not None else []
            if "interior__texto-lectura" in clases and type(caja).__name__ == "BlockBox":
                esperado = "".join("".join(elemento.itertext()).split())
                obtenido = "".join(texto_cajas(caja).split())
                self.assertEqual(obtenido, esperado)
                comparadas.append(esperado)
            for hija in getattr(caja, "children", ()):
                comprobar(hija)

        for pagina in documento.pages:
            comprobar(pagina._page_box)
        self.assertEqual(len(comparadas), 4)

    def test_html_historico_incorpora_imagenes_y_fondos(self):
        html = html_autonomo(renderizar())
        self.assertIn('src="data:image/', html)
        self.assertIn('url("data:image/', html)
        self.assertNotIn('src="assets/', html)
        self.assertNotIn('url("assets/', html)

    def test_odg_requiere_libreoffice(self):
        with patch("generar.shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "LibreOffice Draw"):
                convertir_a_odg(b"%PDF-prueba")

    def test_odg_sin_sincronizar_no_sobrescribe_historico(self):
        self.escribir()
        historial = Path(self.tmp.name) / "historico"
        carpeta = historial / self.datos["fecha"]
        carpeta.mkdir(parents=True)
        (carpeta / "hoja.odg").write_bytes(b"edicion anterior")
        (carpeta / "hoja.pdf").write_bytes(b"pdf anterior")
        with patch("generar.HISTORICO", historial), \
             patch("generar.actualizar_datos", side_effect=lambda datos, url: datos), \
             patch.object(sys, "argv", ["generar.py", "--datos", str(self.path)]):
            with self.assertRaises(SystemExit):
                main()
        self.assertEqual((carpeta / "hoja.odg").read_bytes(), b"edicion anterior")
        self.assertEqual((carpeta / "hoja.pdf").read_bytes(), b"pdf anterior")

    def test_fallo_conversion_odg_no_sobrescribe_historico(self):
        self.escribir()
        historial = Path(self.tmp.name) / "historico"
        carpeta = historial / self.datos["fecha"]
        carpeta.mkdir(parents=True)
        (carpeta / "hoja.odg").write_bytes(b"edicion anterior")
        (carpeta / "hoja.pdf").write_bytes(b"pdf anterior")
        documento = Mock()
        documento.write_pdf.return_value = b"%PDF-prueba"
        with patch("generar.HISTORICO", historial), \
             patch("generar.actualizar_datos", side_effect=lambda datos, url: datos), \
             patch("generar.renderizar", return_value="<p>prueba</p>"), \
             patch("generar.HTML") as pdf, patch("generar.validar_paginas"), \
             patch("generar.convertir_a_odg", side_effect=RuntimeError("fallo")), \
             patch.object(sys, "argv", ["generar.py", "--datos", str(self.path), "--odg"]):
            pdf.return_value.render.return_value = documento
            with self.assertRaisesRegex(RuntimeError, "fallo"):
                main()
        self.assertEqual((carpeta / "hoja.odg").read_bytes(), b"edicion anterior")
        self.assertEqual((carpeta / "hoja.pdf").read_bytes(), b"pdf anterior")

    def test_historico_sobrescribe_solo_la_fecha_seleccionada(self):
        self.escribir()
        historial = Path(self.tmp.name) / "historico"
        salida = Path(self.tmp.name) / "ultimo.pdf"
        documento = Mock()
        documento.write_pdf.return_value = b"%PDF-primero"
        html = '<img src="assets/qr.png"><style>p{background:url("assets/qr.png")}</style>'
        with patch("generar.HISTORICO", historial), \
             patch("generar.actualizar_datos", side_effect=lambda datos, url: datos), \
             patch("generar.renderizar", return_value=html), \
             patch("generar.HTML") as pdf, patch("generar.validar_paginas"), \
             patch.object(sys, "argv", ["generar.py", "--datos", str(self.path), "--salida", str(salida)]):
            pdf.return_value.render.return_value = documento
            main()
            primero = historial / "2026-12-25"
            self.assertEqual((primero / "hoja.pdf").read_bytes(), b"%PDF-primero")
            contenido_html = (primero / "hoja.html").read_text(encoding="utf-8")
            self.assertNotIn("assets/qr.png", contenido_html)

            self.datos["fecha"] = "2026-12-27"
            self.datos["fecha_referencias"] = "2026-12-27"
            self.datos["url_lecturas"] = self.datos["url_lecturas"].replace("2026-12-25", "2026-12-27")
            self.escribir()
            documento.write_pdf.return_value = b"%PDF-segundo"
            main()
            segundo = historial / "2026-12-27"
            self.assertEqual((primero / "hoja.pdf").read_bytes(), b"%PDF-primero")
            self.assertEqual((segundo / "hoja.pdf").read_bytes(), b"%PDF-segundo")

            documento.write_pdf.return_value = b"%PDF-actualizado"
            main()
            self.assertEqual((primero / "hoja.pdf").read_bytes(), b"%PDF-primero")
            self.assertEqual((segundo / "hoja.pdf").read_bytes(), b"%PDF-actualizado")
            self.assertEqual(salida.read_bytes(), b"%PDF-actualizado")

            with patch("generar.validar_paginas", side_effect=ValueError("No cabe")):
                with self.assertRaisesRegex(ValueError, "No cabe"):
                    main()
            self.assertEqual((segundo / "hoja.pdf").read_bytes(), b"%PDF-actualizado")
            self.assertTrue((segundo / "hoja.html").is_file())

    def test_servidor_publica_solo_archivos_historicos_validos(self):
        root = Path(self.tmp.name)
        carpeta = root / "historico" / "2026-12-25"
        carpeta.mkdir(parents=True)
        (carpeta / "hoja.html").write_text("<p>Archivo histórico</p>", encoding="utf-8")
        (carpeta / "hoja.pdf").write_bytes(b"%PDF-prueba")
        (carpeta / "hoja.odg").write_bytes(b"ODG-prueba")
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            with patch("vista_previa.ROOT", root):
                base = f"http://127.0.0.1:{server.server_port}"
                with urlopen(base + "/historico/2026-12-25/hoja.html") as respuesta:
                    self.assertIn("Archivo histórico", respuesta.read().decode())
                    self.assertTrue(respuesta.headers["Content-Type"].startswith("text/html"))
                with urlopen(base + "/historico/2026-12-25/hoja.pdf") as respuesta:
                    self.assertEqual(respuesta.read(), b"%PDF-prueba")
                with urlopen(base + "/historico/2026-12-25/hoja.odg") as respuesta:
                    self.assertEqual(respuesta.read(), b"ODG-prueba")
                    self.assertEqual(respuesta.headers["Content-Type"], "application/vnd.oasis.opendocument.graphics")
                for ruta in ("/historico/2026-02-30/hoja.pdf", "/historico/2026-12-25/otro.pdf",
                             "/historico/2026-12-25/..%2F..%2Fdatos.json"):
                    with self.assertRaises(HTTPError) as error:
                        urlopen(base + ruta)
                    self.assertEqual(error.exception.code, 404)
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
