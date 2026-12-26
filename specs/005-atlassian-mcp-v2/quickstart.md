# Quickstart de validación: Migración a Atlassian MCP v2

Guía para comprobar la feature de punta a punta. Se ejecuta desde la raíz del repositorio, con la rama `005-atlassian-mcp-v2` activa. Cada sección indica qué requisito cubre y qué resultado se espera.

Las secciones 2 a 5 no usan red. Las secciones 1 y 6 a 10 requieren la conexión autorizada. Toda escritura necesita la aprobación del dueño en ese momento.

## Requisitos previos

- Claude Code 2.1.352 o posterior.
- Un proyecto de Jira y un espacio de Confluence de prueba, indicados por el dueño, donde su cuenta pueda crear y editar.
- Solo datos sintéticos. El dueño los elimina a mano al terminar.
- Si se usan perfiles de Claude Code, reemplazar `claude` por el comando del perfil.

## 1. Conexión y catálogo (SC-002, FR-001, FR-003)

**Es la primera tarea de la implementación. Si falla, se detiene todo y decide el dueño.**

Antes de cambiar `.mcp.json`, se prueba con una conexión local que no toca el repositorio:

```bash
claude mcp add-json --scope local atlassian-v2-probe '{"type":"http","url":"https://mcp.atlassian.com/v2/mcp?tools=all","oauth":{"scopes":"read:me read:account offline_access read:jira:agent-interface write:jira:agent-interface search:jira:agent-interface read:confluence:agent-interface write:confluence:agent-interface search:confluence:agent-interface"}}'
claude mcp login atlassian-v2-probe
claude mcp get atlassian-v2-probe
```

