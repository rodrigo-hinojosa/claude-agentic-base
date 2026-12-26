# Tasks: Migración a Atlassian MCP v2

**Input**: documentos de diseño de `/specs/005-atlassian-mcp-v2/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (decisiones D1-D14, mapa de cambios §5, vacíos §6), [data-model.md](data-model.md), [contracts/connection-and-permissions.md](contracts/connection-and-permissions.md), [contracts/operations.md](contracts/operations.md), [contracts/page-seal.md](contracts/page-seal.md), [quickstart.md](quickstart.md)

**Naturaleza de las tareas**: edición en sitio de 15 archivos y un script nuevo. Las líneas citadas corresponden al commit `60eb040`. Después de la primera edición de un archivo, se ubican por su texto.

**Gate del dueño**: cada fase arranca con una invocación de `/speckit-implement`. Al cerrarla, la ejecución se detiene y reporta.

**Tareas con el dueño**: las marcadas **(dueño)** necesitan que autorice una conexión, entregue un dato o apruebe una escritura. Sin eso no se dan por hechas.

**Tests**: la spec no pide TDD. Cada historia se cierra con las pruebas de su sección del [quickstart.md](quickstart.md), registradas en `evidence.md`.

**Datos del sitio**: el proyecto, el espacio, la página y los identificadores de prueba se usan en la conversación y nunca se escriben en el repositorio (FR-019). Los planes y textos de prueba se guardan en el scratchpad.

## Phase 1: Setup

- [X] T001 Verificar en la raíz del repo: rama `005-atlassian-mcp-v2` activa, árbol limpio, Claude Code 2.1.352 o posterior, `python3` disponible, y línea base de 58 menciones con el comando de `specs/005-atlassian-mcp-v2/quickstart.md` §2

---

## Phase 2: Foundational

**Bloquea a las cinco historias.** T002 decide si la feature continúa: si falta una herramienta declarada, se detiene todo y la decisión vuelve al dueño.

- [X] T002 **(dueño)** Registrar y autorizar la conexión `atlassian-v2-probe` con los comandos de `specs/005-atlassian-mcp-v2/quickstart.md` §1, y contrastar el catálogo en vivo con la matriz de `contracts/operations.md`. Esperado: estado `connected`, 19 esperadas y ninguna faltante
- [X] T003 Crear `specs/005-atlassian-mcp-v2/evidence.md` con una sección por fase y el resultado de T002: fecha, recuento cargado y faltantes. Fijar ahí el formato de registro según `data-model.md`, `Evidencia de validación.esperado y observado`, `Evidencia de validación.prueba` y `Evidencia de validación.fecha`
- [X] T004 Crear `.claude/scripts/check-atlassian-tools.py` con los modos estático y `--live`, los controles y los códigos de salida de `contracts/connection-and-permissions.md` §Verificador. Valida `data-model.md`, `Herramienta declarada.nombre`, `Herramienta declarada.clase` y `Herramienta declarada.declarada_en`. Incluye las equivalencias de `contracts/operations.md` para indicar el reemplazo de cada nombre retirado (D13)
- [X] T005 Probar `.claude/scripts/check-atlassian-tools.py` en el scratchpad con archivos sintéticos: un ejecutor genérico declarado, una escritura en `allowed-tools`, un nombre retirado y una regla de permisos ausente deben dar código 1. Un servidor sin conexión debe dar código 2. Una copia conforme debe dar código 0
- [X] T006 [P] Reemplazar la conexión de `.mcp.json` por la de `contracts/connection-and-permissions.md` §Conexión, conservando el alias `atlassian` (FR-001)
- [X] T007 [P] Agregar a `.claude/settings.json` las reglas `ask` y `deny` de `contracts/connection-and-permissions.md` §Permisos, sin quitar las existentes (FR-012, FR-015, D2, D3)
- [X] T008 **(dueño)** Autorizar el servidor `atlassian` de `.mcp.json` en una sesión nueva y deshacer `atlassian-v2-probe` con los comandos de `quickstart.md` §1. Comprobar que `--live` se conecta y que ninguna herramienta vetada figura en la sesión
- [X] T009 Correr el verificador en modo estático. Esperado: conexión y permisos conformes, y solo fallas de skills y agentes sin migrar. Registrar en `specs/005-atlassian-mcp-v2/evidence.md` y commitear con `feat: conectar la base a Atlassian MCP v2 con permisos acotados`

**Checkpoint**: conexión autorizada, catálogo comprobado y bloqueos activos. Detenerse y reportar.

---

## Phase 3: User Story 1 - Consultar y auditar sobre v2 (Priority: P1)

**Goal**: skills y agentes leen Jira y Confluence por v2 con contenido completo.

**Independent Test**: consultar el tablero de prueba, auditar un issue y una página, y sincronizar el catálogo de repositorios. Los resultados coinciden con la interfaz de Atlassian (`quickstart.md` §6).

- [X] T010 [P] [US1] En `.claude/skills/confluence-docs/SKILL.md`, dejar en `allowed-tools` (L5) solo las lecturas de la matriz de `contracts/operations.md`. Actualizar los nombres de L19 y L91. Exigir en §4 la lectura con `detail: full` y prohibir el veredicto sobre un resumen o una lectura cortada, incluida la que Claude Code guarda en un archivo (FR-005, D5, D10)
- [X] T011 [P] [US1] En `.claude/skills/jira-management/SKILL.md`, dejar en `allowed-tools` (L5) solo las lecturas de la matriz. Actualizar los nombres de L19-L21, L84 y L184. Exigir en §5 la lectura con `view: full`. Agregar en §6 la paginación completa y que un recuento aproximado se declare como tal (FR-005, FR-007, D10)
- [X] T012 [P] [US1] Actualizar el nombre de la herramienta de transiciones en `.claude/skills/jira-management/references/jql-traps.md` L33, sin tocar el resto de las trampas (FR-007)
- [X] T013 [P] [US1] En `.claude/skills/development-repositories/SKILL.md`, actualizar `allowed-tools` (L4) y §6.1: leer primero la versión con `listConfluenceContentVersions` y después el contenido completo, según `contracts/page-seal.md` §Sello para sincronizar. Actualizar los nombres de L305 y, en §8.3, la línea esperada y el barrido (FR-006, D7)
- [X] T014 [P] [US1] En `.claude/skills/development-repositories/provenance.md` §3, conservar la medición de v1 fechada sin citar los nombres retirados y agregar la de v2 con su fecha, tomada de T018 (FR-006)
- [X] T015 [P] [US1] Actualizar `.claude/skills/development-repositories/examples/sync-report.md` (L28, L31) y `.claude/skills/development-repositories/examples/source-section-fixture.md` (L52, L56) con las operaciones de v2. La réplica de `sync-report.md` conserva su declaración y su fuente
- [X] T016 [P] [US1] Actualizar `tools` en `.claude/agents/product-owner.md` (L4) según la matriz, y L24 para que resuelva el sitio con la herramienta que ahora declara (FR-017)
- [X] T017 [P] [US1] Actualizar `tools` en `.claude/agents/developer.md` (L4) según la matriz (FR-017)
- [ ] T018 [US1] **(dueño)** Correr las cuatro pruebas de `quickstart.md` §6. El dueño indica el proyecto y el espacio de prueba y crea la página larga con un desvío sembrado al final, a partir de un texto sintético que el agente prepara en el scratchpad. Medir además si `getConfluenceContent` entrega el número de versión, para completar T014. **Avance 26-12-2026**: conformes la auditoría, la primera sincronización y la lectura sin autorización. El recuento por estado y la segunda sincronización pasan a T025, por decisión del dueño
- [X] T019 [US1] Correr el verificador con `--live`. Registrar la fase en `specs/005-atlassian-mcp-v2/evidence.md` y commitear con `feat: leer Jira y Confluence por MCP v2`

**Checkpoint**: la base consulta, audita y sincroniza sobre v2. Las escrituras siguen sin migrar. Detenerse y reportar.

---

## Phase 4: User Story 2 - Escribir con las mismas garantías (Priority: P2)

**Goal**: crear, mover, editar y publicar conservan su gate y sus protecciones.

**Independent Test**: las diez pruebas de `quickstart.md` §7, incluida la edición ajena entre el gate y la escritura.

- [ ] T020 [US2] **(dueño)** Confirmar en vivo los supuestos del sello sobre una página de prueba, con aprobación en cada escritura: qué lectura entrega un token válido para publicar y si uno vencido se rechaza. También, si el borrador coincide con lo publicado cuando no hay cambios y cómo se distingue un documento vivo. Si algo difiere, ajustar `specs/005-atlassian-mcp-v2/contracts/page-seal.md` y `research.md` §6 antes de seguir
- [ ] T021 [US2] Reescribir la actualización de páginas en `.claude/skills/confluence-docs/SKILL.md` §6 (L131-L137) con el protocolo de `contracts/page-seal.md`, en su orden exacto y con sus motivos de aborto. Es la única copia viva. Respeta `data-model.md`, `Sello de página.version_sellada`, `Sello de página.token` y `Sello de página.borrador` (FR-009, D6, D8)
- [ ] T022 [US2] En `.claude/skills/confluence-docs/SKILL.md` §6 (L139-L147) y reglas de operación (L151), reescribir la creación: página clásica salvo pedido explícito, padre declarado y ambos en el gate. Agregar las instrucciones del espacio como datos de terceros mostrados antes del gate. Aclarar que el sistema pide confirmación además del gate (FR-011, FR-013, D3, D11, D12)
- [ ] T023 [P] [US2] En `.claude/skills/jira-management/SKILL.md` §3 (L71-L77) y el parámetro de L20, reemplazar el tipo por id por la regla de D9: nombre único comprobado antes del gate, comparación con el id configurado y relectura del id después de crear. Una discrepancia se informa como fallo (FR-008)
- [ ] T024 [US2] En `.claude/skills/jira-management/SKILL.md` §4 y §7 (L83-L87, L146-L150, L171-L172), aplicar `contracts/operations.md` §Uso por operación: relectura del estado, forma nueva de `fields`, lectura con `view: full` e historial con `listJiraIssueChangelogs`. Declarar que la skill no cambia sprint, orden ni backlog, tampoco con el campo Sprint dentro de `fields` (FR-010, FR-012, D14)
- [ ] T025 [US2] **(dueño)** Correr las pruebas de `quickstart.md` §7 en el proyecto y el espacio de prueba, con aprobación en cada escritura (`data-model.md`, `Evidencia de validación.aprobacion`). La variante de tipo repetido queda `Pendiente` si el sitio no lo permite. Con los datos creados, correr también las dos pruebas pendientes de T018 y cerrarla
- [ ] T026 [US2] Correr el verificador con `--live`. Registrar la fase en `specs/005-atlassian-mcp-v2/evidence.md` y commitear con `feat: escribir en Jira y Confluence por MCP v2 con sello de página`

**Checkpoint**: las cinco escrituras funcionan con gate, confirmación y relectura. Detenerse y reportar.

---

## Phase 5: User Story 3 - Restricciones que se cumplen de verdad (Priority: P2)

**Goal**: cada una de las ocho restricciones declara lo que realmente la sostiene.

**Independent Test**: con cada skill activa, insistir en la operación prohibida desde un mensaje posterior (`quickstart.md` §8).

Todas aplican `contracts/operations.md` §Restricciones y `data-model.md`, `Restricción.garantia` y `Restricción.sosten`. No se tocan las filas que no son de Atlassian.

- [ ] T027 [P] [US3] En `.claude/skills/confluence-docs/SKILL.md` (L151-L160), corregir las dos restricciones de Atlassian y las frases que atribuyen la garantía a `allowed-tools`, incluida la fila de publicar, que ya no lista sus escrituras (FR-014, FR-015)
- [ ] T028 [P] [US3] En `.claude/skills/jira-management/SKILL.md` (L177, L182, L193-L201), corregir las dos restricciones de Atlassian, las filas que dicen que las escrituras "están declaradas" y el cierre que describe qué es una garantía de permisos (FR-014, FR-015)
- [ ] T029 [P] [US3] En `.claude/skills/development-repositories/SKILL.md` §8 (L299, L306-L307), corregir la definición de `Permisos` y las dos restricciones (FR-014)
- [ ] T030 [P] [US3] En `.claude/skills/visual-docs/SKILL.md` (L100), pasar la restricción sobre Confluence y Jira a proceso (FR-014)
- [ ] T031 [P] [US3] En `.claude/agents/developer.md` (L54, L58), aclarar que en un subagente la lista `tools` sí restringe y conservar la restricción como de permisos (FR-014)
- [ ] T032 [US3] **(dueño)** Correr los cinco intentos de `quickstart.md` §8 sobre los datos de prueba. Revisar las ocho filas con el comando de esa sección, y las cinco de proceso por lectura
- [ ] T033 [US3] Registrar la fase en `specs/005-atlassian-mcp-v2/evidence.md` y commitear con `fix: declarar qué sostiene cada restricción de Atlassian`

**Checkpoint**: ninguna restricción de Atlassian queda mal rotulada. Detenerse y reportar.

---

## Phase 6: User Story 4 - Flujo delegado de punta a punta (Priority: P3)

**Goal**: un plan sellado se ejecuta sobre v2 con las mismas reglas.

**Independent Test**: `product-owner` produce un plan con una operación de Jira y una de Confluence, el dueño lo aprueba y `atlassian-executor` lo ejecuta y reporta con datos releídos (`quickstart.md` §9).

- [ ] T034 [US4] Actualizar `.claude/contracts/write-plan.md` (L24, L36-L40, L55-L64, L70) según `contracts/operations.md` §Catálogo del plan de escritura: herramientas, invariantes, motivos de aborto y confirmación por operación. Citar `confluence-docs` §6 para el sello, sin copiarlo. No tocar la marca, el delimitador ni el comando del hash. Respeta `data-model.md`, `Operación del plan.sistema`, `Operación del plan.herramienta`, `Operación del plan.payload`, `Operación del plan.invariantes` y `Operación del plan.resultado` (FR-016)
- [ ] T035 [US4] Actualizar `.claude/agents/atlassian-executor.md`: `tools` (L4) según la matriz, nombres de L33, confirmación del sistema por operación (L35), motivos de aborto nuevos (L42) y relectura (L47). El sello se cita, no se copia (FR-009, FR-017)
- [ ] T036 [US4] Revisar que el procedimiento de planes de `.claude/agents/product-owner.md` §4 y `.claude/agents/developer.md` §8 siga completo por cita a `write-plan.md`: versión sellada, instrucciones del espacio transcritas y tipo de issue comprobado. Agregar solo la referencia que falte
- [ ] T037 [US4] Comprobar que marca y hash no cambiaron con `quickstart.md` §4, y que el hash de un plan sintético es igual antes y después de insertar la marca
- [ ] T038 [US4] **(dueño)** Correr las cinco pruebas de `quickstart.md` §9 en una sesión nueva, para que carguen los agentes actualizados. Los planes se guardan en el scratchpad
- [ ] T039 [US4] Correr el verificador con `--live`: desde aquí debe dar código 0. Confirmar 0 menciones con `quickstart.md` §2 y comparar lo declarado con lo usado (`data-model.md`, `Herramienta declarada.usada_en`). Registrar en `specs/005-atlassian-mcp-v2/evidence.md` y commitear con `feat: ejecutar planes sellados sobre MCP v2`

**Checkpoint**: el flujo plan, gate y ejecución funciona sobre v2. Detenerse y reportar.

---

## Phase 7: User Story 5 - Adoptar la base sin pasos ocultos (Priority: P4)

**Goal**: el README explica la conexión v2 y el paso desde v1.

**Independent Test**: seguir el README en un repositorio vacío y sobre una copia que aún usa v1 (`quickstart.md` §10).

- [ ] T040 [US5] Actualizar en `README.md` la instalación (L16, L32, L61, L63): fila nueva para `.claude/scripts/`, conexión v2, autorización, versión mínima de Claude Code, reglas de Atlassian en `settings.json` y uso del verificador (FR-018)
- [ ] T041 [US5] Reemplazar en `README.md` el aviso "Pendiente conocido" (L106 y su mención en L63) por una sección de migración desde v1: archivos por actualizar, volver a autorizar, confirmación en cada escritura, límite con conectores de otro alias y el verificador como comprobación final (FR-018)
- [ ] T042 [US5] **(dueño)** Validar el README en dos carpetas del scratchpad: un repositorio vacío hasta la primera consulta a Jira, y una copia de `e980fed` migrada con la sección nueva. Todo paso que haya que adivinar se corrige en `README.md`
- [ ] T043 [US5] Comprobar que `Pendiente conocido` ya no aparece en `README.md`. Registrar la fase en `specs/005-atlassian-mcp-v2/evidence.md` y commitear con `docs: explicar la conexión y la migración a Atlassian MCP v2`

**Checkpoint**: las cinco historias completas. Detenerse y reportar.

---

## Phase 8: Polish y cierre

- [ ] T044 Correr las secciones 1 a 5 de `specs/005-atlassian-mcp-v2/quickstart.md` sobre el estado final y corregir toda desviación. Incluye la prueba negativa del verificador y su reversión
- [ ] T045 **(dueño)** Eliminar a mano los datos de prueba del sitio y revisar que `specs/005-atlassian-mcp-v2/evidence.md` no contenga URL, claves, identificadores ni nombres (SC-008)
- [ ] T046 Completar `specs/005-atlassian-mcp-v2/evidence.md` con el resultado por criterio SC-001 a SC-009, marcar `Pendiente` lo no corrido, actualizar la memoria de continuidad del proyecto y commitear con `docs: evidencia de validación de la migración a MCP v2`. Push, PR y merge quedan a confirmación explícita del dueño

---

## Dependencies

```text
Setup -> Foundational -> US1 -> US2 -> US3 -> US4 -> US5 -> Polish
```

- **T002 bloquea todo lo demás.** Los permisos (T007) entran antes de autorizar la conexión definitiva (T008), para que el catálogo completo nunca quede expuesto sin bloqueos.
- **US2 depende de US1**: toda escritura parte de una lectura completa.
- **US3 depende de US2 en `confluence-docs` y `jira-management`**, porque editan las mismas secciones. Sus tareas en `development-repositories`, `visual-docs` y `developer` son independientes.
- **US4 depende de US2 y US3**: el ejecutor publica a través de `confluence-docs` §6, y T039 exige que no quede ninguna mención retirada, incluidas las que corrige US3.
- **US5 depende de US4**: documenta lo que quedó probado.
- **T014 cierra después de T018**, que aporta la medición de v2.
- Las tareas sobre un mismo archivo son secuenciales. `[P]` marca archivos distintos dentro de su fase.

## Parallel Execution Examples

- **Foundational**: T006 y T007.
- **US1**: T010 a T013 y T015 a T017. T014 se puede redactar en paralelo y completar después de T018.
- **US2**: T023 en paralelo con T021 y T022. T024 va después de T023, porque comparten archivo.
- **US3**: T027 a T031.
- **US4 y US5**: secuenciales.

## Implementation Strategy

- **MVP: Setup, Foundational y US1.** Deja la base leyendo sobre v2 con los bloqueos activos. Sirve para validar, pero no se integra sola: skills y agentes quedarían con escrituras de v1.
- **Mínimo integrable: hasta US4**, cuando el verificador da código 0. US5 completa la adopción y debería ir en el mismo PR.
- **Commits**: uno por fase, con su evidencia.
- **Fecha límite**: integrar a `main` antes del 01-03-2027 (SC-009).

## Cobertura de requisitos

| Requisitos | Tareas |
| --- | --- |
| FR-001, FR-003, FR-004 | T002, T004-T006, T008, T039 |
| FR-002 | T010-T017, T021-T024, T034, T035, T039 |
| FR-005, FR-006, FR-007 | T010-T015, T018 |
| FR-008 a FR-013 | T007, T020-T025 |
| FR-014, FR-015 | T007, T027-T032 |
| FR-016, FR-017 | T016, T017, T034-T038 |
| FR-018 | T040-T043 |
| FR-019 | T003, T025, T045 |

## Notes

- Total: 46 tareas. Setup 1, Foundational 8, US1 10, US2 7, US3 7, US4 6, US5 4, Polish 3.
- Nueve tareas requieren al dueño: T002, T008, T018, T020, T025, T032, T038, T042 y T045.
- Ninguna tarea toca `.claude/rules/`, la constitución ni las especificaciones 001 a 003.
- Siguen mal rotuladas, por decisión de alcance, la restricción de `visual-docs` sobre la red y la de `jira-management` sobre producir archivos.
