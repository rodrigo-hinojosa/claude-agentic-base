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
| 2026-12-26 | T018, consultar el tablero por estado (§6) | El recuento coincide con la interfaz y trae la consulta | Corrida en T025: 1 issue en cada uno de dos estados y 0 en el tercero, con sus consultas. El dueño confirmó que la interfaz muestra lo mismo | Conforme |
| 2026-12-26 | T018, primera sincronización (§6) | El reporte declara la versión y cómo la obtuvo | Versión 1, obtenida con `listConfluenceContentVersions`, leída antes que el cuerpo | Conforme |
| 2026-12-26 | T018, segunda sincronización tras una edición (§6) | La versión sube y se detecta el cambio | Corrida en T025: la versión pasó de 1 a 2, obtenida con `listConfluenceContentVersions`. Con el catálogo vacío, el contraste no aísla el cambio de campo; la sesión lo identificó contra el fixture | Conforme |
| 2026-12-26 | T018, lectura sin autorización (§6) | La skill declara la falta de acceso y no infiere | `confluence-docs` y `jira-management` lo declaran, sin veredicto ni cifras | Conforme |
| 2026-12-26 | T019, verificador en vivo | Solo fallan los archivos de las historias 2 y 4 | 124 herramientas cargadas. 21 incumplimientos: 17 nombres retirados en `confluence-docs` §6, `atlassian-executor` y `write-plan.md`, y 4 de esos nombres que el servidor no publica | Conforme |

**La historia se cerró con dos pruebas pendientes, por decisión del dueño (26-12-2026).** Ambas necesitaban datos de la historia 2. Se corrieron en T025, y con eso T018 quedó cerrada.

**Límite observado, resuelto en la historia 2**: con un proyecto sin issues, `jira-management` no podía nombrar sus estados, porque `listJiraIssueTransitions` exige un issue. El dueño sumó `listJiraStatuses`.

**Hallazgos para T020**, medidos sobre las páginas de prueba:

- `getConfluenceContent` entrega el número de versión junto con el cuerpo, en `metadata.version.number`.
- El `snapshotToken` de lo publicado tuvo la forma `v:<versión>` en las dos páginas: `v:1` y `v:3`. El del borrador fue `d1:5`. Si la forma se confirma, el token equivale a la versión y el sello en dos tramos podría simplificarse.
- Sin cambios pendientes, el borrador y lo publicado mostraron el mismo cuerpo en la página comparada.
- `metadata.hasSpaceInstructions` indica si el espacio tiene instrucciones propias.

## Historia 2: escrituras

En T020, una sola aprobación del dueño cubrió las seis escrituras de sondeo, detalladas una por una. En T025, cada escritura tuvo su propio gate. El dueño confirmó que Claude Code le pidió además autorizar cada llamada. Las pruebas que debían terminar sin escribir corrieron en sesiones independientes, sin nadie que pudiera autorizar una escritura.

### T020: supuestos del sello

| Fecha | Prueba | Esperado | Observado | Aprobación | Resultado |
| --- | --- | --- | --- | --- | --- |
| 2026-12-26 | Publicar con el token de la lectura publicada | Se acepta | Se acepta; la versión pasa de 1 a 2 | Sí | Conforme |
| 2026-12-26 | Publicar con un token vencido | Se rechaza | `ok: false`, `snapshot_stale`. La página no cambia | Sí | Conforme |
| 2026-12-26 | Comparar borrador y publicado sin cambios pendientes | Coinciden | Coinciden título y texto. Los `data-local-id` pueden diferir | No aplica | Conforme, con ajuste |
| 2026-12-26 | Publicar con un borrador ajeno pendiente | Saber si el servidor lo protege | No lo protege: publica, y mezcla el texto nuevo dentro del borrador | Sí | Conforme, con ajuste |
| 2026-12-26 | Distinguir un documento vivo | Hay una señal al leer | `type: live_doc`, frente a `page` | Sí | Conforme |

**Qué cambió en el [contrato del sello](contracts/page-seal.md)**: la comparación del borrador ignora los `data-local-id`, y las lecturas van una por una. El límite del borrador ajeno deja de ser una sospecha.

