# Análisis de seguridad: webapp-testing

- **Skill**: webapp-testing
- **Repositorio**: https://github.com/anthropics/skills
- **Commit**: 719bc4d770751e89b8937629f83a2f87bcdef070
- **Versión**: 2026-12-22, rama principal. El repositorio no publica versiones
- **Huella**: 284e5470eeabe0cd761e71869b823b7305b6e22cf1ca071eb92ddac5b165efd7
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Guía para probar una aplicación web local con Playwright y Python. Trae un script que levanta los servidores que se le indiquen, corre una prueba y los detiene. No envía datos, no descarga nada por su cuenta y no lee claves. Se propone aprobarla.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí | 6 archivos, 4 avisos. Dos quedaron como H1 |
| 2. Búsqueda por categoría | Sí | 6 archivos de texto. Las únicas direcciones son `localhost` y la de la licencia |
| 3. Lectura | Sí | Los 6 archivos, completos |
| 4. Comparación con el paquete oficial | No aplica | No incluye código de terceros. Playwright se instala aparte |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| TM1 y AST4, ejecución por la terminal | `scripts/with_server.py:69` | Se confirma. Ver H1 |
| AST4, ejecución de un proceso | `scripts/with_server.py:88` | Es el comando de prueba que se le entrega. Mismo caso que H1, sin pasar por la terminal |
| LP3, no declara herramientas | `SKILL.md:1` | Se descarta como riesgo. Sin esa lista, Claude Code pide los permisos de siempre |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Media | `scripts/with_server.py:69-74` | Ejecuta en la terminal el texto que reciba en `--server`. Autorizar este script equivale a autorizar cualquier comando | Claude Code muestra el comando completo antes de correrlo. No conviene autorizar el script de forma permanente |
| H2 | Baja | `SKILL.md:14` y `:85` | Pide usar los scripts sin leerlos antes. En una skill sin revisar, eso escondería lo que hacen | El script se leyó completo en este análisis, y la huella asegura que se instala ese mismo |
| H3 | Baja | `scripts/with_server.py:91-101` | Al terminar detiene la terminal que abrió. Un servidor lanzado con `cd … && …` puede quedar corriendo | Revisar los puertos si una prueba siguiente falla. Inferido de la lectura, no probado |
| H4 | Baja | `examples/console_logging.py:31`, `examples/static_html_automation.py:17` y `:29` | Los ejemplos escriben en carpetas que no existen en un equipo normal | Fallan sin causar daño. Hay que cambiar la ruta |

## Qué no se revisó

- Playwright y el navegador Chromium que descarga al instalarse. La skill los necesita, pero no los instala ni fija su versión.
- Las páginas que se visiten con ella. El navegador ejecuta el código de esas páginas.
- El resto del repositorio de Anthropic, que no se instala.

## Decisión del dueño

Aprobada el 2026-12-27. Sin riesgos graves que aceptar.
