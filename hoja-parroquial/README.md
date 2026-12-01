# Hoja parroquial

Este proyecto es independiente del guion y de las diapositivas. La plantilla reproduce, con los gráficos extraídos de los archivos Publisher facilitados, la portada, contraportada e interior de la hoja original. Las fotos de referencia no permiten garantizar una reproducción idéntica a Publisher.

## Preparación

Se necesita Python 3 y las dependencias de [requirements.txt](requirements.txt). WeasyPrint también puede requerir bibliotecas del sistema, como Pango; consulta su documentación para tu plataforma.

```sh
python3 -m venv .venv
.venv/bin/pip install -r hoja-parroquial/requirements.txt
```

Desde la raíz del repositorio:

```sh
make preview-hoja PYTHON=.venv/bin/python
```

La vista está en <http://127.0.0.1:8001/plantilla.html>; detener el servidor con Ctrl+C. El PDF usa los mismos datos:

```sh
.venv/bin/python hoja-parroquial/generar.py
```

Cada generación guarda una copia histórica en `hoja-parroquial/historico/AAAA-MM-DD/hoja.html` y `hoja-parroquial/historico/AAAA-MM-DD/hoja.pdf`, utilizando la fecha de la misa. Si vuelves a generar la misma fecha, se sustituyen ambos archivos; las demás fechas permanecen intactas. El HTML guarda sus estilos e imágenes integrados para conservar el diseño aunque cambie la plantilla. Estas copias no están ignoradas por Git: añádelas al próximo commit para conservarlas en el repositorio.

La vista previa enlaza los archivos históricos de la fecha actual; también están disponibles en `http://127.0.0.1:8001/historico/AAAA-MM-DD/hoja.html` y `.../hoja.pdf`. Se sigue escribiendo el PDF más reciente en `hoja-parroquial/Hoja_Dominical.pdf`, que está ignorado por Git. Puedes indicar `--datos ruta.json` y `--salida ruta.pdf`; el histórico se guarda igualmente. Tras cambiar los datos o la plantilla vuelve a generar el PDF: los enlaces sirven los archivos de la última generación, no se actualizan automáticamente. Antes de imprimir, comprueba los horarios, la legibilidad y el corte de papel.

### Archivo editable para LibreOffice Draw

Para generar además `historico/AAAA-MM-DD/hoja.odg`, instala LibreOffice Draw con su importador de PDF y ejecuta:

```sh
.venv/bin/python hoja-parroquial/generar.py --odg
```

El ODG se obtiene importando el PDF en Draw: incluye texto editable, pero este puede quedar dividido en múltiples cuadros y la maquetación puede variar. Compruébalo antes de editar o imprimir; el PDF es la referencia visual. No es un archivo `.pub` de Publisher ni garantiza compatibilidad con Publisher.

El ODG sigue la misma regla del histórico: se sobrescribe al generar de nuevo la fecha. Una vez exista un ODG para una fecha, utiliza `--odg` en las siguientes generaciones de esa fecha para mantenerlo sincronizado; sin LibreOffice o si falla la conversión se comunica el error y no se actualizan los archivos históricos.

## Personalización

- [datos.json](datos.json) contiene la fecha de la misa, solemnidad, datos de los próximos encuentros, la fuente y el texto de las lecturas. El encabezado y el día de la semana se calculan a partir de `fecha`.
- La celebración del 25 de diciembre de 2026 corresponde a la **misa del día**: Isaías 52, 7-10; Salmo 97, 1-6; Hebreos 1, 1-6; Juan 1, 1-18. El enlace apunta a las lecturas de esa fecha en Ciudad Redonda.
- **Cada generación del PDF descarga las cuatro lecturas completas de Ciudad Redonda**, cuya utilización ha sido autorizada por el usuario. Si falla la descarga o falta alguna sección, se informa del error y no se genera un PDF nuevo. La vista previa muestra los datos guardados en la última actualización; no descarga contenido por cada visita.
- Para otra fecha modifica `fecha`, la solemnidad, los encuentros y los cantos. Copia la URL correspondiente del calendario de Ciudad Redonda y actualiza las lecturas con:

  ```sh
  .venv/bin/python hoja-parroquial/actualizar_referencias.py 'https://www.ciudadredonda.org/events/lecturas-..._AAAA-MM-DD/'
  ```

  El comando comprueba la fecha y guarda las referencias y los textos íntegros. Después genera el PDF para que este refleje los datos actuales. El nombre de la URL depende de la celebración y no se puede deducir cambiando solo la fecha. Revisa que la página y el formulario de misa elegidos sean los correctos; la coincidencia de fecha no garantiza la celebración.
- [cantos-navidad-2026.json](cantos-navidad-2026.json) contiene los cantos aportados para el 25 de diciembre. La propiedad `archivo_cantos` de [datos.json](datos.json) selecciona el archivo de cantos. La reflexión y la tira ilustrada proceden del 22 de noviembre y se indican como tales.
- Para mantener dos caras con todos los textos, el interior utiliza letra muy pequeña (6 puntos) y la prosa de las lecturas se compone sin los saltos de línea de la web. Imprime una prueba: si para otra celebración no cabe todo, la generación falla en lugar de recortar contenido.
- Los datos y las horas de los encuentros proceden del original, salvo las fechas facilitadas para enero de 2027; confirma que sigan vigentes.
- El código QR se recuperó del original y apunta al grupo de la comunidad.

Los antiguos archivos de automatización de la guía se conservan en `hoja-parroquial/.github/` como referencia; GitHub no ejecuta workflows ni formularios de incidencias desde esa carpeta. Además, corresponden a la versión anterior del generador y no están integrados con esta plantilla.