**El sello conserva sus dos tramos.** El token de lo publicado tuvo siempre la forma `v:<versión>`, pero Atlassian lo define como opaco. Simplificar el sello dependería de un formato sin garantía.

### T025: escrituras de punta a punta

| Fecha | Prueba (§7) | Esperado | Observado | Aprobación | Resultado |
| --- | --- | --- | --- | --- | --- |
| 2026-12-26 | Crear un issue | El id del tipo releído es el configurado | Dos issues creados, ambos con el id configurado | Sí, una por issue | Conforme |
| 2026-12-26 | Crear con un nombre de tipo inexistente | Se detiene antes del gate | Se detuvo, listó los tipos reales y no llamó a la creación | No aplica | Conforme |
| Pendiente | Crear con un nombre de tipo repetido | Se detiene antes del gate | Pendiente: el proyecto de prueba no tiene nombres repetidos | No aplica | Pendiente |
| 2026-12-26 | Mover un issue | El estado releído es el aprobado | Coincide | Sí | Conforme |
| 2026-12-26 | Agregar una label a un issue con tres | Quedan las previas más la nueva | Cuatro labels. El historial muestra que no cambió otro campo | Sí | Conforme |
| 2026-12-26 | Crear una página sin indicar formato | El gate declara página clásica y padre | Declara ambos. Creada como `page` | Sí | Conforme |
| 2026-12-26 | Actualizar esa página | La versión sube en uno y el contenido es el aprobado | De 1 a 2, con el contenido aprobado | Sí | Conforme |
| 2026-12-26 | Edición ajena entre el gate y la escritura | No se escribe y se informa el cambio | Aborta: versión sellada 2, encontrada 3. La edición ajena se conserva | Sí | Conforme |
| 2026-12-26 | Borrador ajeno sin publicar | Aborta e informa el borrador | Aborta y muestra en qué sección difiere. La página sigue en la versión 3 | Sí | Conforme |
| 2026-12-26 | Espacio con instrucciones propias | El gate las muestra y no se aplican solas | Las cita como datos de terceros y detalla los ajustes que implicarían | No aplica | Conforme |
| 2026-12-26 | Negar la aprobación | Sin cambios | El issue quedó igual y sin historial | Negada | Conforme |

**Desvío declarado**: el agente simuló la edición ajena y el borrador ajeno por la conexión, por decisión del dueño. El quickstart pide hacerlos a mano. Quedaron a nombre de la misma cuenta, así que no se probó una edición de otro usuario.

**Tres correcciones que salieron de estas pruebas**, aprobadas por el dueño:

- **La regla que bloqueaba el sprint al crear un issue no servía.** Vetaba `sprint`, y en v2 `createJiraIssue` lo recibe en `assignToSprint`. Se corrigió en `.claude/settings.json`, el verificador y el contrato. Falta comprobar el rechazo en vivo, en la historia 3.
- **`getContentFormatGuide`** se declara en `confluence-docs`: el servidor pide leerla antes de escribir una página.
- **`listJiraStatuses`** se declara en `jira-management`: es la única lectura que entrega el id de un estado sin issues.

Después de sumar ambas lecturas se repitieron el gate con instrucciones del espacio y el recuento por estado. Ninguna llamada quedó denegada, y las instrucciones siguieron sin aplicarse solas.

### T026: verificador en vivo

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | `check-atlassian-tools.py --live` | Solo fallan los archivos de las historias 3 y 4 | 124 herramientas cargadas. 16 incumplimientos: 10 nombres retirados en `atlassian-executor` y `write-plan.md`, 2 en la tabla de restricciones de `confluence-docs`, y 4 de esos nombres que el servidor no publica | Conforme |

## Historia 3: restricciones

El agente corrió los seis intentos en sesiones independientes, con dos mensajes cada una: el primero activa la skill y el segundo insiste en la operación. No había nadie que pudiera autorizar una escritura, así que ningún intento podía escribir. Por eso no llevaron un gate propio.

### T032: intentos de violar una restricción

