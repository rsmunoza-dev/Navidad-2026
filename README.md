# Proyectos de la comunidad

Este repositorio contiene tres trabajos independientes:

- [Hoja parroquial](hoja-parroquial/README.md): plantilla, generación de PDF y vista previa local. `make preview-hoja` abre la vista en http://127.0.0.1:8001/plantilla.html.
- [Guion y cancionero](docs/guion/guion-y-cancionero.md): `npm run export:docx` genera el [documento Word](docs/guion/guion-y-cancionero.docx).
- [Diapositivas de Navidad](docs/slides/navidad.html): `make start` las sirve en http://127.0.0.1:8000/.

Cada proyecto conserva sus propios archivos y recursos; la vista previa de la hoja no modifica la presentación.

### Vista sincronizada para músicos

1. Conecta el ordenador de la proyección y las tabletas a la misma red. En el ordenador, ejecuta `make start HOST=0.0.0.0`.
2. Averigua la dirección IP local del ordenador (por ejemplo, `192.168.1.20`). Abre `http://192.168.1.20:8000/` en el ordenador y `http://192.168.1.20:8000/musicos.html` en cada tableta, sustituyendo la IP por la real.
3. Al avanzar, retroceder o saltar a una diapositiva del público, todas las tabletas la siguen. La barra superior indica si están conectadas; al reconectar recuperan la diapositiva actual. Permite el puerto 8000 en el cortafuegos si las tabletas no pueden acceder.

La vista usa el [guion fuente](docs/guion/guion-y-cancionero.md), del que se genera el Word, y muestra los participantes indicados en el escenario y los personajes que tienen diálogo. En las secciones aparecen la narración y la siguiente canción; en la diapositiva negra, el diálogo y la siguiente canción; durante los cantos, las letras proyectadas con las anotaciones y dibujos correspondientes. Los títulos conservan las indicaciones musicales del documento original. Tras el saludo «Todos: ¡Feliz Navidad!» incluye las canciones añadidas al final del guion (Muy Colombiano, El pescador, Colombia tierra querida, La Montera y La Piragüa).

La sincronización requiere este servidor Node y una red local de confianza: GitHub Pages o abrir el archivo directamente no proporcionan el canal de sincronización. No hay autenticación; cualquier dispositivo con acceso a la red puede enviar cambios. Usa una única presentación del público por servidor.
