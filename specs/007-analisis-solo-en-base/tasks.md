# Tasks: Análisis de seguridad solo en la base

**Input**: documentos de diseño de `/specs/007-analisis-solo-en-base/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (decisiones D1-D12, reglas reemplazadas §4, mapa de cambios §5, riesgos §6), [data-model.md](data-model.md), [contracts/cli.md](contracts/cli.md), [contracts/copy-and-weight.md](contracts/copy-and-weight.md), [quickstart.md](quickstart.md)

**Gate del dueño**: cada fase arranca con una invocación de `/speckit-implement`. Setup y Foundational van juntas. Al cerrar una fase, la ejecución se detiene y reporta.

**Tareas con el dueño**: las marcadas **(dueño)** necesitan su evaluación o su confirmación. Sin eso no se dan por hechas.

**Tests**: el plan pide `unittest` sin red. En cada fase las pruebas se escriben antes que el código y deben fallar primero, salvo las de T007, que protegen algo que ya funciona. Las pruebas en vivo son las del [quickstart.md](quickstart.md). Todo se registra en `evidence.md`.

**Orden de las historias**: US3 y US2 van antes que US1, aunque las tres son P1. La protección entra antes que la exclusión de los análisis.

**Alteraciones de prueba**: se hacen en copias temporales, nunca en el repositorio de la base.

**Datos locales**: ningún archivo versionado lleva rutas del equipo ni datos de la configuración personal.

**Abreviatura**: "el script" es `.claude/scripts/third-party-skills.py`, "las pruebas" son `.claude/third-party-skills/tests/test_third_party_skills.py` y "las pruebas de copia" son `.claude/third-party-skills/tests/test_copy.py`.

## Phase 1: Setup

- [X] T001 Verificar en la raíz del repo: rama `007-analisis-solo-en-base` activa, sin cambios de `main` por traer, requisitos de "Preparación" de `specs/007-analisis-solo-en-base/quickstart.md`, y en verde las pruebas del catálogo, las de `visual-docs` y `.claude/scripts/check-atlassian-tools.py`
- [X] T002 Crear `specs/007-analisis-solo-en-base/evidence.md` con una sección por fase y la línea base: versiones de las herramientas, cantidad de pruebas y peso de la copia en `c30b88d` y `a7313c4`. Commitear los artefactos de diseño de `specs/007-analisis-solo-en-base/` con `docs: especificar los análisis de seguridad solo en la base`, si aún no lo están

---

## Phase 2: Foundational

**Bloquea a las cinco historias.** Todas necesitan distinguir la base de un proyecto.

- [X] T003 Marcar como base la preparación común de las pruebas: una línea en `Case.setUp` de `.claude/third-party-skills/tests/test_third_party_skills.py` que crea la carpeta `tests` (D12). La suite completa tiene que seguir en verde con el script actual
- [X] T004 Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` un grupo que corre como proyecto, sin carpeta `tests`, sin análisis y con una base aparte. Casos: `list`, `show`, `verify`, `remove` y `validate` sin red y sin análisis; `validate` dice qué regla aplicó en cada tipo de copia; con algunos análisis, cuenta solo los que faltan; uno presente que no calza es un error en todos los comandos. Deben fallar
- [X] T005 Implementar en `.claude/scripts/third-party-skills.py` el tipo de copia y la ausencia tolerada, según D1, D3 y `contracts/cli.md` §3. Cubre de `data-model.md` §1 `Tipo de copia.Base` y `Tipo de copia.Proyecto`, y de `data-model.md` §3 `Análisis en un proyecto.Ausente`, `Análisis en un proyecto.Presente y conforme` y `Análisis en un proyecto.Presente y no conforme` (FR-007 a FR-011)
- [X] T006 Comprobar que pasan las pruebas de T004 y las 149 anteriores, y que `validate` en la base sigue conforme. Registrarlo en `specs/007-analisis-solo-en-base/evidence.md` y commitear con `feat: distinguir la base de un proyecto y tolerar análisis ausentes`

**Checkpoint**: un proyecto sin análisis funciona, pero `install` todavía no compara con la base. No se integra en este punto. Detenerse y reportar.

