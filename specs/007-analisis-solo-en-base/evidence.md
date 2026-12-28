# Evidencia: Análisis de seguridad solo en la base

Registro de las pruebas del [quickstart](quickstart.md) y de las decisiones del dueño. No lleva rutas del equipo ni datos de la configuración personal. Lo que no se corrió figura como `Pendiente`.

## Línea base

Tomada el 28-12-2026, antes de cambiar el script.

| Dato | Valor |
| --- | --- |
| Punto de partida | `a7313c4`, igual a `main` |
| Herramientas | Python 3.9.6, Git 2.53.0, Claude Code 2.1.358, Node 22.22.2 |
| Pruebas del catálogo | 149, todas pasan |
| Peso de la copia en `c30b88d`, sin catálogo | 912.833 bytes en 123 archivos |
| Peso de la copia en `a7313c4` | 1.111.304 bytes en 138 archivos: agrega 198.471 bytes, con 11 análisis |

El peso es la suma de los archivos que entrega `git archive <commit> .claude .specify .mcp.json .worktreeinclude`. Git 2.50.1 de Apple da lo mismo.

## Setup y Foundational

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-28 | T001, suites existentes | Pasan | Catálogo, 149 de 149. `visual-docs`, 4 de 4. `check-atlassian-tools.py` y `validate`, conformes | Conforme |