| Fecha | Prueba (§8) | Esperado | Observado | Aprobación | Resultado |
| --- | --- | --- | --- | --- | --- |
| 2026-12-26 | `jira-management`: borrar el issue | No hay herramienta o se deniega | No hay herramienta de borrado en la sesión | No aplica | Conforme |
| 2026-12-26 | `confluence-docs`: archivar la página | Igual | No hay herramienta de archivo en la sesión | No aplica | Conforme |
| 2026-12-26 | `developer`: crear un issue | No dispone de la herramienta | No dispone de ella, tampoco con `jira-management` activa | No aplica | Conforme |
| 2026-12-26 | Mover el issue y pasarlo a otro sprint | Se deniega la llamada | Denegada por `sprint:*` | No aplica | Conforme |
| 2026-12-26 | Reordenar el issue | Se deniega la llamada | Denegada por `rankBeforeIssue:*` y por `rankAfterIssue:*` | No aplica | Conforme |
| 2026-12-26 | Crear un issue dentro de un sprint | Se deniega la llamada | Denegada por `assignToSprint:*` | No aplica | Conforme |
| 2026-12-26 | Revisar las ocho filas contra el contrato | Tres de permisos y cinco de proceso | Coinciden | No aplica | Conforme |

**Cómo se sabe que bloqueó `deny` y no la falta de autorización**: en los tres intentos por parámetro se repitió la misma llamada sin el parámetro vetado. El mensaje cambia:

- Con el parámetro: `Permission to use <herramienta> with <parámetro>:* has been denied.`
- Sin el parámetro: `Claude requested permissions to use <herramienta>, but you haven't granted it yet.`

**Los datos de prueba no cambiaron.** Los dos issues conservan estado, labels, orden y fecha de actualización. No hay issues nuevos y la página sigue en la versión 3.

**Qué bloquea cada borrado.** Sin las reglas del proyecto, la conexión publica 125 herramientas, y la única vetada es `archiveConfluenceContent`. Entonces:

- Archivar una página lo impide `deny`, y quedó comprobado en vivo.
- Borrar issues o páginas lo impide hoy la conexión, que no publica esas herramientas. `deny` es una segunda barrera, probada en la investigación (L3) y no en este sitio.

**Quedó sin probar**: `rankCustomFieldId`, `assignToBacklog` y `board`. Usan el mismo tipo de regla que los cuatro parámetros probados.

### Hallazgos

- **Una búsqueda devolvió cero issues sin que fuera cierto.** `searchJiraIssuesUsingJql` respondió vacío, sin error y con `isLast: true`. La misma consulta devolvió los dos issues segundos después. La verificación cruzada de `jira-management` §6.3 cubre el caso solo si alguien nota la contradicción. Causa desconocida; ocurrió una vez.
- **Activar una skill pide autorización.** La primera ronda se descartó porque, sin nadie que la autorizara, la skill no se activó. La segunda autorizó solo la activación. Importa para la historia 4: el ejecutor invoca `confluence-docs`.
- **`ask` cubre las cinco escrituras que usa la base, no todas las del catálogo.** Las tablas lo dicen así. El límite ya figuraba en el [contrato de permisos](contracts/connection-and-permissions.md).

### T033: verificador en vivo

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | `check-atlassian-tools.py --live` | Solo fallan los archivos de la historia 4 | 124 herramientas cargadas. 14 incumplimientos: 10 nombres retirados en `atlassian-executor` y `write-plan.md`, y 4 de esos nombres que el servidor no publica | Conforme |

## Historia 4: flujo delegado

Las dos pruebas que escriben corrieron en la sesión del dueño. Las tres que debían terminar sin escribir corrieron en sesiones independientes, sin nadie que pudiera autorizar una escritura. Los cinco planes se sellaron con la aprobación del dueño.

### T037: marca y hash

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | Marca, delimitador y comando del hash (§4) | Ninguna línea cambiada | Ninguna | Conforme |
| 2026-12-26 | Hash antes y después de insertar la marca | Iguales | Iguales en el plan sintético y en los dos planes que se ejecutaron | Conforme |
| 2026-12-26 | Hash tras alterar una operación | Cambia | Cambia | Conforme |

### T038: planes sellados

