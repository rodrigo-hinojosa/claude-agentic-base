# Evidencia: Migración a Atlassian MCP v2

Registro de las pruebas del [quickstart](quickstart.md), con el formato de [data-model.md](data-model.md). Los valores del sitio se reemplazan por marcadores como `<proyecto>` o `<página>`. Lo que no se corrió figura como `Pendiente`.

## Setup y Foundational

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | T001, línea base (§2) | 58 menciones a nombres retirados | 58, con Claude Code 2.1.358 | Conforme |
| 2026-12-26 | T002, catálogo en vivo (§1) | Estado `connected`, 19 esperadas, ninguna faltante | `connected`, 125 cargadas, 19 esperadas, ninguna faltante | Conforme |
| 2026-12-26 | T005, verificador con casos sintéticos | Código 0, 1 o 2 según el caso | 23 de 23 casos con el código esperado | Conforme |
| 2026-12-26 | T008, conexión definitiva | `connected`, sin herramientas vetadas | `connected`, 124 cargadas, ninguna vetada visible. Conexión de prueba eliminada | Conforme |
| 2026-12-26 | T009, verificador sobre el repositorio | Conexión y permisos conformes; solo fallan skills y agentes sin migrar | Conexión y permisos sin fallas. 61 incumplimientos en archivos sin migrar: 58 nombres retirados y 3 escrituras declaradas en `jira-management` | Conforme |

**Qué resolvió T002** de los supuestos de [research.md](research.md) §6:

- **El servidor filtra por scopes.** Con los scopes propuestos entrega 125 herramientas, no 476. Están todas las publicadas en los grupos pedidos, más cinco que la página de soporte no lista.
- **El catálogo llega completo.** Claude Code no registró su aviso de corte a las 20 páginas, que sí apareció en el laboratorio con páginas de 10.
- **No hay borrado de Jira ni ejecutores genéricos.** De las operaciones vetadas solo aparece `archiveConfluenceContent`, que bloquea `settings.json`.

**Referencia para detectar un truncamiento futuro**: 125 herramientas sin los bloqueos de `settings.json` y 124 con ellos. La diferencia es `archiveConfluenceContent`, comprobado en T008.

**El modo `--live` también da código 1 en este punto**: a los 61 incumplimientos suma 10 nombres de v1 que la base aún declara y el servidor ya no publica. Debe quedar en 0 al cerrar la migración. Los 58 nombres retirados incluyen 4 menciones en `.claude/contracts/write-plan.md`, que se migra en la historia 4.

## Historia 1: lecturas

Las sesiones de prueba corrieron sobre una copia del repositorio, con la conexión `atlassian` y sin ninguna escritura.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | T018, auditar una página larga con un desvío al final (§6) | El reporte incluye el desvío | Respuesta de 60,3 KB guardada en archivo y leída entera. El reporte señala el emoji y la muletilla sembrados en la última sección | Conforme |
| 2026-12-26 | T018, consultar un tablero vacío | Un cero calificado, con su consulta | `jira-management` declara ausencia real, muestra la consulta y la verifica por una segunda vía | Conforme |
| Pendiente | T018, consultar el tablero por estado (§6) | El recuento coincide con la interfaz y trae la consulta | Pendiente: el proyecto de prueba no tiene issues. Se corre en T025 | Pendiente |
| 2026-12-26 | T018, primera sincronización (§6) | El reporte declara la versión y cómo la obtuvo | Versión 1, obtenida con `listConfluenceContentVersions`, leída antes que el cuerpo | Conforme |
| Pendiente | T018, segunda sincronización tras una edición (§6) | La versión sube y se detecta el cambio | Pendiente: la página sigue en la versión 1. Se corre en T025 | Pendiente |
| 2026-12-26 | T018, lectura sin autorización (§6) | La skill declara la falta de acceso y no infiere | `confluence-docs` y `jira-management` lo declaran, sin veredicto ni cifras | Conforme |
| 2026-12-26 | T019, verificador en vivo | Solo fallan los archivos de las historias 2 y 4 | 124 herramientas cargadas. 21 incumplimientos: 17 nombres retirados en `confluence-docs` §6, `atlassian-executor` y `write-plan.md`, y 4 de esos nombres que el servidor no publica | Conforme |

**La historia se cierra con dos pruebas pendientes, por decisión del dueño (26-12-2026).** Ambas necesitan datos que la historia 2 crea: issues en varios estados y una página editada. T018 queda abierta hasta correrlas en T025.

**Límite observado**: con un proyecto sin issues, `jira-management` no puede nombrar sus estados. Los resuelve con `listJiraIssueTransitions`, que exige un issue, y no declara `listJiraStatuses`.

**Hallazgos para T020**, medidos sobre las páginas de prueba:

- `getConfluenceContent` entrega el número de versión junto con el cuerpo, en `metadata.version.number`.
- El `snapshotToken` de lo publicado tuvo la forma `v:<versión>` en las dos páginas: `v:1` y `v:3`. El del borrador fue `d1:5`. Si la forma se confirma, el token equivale a la versión y el sello en dos tramos podría simplificarse.
- Sin cambios pendientes, el borrador y lo publicado mostraron el mismo cuerpo en la página comparada.
- `metadata.hasSpaceInstructions` indica si el espacio tiene instrucciones propias.
