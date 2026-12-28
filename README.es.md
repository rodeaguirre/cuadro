# cuadro (en castellano)

**Video animado hecho con código.** Escribís una escena en Python y sale un MP4
verificado, con subtítulos quemados y en archivo aparte, portada, sonido original
sintetizado y un informe técnico. Sirve para reels verticales, posteos cuadrados,
explicativos 16:9 y escenas 3D chicas.

![Cuadros de los cuatro ejemplos](docs/img/examples.png)

## Qué trae

- Lienzo 2D con supermuestreo y cámara (zoom y desplazamiento).
- Componentes que toman los colores del tema: títulos, subtítulos, rótulos, tarjetas
  de datos, barras, contadores, zócalos, relojes, barridos, pausa, rebobinado,
  acelerado y cierres dentro de la escena.
- Un estudio 3D en NumPy que corre en el procesador, y que además cuenta cuántos
  píxeles se ven de cada objeto (sirve para probar que algo quedó tapado).
- Render de cuadros en paralelo que se puede retomar.
- Sonido propio: instrumentos, efectos y músicas generadas, normalizadas a −15 LUFS.
- **Un proceso:** idea → historia → tres imágenes fijas → prueba de 7 segundos →
  máster → verificación técnica → revisión de una persona. Detalle en
  [docs/process.md](docs/process.md) (en inglés).

## Con Claude, sin programar

En Claude Code (la app de escritorio o la terminal), instalá el complemento una vez:

```
/plugin install cuadro --marketplace rodeaguirre/cuadro
```

Después pedí, por ejemplo: «Haceme un reel de 15 segundos sobre por qué los gatos tiran cosas de la mesa». Claude revisa que estén Python y FFmpeg (y ofrece instalarlos), te hace unas preguntas cortas, te muestra tres imágenes para aprobar, hace una prueba de 7 segundos y después el video final con subtítulos, portada y sonido. Todo corre en tu computadora y no se sube nada.

## Uso rápido

```bash
pip install -e .
cuadro new mi-video --type story     # story, explainer, square o 3d
cuadro stills mi-video 1 4 8         # tres imágenes fijas lado a lado
cuadro render mi-video --test 7      # prueba de 7 segundos
cuadro render mi-video               # versión completa con informe
```

Necesita Python 3.9 o más nuevo y FFmpeg instalado. Licencia MIT.
