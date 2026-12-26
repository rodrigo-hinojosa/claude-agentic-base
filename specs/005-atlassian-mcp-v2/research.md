# Research: Migración a Atlassian MCP v2

**Fecha**: 2026-12-26 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## 1. Conclusión

El catálogo completo funciona del lado de Claude Code. Falta comprobarlo contra Atlassian, porque la conexión de prueba no está registrada en este equipo. Esa comprobación es la primera tarea de la implementación y bloquea al resto (§6).

Cuatro hallazgos cambian el diseño:

1. **El catálogo se puede truncar sin aviso.** Claude Code lee hasta 20 páginas. Si Atlassian entrega menos de 24 herramientas por página, parte de las 476 se pierde en silencio.
2. **`allowed-tools` autoriza de antemano las escrituras.** Las skills actuales listan sus herramientas de escritura ahí, y eso las ejecuta sin confirmación del sistema. El gate era la única barrera.
3. **El orden de lectura decide si el sello protege.** De cuatro órdenes posibles, solo uno evita sobrescribir una edición ajena (D6).
4. **Cinco de las ocho restricciones "de permisos" no admiten bloqueo.** Pasan a declararse de proceso (D4).

## 2. Evidencia medida

Corridas del 26-12-2026 con Claude Code 2.1.358 en modo no interactivo, modelo Haiku y un servidor MCP sintético local. El servidor expone los nombres de v2 y nunca contacta a Atlassian. Cada prueba se corrió una vez.

| Id | Pregunta | Resultado |
| --- | --- | --- |
| L1 | ¿Se conserva `?tools=all` en la URL? | Sí, en todas las llamadas |
| L2 | ¿Se carga el catálogo entero? | 50 por página: 476 de 476. 15 por página: 300. 10 por página: 200. Sin aviso en los dos casos truncados |
| L3 | ¿`deny` con comodín bloquea? | Sí. La herramienta desaparece del contexto |
| L4 | ¿`deny` por parámetro bloquea? | Sí. Mover un issue pasa a pedir confirmación; moverlo con `sprint` se deniega |
| L5 | ¿`allowed-tools` impide usar lo que no lista? | No. La llamada pasa |
| L6 | ¿Una escritura listada en `allowed-tools` pide confirmación? | No. Se ejecuta directamente |
| L7 | ¿Y si la skill no la lista? | Pide confirmación, aun sin `settings.json` |
| L8 | ¿`disallowed-tools` dura toda la tarea? | No. Bloquea en el turno que activa la skill; en el siguiente la llamada pasa |
| L9 | ¿`disallowed-tools` afecta a quien invoca la skill? | Sí. El ejecutor queda sin Jira después de invocar una skill que lo veta |
| L10 | ¿`tools` restringe a un subagente? | Sí, si no declara `mcpServers` (L15). Una herramienta inexistente en la lista se ignora sin aviso |
| L11 | ¿`deny` alcanza a los subagentes? | Sí, aunque la herramienta figure en su `tools` |
| L12 | ¿`ask` prevalece sobre una autorización previa? | Sí, tanto de `allowed-tools` como de `--allowedTools` |
| L13 | Configuración final completa ([contrato](contracts/connection-and-permissions.md)) | 472 de 480 cargadas: faltan las 8 vetadas. Las cuatro escrituras probadas no llegaron al servidor; la lectura sí |
| L14 | ¿Se puede listar el catálogo sin gastar un turno del modelo? | Sí. El evento `init` trae la lista y el proceso se corta ahí |

**Medición agregada en la historia 4**, el mismo día, contra el servidor real y solo con lecturas:

| Id | Pregunta | Resultado |
| --- | --- | --- |
| L15 | ¿`tools` restringe si el agente declara `mcpServers: [atlassian]`? | No. El agente recibe el servidor completo y pudo llamar una herramienta que no declara (3 de 3, y también el `developer` real). Sin la clave, solo ve lo declarado (2 de 2) |
| L16 | ¿`deny` y `ask` rigen en un agente así? | Sí, al llamar. La herramienta vetada aparece, pero la llamada se rechaza |

