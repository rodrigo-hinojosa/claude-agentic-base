# Análisis de seguridad: skill-creator

- **Skill**: skill-creator
- **Repositorio**: https://github.com/anthropics/skills
- **Commit**: 719bc4d770751e89b8937629f83a2f87bcdef070
- **Versión**: 2026-12-22, rama principal. El repositorio no publica versiones
- **Huella**: 3b4b276a2c9612c5eb31ddea47806298a2d13f7d74f40d46d6d47cbef700f453
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Ayuda a crear, probar y mejorar skills. No envía datos a servicios nuevos ni lee claves. Sus riesgos están en las herramientas de prueba: abre muchas sesiones de Claude, crea un comando temporal en el proyecto y cierra el programa que esté usando un puerto. Ninguno llega a grave, y la base la deja solo por comando. Se propone aprobarla.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí | 16 de 18 archivos por completo. Las dos páginas, `viewer.html` y `eval_review.html`, quedaron parciales, y se cubrieron con la lectura. 9 avisos, algunos confirmados como hallazgo |
| 2. Búsqueda por categoría | Sí | 18 archivos de texto. Sin caracteres invisibles ni instrucciones para ocultar algo |
| 3. Lectura | Sí | Todas las instrucciones, los 9 scripts y el código de las 2 páginas. De los estilos solo se comprobó que no cargan nada externo |
| 4. Comparación con el paquete oficial | Sí | `xlsx` 0.20.3, que el visor carga desde internet. La huella que exige el visor coincide con el archivo oficial y con su paquete |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| E2, copia de variables de entorno (2) | `scripts/improve_description.py:33`, `scripts/run_eval.py:83` | Se descarta como robo de claves. Pasa el entorno a `claude` y le quita una variable, sin guardarlo ni enviarlo. Ver H1 |
| AS1, lee la carpeta del agente | `scripts/run_eval.py:23` | Se confirma, pero para escribir. Ver H2 |
| AST4, ejecución de procesos (3) | `scripts/run_eval.py:85`, `scripts/improve_description.py:35`, `eval-viewer/generate_review.py:291` | Se confirma. Son `claude` y `lsof`, con argumentos separados y sin terminal. Ver H1 y H3 |
| RA2, persistencia | `SKILL.md:238` | Se descarta. Deja el visor en segundo plano durante la revisión y luego pide cerrarlo |
| AE1, archivo sin inspeccionar | `SKILL.md:364` | Se descarta. El archivo viene en la skill y se leyó |
| LP3, no declara herramientas | `SKILL.md:1` | Se descarta como riesgo. Claude Code pide los permisos de siempre |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Media | `scripts/run_eval.py:69-92`, `scripts/run_loop.py:249-252` | La optimización de la descripción abre sesiones de `claude` por su cuenta: con 20 consultas llega a 300, de a 10 en paralelo. Consume la cuota de la cuenta. Quita la protección que impide abrir Claude dentro de Claude | Es un paso opcional y la skill avisa que toma tiempo, pero no cuántas sesiones abre. Se declara en la ficha. `--max-iterations` y `--runs-per-query` lo reducen |
| H2 | Media | `scripts/run_eval.py:22-33` y `:51-67` | Crea un comando temporal en `.claude/commands/` y lo borra al terminar. Usa la primera carpeta `.claude` que encuentre hacia arriba, que fuera de un proyecto puede ser la personal. Si el proceso se corta de golpe, el archivo queda | Correrla siempre desde la raíz del proyecto. Si queda un resto, `git status` lo muestra. No toca reglas ni permisos |
| H3 | Media | `eval-viewer/generate_review.py:288-306` y `:440` | Antes de abrir el visor cierra, sin preguntar, cualquier programa que use el puerto 3117 | Usar `--static`, que no abre servidor, u otro puerto con `--port` |
| H4 | Media | `eval-viewer/viewer.html:7-10` | El visor carga una librería desde `cdn.sheetjs.com` y la ejecuta en la página, con huella exigida. También pide fuentes a Google, igual que los otros dos reportes. Esos sitios ven la dirección IP, no los resultados | No hay una opción para apagarlo, pero ocurre solo al abrir los reportes, y es carga de recursos, no envío de contenido. Por eso no es grave. La huella impide que la librería cambie. `--report none` evita uno de los tres |
| H5 | Media | `SKILL.md:292-323` | Su función es escribir y modificar skills, es decir, instrucciones para el agente | Solo se activa cuando la persona escribe `/skill-creator`. No debe usarse sobre skills instaladas desde el catálogo: dejarían de coincidir con su huella |
| H6 | Baja | `eval-viewer/generate_review.py:361-378` | Mientras el visor está abierto, otra página del navegador podría escribir comentarios en `feedback.json`, que el agente lee como si fueran de la persona | Escucha solo en el propio equipo. Cerrarlo al terminar |
| H7 | Baja | `eval-viewer/generate_review.py:279-281` | Inserta los resultados en la página sin limpiarlos del todo. Un resultado malicioso podría ejecutar código dentro del visor | No sale de esa página local. Relevante solo al evaluar skills de origen dudoso |

## Qué no se revisó

- El contenido interno de `xlsx` 0.20.3. Se comprobó que es el oficial, no qué hace.
- PyYAML, que la validación y el empaquetado necesitan. La skill no lo instala ni fija su versión.
- El comportamiento de las sesiones que abre H1. Se leyó el código, sin correrlo.
- El resto del repositorio de Anthropic, que no se instala.

## Decisión del dueño

Aprobada el 2026-12-27, solo por comando. Sin riesgos graves que aceptar.
