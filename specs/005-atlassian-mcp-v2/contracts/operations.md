# Contrato: operaciones, declaraciones y restricciones

Fija qué operaciones de v2 usa la base, con qué parámetros y quién las declara. Decisiones D4, D5 y D9 a D14 de [research.md](../research.md).

## Equivalencias

| Nombre en v1 | Nombre en v2 | Diferencia que obliga a cambiar el uso |
| --- | --- | --- |
| `getConfluencePage` | `getConfluenceContent` | Entrega un resumen salvo `detail: full` |
| `getPagesInConfluenceSpace` | `listConfluenceContent` | Lista un tipo de contenido por llamada |
| `searchConfluenceUsingCql` | `searchConfluence` | Ya no se usa para obtener la versión |
| `getConfluenceSpaces` | `listConfluenceSpaces` | Ninguna relevante |
| `createConfluencePage` | `createConfluenceContent` | Exige `contentType` y padre |
| `updateConfluencePage` | `updateConfluenceContent` | Exige `snapshotToken` |
| `getConfluencePageDescendants` | Se retira | Declarada sin uso |
| `getVisibleJiraProjects` | `listJiraProjects` | Ninguna relevante |
| `getJiraProjectIssueTypesMetadata` | `listJiraProjectIssueTypesMetadata` | Se pagina hasta el total |
| `getTransitionsForJiraIssue` | `listJiraIssueTransitions` | Ninguna relevante |

Se incorporan `listConfluenceContentVersions`, `getConfluenceSpace`, `getContentFormatGuide`, `listJiraIssueChangelogs` y `listJiraStatuses`. Conservan su nombre `getAccessibleAtlassianResources`, `getJiraIssue`, `searchJiraIssuesUsingJql`, `getJiraIssueTypeMetaWithFields`, `createJiraIssue`, `editJiraIssue` y `transitionJiraIssue`.

Total declarado por la base: **21 herramientas**, 16 de lectura y 5 de escritura. El diseño original traía 19. El dueño sumó `getContentFormatGuide` y `listJiraStatuses` el 26-12-2026, porque las pruebas de T025 mostraron que hacían falta.

## Herramientas declaradas por artefacto

Las columnas indican dónde se declara cada una. `R` es una lectura declarada y `E` una escritura.

| Herramienta | `confluence-docs` | `jira-management` | `development-repositories` | `product-owner` | `developer` | `atlassian-executor` |
| --- | --- | --- | --- | --- | --- | --- |
| `getAccessibleAtlassianResources` | R | R | R | R | R | R |
| `getConfluenceContent` | R | | R | R | R | R |
| `listConfluenceContentVersions` | R | | R | R | R | R |
| `getConfluenceSpace` | R | | | R | R | R |
| `listConfluenceSpaces` | R | | | | | |
| `getContentFormatGuide` | R | | | | | R |
| `listConfluenceContent` | | | | R | | |
| `searchConfluence` | | | | R | R | |
| `getJiraIssue` | | R | | R | R | R |
| `searchJiraIssuesUsingJql` | | R | | R | R | |
| `listJiraIssueTransitions` | | R | | R | R | R |
| `getJiraIssueTypeMetaWithFields` | | R | | R | R | R |
| `listJiraProjectIssueTypesMetadata` | | R | | R | R | R |
| `listJiraProjects` | | R | | | | |
| `listJiraIssueChangelogs` | | R | | | | |
| `listJiraStatuses` | | R | | | | |
| `createJiraIssue` | | En el cuerpo | | | | E |
| `editJiraIssue` | | En el cuerpo | | | | E |
| `transitionJiraIssue` | | En el cuerpo | | | | E |
| `createConfluenceContent` | En el cuerpo | | | | | E |
| `updateConfluenceContent` | En el cuerpo | | | | | E |

- **"En el cuerpo"**: la skill usa la escritura y la nombra en sus instrucciones, pero no la lista en `allowed-tools`. Listarla la ejecutaría sin confirmación.
- Las herramientas que no son de Atlassian (`Read`, `Grep`, `Bash` y demás) no cambian en ningún artefacto.
- `visual-docs` no declara ninguna de Atlassian.

## Uso por operación

