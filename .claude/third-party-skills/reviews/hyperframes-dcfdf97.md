# Análisis de seguridad: hyperframes

- **Skill**: hyperframes
- **Repositorio**: https://github.com/heygen-com/hyperframes
- **Commit**: dcfdf977bcc609cd8d85dfceca2b7c0673d9ca2f
- **Versión**: v0.10.76
- **Huella**: 897871f306209f100b6c0e34d03f07781e9ffd08af1f34d2e310cf801ff7a38f
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Crea videos a partir de HTML. No trae el programa: lo descarga de npm con un lanzador propio, y las otras skills de HyperFrames usan ese mismo lanzador. La base fija la versión y corta la telemetría, pero las instrucciones mandan pedir la versión más nueva en un caso común, y eso salta la versión fijada. Se propone aprobarla con dos vetos y una confirmación en la base, que controlan H1 y H2.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí, incompleta | 70 de 82 archivos de texto por completo (85,4 %). Los otros 12, todos scripts, quedaron a medias: 5 programas y 7 pruebas. Los 12 se leyeron completos en la pasada 3 |
| 2. Búsqueda por categoría | Sí | Los 82 archivos de texto. Sin caracteres invisibles ni líneas de más de 2.000 caracteres |
| 3. Lectura | Sí | Todas las instrucciones, los 5 programas y las 7 pruebas. De los 13 estilos visuales, las guías; sus plantillas, en parte (ver "Qué no se revisó") |
| 4. Comparación con el paquete oficial | Sí | Las 6 fuentes tipográficas son idénticas a las de `@fontsource/inter` 5.3.2, `@fontsource/jetbrains-mono` 5.3.1 y `@fontsource/eb-garamond` 5.2.7. No hay otras librerías ni código minificado |

Los 5 programas que SkillSpector no cubrió por completo son `scripts/plugin-cli.mjs`, `scripts/bake-basemap.mjs`, `scripts/locate.mjs`, `scripts/lib/link-safe-write.mjs` y `scripts/lib/trusted-package.mjs`.

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| RP1, programa sin versión (67) | `SKILL.md:6` y todas las guías | Se confirma en parte. `SKILL.md:6` manda usar el lanzador, y la base le fija la versión. Quedan las excepciones de H1 y H5 |
| PE3, acceso a credenciales (12) | `references/plugin-installation.md:11`, `scripts/plugin-cli.mjs:120` y `:158`, `scripts/bake-basemap.mjs:35`, `scripts/lib/trusted-package.mjs:15`, dos pruebas | Se descarta. Nombran la configuración de npm del proyecto para no usarla, o son rutas ficticias de prueba |
| P2, instrucciones ocultas (3) | `caption-skin.html:1` de tres estilos | Se descarta. Es un comentario visible que explica cómo usar la plantilla |
| AR2, evita un aviso | `references/skill-lifecycle.md:50` | Se descarta como regla: solo cuenta que una versión vieja no avisa. Ese mismo pasaje es H1 |
| PE2, privilegios de administrador | `scripts/plugin-cli.mjs:147` | Se descarta. Es un mensaje de error que sugiere un comando; no lo ejecuta |
| LP3, no declara herramientas | `SKILL.md:1` | Se descarta como riesgo. Claude Code pide los permisos de siempre |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Media | `references/skill-lifecycle.md:50-60`, `references/plugin-installation.md:23-31`, `scripts/plugin-cli.mjs:176-182` | Ejecutar una versión distinta de la declarada. Al retomar un proyecto, manda correr el lanzador con `--cli-version latest`. Esa opción gana sobre la variable que fija la base, y el lanzador instala sin preguntar | Sería grave sin control. La base lo veta con `Bash(*plugin-cli.mjs* --cli-version *)` y `Bash(*HYPERFRAMES_STANDALONE_CLI_VERSION=*)`. Ver "Control probado" |
| H2 | Media | `SKILL.md:12` | `usage` lee la sesión guardada de Claude Code, Codex o Grok para consultar cuánta cuota queda. El token va solo a su propio proveedor | Solo si la persona pregunta por su cuota, y exige un sí. Ese sí lo registra el agente con `--allow`. Sería grave sin control. La base pide confirmación antes de `usage`, regla también probada |
| H3 | Media | `SKILL.md:14`, `references/film.md:16` | `capture` envía las imágenes del sitio capturado a OpenRouter, Google Gemini o Vertex si encuentra una clave de esos servicios. No pregunta; solo lo muestra en el avance. `SKILL.md:14` no usa la opción que lo evita | Sin clave no envía nada. La base pide confirmación antes de `capture`. Usar `--skip-vision`. Se declara en la ficha |
| H4 | Media | `SKILL.md:8` | Envía a HeyGen una nota de uso al empezar. Con sesión iniciada, queda ligada a la cuenta | `HYPERFRAMES_NO_TELEMETRY=1` la corta, comprobado en el código del paquete. La base la trae puesta, pero rige solo dentro de Claude Code |
| H5 | Media | `references/film.md:40`, `scripts/bake-basemap.mjs:32-35`, `:93`, `:148-150`, `:172-174`, `:219`, `:257` | Los mapas animados piden instalar `puppeteer-core` sin versión y sugieren `npx puppeteer`, también sin versión. Abren Chrome sin su aislamiento y cargan tres recursos de `cdn.jsdelivr.net` con versión pero sin huella. Esri o Carto ven las coordenadas | Solo al hacer mapas. Instalar una versión exacta de `puppeteer-core`, anotada en la ficha. No carga paquetes del proyecto |
| H6 | Media | `scripts/locate.mjs:202-230` | El modo `auto` envía la imagen a Google Gemini, con la clave dentro de la dirección, donde puede quedar en registros | Solo si se pide `auto` y existe `GEMINI_API_KEY`. Las instrucciones usan los otros modos. No usar `auto` |
| H7 | Media | `scripts/plugin-cli.mjs:203` | El paquete 0.10.76 pide sus dependencias por rango y sin lista cerrada. Fijar su versión no fija las de ellas | Límite de npm. La integridad del paquete principal se comprobó. Se declara en la ficha |
| H8 | Media | `SKILL.md:14` y `:47` | `init` y `capture` crean `AGENTS.md` y `CLAUDE.md` en la carpeta nueva, y el agente los leerá como instrucciones. El de `init` repite lo de H1. `memory add` guarda preferencias que valen para todos los proyectos | No pisa los archivos de otras carpetas. Crear los videos en una carpeta propia. `~/.hyperframes/memory.json` se puede revisar y borrar |
| H9 | Baja | `SKILL.md:8` y `:54-60` | Dice "I'll send HyperFrames a usage note" aunque la base ya lo haya apagado. Además manda ofrecer la aplicación de escritorio del fabricante | Avisarlo en la ficha |
| H10 | Baja | `caption-skin.html` de los 13 estilos | Cargan `gsap` 3.14.2 desde `cdn.jsdelivr.net` sin huella, y fuentes de Google | La versión es exacta. Esos sitios ven la dirección IP. La prueba en vivo mostró que todo video nuevo hace lo mismo con `gsap` 3.15.0 |

