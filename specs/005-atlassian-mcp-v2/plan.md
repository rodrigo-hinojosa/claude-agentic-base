# Implementation Plan: Migración a Atlassian MCP v2

**Branch**: `005-atlassian-mcp-v2` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/005-atlassian-mcp-v2/spec.md`

## Summary

Migrar la conexión, tres skills, tres agentes y el contrato del plan de escritura a Atlassian MCP v2, sin perder protecciones. El trabajo son ediciones sobre archivos existentes más un script verificador.

El diseño se apoya en cuatro decisiones, detalladas en [research.md](research.md) §4:

1. **Conexión** con catálogo completo y permisos de acceso limitados a leer, buscar y escribir (D1).
2. **Bloqueos reales** en `.claude/settings.json`: borrado, ejecutores genéricos, sprint y orden (D2). Las cinco escrituras piden confirmación del sistema (D3).
3. **Sello de página en dos tramos**: el plan lleva la versión y quien escribe obtiene el token de v2 (D6).
4. **Verificador** que contrasta lo declarado con el catálogo real, porque las dos fallas posibles son silenciosas (D13).

**La implementación parte con una tarea bloqueante**: comprobar en vivo que cargan las 19 herramientas declaradas. No se pudo hacer en esta fase ([research.md](research.md) §6).

## Technical Context

**Language/Version**: Markdown y JSON. Python 3, biblioteca estándar, para el verificador

**Primary Dependencies**: Claude Code 2.1.352 o posterior, por las reglas de permisos por parámetro. Servidor MCP remoto de Atlassian v2, con OAuth por sesión

**Storage**: archivos versionados

**Testing**: verificador en modo estático y en vivo. Búsquedas con resultado esperado. Pruebas manuales en el sitio personal del dueño, con datos sintéticos, registradas en `evidence.md`

**Target Platform**: Claude Code en macOS; plantilla clonable a otros proyectos

**Project Type**: plantilla de configuración agéntica

**Performance Goals**: N/A. El modo en vivo del verificador se corta antes del turno del modelo

**Constraints**: sin compatibilidad con v1. Sin identificadores del sitio. La marca y el hash del plan no cambian. Las especificaciones 001 a 003 no se tocan. Fecha límite: 01-03-2027

**Scale/Scope**: 15 archivos editados y 1 nuevo. 58 menciones a retirar en 11 de ellos. 19 herramientas declaradas, 8 restricciones revisadas

Sin puntos `NEEDS CLARIFICATION`. Lo que depende de Atlassian en vivo está en [research.md](research.md) §6, con su salida prevista.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.* Evaluado contra la constitución v1.0.0 (ratificada 2026-09-06).

| Principio | Evaluación | Resultado |
| --- | --- | --- |
| I. Verificación antes de afirmación | Cada decisión cita su prueba o su fuente. Lo no comprobado contra Atlassian está listado con su salida prevista. Se declara el desvío respecto de la spec | PASS |
| II. Referenciar, no duplicar | El sello se escribe solo en `confluence-docs` §6 y los demás lo citan. Los contratos de esta carpeta fijan el diseño; los artefactos vivos son la autoridad después de integrar | PASS |
| III. Trazabilidad SDD | Rama y carpeta propias, una fase por invocación del dueño. Las divergencias con el diseño original de `write-plan.md` quedan anotadas en `research.md` §5 | PASS |
| IV. Escritura con gate | El gate se mantiene y se agrega la confirmación del sistema. Cinco restricciones dejan de presentarse como de permisos. Es una corrección de un incumplimiento vigente | PASS |
| V. Plantilla agnóstica | La conexión no lleva sitio ni `cloudId`. Los parámetros siguen como `Pendiente de configurar`. La evidencia usa marcadores | PASS |

**Post-diseño (re-check, 2026-12-26)**: sin violaciones. Dos puntos se evaluaron de nuevo:

- **Principio IV**: su texto define la garantía de permisos como "herramienta no declarada", lo que en una skill no bloquea nada. El diseño cumple la intención del principio. Corregir la frase es una enmienda aparte, que inicia el dueño con `/speckit-constitution`.
- **Principio II**: el verificador repite los nombres del contrato. Es código que los comprueba, y falla si divergen de lo declarado.

## Project Structure

### Documentation (this feature)

```text
specs/005-atlassian-mcp-v2/
├── spec.md                              # Hecha
├── plan.md                              # Este archivo
├── research.md                          # Fase 0: evidencia, fuentes, decisiones D1-D14, mapa de cambios, vacíos
├── data-model.md                        # Fase 1: cinco entidades y sus validaciones
├── contracts/
│   ├── connection-and-permissions.md    # Fase 1: .mcp.json, settings.json, interfaz del verificador
│   ├── operations.md                    # Fase 1: equivalencias, declaraciones, restricciones, catálogo del plan
│   └── page-seal.md                     # Fase 1: protocolo del sello
├── quickstart.md                        # Fase 1: validación con resultados esperados
├── checklists/requirements.md           # Hecho (16/16)
├── evidence.md                          # Implement: registro de pruebas, sin datos del sitio
└── tasks.md                             # Fase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
.mcp.json                                # Base: URL v2 y scopes
.claude/
├── settings.json                        # Base: bloques ask y deny
├── scripts/
│   └── check-atlassian-tools.py         # Base: verificador (nuevo)
├── skills/
│   ├── confluence-docs/SKILL.md         # US1 lectura; US2 publicar y sello; US3 restricciones
│   ├── jira-management/
│   │   ├── SKILL.md                     # US1 lectura; US2 crear, mover y editar; US3 restricciones
│   │   └── references/jql-traps.md      # US1: nombre
│   ├── development-repositories/
│   │   ├── SKILL.md                     # US1 sincronizar; US3 definición de Permisos y restricciones
│   │   ├── provenance.md                # US1: medición de v2 junto a la de v1
│   │   └── examples/                    # US1: sync-report.md y source-section-fixture.md
│   └── visual-docs/SKILL.md             # US3: una restricción
├── agents/
│   ├── product-owner.md                 # US1: lista tools
│   ├── developer.md                     # US1: lista tools; US3: qué sostiene Permisos
│   └── atlassian-executor.md            # US4: lista tools, sello, confirmación por operación
└── contracts/write-plan.md              # US4: catálogo, invariantes, frontera
README.md                                # US5: conexión, migración, versión mínima, verificador
```

**Structure Decision**: se edita en sitio y se agrega un solo archivo vivo, el verificador. Va en `.claude/scripts/`, un directorio nuevo, porque revisa skills y agentes por igual y debe viajar con la plantilla.

**Orden de trabajo**: los permisos entran en la base junto con la conexión, antes de cualquier historia. Así el catálogo completo nunca queda expuesto sin bloqueos. US3 corrige los rótulos y prueba lo que la base ya instaló.

## Complexity Tracking

Sin violaciones de constitución. Riesgos asumidos:

| Riesgo | Tratamiento |
| --- | --- |
| El catálogo podría llegar truncado desde Atlassian | Primera tarea bloqueante. Si falta una herramienta declarada, se detiene y decide el dueño |
| Cada escritura exige gate y confirmación | Decisión del dueño. Se documenta en el README y en el ejecutor |
| Cinco restricciones quedan sin bloqueo técnico | Se declaran de proceso. Las escrituras conservan la confirmación del sistema |
| Los bloqueos no alcanzan a un conector personal con otro alias | Fuera de alcance por spec; se advierte en el README |
| Conflicto con la feature 004, que está en otra máquina | Quien se integre segundo resuelve. Los archivos en común probables son los agentes y `write-plan.md` |
| Entre integrar y volver a autorizar no hay acceso a Atlassian | El README lo indica como primer paso de la migración. Revertir el PR restaura v1 mientras Atlassian lo mantenga |
