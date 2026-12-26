# Contrato: conexión, permisos y verificador

Fija la configuración que la base versiona para operar Atlassian v2. Decisiones D1, D2, D3 y D13 de [research.md](../research.md).

## Conexión

`.mcp.json` queda así:

```json
{
  "mcpServers": {
    "atlassian": {
      "type": "http",
      "url": "https://mcp.atlassian.com/v2/mcp?tools=all",
      "oauth": {
        "scopes": "read:me read:account offline_access read:jira:agent-interface write:jira:agent-interface search:jira:agent-interface read:confluence:agent-interface write:confluence:agent-interface search:confluence:agent-interface"
      }
    }
  }
}
```

- El alias `atlassian` no cambia: todos los nombres `mcp__atlassian__*` y las reglas de permisos dependen de él.
- No se agregan `delete:jira` ni `manage:jira`.
- El archivo no contiene sitio, `cloudId` ni credenciales.
- Pasar de v1 a v2 exige autorizar de nuevo, porque cambia la URL.

## Permisos

Se agregan a los bloques existentes de `.claude/settings.json`, sin quitar nada:

```json
{
  "permissions": {
    "ask": [
      "mcp__atlassian__createJiraIssue",
      "mcp__atlassian__editJiraIssue",
      "mcp__atlassian__transitionJiraIssue",
      "mcp__atlassian__createConfluenceContent",
      "mcp__atlassian__updateConfluenceContent"
    ],
    "deny": [
      "mcp__atlassian__delete*",
      "mcp__atlassian__archive*",
      "mcp__atlassian__execute*",
      "mcp__atlassian__discover",
      "mcp__atlassian__createJiraIssue(assignToSprint:*)",
      "mcp__atlassian__editJiraIssue(rankBeforeIssue:*)",
      "mcp__atlassian__editJiraIssue(rankAfterIssue:*)",
      "mcp__atlassian__editJiraIssue(rankCustomFieldId:*)",
      "mcp__atlassian__transitionJiraIssue(sprint:*)",
      "mcp__atlassian__transitionJiraIssue(assignToBacklog:*)",
      "mcp__atlassian__transitionJiraIssue(board:*)"
    ]
  }
}
```

| Regla | Cubre | Comportamiento esperado |
| --- | --- | --- |
| `ask` | Decisión del dueño, principio IV | Pide confirmación aunque algo la haya autorizado antes. Sin persona presente, se deniega |
| `deny` con comodín | FR-004, FR-015 | La herramienta no aparece en la sesión ni en los subagentes |
| `deny` por parámetro | FR-012 | Se rechaza solo la llamada que trae ese parámetro |

**Versión mínima**: Claude Code 2.1.352, por las reglas por parámetro. No se probó qué hace una versión anterior con ellas, así que el README exige la versión.

**Lo que estas reglas no cubren**, y se declara donde corresponda:

- Conectores de Atlassian con otro alias.
- El campo Sprint escrito dentro de `fields`.
- Las operaciones de v2 que la base no usa ni veta, por ejemplo mover una página o cambiar sus permisos. En modo normal piden confirmación, como cualquier herramienta sin regla.

## Verificador

`.claude/scripts/check-atlassian-tools.py`, solo con la biblioteca estándar de Python 3.

```text
check-atlassian-tools.py            verifica los archivos; no usa red
check-atlassian-tools.py --live     además contrasta con el catálogo del servidor
  --claude <ruta>                   ejecutable de Claude Code; por defecto, el que esté en PATH
```

**Entradas**: `tools` y `allowed-tools` de `.claude/agents/*.md` y `.claude/skills/*/SKILL.md`, `.mcp.json` y `.claude/settings.json`.

**Modo estático**. Falla si ocurre cualquiera de estos casos:

- Un `.md` de `.claude/` cita un nombre retirado. El mensaje indica el reemplazo, tomado de las [equivalencias](operations.md#equivalencias).
- Un artefacto declara `discover` o un ejecutor genérico.
- Una skill lista una escritura en `allowed-tools`.
- `product-owner` o `developer` declaran una escritura.
- Un agente no limita sus herramientas: le falta `tools`, está vacía o es `*`, o su frontmatter no se puede leer. En ese caso hereda el servidor completo.
- Un agente declara `mcpServers` en su frontmatter: suma el servidor completo y anula su lista `tools` ([research.md](../research.md), L15).
- La conexión o los permisos difieren de este contrato. En la entrada `atlassian` tampoco se admiten claves adicionales: `command` y `headersHelper` ejecutan un programa al conectar.

**Modo en vivo**. Abre una sesión no interactiva, lee el evento `init` y la corta antes del turno del modelo. No llama a ninguna operación de Atlassian. La sesión usa la conexión de este contrato, no la del archivo, y de `.claude/settings.json` carga solo las reglas `deny`. Si la conexión del repositorio difiere, no se abre.

| Código | Significado | Salida |
| --- | --- | --- |
| 0 | Todo lo declarado existe | Recuento declarado y recuento cargado |
| 1 | Hay incumplimientos | Una línea por caso, con archivo y herramienta |
| 2 | No se pudo contrastar: el servidor no figura como `connected` | Motivo. Nunca se presenta como éxito |

El recuento cargado se informa siempre: si cae mucho respecto de la corrida anterior, el catálogo pudo truncarse aunque lo declarado siga presente.