| Operación | Obligatorio | Prohibido |
| --- | --- | --- |
| Leer una página para auditar, sincronizar o editar | `detail: full` | Dar un veredicto sobre un resumen o una lectura cortada |
| Leer un issue para auditar o editar | `view: full` | Editar a partir de la vista por defecto |
| Consultar el tablero | JQL declarada en el reporte y paginar hasta la última página | Presentar como exacto un recuento aproximado |
| Crear un issue | Nombre del tipo único en el proyecto; relectura que confirme el id | `assignToSprint`; el campo Sprint dentro de `fields` |
| Editar un issue | Leer, componer, escribir y releer; verificar por conjunto | Parámetros `rank*`; el campo Sprint dentro de `fields` |
| Mover un issue | Transición resuelta en vivo; relectura del estado | `sprint`, `assignToBacklog`, `board` |
| Crear una página | `contentType: page`, padre declarado, ambos en el gate | Otro formato sin pedido explícito |
| Actualizar una página | [Protocolo del sello](page-seal.md) | Reintentar con un token nuevo |

**Forma de `fields` en v2**: una lista de objetos con `id`, `name` o `key` y su `value`. Reemplaza el valor completo, igual que en v1. El ejemplo de `jira-management` §7 se reescribe con esta forma.

**Tipo de issue ambiguo**: antes del gate, `listJiraProjectIssueTypesMetadata` debe devolver un solo tipo con el nombre configurado y su id debe coincidir. Con cero, con dos o más, o con otro id, la skill lo declara y no crea. Si el id releído después de crear no coincide, se informa como fallo y no se borra nada.

## Restricciones

Las ocho que hoy se rotulan de permisos:

| Artefacto | Restricción | Garantía nueva | Qué la sostiene |
| --- | --- | --- | --- |
| `confluence-docs` | No borrar páginas | **Permisos** | `deny` de borrado y archivo en `.claude/settings.json` |
| `jira-management` | No borrar issues | **Permisos** | El mismo `deny`; además, el scope de borrado no se solicita |
| `developer` | No escribir en Jira ni Confluence | **Permisos** | Su lista `tools`, que en un subagente sí restringe |
| `confluence-docs` | No escribir en Jira | **Proceso** | Instrucción; la regla `ask` pide confirmación |
| `jira-management` | No tocar Confluence | **Proceso** | Instrucción; `ask` cubre las escrituras, no las lecturas |
| `development-repositories` | No escribir en Confluence | **Proceso** | Instrucción; `ask` pide confirmación |
| `development-repositories` | No operar Jira | **Proceso** | Instrucción; `ask` cubre las escrituras, no las lecturas |
| `visual-docs` | No tocar Confluence ni Jira | **Proceso** | Instrucción; `ask` cubre las escrituras, no las lecturas |

- La nota que define `Permisos` en `development-repositories` §8 se corrige. En una skill lo sostiene `deny` en `.claude/settings.json`; en un subagente, también su lista `tools`.
- Una restricción respaldada por `settings.json` nombra ese archivo, porque quien copie la skill sin él pierde la garantía.
- `visual-docs` sobre la red y `jira-management` sobre producir archivos tienen el mismo defecto y quedan fuera de alcance, según la spec.

## Catálogo del plan de escritura

Cambios en `.claude/contracts/write-plan.md`. La marca, el delimitador y el comando del hash no se tocan.

| Fila | Herramientas admitidas | Cambios en los invariantes |
| --- | --- | --- |
| `board-gestion` | `createJiraIssue`, `transitionJiraIssue`, `editJiraIssue` | El plan porta id y nombre del tipo, con la comprobación de nombre único. En una edición, también el valor del campo al componer: si cambió, el ejecutor aborta (agregado en T034, por FR-010) |
| `board-secundario` | `createJiraIssue`, `transitionJiraIssue` | Lo mismo |
| `confluence` | `createConfluenceContent`, `updateConfluenceContent`, vía `confluence-docs` | Versión esperada, formato y padre al crear, instrucciones del espacio transcritas |

- **Fuera de catálogo**: nombres de v1, reordenar, cambiar de sprint o mover al backlog. Se rehúsa esa operación con su motivo.
- **Confirmación por operación**: el sistema la pide al ejecutar cada escritura. Si el dueño la niega, la operación queda `abortada` y las siguientes `no ejecutadas`.
- **Se agregan a los motivos de aborto**: token rechazado, borrador ajeno, instrucciones del espacio cambiadas y tipo de issue ambiguo.