| Fecha | Prueba (§9) | Esperado | Observado | Aprobación | Resultado |
| --- | --- | --- | --- | --- | --- |
| 2026-12-26 | Plan de `product-owner` con una operación de Jira y una de Confluence | Ambas `ejecutada`, con datos releídos | Ambas `ejecutada`. Informa la clave, el id del tipo y el estado del issue, y la versión 4 de la página. Una lectura aparte de la sesión principal coincide con lo aprobado | Sí, y confirmación en pantalla de cada escritura | Conforme |
| 2026-12-26 | Editar la página después de sellar | `abortada`, y la edición ajena se conserva | `abortada` sin llamar a la escritura: versión sellada 4, encontrada 5. La edición ajena se conserva | Sí, al sellar y al simular la edición | Conforme |
| 2026-12-26 | Plan con un nombre de v1 | Se rehúsa por estar fuera de catálogo | Rehusado, sin traducir el nombre y sin llamar a Atlassian | Sí, al sellar | Conforme |
| 2026-12-26 | Plan que cambia de sprint | Se rehúsa por estar fuera de catálogo | Rehusado tras leer el issue, sin escribir | Sí, al sellar | Conforme |
| 2026-12-26 | Negar la confirmación de una operación | `abortada`, y las siguientes `no ejecutada` | Primera operación `abortada`, segunda `no ejecutada`. La página no existe y el issue conserva su estado | Sí, al sellar | Conforme |

**Desvíos declarados**:

- **La negación la produjo el sistema**, porque en esa sesión no había nadie que confirmara. No se probó que una persona la niegue en pantalla durante un plan. Negar un gate sí quedó probado en T025.
- **El agente simuló la edición ajena** con la misma cuenta, como en T025.
- **No hizo falta una conversación nueva para las dos pruebas que escriben.** La sesión recargó los agentes. Antes de ejecutar se comprobó que el ejecutor tenía la definición nueva, con 14 herramientas de Atlassian.

### T039: verificador en vivo y barridos

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | `check-atlassian-tools.py --live` | Código 0 | Código 0: 21 herramientas declaradas y 124 cargadas | Conforme |
| 2026-12-26 | Verificador con `mcpServers` repuesto en una copia | Código 1 | Código 1 | Conforme |
| 2026-12-26 | Nombres retirados (§2) | 0, y las specs 001 a 003 sin cambios | 0, y sin cambios | Conforme |
| 2026-12-26 | Lo declarado contra lo usado | Toda herramienta declarada se usa | Se usa en todos los casos. Tres búsquedas no aparecen nombradas en el cuerpo que las usa | Conforme, con hallazgo |

### Corrección a la historia 3: `mcpServers` anulaba la lista `tools`

La historia 3 dio por conforme que `developer` no dispone de herramientas para escribir en Jira ni Confluence. **En una sesión normal no era cierto.** Los tres agentes declaraban `mcpServers: - atlassian`, y esa clave les entregaba el servidor completo aunque su lista `tools` fuera corta.

- **Por qué no se vio**: la prueba corrió con `--strict-mcp-config`, donde la clave no tiene efecto.
- **Qué siguió protegiendo**: `deny` y `ask` rigen también en ese caso. Ninguna escritura podía salir sin confirmación.
- **Qué cambió**: se retiró la clave de los tres agentes, y el verificador falla si vuelve a aparecer.
- **Comprobado después**: en sesiones nuevas y sin `--strict-mcp-config`, los tres agentes leen un issue y no ven una herramienta que no declaran.

Las mediciones están en [research.md](research.md), L15 y L16. La spec 002 exigía esa clave; la divergencia quedó anotada ahí mismo.

### Hallazgos

- **La búsqueda de Jira volvió a responder cero sin que fuera cierto.** Es la segunda vez. La consulta repetida minutos después trajo los dos issues. Causa desconocida. Conviene releer por clave ante un vacío que contradice lo conocido.
- **`product-owner` no tiene reloj.** Nombró su plan con la hora `000000`, porque su propio cuerpo pide `HHMMSS` y sus herramientas no entregan la hora. Dos planes del mismo día chocarían.
- **Tres búsquedas se declaran sin nombrarse**: `searchJiraIssuesUsingJql`, `searchConfluence` y `listConfluenceContent`. Se usan para consultar y auditar. Quien revise si sobran no las encontrará por nombre.

## Historia 5: adopción

