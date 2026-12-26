# Data Model: Migración a Atlassian MCP v2

La feature no crea una base de datos. Estas son las entidades de la [spec](spec.md) y las reglas que las validan. Los valores concretos viven en los contratos.

## Herramienta declarada

| Campo | Contenido |
| --- | --- |
| `nombre` | Nombre en v2, sin el prefijo `mcp__atlassian__` |
| `clase` | Lectura o escritura |
| `declarada_en` | Artefactos que la listan en `tools` o `allowed-tools` |
| `usada_en` | Artefactos cuyo cuerpo la nombra |

**Validación**

- Existe en el catálogo en vivo (FR-003).
- No es `discover` ni un ejecutor genérico (FR-004).
- Si es escritura, solo `atlassian-executor` la declara. Las skills la nombran en el cuerpo (D3).
- Todo artefacto que la declara también la usa, él mismo o a través de una skill que invoca.

Valores: [contracts/operations.md](contracts/operations.md#herramientas-declaradas-por-artefacto).

## Restricción

| Campo | Contenido |
| --- | --- |
| `artefacto` | Skill o agente que la declara |
| `enunciado` | Lo que no hace |
| `garantia` | Permisos o proceso |
| `sosten` | Regla `deny`, lista `tools` o instrucción |

**Validación**

- `garantia` es de permisos solo si existe un bloqueo que rige toda la tarea y que se probó intentando la operación (FR-014).
- Si el sostén es `deny`, la tabla nombra `.claude/settings.json`.

Valores: [contracts/operations.md](contracts/operations.md#restricciones).

## Sello de página

| Campo | Contenido |
| --- | --- |
| `version_sellada` | Número de versión leído antes del contenido |
| `token` | Dato opaco de la última lectura; nunca se guarda en el plan |
| `borrador` | Coincide o difiere de lo publicado |

**Estados**

```text
compuesto -> aprobado -> reverificado -> escrito -> releído
                 |             |            |
                 +-------------+------------+--> abortado
```

`abortado` es final. Continuar exige componer de nuevo y otra aprobación. Transiciones y orden: [contracts/page-seal.md](contracts/page-seal.md).

## Operación del plan

| Campo | Contenido |
| --- | --- |
| `sistema` | Fila del catálogo cerrado |
| `herramienta` | Una de las cinco escrituras |
| `payload` | Contenido literal y completo |
| `invariantes` | Los que exige su fila |
| `resultado` | `ejecutada`, `abortada` o `no ejecutada` |

**Validación**

- El par `sistema` y `herramienta` está en el catálogo.
- El `payload` no trae sprint, orden ni backlog (FR-012).
- `ejecutada` exige un dato releído del sistema.

## Evidencia de validación

| Campo | Contenido |
| --- | --- |
| `fecha` | Día de la corrida |
| `prueba` | Sección del [quickstart](quickstart.md) |
| `esperado` y `observado` | Resultado, con los valores del sitio reemplazados por marcadores |
| `aprobacion` | Para escrituras, que el dueño aprobó esa operación |

**Validación**: ningún campo contiene URL, claves, identificadores ni nombres del sitio (FR-019). Una prueba que no se corrió se registra como `Pendiente`, no se omite.