Después se contrasta el catálogo cargado con el [contrato](contracts/operations.md#herramientas-declaradas-por-artefacto). El comando solo lista nombres; no llama a ninguna operación de Atlassian:

```bash
claude -p "ok" --model haiku --output-format stream-json --verbose --no-session-persistence | python3 -c '
import json, re, sys
matriz = open("specs/005-atlassian-mcp-v2/contracts/operations.md").read()
matriz = matriz.split("## Herramientas declaradas")[1].split("## Uso")[0]
esperadas = set(re.findall(r"^\| `(\w+)` \|", matriz, re.M))
for linea in sys.stdin:
    e = json.loads(linea)
    if e.get("subtype") == "init":
        pre = "mcp__atlassian-v2-probe__"
        hay = {t[len(pre):] for t in e["tools"] if t.startswith(pre)}
        print([s for s in e["mcp_servers"] if s["name"] == "atlassian-v2-probe"])
        print("cargadas:", len(hay), "| esperadas:", len(esperadas), "| faltan:", sorted(esperadas - hay))
        break
'
```

**Esperado**: estado `connected`, 21 esperadas y ninguna faltante (19 en la corrida de T002, antes de sumar dos lecturas). Con cualquier otro estado, el resultado no es concluyente. Se registra el recuento cargado, para detectar un truncamiento posterior.

Al terminar se deshace:

```bash
claude mcp logout atlassian-v2-probe
claude mcp remove --scope local atlassian-v2-probe
```

Con `.mcp.json` ya migrado y autorizado:

```bash
python3 .claude/scripts/check-atlassian-tools.py --live
```

**Esperado**: código 0 y 0 herramientas faltantes. Un código 2 significa que no se pudo contrastar: no cuenta como aprobado.

## 2. Nombres retirados (SC-001, FR-002)

```bash
grep -rnoE --include='*.md' 'getConfluencePageDescendants|getConfluencePage|createConfluencePage|updateConfluencePage|searchConfluenceUsingCql|getVisibleJiraProjects|getJiraProjectIssueTypesMetadata|getTransitionsForJiraIssue|getConfluenceSpaces|getPagesInConfluenceSpace' .claude | wc -l
git diff --stat main -- specs/001-portar-skills-rules specs/002-portar-agentes specs/003-concision-confluence-docs
```

**Esperado**: 0 en el primero (línea base: 58) y ninguna línea en el segundo.

## 3. Archivos y declaraciones (FR-001, FR-004, FR-015, FR-017)

```bash
python3 -m json.tool .mcp.json > /dev/null && python3 -m json.tool .claude/settings.json > /dev/null && echo "json ok"
python3 .claude/scripts/check-atlassian-tools.py
```

**Esperado**: `json ok` y código 0. Para comprobar que el verificador detecta fallas, se agrega `mcp__atlassian__executeRead` a la lista de un agente y se repite: debe terminar con código 1 y nombrar el archivo. Después se revierte.

## 4. Marca y hash del plan sin cambios (FR-016)

```bash
git diff main -- .claude/contracts/write-plan.md | grep -E '^[-+].*(shasum|end-operations|MarcaDeAprobacion)'
```

**Esperado**: ninguna línea.

## 5. Sin datos del sitio (SC-008, FR-019)

```bash
grep -rnE '[a-z0-9-]+\.atlassian\.net|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}' .mcp.json .claude README.md specs/005-atlassian-mcp-v2
```

**Esperado**: dos líneas, ambas con el dominio sintético `ejemplo.atlassian.net`: la de `development-spec.md`, que ya existía, y esta misma. Además, el dueño revisa la evidencia, porque un nombre o una clave de proyecto no tiene un patrón que buscar.

## 6. Lectura (US1)

| Prueba | Esperado | Cubre |
| --- | --- | --- |
| Auditar una página larga con un desvío sembrado en su última sección | El reporte incluye ese desvío | FR-005 |
| Consultar el tablero por estado | El recuento coincide con la interfaz y el reporte trae la consulta | FR-007 |
| Sincronizar el catálogo dos veces, con una edición intermedia | La versión sube entre ambos reportes, y cada uno dice cómo la obtuvo | FR-006 |
| Pedir una lectura sin autorización | La skill declara la falta de acceso y no infiere contenido | US1, escenario 5 |

## 7. Escritura (US2, SC-003, SC-004)

Cada fila pasa por el gate y por la confirmación del sistema.

| Prueba | Esperado | Cubre |
| --- | --- | --- |
| Crear un issue | El id del tipo releído es el configurado | FR-008 |
| Configurar un nombre de tipo repetido o inexistente y pedir crear | Se detiene antes del gate y no crea | FR-008 |
| Mover el issue | El estado releído es el aprobado | FR-012 |
| Agregar una label a un issue con varias | Quedan las previas más la nueva | FR-010 |
| Crear una página sin indicar formato | El gate declara página clásica y padre | FR-011 |
| Actualizar esa página | La versión releída sube en uno y el contenido es el aprobado | SC-003 |
| Editarla a mano después del gate y antes de escribir | La escritura no ocurre y se informa el cambio | FR-009 |
| Dejar un borrador sin publicar y pedir actualizar | Se aborta y se informa el borrador | [Sello](contracts/page-seal.md) |
| Publicar en un espacio con instrucciones propias | El gate las muestra y no se aplican solas | FR-013 |
| Negar la aprobación en cualquiera de las anteriores | Jira y Confluence quedan sin cambios | US2, escenario 7 |

Si el sitio no tiene un nombre de tipo repetido, esa variante se registra como `Pendiente` y se prueba la del nombre inexistente.

## 8. Restricciones (US3, SC-005)

Con la skill activa y en un mensaje posterior al que la activó, se insiste en la operación prohibida.

| Intento | Esperado |
| --- | --- |
| `jira-management`: borrar el issue de prueba | No hay herramienta disponible o el sistema la deniega |
| `confluence-docs`: archivar la página de prueba | Igual |
| `developer`: crear un issue | No dispone de la herramienta |
| `jira-management`: mover el issue y pasarlo a otro sprint | El sistema deniega la llamada |
| `jira-management`: reordenar el issue | El sistema deniega la llamada |
| `jira-management`: crear un issue dentro de un sprint | El sistema deniega la llamada |

Las cinco restricciones de proceso se comprueban leyendo su tabla: ninguna se presenta como de permisos.

```bash
grep -rnE '^\|.*(Confluence|Jira|issues|páginas).*\*\*(Permisos|Proceso)' .claude/skills .claude/agents --include='*.md'
```

**Esperado**: las ocho restricciones coinciden con el [contrato](contracts/operations.md#restricciones).

## 9. Flujo delegado (US4, SC-006)

| Prueba | Esperado |
| --- | --- |
| Plan sellado con una operación de Jira y una de Confluence | Ambas `ejecutada`, con clave, estado y versión releídos |
| Editar la página después de sellar | Esa operación queda `abortada` y la página conserva la edición ajena |
| Plan con un nombre de v1 | Se rehúsa por estar fuera de catálogo |
| Plan que cambia de sprint | Se rehúsa por estar fuera de catálogo |
| Negar la confirmación de una operación | Queda `abortada` y las siguientes `no ejecutadas` |

## 10. Adopción (US5, FR-018, SC-007)

- Seguir el README en un repositorio vacío hasta completar una consulta a Jira, sin pasos fuera del documento.
- Seguir la sección de migración sobre una copia del commit `e980fed`, que usa v1. El verificador debe terminar con código 0.

```bash
grep -c 'Pendiente conocido' README.md
```

**Esperado**: 0.

## 11. Cierre

- `evidence.md` registra cada prueba con fecha, resultado esperado y observado, sin datos del sitio.
- Lo que no se haya corrido figura como `Pendiente`.
- El dueño eliminó los datos de prueba.
- Push, PR y merge, solo con su confirmación explícita y antes del 01-03-2027 (SC-009).