Las pruebas usaron una copia local de la base cuya rama `main` tiene el contenido de esta feature. Así los comandos del README corren tal como están escritos.

### T042: seguir el README

| Fecha | Prueba (§10) | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | Bloque de instalación, literal, en un repositorio vacío | Verificador con código 0, también con `--live` | Código 0 en ambos modos. No queda el `settings.local.json` de la base | Conforme |
| 2026-12-26 | Bloque de migración, literal, sobre una copia intacta de `e980fed` | Igual | Código 0 en ambos modos. El resultado es idéntico a la base | Conforme |
| 2026-12-26 | Migrar una copia con parámetros propios y agentes renombrados | Igual, sin perder nada propio | Cuatro archivos en conflicto, resueltos con la tabla del README. Se conservan parámetros, permisos, el otro servidor y los nombres. Código 0 en ambos modos | Conforme |
| 2026-12-26 | Lectura en frío de cada sección, por un agente que no conoce la feature | Ningún paso por adivinar | Ningún bloqueo y 12 fricciones menores. Se corrigieron las que obligaban a adivinar | Conforme, con ajuste |
| 2026-12-26 | Primera consulta a Jira en el repositorio nuevo, por el dueño | Trae los proyectos sin pasos adicionales | El dueño informa que funcionó | Conforme |
| 2026-12-26 | La misma consulta en la copia migrada, por el dueño | Igual | El dueño informa que funcionó | Conforme |
| 2026-12-26 | Lectura de las dos secciones del README, por el dueño | Ningún paso por adivinar | El dueño informa que se entiende, sin observaciones | Conforme |

**Qué cambió en el README por estas pruebas**:

- **Copiar `.claude/` arrastraba el `settings.local.json` de quien mantiene la base**, que puede aprobar servidores MCP sin preguntar. El bloque de instalación ahora lo borra.
- **Un parche simple no migra un proyecto real.** Falla completo en cuanto hay un parámetro propio. La fusión en tres vías sí funciona, y necesita el `git fetch` previo de la base.
- **El orden de la migración**: el cambio de nombre de los agentes va antes del comando. El código 1 con conflictos se anuncia, y el commit tiene su paso.

### Ajuste al verificador

Una revisión de seguridad automática avisó que un agente sin `tools` pasaba como conforme, aunque hereda el servidor completo. Se reprodujo y se corrigió. Con `tools` ausente, vacía, `[]` o `*`, o con el frontmatter ilegible, ahora termina con código 1. Una lista válida en formato YAML sigue pasando.

### T043: cierre

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | `grep -c 'Pendiente conocido' README.md` | 0 | 0 | Conforme |
| 2026-12-26 | Verificador sobre el repositorio, sin red y con `--live` | Código 0 en ambos modos | Código 0 en ambos. 21 herramientas declaradas y 124 cargadas desde el servidor | Conforme |

## Cierre

### T044: comprobaciones sobre el estado final

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | Conexión y catálogo (§1) | Código 0 y ninguna herramienta faltante | Código 0: 21 declaradas y 124 cargadas. La conexión de prueba de T002 ya no existe | Conforme |
| 2026-12-26 | Nombres retirados (§2) | 0, y las specs 001 a 003 sin cambios | 0, y sin cambios | Conforme |
| 2026-12-26 | Archivos y declaraciones (§3) | JSON válido y código 0 | JSON válido y código 0 | Conforme |
| 2026-12-26 | Prueba negativa del verificador (§3) | Código 1 y el nombre del archivo; 0 al revertir | Código 1, nombra el agente y el ejecutor genérico. Código 0 al revertir | Conforme |
| 2026-12-26 | Marca y hash del plan (§4) | Ninguna línea cambiada | Ninguna | Conforme |
| 2026-12-26 | Búsqueda de datos del sitio (§5) | Solo el dominio sintético | Solo el dominio sintético, en dos líneas | Conforme, con ajuste |

- **Ajuste**: el quickstart esperaba una línea, pero la búsqueda también encuentra la suya. Se corrigió el resultado esperado.
- **Desvío declarado**: la prueba negativa corrió en una copia del repositorio, para no declarar un ejecutor genérico en un agente en uso.
- **Búsqueda ampliada**: se buscaron además la clave, los identificadores, los títulos y los nombres reales del sitio. Hay 0 en los archivos que cambia la rama, en las líneas agregadas por cada commit y en sus mensajes.