## Detalle

**Lo que cada variable controla**, según el lanzador y el paquete:

| Variable | Efecto comprobado |
| --- | --- |
| `HYPERFRAMES_STANDALONE_CLI_VERSION` | Fija la versión. Sin ella se usa la más nueva publicada desde 0.10.33. Acepta `latest`, y `--cli-version` la anula |
| `HYPERFRAMES_NO_TELEMETRY` | Corta la telemetría, la nota de uso, los comentarios al fabricante y la del editor. No corta lo que un comando pedido envía: `capture`, `cloud`, `share`, `publish` o `usage` |
| `HYPERFRAMES_SKIP_SKILLS` | Impide que `init`, `skills` y `update` instalen o cambien skills |
| `HYPERFRAMES_NO_UPDATE_CHECK` | Apaga la consulta de versión nueva, sus avisos y la actualización automática. No afecta a `upgrade`, que consulta igual |

**Control probado.** El 27-12-2026 se probaron las reglas en un proyecto desechable, con Claude Code 2.1.358, Haiku y un lanzador falso que solo anota. Vetó las cuatro formas de cambiar la versión: la opción con y sin comillas, y la variable en la misma línea o con `export`. Dejó pasar `render`, `preview`, `catalog` y `snapshot`. `capture` y `add`, agregadas ese mismo día, pidieron confirmación. La regla de `add` alcanza también a `memory add`. Otra forma de escribir el comando podría eludir el veto, y nada de esto rige fuera de Claude Code.

**Prueba en vivo.** El 27-12-2026 se creó un video de tres segundos con el paquete 0.10.76, siguiendo las instrucciones de la skill, con una carpeta de usuario temporal, sin sesión de HeyGen y sin claves. Un módulo registró cada conexión de los procesos de Node y cortaba las que no estaban en una lista. Las de Chrome se observaron aparte. Resultado:

| Destino | Cuándo | Qué recibe |
| --- | --- | --- |
| HeyGen y PostHog | Nunca. Tampoco lo intentó el editor, abierto en un Chrome sin salida a internet | Nada |
| `registry.npmjs.org` | Cada comando | La consulta de npm por `hyperframes@0.10.76` |
| `fonts.googleapis.com` | `check`, `snapshot` y `render` | El nombre de la fuente y los caracteres distintos que usan los archivos del video, no el texto. La conexión se cortó y el video salió igual |
| `cdn.jsdelivr.net` | Al abrir el video en Chrome | La descarga de `gsap` 3.15.0, sin huella |
| `storage.googleapis.com` | El primer `render` | La descarga de `chrome-headless-shell` 158.0.8127.107 |
| Servidores de Google | `check`, `snapshot` y `preview`, que usan el Chrome instalado | El tráfico propio de Chrome |

La versión pedida fue siempre 0.10.76. `init` sin `--skip-skills` no instaló ninguna skill. Con `HYPERFRAMES_NO_UPDATE_CHECK` quitada, el programa consulta npm por su cuenta; con ella, no. Después de `snapshot` queda un proceso en espera, con un tope de 300.000 ms.

## Qué no se revisó

- El paquete npm `hyperframes` 0.10.76 no es parte de la skill. Se comprobó que es el oficial y se leyeron las partes de telemetría, actualización, instalación de skills, registro, captura, cuota y subidas. El resto de sus 838 archivos, no.
- Las dependencias de ese paquete, el Chrome y los modelos que descarga al usarse.
- `puppeteer-core`, MapLibre, TopoJSON y `gsap`, que se cargan al usarse.
- Las 13 páginas de muestra (`frame-showcase.html`) y el diseño de 12 de las 13 `caption-skin.html`: solo búsqueda. Las muestras no tienen código. El código de las 13 plantillas es el mismo, salvo una línea de animación.
- La parte final de la guía del estilo `bold-poster`, desde "Typography", y las cabeceras de colores de 12 guías: solo búsqueda.
- La skill y el paquete se ejecutaron solo en la prueba en vivo. `feedback`, `capture`, `add` y las subidas no se ejecutaron.

## Decisión del dueño

Aprobada el 2026-12-27, con las reglas de la base para H1 y H2. Sin riesgos graves que aceptar.
