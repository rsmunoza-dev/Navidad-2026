---
name: exportar-guion-navidad
description: Exporta el guion y cancionero navideño en Markdown a un documento Word ilustrado, con diseño de lectura fácil inspirado en el original.
---

# Exportar el guion y cancionero

Usa este skill cuando se solicite convertir `docs/guion/guion-y-cancionero.md` en un documento Word.

## Exportación

Desde la raíz del repositorio, ejecuta:

```sh
npm run export:docx
```

El documento se escribe por defecto en `docs/guion/guion-y-cancionero.docx`. Para elegir otros archivos:

```sh
npm run export:docx -- ruta/al/guion.md ruta/de/salida.docx
```

El exportador incluye las imágenes referenciadas desde Markdown, conserva el orden de las secciones y canciones, respeta los saltos de verso y aplica un diseño tipográfico claro con títulos jerarquizados, colores navideños, márgenes amplios y texto de lectura fácil. Las imágenes se centran y ajustan al ancho de página.

## Comprobaciones

- Mantén las rutas de imágenes relativas al archivo Markdown.
- Si se edita el Markdown, vuelve a ejecutar el comando para regenerar el `.docx`.
- Si el exportador falla, informa del error y corrige la causa; no entregues un documento antiguo como si fuese el resultado nuevo.