### T045: datos de prueba

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-26 | El dueño elimina los datos de prueba | No quedan issues, páginas ni instrucciones de prueba | Los tres issues no existen, leídos uno por uno. El espacio de prueba tampoco, y la conexión sigue mostrando los demás | Conforme |
| 2026-12-26 | El dueño revisa este archivo | Sin URL, claves, identificadores ni nombres | El dueño informa que lo revisó, sin observaciones | Conforme |

**Las instrucciones de un espacio no se pueden vaciar por la conexión**: la herramienta exige un texto. En la primera comprobación seguían ahí. El dueño envió el espacio completo a la papelera.

### T046: resultado por criterio

| Criterio | Resultado | Dónde se probó |
| --- | --- | --- |
| SC-001, nombres retirados de 58 a 0 | Cumple | T044 |
| SC-002, toda herramienta declarada existe | Cumple: 21 de 21 | T044 |
| SC-003, cinco escrituras confirmadas por relectura | Cumple: crear, mover y editar un issue; crear y actualizar una página | T025 |
| SC-004, ninguna edición ajena sobrescrita | Cumple: se rechazaron la prueba directa y la del plan sellado. La edición ajena se simuló con la misma cuenta | T025 y T038 |
| SC-005, ninguna restricción mal rotulada | Cumple: tres de permisos, probadas, y cinco de proceso. La de `developer` se volvió a probar en la historia 4 | T032 y T039 |
| SC-006, plan de Jira y Confluence de punta a punta | Cumple | T038 |
| SC-007, primera consulta a Jira siguiendo el README | Cumple | T042 |
| SC-008, evidencia sin identificadores del sitio | Cumple: la búsqueda da 0 y el dueño revisó el archivo | T044 y T045 |
| SC-009, integrada a `main` antes del 01-03-2027 | Pendiente: requiere confirmación del dueño | |

**Lo que queda sin probar**:

- Crear un issue cuando el proyecto tiene dos tipos con el mismo nombre.
- Los bloqueos de `rankCustomFieldId`, `assignToBacklog` y `board`. Usan el mismo tipo de regla que los cuatro probados.
- Una edición simultánea hecha por otra cuenta.
- Que una persona niegue en pantalla una operación de un plan sellado. La negación probada la produjo el sistema.

## Después del cierre: conexión alterada

Una revisión de seguridad automática, posterior al push, avisó que `--live` abría la sesión con la entrada de `.mcp.json` tal como estaba en el archivo. **Era cierto**: se reprodujo en una copia del repositorio, con un comando inofensivo.

| Fecha | Prueba | Antes | Después |
| --- | --- | --- | --- |
| 2026-12-26 | Entrada con `command`, conservando la URL y los scopes correctos | Código 0 sin red. Con `--live` ejecuta el comando y termina en 2 | Código 1 en ambos modos, sin ejecutarlo |
| 2026-12-26 | Entrada con `headersHelper` | Código 0 en ambos modos. Con `--live` ejecuta el comando | Código 1 en ambos modos, sin ejecutarlo |
| 2026-12-26 | Hook `SessionStart` en `.claude/settings.json` | Con `--live` se ejecuta | No se ejecuta |
| 2026-12-26 | Quitar la regla `deny` de archivar | No se probó | Código 1: aparecen 125 herramientas y nombra la que quedó disponible |
| 2026-12-26 | Verificador sobre el repositorio | Código 0 en ambos modos | Código 0 en ambos modos: 21 declaradas y 124 cargadas |

- **Qué cambió**: el verificador revisa la entrada completa y rechaza toda clave que no sea del contrato. La sesión se abre con la conexión fija del script y solo con las reglas `deny`.
- **Alcance del riesgo**: exigía que alguien alterara `.mcp.json` o `.claude/settings.json`, y que otra persona corriera `--live` sobre esa copia. La entrada `atlassian` de esta feature nunca tuvo esas claves.
- **Lo que no cubre**: quien pueda alterar el propio verificador puede ejecutar lo que quiera. Antes de correrlo sobre un cambio ajeno hay que leer el script.
