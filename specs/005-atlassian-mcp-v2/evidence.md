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
