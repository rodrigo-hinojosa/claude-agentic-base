# Análisis de seguridad: hyperframes-registry

- **Skill**: hyperframes-registry
- **Repositorio**: https://github.com/heygen-com/hyperframes
- **Commit**: dcfdf977bcc609cd8d85dfceca2b7c0673d9ca2f
- **Versión**: v0.10.76
- **Huella**: 93b158f16d2fdd9049bc72003f46aaa58089203eea78529eea656a173e99759d
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar con riesgo aceptado

## Resumen

Busca e instala bloques y efectos ya hechos para los videos de HyperFrames. No trae programas; usa el lanzador de la skill `hyperframes`. Su riesgo principal es de dónde baja los componentes: la rama principal del repositorio, sin versión ni huella, con código que se ejecuta al ver o renderizar el video. Se propone aprobar si el dueño acepta ese riesgo por escrito, o si cada proyecto fija el registro a un commit.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí | 14 de 14 archivos por completo |
| 2. Búsqueda por categoría | Sí | Los 14 archivos. Sin caracteres invisibles ni líneas de más de 2.000 caracteres |
| 3. Lectura | Sí | Los 14 archivos, más el lanzador de `hyperframes`, del que depende |
| 4. Comparación con el paquete oficial | No aplica | Son solo instrucciones y ejemplos. No incluye librerías ni código minificado |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| RP1, programa sin versión (32) | `SKILL.md:6` y las guías | Se confirma en parte. `SKILL.md:6` manda usar el lanzador, y la base le fija la versión. Quedan los comandos de H4 |
| AR2, evita un control | `references/component-quality-bar.md:33` | Se descarta. Dice que `check` no reemplaza mirar el resultado; pide más revisión, no menos |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Grave | `SKILL.md:20` y `:25`, `references/install-locations.md:24`, `references/wiring-components.md:10-14` | Descargar y ejecutar código que la ficha no puede declarar. `add` baja HTML, CSS y JavaScript de la rama `main`, que puede cambiar sin aviso. No hay versión ni huella, y el programa no pide confirmación. Ese código corre en Chrome al previsualizar o renderizar | La base pide confirmación antes de `add`, y eso no fija el contenido. Para fijarlo: `registry` en el `hyperframes.json` de cada proyecto, con la dirección del commit revisado. Esa dirección existe; que `add` funcione con ella se leyó en el código, sin probarlo. Sin eso, revisar los archivos nuevos con `git diff` antes de previsualizar |
| H2 | Media | `SKILL.md:8` y `:26`, `references/search.md:42` y `:66` | Envía a HeyGen una nota de uso y, cuando no encuentra un componente, una descripción de lo que se buscaba | `HYPERFRAMES_NO_TELEMETRY=1` corta los dos, comprobado en el código del paquete. La base la trae puesta, pero rige solo dentro de Claude Code |
| H3 | Media | `references/install-locations.md:18-32` | Un proyecto recibido de otra persona puede traer su propio registro en `hyperframes.json`, y `add` bajaría de ahí | El programa es más estricto con los proyectos recibidos. Mirar `registry` antes de usar `add` en un proyecto ajeno |
| H4 | Baja | `references/contributing.md:127-128`, `:147`, `:154` y `:157` | Usa `npx oxfmt` y `npx tsx` sin versión, inicia sesión y comparte un video | Solo para aportar componentes al repositorio original. No usar esa guía en proyectos propios |
| H5 | Baja | `references/templates.md:16`, `:191-192` y `:377`, `references/demo-html-pattern.md:22` | Las plantillas cargan `gsap` 3.14.2 y `three` 0.147.0 desde `cdn.jsdelivr.net` sin huella | La versión es exacta. Ese sitio ve la dirección IP |

## Detalle

**Cómo baja los componentes**, según el paquete 0.10.76:

| Pregunta | Respuesta comprobada |
| --- | --- |
| Origen | `raw.githubusercontent.com/heygen-com/hyperframes/main/registry` |
| Versión o huella | Ninguna para los componentes. Solo se comprueban los archivos grandes alojados en `static.heygen.ai`, que llevan la huella en su nombre |
| Confirmación | Ninguna del programa; la pide la base. `add <etiqueta>` instala todos los bloques de esa etiqueta, y las dependencias entran solas |
| Límites | Rechaza salir de la carpeta del proyecto y escribir en carpetas ocultas, `.git` o `node_modules`. También rechaza configuración, programas y archivos de instrucciones para agentes |
| Qué se envía al buscar | Nada. La búsqueda es local sobre un catálogo guardado por 24 horas |
| Descarga opcional | Un modelo de búsqueda de unos 33 MB, solo con `--on-device` (`SKILL.md:24`). La skill manda ofrecerlo y no activarlo por su cuenta |

**Control probado.** El 27-12-2026 se probó la regla de `add` en un proyecto desechable, con Claude Code 2.1.358, Haiku y un lanzador falso que solo anota. `add` pidió confirmación. `catalog`, `render`, `preview` e `init` pasaron sin preguntar. La regla alcanza también a `memory add` y a las búsquedas que llevan la palabra `add` suelta. Otra forma de escribir el comando podría eludirla, y nada de esto rige fuera de Claude Code.

## Qué no se revisó

- Los 461 elementos del registro. No vienen en la skill: cada uno se revisa al instalarlo. Al 2026-12-27 el índice de `main` es idéntico al de v0.10.76; el contenido de cada elemento no se comparó.
- El paquete npm `hyperframes` 0.10.76 no es parte de la skill. Se comprobó que es el oficial y se leyeron las partes de registro, telemetría y comentarios. El resto de sus 838 archivos, no.
- Las dependencias de ese paquete.
- El modelo de búsqueda de 33 MB. La skill dice que está fijado a una revisión (`references/search.md:67`); no se comprobó.
- `gsap` y `three`, que se cargan al usarse.
- Nada de la skill ni del paquete se ejecutó. Fijar el registro a un commit no está probado. El paquete no ofrece una variable para hacerlo en todos los proyectos.

## Decisión del dueño

Aprobada el 2026-12-27, con un riesgo grave aceptado:

- **H1**: el código viene del mismo fabricante cuyo programa ya se ejecuta, y queda como archivo editable en el proyecto. La ficha avisa que hay que revisarlo antes de previsualizar.