---

## Phase 3: User Story 3 - Mantener la exigencia en la base (Priority: P1)

**Goal**: la base sigue exigiendo un análisis por versión, con todas las comprobaciones de hoy, y nunca borra uno por su cuenta.

**Independent Test**: en una copia completa de la base, borrar un análisis, luego todos, y luego alterar el commit de uno. Los tres casos fallan (`quickstart.md` §4).

- [X] T007 [US3] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas de la exigencia en la base: borrar por separado el análisis de una versión vigente, una anterior, una retirada y una skill excluida; borrar todos; borrar la carpeta; alterar skill, commit y huella; y un hallazgo grave sin aceptar. Cada una nombra el archivo. Ya deben pasar: comprobar que fallan si el script trata la carpeta como proyecto (FR-007, FR-010)
- [X] T008 [US3] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` la prueba de que `refresh` en la base no borra análisis ni lo anuncia, y ajustar `test_warns_about_what_would_be_lost`, la única prueba de la 006 que cambia (D12). Deben fallar
- [X] T009 [US3] Implementar FR-019 en `.claude/scripts/third-party-skills.py`: en la base, `refresh` agrega y reemplaza análisis, pero no borra ninguno (D8)
- [X] T010 [US3] Correr `specs/007-analisis-solo-en-base/quickstart.md` §4 en un clon temporal con los once análisis reales (SC-003). Registrar el resultado en `specs/007-analisis-solo-en-base/evidence.md` y commitear con `feat: conservar los análisis de la base al traer el catálogo`

**Checkpoint**: la base no puede perder un análisis sin que la validación falle. Detenerse y reportar.

---

## Phase 4: User Story 2 - Instalar con la misma protección (Priority: P1)

**Goal**: en un proyecto, `install` y `update` comparan el catálogo completo con la base antes de mostrar el plan.

**Independent Test**: en un proyecto sin análisis, alterar el commit y la huella de una ficha, intentar instalar esa skill y comprobar que nada cambió. Repetir con la base inaccesible (`quickstart.md` §3).

### Pruebas

- [X] T011 [US2] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas de comparación, con cada resultado de `data-model.md` §4. No coincide: commit, huella, hallazgo aceptado que falta, hallazgo aceptado que sobra, y un análisis que está en la carpeta pero no en el catálogo de la base. Repetir con una ficha que no es de la skill pedida. Coincide: ficha intacta, y base con una versión más nueva. En cada rechazo cambian 0 archivos y el mensaje nombra la ficha y `refresh`. Deben fallar
- [X] T012 [US2] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas de acceso a la base: no responde, carpeta que no es una copia de la base, base inválida, base sin sus análisis, y `--from` con carpeta y con dirección. Con sus códigos de `contracts/cli.md` §4. Incluir que sin nada que descargar no la consulta, que la descarga una sola vez por comando y que el plan muestra cuál usó. Deben fallar
- [X] T013 [US2] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas de retiros y de `update`: retirada o excluida solo en la base, junto con otra que sí se instala; retirada con un hallazgo grave nuevo, que no cuenta como alterada (D5); `update` a una versión retirada saca el grupo que comparte una variable; `update` consulta la base si una versión cambia, aunque no esté instalada (D6); y en la base se usan sus propios análisis, salvo con `--from`. Deben fallar

### Implementación

- [X] T014 [US2] Separar en `.claude/scripts/third-party-skills.py` la parte de `refresh` que obtiene y valida una copia de la base, para que la usen los tres comandos. Las pruebas de `refresh` pasan sin cambios (D4, FR-018)
- [X] T015 [US2] Implementar en `.claude/scripts/third-party-skills.py` la comparación, en el orden de `data-model.md` §4: `Comparación con la base.Excluida`, `Comparación con la base.No coincide`, `Comparación con la base.Retirada` y `Comparación con la base.Coincide` (FR-012, FR-030, D4, D5)
- [X] T016 [US2] Conectar la comparación y `--from` a `install` en `.claude/scripts/third-party-skills.py`, con los pasos, códigos y mensajes de `contracts/cli.md` §2 y §4 (FR-013, FR-014, FR-015, FR-029, D6, D7)
- [X] T017 [US2] Conectar la comparación y `--from` a `update` en `.claude/scripts/third-party-skills.py`, incluido el grupo que comparte una variable (`contracts/cli.md` §4, D6)
- [X] T018 [US2] Actualizar "Skills de terceros" en `README.md`: `install` y `update` necesitan acceso a la base, `--from` en la tabla de comandos y con una base privada, y cuándo se detecta un retiro, según `contracts/copy-and-weight.md` §4 (FR-027)
- [X] T019 [US2] Correr `specs/007-analisis-solo-en-base/quickstart.md` §3 en proyectos temporales con los análisis quitados a mano, porque la copia todavía los trae (SC-006, SC-011, SC-012). Registrar el resultado en `specs/007-analisis-solo-en-base/evidence.md` y commitear con `feat: comparar el catálogo con la base al instalar y actualizar`

**Checkpoint**: una ficha alterada no se instala aunque el proyecto no tenga análisis. Detenerse y reportar.

---

## Phase 5: User Story 1 - Partir un proyecto sin los análisis (Priority: P1)

**Goal**: un proyecto nuevo parte con 0 análisis, con todas las fichas y con un enlace a cada análisis.

**Independent Test**: copiar la base a un proyecto vacío siguiendo el README, contar los análisis copiados, medir el peso y recorrer el catálogo sin red (`quickstart.md` §2).

- [X] T020 [P] [US1] Crear `.claude/third-party-skills/tests/test_copy.py` con las pruebas de las rutas de copia de `contracts/copy-and-weight.md` §3, sobre el árbol de trabajo y sin escribir en el repositorio (D11). La copia inicial y cada fusión del README no llevan análisis ni pruebas, que es `Peso de la copia.Otra condición` de `data-model.md` §5. Los comandos se leen de `README.md` y sus rutas se evalúan sobre los archivos actuales, para que la prueba no dependa del historial. Deben fallar con once análisis en cada ruta (FR-025)
- [X] T021 [P] [US1] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas del enlace: una versión vigente, una anterior, una retirada y una skill excluida; con otra dirección en el catálogo cambia el enlace; y funciona sin red. Deben fallar (FR-004, FR-005, FR-006)
- [X] T022 [P] [US1] Mostrar en `.claude/scripts/third-party-skills.py` el enlace al análisis de cada versión y de una skill excluida, armado como dice D9
- [X] T023 [P] [US1] Excluir `reviews` de la copia en `.gitattributes`, junto a la línea de `tests` (D2, FR-001)
- [X] T024 [P] [US1] Actualizar `README.md`: excluir los análisis en las fusiones desde `c30b88d` y `e980fed`, y corregir la fila de `.claude/third-party-skills/` y "Qué cubre la seguridad y qué no" con dónde están los análisis y qué se comprueba en cada tipo de copia (FR-002, FR-027)
- [X] T025 [US1] Correr `specs/007-analisis-solo-en-base/quickstart.md` §2 y la fila de `c30b88d` y `e980fed` de su §5, y comprobar que el catálogo llega idéntico (FR-003, SC-001, SC-002, SC-004, SC-005). Registrar el resultado en `specs/007-analisis-solo-en-base/evidence.md` y commitear con `feat: dejar los análisis de seguridad solo en la base`

**Checkpoint**: las tres historias P1 están completas y se podrían integrar juntas. Detenerse y reportar.

---

## Phase 6: User Story 4 - Actualizar un proyecto que ya tiene los análisis (Priority: P2)

**Goal**: un proyecto que ya tiene el catálogo llega a 0 análisis con un solo bloque del README y `refresh`, viendo antes qué se borra.

**Independent Test**: en una copia de `ddf08c5`, `de3950b` y `a7313c4`, seguir el README para traer el script nuevo, traer el catálogo y revisar el plan, la confirmación y el resultado (`quickstart.md` §5).

- [X] T026 [US4] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas de `refresh` en un proyecto, según `contracts/cli.md` §5: propone borrar aunque el catálogo no cambie; señala los distintos y los que la base ya no cita; no toca un archivo ajeno; sin confirmar cambian 0 archivos y termina con código 3; no guarda ninguno; repetir dice que está al día; un fallo a mitad de camino y un archivo que cambia mientras pregunta dejan todo como estaba; con el catálogo del proyecto roto cuentan solo los de la base; y un origen que es un proyecto sin análisis se rechaza. Deben fallar
- [X] T027 [US4] Implementar `refresh` en un proyecto en `.claude/scripts/third-party-skills.py`, según D8 y `contracts/cli.md` §5. Cubre de `data-model.md` §3 `Análisis en un proyecto.Distinto al de la base` y `Análisis en un proyecto.Ajeno`, y su única transición (FR-016, FR-017, FR-020, FR-021)
- [X] T028 [US4] Agregar a "Skills de terceros" de `README.md` la sección para traer el script nuevo, con el bloque de `contracts/copy-and-weight.md` §2, y corregir en "Mantener" qué archivos cambia `refresh` y se commitean (FR-022, D10). La prueba de fusiones de T020 debe reconocer también este bloque
- [X] T029 [US4] Recorrer `specs/007-analisis-solo-en-base/quickstart.md` §5 con `ddf08c5`, `de3950b` y `a7313c4`, incluido un script adaptado y el bloque repetido (SC-007, SC-008, FR-023). `main` todavía no tiene el script nuevo: usar como `BASE` un clon temporal cuya rama `main` lleve estos cambios. Registrar el resultado en `specs/007-analisis-solo-en-base/evidence.md` y commitear con `feat: retirar los análisis copiados al traer el catálogo`

**Checkpoint**: los proyectos existentes se actualizan sin pasos manuales, y los que no lo hacen siguen funcionando. Detenerse y reportar.

---

## Phase 7: User Story 5 - Vigilar el peso (Priority: P3)

**Goal**: pasarse del tope de 200 KB hace fallar una prueba, no se descubre midiendo a mano.

**Independent Test**: ejecutar las pruebas con la base actual, que pasan, y con un archivo agregado que supere el tope, que fallan.

- [X] T030 [US5] Agregar a `.claude/third-party-skills/tests/test_copy.py` la prueba de peso y la del exceso provocado, con `Peso de la copia.Qué se suma`, `Peso de la copia.Línea base` y `Peso de la copia.Tope` de `data-model.md` §5. La línea base queda como constante, con su commit y su método al lado. El mensaje dice cuánto agrega la copia y cuál es el tope (FR-024, FR-026, D11)
- [X] T031 [US5] Comprobar en un clon temporal que las pruebas pasan sin cambios, fallan con 1 KB sobre el tope y fallan si se quita la línea de `reviews` de `.gitattributes`, aunque el peso siga bajo el tope (SC-009). Comprobar que correrlas no escribe en el repositorio. Registrar el resultado en `specs/007-analisis-solo-en-base/evidence.md` y commitear con `test: vigilar el peso de la copia de la base`

**Checkpoint**: las cinco historias completas. Detenerse y reportar.

---

## Phase 8: Polish y cierre

- [X] T032 Revisar los cambios de `.claude/scripts/third-party-skills.py` con un agente independiente de solo lectura, enfocado en saltarse la comparación, borrar un archivo ajeno, rutas hostiles en el catálogo recibido, enlaces simbólicos en `reviews`, e interrupciones a mitad de camino. Cada defecto confirmado se corrige con su prueba
- [X] T033 Correr las secciones 1 a 6 de `specs/007-analisis-solo-en-base/quickstart.md` sobre el estado final, salvo la fila que sigue una persona. Incluye la lista de pruebas de la 006 que cambiaron (SC-010), el tiempo de la comparación en tres corridas, los artefactos de la 006 sin cambios (FR-028) y la búsqueda de datos locales. Corregir toda desviación
- [X] T034 Completar `specs/007-analisis-solo-en-base/evidence.md` con el resultado por criterio, SC-001 a SC-012, y dejar `Pendiente` lo no corrido. Actualizar la memoria de continuidad y commitear con `docs: evidencia de validación de los análisis solo en la base`
- [X] T035 **(dueño)** Seguir sin ayuda la sección de `README.md` que trae el script nuevo, en un proyecto de prueba de `a7313c4` y con el clon de T029 como `BASE`, que prepara el agente. Llega a 0 análisis sin preguntar nada. Registrar el resultado en `specs/007-analisis-solo-en-base/evidence.md` y corregir lo que haya tenido que adivinar
- [X] T036 **(dueño)** Pedir confirmación para subir la rama `007-analisis-solo-en-base` y abrir el pull request, con `specs/007-analisis-solo-en-base/evidence.md` como respaldo. El merge es otra confirmación

---

## Dependencies

```text
Setup -> Foundational -> US3 -> US2 -> US1 -> US4 -> US5 -> Polish
```

- **Foundational bloquea todo.** Sin el tipo de copia no se sabe a quién exigirle los análisis.
- **US3 solo depende de Foundational.** Va primero porque comprueba que tolerar la ausencia no debilitó a la base.
- **US2 depende de Foundational.** T014 cambia `refresh`, así que va después de T009.
- **US1 depende de US2 para integrarse**, no para escribirse: excluir los análisis sin la comparación dejaría proyectos sin protección.
- **US4 depende de US2 y US1**: usa la copia de la base de T014, y la prueba de fusiones de T020.
- **US5 depende de US1**: comparte el archivo de pruebas, y el peso final se mide sin los análisis.
- Las tareas sobre un mismo archivo son secuenciales. `[P]` marca archivos distintos dentro de su fase, una vez cerradas las tareas que la preceden.

## Parallel Execution Examples

- **US1, pruebas**: T020 y T021, en dos archivos distintos.
- **US1, cambios**: T022, T023 y T024, después de T020 y T021.
- **Foundational, US3, US2, US4 y US5**: secuenciales, porque comparten el script o el archivo de pruebas.
- **Polish**: secuencial.

## Implementation Strategy

- **MVP: hasta US1, con las tres historias P1 juntas.** US1 sola baja el peso, pero deja la instalación sin protección.
- **Mínimo útil para los proyectos que ya existen: hasta US4.** Si se integra antes, siguen funcionando con sus análisis y el script anterior.
- **US5 se puede postergar**, con el riesgo de que el tope vuelva a depender de una medición manual.
- **Un commit por fase**, con su evidencia. Cada uno deja la suite en verde.
- **La rama se integra completa, en un solo pull request**, después de Polish.

## Cobertura de requisitos

| Requisitos | Tareas |
| --- | --- |
| FR-001, FR-002, FR-003 | T020, T023-T025 |
| FR-004, FR-005, FR-006 | T021, T022, T025 |
| FR-007, FR-010 | T004, T005, T007, T010 |
| FR-008, FR-009, FR-011 | T004, T005, T025 |
| FR-012 a FR-015, FR-029, FR-030 | T011-T013, T015-T017, T019 |
| FR-016, FR-017, FR-020, FR-021 | T026, T027, T029 |
| FR-018 | T012, T014, T026 |
| FR-019 | T008-T010 |
| FR-022, FR-023 | T028, T029, T035 |
| FR-024, FR-025, FR-026 | T020, T030, T031 |
| FR-027 | T018, T024 |
| FR-028 | T033 |

| Criterios | Tareas |
| --- | --- |
| SC-001, SC-002, SC-004, SC-005 | T025 |
| SC-003 | T010 |
| SC-006, SC-011, SC-012 | T019 |
| SC-007, SC-008 | T029, T035 |
| SC-009 | T031 |
| SC-010 | T003, T006, T008, T033 |

## Notes

- Total: 36 tareas. Setup 2, Foundational 4, US3 4, US2 9, US1 6, US4 4, US5 2, Polish 5.
- Dos tareas requieren al dueño: T035 y T036. El 29-12-2026 autorizó por escrito que el agente las hiciera por él, solo en esa corrida. Ninguna persona completó el recorrido de T035: el detalle está en `evidence.md`.
- Ninguna tarea cambia el catálogo, los análisis, `settings.json`, las reglas ni los artefactos de la 006.
- Después del merge falta repetir la primera fila de `quickstart.md` §3 contra la base publicada. T034 la deja `Pendiente` en la evidencia.