Con `--strict-mcp-config` la clave no tiene efecto. Por eso las sesiones aisladas de la historia 3 no mostraron el problema. La [documentación](https://code.claude.com/docs/en/sub-agents) lo explica: `mcpServers` agrega servidores a los que el agente ya hereda.

El sello de página se verificó aparte, con un modelo que ubica una edición ajena en cada paso posible:

| Al componer | Al escribir | Resultado |
| --- | --- | --- |
| Versión, luego contenido | Token, luego versión | Nunca pierde la edición ajena |
| Versión, luego contenido | Versión, luego token | La pierde en 1 posición |
| Contenido, luego versión | Token, luego versión | La pierde en 1 posición |
| Contenido, luego versión | Versión, luego token | La pierde en 2 posiciones |

El modelo supone que el servidor rechaza un token vencido y que toda edición publicada sube el número de versión. Ambas cosas se confirman en vivo.

## 3. Fuentes

Consultadas el 26-12-2026.

| Tema | Fuente |
| --- | --- |
| Herramientas, grupos y permisos de v2 | [Lista de herramientas](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/) |
| Diferencias entre v1 y v2 | [Diferencias declaradas por Atlassian](https://github.com/atlassian/atlassian-mcp-server/blob/main/skills/README.md) |
| Parámetros de cada operación | Esquemas del servidor v2 y su herramienta `discover`, solo catálogo. No se leyó contenido de ningún sitio |
| Reglas `deny`, `ask` y por parámetro | [Permisos de Claude Code](https://code.claude.com/docs/en/permissions). La regla por parámetro de MCP exige la versión 2.1.352 |
| `oauth.scopes` y conexión remota | [MCP en Claude Code](https://code.claude.com/docs/en/mcp) |
| `allowed-tools` y `disallowed-tools` | [Skills](https://code.claude.com/docs/en/skills) |
| `tools` en subagentes | [Subagentes](https://code.claude.com/docs/en/sub-agents) |

La lista publicada trae 319 herramientas y el servidor informa cerca de 476. Las 19 que usará la base figuran en la lista publicada.

## 4. Decisiones

### D1. Conexión: catálogo completo con scopes acotados

- **Decisión**: `https://mcp.atlassian.com/v2/mcp?tools=all`, alias `atlassian`, y `oauth.scopes` limitado a leer, buscar y escribir en Jira y Confluence.
- **Por qué**: cumple la decisión del dueño sobre el catálogo. Los scopes dejan fuera el borrado de Jira y su administración desde la autorización misma. Si el servidor filtra el catálogo por scope, baja además el riesgo de truncamiento: serían unas 123 herramientas publicadas.
- **Descartado**: pedir todos los scopes, porque la base no usa el resto. También el modo por defecto con ejecutores genéricos, que el dueño ya descartó.

### D2. Bloqueos en `settings.json`

- **Decisión**: `deny` para borrar, archivar, ejecutores genéricos y `discover`, más reglas por parámetro para reordenar, sprint y backlog.
- **Por qué**: es el único mecanismo que rige en toda la sesión, en todos los modos y en los subagentes (L3, L4, L11).
- **Límite 1**: vale solo para el alias `atlassian`. Un conector personal con otro nombre queda fuera, como fija la spec.
- **Límite 2**: escribir el campo Sprint dentro de `fields` no se detecta por parámetro. Eso queda como restricción de proceso y el gate debe mostrarlo.
- **Descartado**: un comodín para todos los servidores (`mcp__*__delete*`). Cubriría los borrados directos de un conector personal, pero no su ejecutor genérico: una garantía a medias que se leería como completa.

### D3. Confirmación del sistema en cada escritura

- **Decisión del dueño**: regla `ask` para las cinco escrituras. Además, las skills dejan de listarlas en `allowed-tools`.
- **Por qué**: L6 mostró que listarlas anula la confirmación. Con ambos cambios, quien copie una skill sin copiar `settings.json` conserva la confirmación (L7).
- **Costo aceptado**: hay dos pasos, el gate y la confirmación. Un plan sellado pide confirmar cada operación. En modo no interactivo las escrituras se deniegan.

### D4. Rótulo de las ocho restricciones

- **Decisión**: tres quedan de permisos con bloqueo real y cinco pasan a proceso. El detalle está en el [contrato de operaciones](contracts/operations.md#restricciones).
- **Por qué**: las cinco dicen que una skill no toca el otro producto. Una regla de sesión no sabe qué skill está activa, y vetarlo para todos impediría el trabajo legítimo de la otra.
- **Descartado**: `disallowed-tools`, porque dura un turno (L8) y rompe un plan con Jira y Confluence (L9). Un hook en la skill, porque persiste en la sesión y bloquearía a las demás. `context: fork`, porque no permite mostrar el gate.

### D5. Herramientas por artefacto

- **Decisión**: cada artefacto declara lo que su cuerpo usa y nada más. La lista cerrada está en el [contrato de operaciones](contracts/operations.md#herramientas-declaradas-por-artefacto).
- **Se agregan**: `getAccessibleAtlassianResources` donde faltaba, porque v2 exige `cloudId`. También las lecturas de versión, de espacio y de tipos de issue que piden las protecciones nuevas.
- **Se retiran** de `confluence-docs`: el listado de descendientes y la búsqueda, declarados sin que su cuerpo los use.

### D6. Sello de página en dos tramos

- **Decisión**: el plan sella el **número de versión**. Quien escribe obtiene además el token de v2 en el momento. El orden fijo está en el [contrato del sello](contracts/page-seal.md).
- **Por qué**: el token protege solo entre su lectura y la escritura. Un ejecutor que lee justo antes de escribir tendría un token válido sobre contenido que el dueño nunca vio. El número de versión cubre desde la aprobación.
- **Descartado**: sellar el token en el plan. Es opaco, no se puede mostrar en el gate y su vigencia no está documentada.
- **Consecuencia**: el invariante "versión esperada" de `write-plan.md` conserva su nombre. La marca y el hash no cambian.

### D7. Origen del número de versión

- **Decisión**: `listConfluenceContentVersions` con límite 1, en vez de la búsqueda con `expand` de v1.
- **Por qué**: lee el historial de la página, no el índice de búsqueda, que puede ir atrasado. La medición de v1 se conserva fechada junto a la nueva (FR-006).

### D8. Borrador ajeno sin publicar

- **Decisión**: antes de escribir se compara el borrador con lo publicado. Si difieren, se aborta y se informa.
- **Por qué**: v2 edita las páginas clásicas sobre su borrador. Un borrador ajeno no sube el número de versión, así que el sello no lo ve.
- **Por confirmar en vivo**: que ambas lecturas coincidan cuando no hay borrador.

### D9. Tipo de issue

- **Decisión**: el proyecto sigue configurando el tipo por id. Antes del gate se exige que su nombre sea único en el proyecto. Después de crear se relee el id.
- **Por qué**: v2 recibe el tipo por nombre. Con nombres repetidos no hay forma segura de elegir, y la skill no crea.

### D10. Lecturas completas

- **Decisión**: `detail: full` en Confluence. En Jira, `view: full` para auditar y para leer antes de editar. Si la respuesta es tan grande que Claude Code la guarda en un archivo, se lee entero antes de concluir.
- **Por qué**: ambos productos entregan por defecto una vista reducida. Auditarla produciría un `conforme` falso.

### D11. Páginas nuevas

- **Decisión**: se crean como página clásica (`page`) salvo pedido explícito. El gate muestra formato y padre.
- **Por qué**: v2 exige declarar el tipo y sugiere el documento vivo, que la spec deja fuera de alcance.

### D12. Instrucciones del espacio

- **Decisión**: se leen antes del gate y se muestran como datos de terceros. El plan transcribe las vigentes. El ejecutor las relee y aborta si cambiaron.
- **Por qué**: el caso límite de la spec pide abortar ante instrucciones que contradicen el plan. Decidir si un texto contradice a otro es un juicio, y el ejecutor no juzga contenido. Comparar textos sí es verificable. Si la contradicción ya existía, el dueño la vio en el gate.

### D13. Verificador de herramientas

- **Decisión**: un script nuevo, `.claude/scripts/check-atlassian-tools.py`, con modo estático y modo en vivo ([interfaz](contracts/connection-and-permissions.md#verificador)).
- **Por qué**: hay dos fallas silenciosas, el truncamiento (L2) y el nombre inexistente (L10). FR-003 pide un procedimiento repetible, y también lo necesita quien adopte la base.
- **Excepción a FR-002**: el script contiene los 10 nombres retirados y su reemplazo, porque los necesita para detectarlos y orientar a quien migra. SC-001 se mide sobre los `.md`, igual que la línea base de 58.
- **Descartado**: dejarlo solo en el `quickstart.md` de esta feature, porque no viaja con la plantilla.

### D14. Historial de cambios de un issue

- **Decisión**: `listJiraIssueChangelogs` en vez de `expand: changelog`.
- **Por qué**: en v2 la expansión trae solo la última página del historial y la presenta como completa.

## 5. Mapa de cambios

Las 58 menciones a nombres retirados están en 11 archivos, contadas con el comando del [quickstart](quickstart.md#2-nombres-retirados-sc-001-fr-002). Las líneas corresponden al commit `60eb040`.

| Archivo | Menciones | Líneas | Qué cambia además del nombre |
| --- | --- | --- | --- |
| `.mcp.json` | 0 | 5 | URL v2 y `oauth.scopes` |
| `.claude/settings.json` | 0 | — | Bloques `ask` y `deny` de Atlassian |
| `skills/confluence-docs/SKILL.md` | 15 | 5, 19, 91, 133-143, 151, 157-160 | Sin escrituras en `allowed-tools`; lectura completa; §6 con el sello, formato, padre e instrucciones; dos restricciones |
| `skills/jira-management/SKILL.md` | 8 | 5, 18-23, 71-77, 83-87, 93, 146-150, 171-172, 177, 182-184, 194-195 | Tipo por nombre único y relectura por id; forma nueva de `fields`; efectos excluidos; dos restricciones |
| `skills/jira-management/references/jql-traps.md` | 1 | 33 | Solo el nombre |
| `skills/development-repositories/SKILL.md` | 11 | 4, 218-226, 299, 305-307, 339, 348 | Origen de la versión; definición de `Permisos`; dos restricciones; línea esperada de §8.3 |
| `skills/development-repositories/provenance.md` | 2 | 81, 86 | Medición de v1 fechada, descrita sin citar el nombre retirado, más la de v2 |
| `skills/development-repositories/examples/sync-report.md` | 2 | 28, 31 | Consulta de versión |
| `skills/development-repositories/examples/source-section-fixture.md` | 2 | 52, 56 | Solo el nombre |
| `skills/visual-docs/SKILL.md` | 0 | 100 | Una restricción |
| `agents/product-owner.md` | 4 | 4, 24 | Lista `tools` |
| `agents/developer.md` | 3 | 4, 54, 58 | Lista `tools`; qué sostiene `Permisos` en un agente |
| `agents/atlassian-executor.md` | 6 | 4, 33, 35, 42, 47 | Lista `tools`; confirmación por operación; dos lecturas del sello |
| `contracts/write-plan.md` | 4 | 24, 36-40, 55-64, 70 | Catálogo, invariantes y frontera |
| `README.md` | 0 | 32, 63, 104-106 | Conexión, migración, versión mínima, verificador; se retira el aviso |
| `.claude/scripts/check-atlassian-tools.py` | — | nuevo | Verificador (D13) |

`write-plan.md` línea 3 exige anotar en la spec de la feature toda divergencia respecto de su diseño original. Esta tabla, D3, D6 y D12 son esa anotación.

## 6. Vacíos y desvíos

**Desvío de la spec.** La spec pide verificar el catálogo completo en la fase plan. Se verificó el lado de Claude Code, no el de Atlassian. El 26-12-2026 la conexión `atlassian-v2-probe` no figuraba en ninguna configuración de este equipo. El diseño avanza porque el riesgo restante se detecta con un solo comando, antes de editar cualquier artefacto.

Resultado de cada punto, medido en vivo el 26-12-2026 ([evidence.md](evidence.md)):

| Por confirmar en vivo | Si resulta distinto | Resultado |
| --- | --- | --- |
| Las 19 herramientas declaradas cargan con la conexión propuesta | Se detiene la implementación y decide el dueño | Cargan las 19 (T002) |
| Los scopes propuestos bastan para leer y escribir | Se agrega el scope que falte, nunca los de borrado o administración | Bastan para leer (T002) y para escribir en Confluence (T020) y en Jira (T025) |
| Qué lectura entrega un token válido para publicar una página clásica | Se ajusta el contrato del sello antes de US2 | La de lo publicado, sin `draft`. Un token vencido se rechaza con `snapshot_stale` |
| Borrador y publicado coinciden cuando no hay borrador (D8) | Se busca otra señal; si no existe, la protección se declara de proceso | Coinciden título y cuerpo, salvo los `data-local-id`, que se ignoran al comparar |
| Cómo se distingue un documento vivo de una página clásica al leer | Si no se distingue, el gate lo pregunta | Por el campo `type`: `live_doc` o `page` |
| `view: full` trae la descripción completa y todas las labels | Se pide el campo por nombre | Sí: trajo las cinco secciones y todas las labels (T025) |

**Correcciones a supuestos de la spec.** No cambian su alcance:

- El caso "Sin equivalente directo" quedó resuelto. `getConfluenceContentDescendants` existe en el servidor, aunque la página de soporte no la lista. La base no la necesita (D5).
- La historia 3 pide bloquear las ocho operaciones. FR-014 admite declarar de proceso lo que no se pueda bloquear, y cinco caen en ese caso (D4).

**Divergencia con la spec 002.** Su contrato de interfaces exige `mcpServers: [atlassian]` en los tres agentes. Se retira en la historia 4 por L15: el servidor ya llega desde `.mcp.json`, y la clave anulaba la restricción que ese mismo contrato pide. La spec 002 queda intacta.

**Pendiente fuera de esta feature.** El principio IV de la constitución describe la garantía de permisos como "herramienta no declarada". Eso vale para subagentes, no para skills. Corregirlo es una enmienda menor que inicia el dueño con `/speckit-constitution`.
