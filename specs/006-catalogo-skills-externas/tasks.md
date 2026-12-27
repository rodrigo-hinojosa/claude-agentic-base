# Tasks: Catálogo de skills de terceros

**Input**: documentos de diseño de `/specs/006-catalogo-skills-externas/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (decisiones D1-D17, mapa de cambios §5, vacíos §6), [data-model.md](data-model.md), [contracts/catalog.md](contracts/catalog.md), [contracts/cli.md](contracts/cli.md), [contracts/security-review.md](contracts/security-review.md), [contracts/settings-and-coexistence.md](contracts/settings-and-coexistence.md), [quickstart.md](quickstart.md)

**Gate del dueño**: cada fase arranca con una invocación de `/speckit-implement`. Setup y Foundational van juntas. Al cerrar una fase, la ejecución se detiene y reporta.

**Tareas con el dueño**: las marcadas **(dueño)** necesitan su aprobación, su equipo o su evaluación. Sin eso no se dan por hechas.

**Tests**: el plan pide `unittest` sin red. En cada fase del script las pruebas se escriben antes que el código y deben fallar primero. Las pruebas en vivo son las del [quickstart.md](quickstart.md). Todo se registra en `evidence.md`.

**Contenido de terceros**: se descarga en una carpeta temporal fuera del repositorio, se trata como dato y no se ejecuta. La única excepción es T045, con aprobación.

**Datos locales**: ningún archivo versionado lleva rutas del equipo ni datos de la configuración personal (FR-032).

**Abreviatura**: "el script" es `.claude/scripts/third-party-skills.py` y "las pruebas" son `.claude/third-party-skills/tests/test_third_party_skills.py`.

## Phase 1: Setup

- [X] T001 Verificar en la raíz del repo: rama `006-catalogo-skills-externas` activa, requisitos de `specs/006-catalogo-skills-externas/quickstart.md` §0, y en verde las dos suites existentes de su §1 (`visual-docs` y `check-atlassian-tools.py`)
- [X] T002 Crear `specs/006-catalogo-skills-externas/evidence.md` con una sección por fase y la línea base: versiones de las herramientas, peso de lo que se copia a un proyecto en `c30b88d` (SC-003) y un resumen del repositorio `Skills` de origen (SC-012). Ese resumen es la salida de `git status` y el SHA-256 de la lista de sus archivos con tamaño y fecha, sin su ruta

---

## Phase 2: Foundational

**Bloquea a las cinco historias.** Los límites entran antes que cualquier skill.

- [X] T003 [P] Crear `.claude/third-party-skills/.gitignore` con `installed/` y `.work/`
- [X] T004 [P] Agregar a `.claude/settings.json` el fragmento de `contracts/settings-and-coexistence.md` §1, sin cambiar las reglas existentes. La versión de HyperFrames es la del último release publicado ese día, y T021 la confirma o la corrige (FR-033, FR-034, FR-035, D8, D9)
- [X] T005 Escribir en `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas del núcleo, con repositorios de Git locales: huella estable y sensible a cada cambio, rutas rechazadas por D3, `measure`, y un caso que falla por cada una de las diez reglas de `contracts/catalog.md` §2. La dirección y el protocolo se reemplazan en memoria, nunca con una opción del script. Deben fallar
- [X] T006 Crear `.claude/scripts/third-party-skills.py` con el núcleo: ubicación de la raíz, lectura del catálogo, descarga por commit sin `checkout`, manifiesto y huella, según D3, D4 y `contracts/catalog.md` §4. Git corre sin la configuración global de la persona y solo acepta HTTPS (FR-013)
- [X] T007 Implementar `measure` en `.claude/scripts/third-party-skills.py` según `contracts/cli.md` §2, incluida la licencia que vive fuera de la carpeta (FR-018). `--output` solo acepta una carpeta vacía fuera de `.claude/skills/`
- [X] T008 Implementar `validate` en `.claude/scripts/third-party-skills.py` con las diez reglas de `contracts/catalog.md` §2. Comprueba estos campos de `data-model.md`: `Ficha.Nombre`, `Ficha.Repositorio`, `Ficha.Estado`, `Ficha.Activación`, `Ficha.Relacionadas`, `Ficha.Versiones`, `Versión.Commit`, `Versión.Descargas`, `Versión.Ajustes`, `Versión.Huella`, `Versión.Análisis`, `Versión.Aprobación`, `Versión.Riesgos aceptados` y `Versión.Estado`
- [X] T009 Comprobar el resultado y registrarlo en `specs/006-catalogo-skills-externas/evidence.md`: las pruebas de T005 pasan, `measure` da dos veces la misma huella sobre `webapp-testing`, y con el `settings.json` real se repiten P3, P6 y P7 de `research.md` §2.1, más `npx skills`. Commitear con `feat: medir y validar skills de terceros con límites activos`

**Checkpoint**: límites activos, y el catálogo se puede medir y validar. Detenerse y reportar.

---

## Phase 3: User Story 1 - Catalogar solo skills revisadas (Priority: P1)

**Goal**: once skills con ficha completa o excluidas con motivo, cada una respaldada por un análisis de su commit exacto.

**Independent Test**: tomar una ficha y, solo con sus datos, llegar al repositorio original, al commit y al análisis de ese mismo commit. Repetir `measure` da la misma huella (`quickstart.md` §2).

- [X] T010 [US1] **(dueño)** Pedir aprobación para construir la imagen de SkillSpector 2.14.0, que descarga software de terceros (D15). Si la aprueba, construirla fuera del repositorio, comprobar que corre sin red y anotar versión e identificador en `specs/006-catalogo-skills-externas/evidence.md`. Si la rechaza, se omite T012 y cada análisis lo declara
- [X] T011 [US1] Fijar la última versión de los cinco repositorios con el criterio de D6 y obtener el contenido de las once skills con `measure --output`. Crear `.claude/third-party-skills/catalog.json` con el encabezado de `contracts/catalog.md` §1 y sin fichas. Registrar commit, versión, archivos, peso y huella en `specs/006-catalogo-skills-externas/evidence.md` (FR-003)
- [X] T012 [US1] Correr SkillSpector sobre las once carpetas, sin modelo, sin red y con el contenido en solo lectura. Los resultados quedan fuera del repositorio. Anotar en `specs/006-catalogo-skills-externas/evidence.md` el comando y el recuento por skill

Las seis tareas siguientes aplican las pasadas 2 a 4 de `contracts/security-review.md` §2 y su plantilla de §4. Cubren `data-model.md`, `Análisis de seguridad`, y FR-006 a FR-011. Confirman o descartan cada hallazgo de T012 leyendo el archivo.

- [X] T013 [P] [US1] Analizar las tres skills de superpowers en `.claude/third-party-skills/reviews/systematic-debugging-<commit7>.md`, `test-driven-development-<commit7>.md` y `verification-before-completion-<commit7>.md`. `systematic-debugging` cita a sus compañeras con el nombre del plugin: el aviso va en su ficha, `Ficha.Avisos`, según el caso borde de la spec
- [X] T014 [P] [US1] Analizar las dos skills de Anthropic en `.claude/third-party-skills/reviews/skill-creator-<commit7>.md` y `webapp-testing-<commit7>.md`
- [X] T015 [P] [US1] Analizar `hyperframes`, `hyperframes-cli` y `hyperframes-registry` en sus tres archivos de `.claude/third-party-skills/reviews/`. Resolver los comportamientos de `research.md` §3: lanzador, envíos, instalación de otras skills y avisos de versión. Comprobar que ninguna depende de `brag`
- [X] T016 [P] [US1] Analizar `media-use` en `.claude/third-party-skills/reviews/media-use-<commit7>.md`, incluidos los paquetes opcionales que sugiere instalar y el uso de una cuenta de HeyGen
- [X] T017 [P] [US1] Analizar `anatomy` en `.claude/third-party-skills/reviews/anatomy-<commit7>.md`, con la pasada 4 sobre el código minificado
- [X] T018 [P] [US1] Analizar `archify` en `.claude/third-party-skills/reviews/archify-<commit7>.md`, con la pasada 4 sobre el código incluido. Resolver los dos comportamientos de `research.md` §3, entre ellos la escritura en el archivo de reglas personales, y medir el costo del análisis (`research.md` §6)

Cada alta presenta lo de `contracts/security-review.md` §5, y el dueño aprueba o excluye **cada skill por separado**. Con su respuesta se completan la decisión en el análisis y la ficha en el catálogo, y `validate` debe dar código 0. Si la última versión no se aprueba, se analiza la más reciente que pueda aprobarse. Si ninguna lo logra, la skill queda excluida (FR-003, FR-010). Posponer una skill también la registra como excluida, con ese motivo, para no dejarla sin resolver (SC-001).

- [X] T019 [US1] **(dueño)** Decidir y dar de alta las tres de superpowers en `.claude/third-party-skills/catalog.json`. Esta alta fija el patrón de los campos que `validate` no comprueba, definidos en `data-model.md`: `Ficha.Para qué sirve`, `Ficha.No incluidas`, `Ficha.Avisos`, `Versión.Nombre visible`, `Versión.Ruta`, `Versión.Licencia`, `Versión.Requisitos`, `Versión.Servicios`, `Versión.Envíos` y `Versión.Peso y archivos`. Commitear con `feat: catalogar las skills de superpowers`
- [X] T020 [US1] **(dueño)** Decidir y dar de alta las dos de Anthropic en `.claude/third-party-skills/catalog.json`. Commitear con `feat: catalogar las skills de Anthropic`
- [X] T021 [US1] **(dueño)** Decidir y dar de alta las cuatro de HyperFrames en `.claude/third-party-skills/catalog.json`. Comprobar que npm publica esa versión exacta e igualarla en `.claude/settings.json`. Commitear con `feat: catalogar las skills de HyperFrames`
- [X] T022 [US1] **(dueño)** Decidir y dar de alta `anatomy` en `.claude/third-party-skills/catalog.json`. Commitear con `feat: catalogar anatomy`
- [X] T023 [US1] **(dueño)** Decidir y dar de alta `archify` en `.claude/third-party-skills/catalog.json`, con el riesgo aceptado y su motivo si corresponde. Commitear con `feat: catalogar archify`
- [X] T024 [US1] Correr las pruebas de `quickstart.md` §2, salvo las filas de `list` y `show`, que nacen en US2. Confirmar once skills resueltas (SC-001, SC-002). Registrar la fase en `specs/006-catalogo-skills-externas/evidence.md` y commitear con `docs: registrar la validación del catálogo`

**Checkpoint**: catálogo completo y aprobado. Ya sirve como lista de versiones revisadas. Detenerse y reportar.

---

## Phase 4: User Story 2 - Instalar solo las elegidas (Priority: P2)

**Goal**: elegir skills, instalarlas verificadas y reproducirlas en otro clon con un comando.

**Independent Test**: en un proyecto nuevo, instalar dos skills, commitear y clonar en otra carpeta. `install --yes` deja las mismas dos, idénticas (`quickstart.md` §3).

- [X] T025 [US2] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas de `list`, `show` e `install`, con un `claude` simulado y una configuración personal temporal: cada paso de `contracts/cli.md` §5, los códigos de §4, las fallas provocadas de `quickstart.md` §3, los cuatro orígenes de duplicado, la skill propia homónima y una interrupción en cada punto de escritura. Deben fallar
- [X] T026 [US2] Implementar `list` y `show` en `.claude/scripts/third-party-skills.py` según `contracts/cli.md` §1 (FR-012)
- [X] T027 [US2] Implementar en `.claude/scripts/third-party-skills.py` la búsqueda de duplicados según `data-model.md`, `Duplicado.Origen`, `Duplicado.Dónde se busca` y `Duplicado.Efecto si se instala igual`. Informa qué carpeta revisó y dice "no comprobado" si no pudo consultar los plugins (FR-024, FR-025, D11)
- [X] T028 [US2] Implementar en `.claude/scripts/third-party-skills.py` lo previo a instalar, pasos 1 a 5 de `contracts/cli.md` §5: rechazos, revisión de `settings.json`, plan con la información de FR-019, requisitos que no están en la máquina, relacionadas que faltan y confirmación (D13). Valida la selección según `data-model.md`, `Selección del proyecto.nombre y commit`. Si la skill tiene envíos, el plan dice que quedan apagados y cómo encenderlos
- [X] T029 [US2] Implementar en `.claude/scripts/third-party-skills.py` la escritura, pasos 6 y 7 de `contracts/cli.md` §5, con las garantías de §7: carpeta de trabajo, comprobación de la huella, `.claude/skills/.gitignore`, movimiento, manifiesto local y selección al final (FR-014 a FR-018, D7, D12)
- [X] T030 [US2] Correr en vivo `quickstart.md` §3 y las filas de `list` y `show` de §2, en proyectos temporales creados con `git archive` (D16), porque el README cambia recién en US5. Medir SC-003, SC-004, SC-005 y el tiempo de instalación del plan. Claude Code pide confirmar cada llamada con `--yes`
- [X] T031 [US2] Registrar la fase en `specs/006-catalogo-skills-externas/evidence.md` y commitear con `feat: instalar skills de terceros a pedido`

**Checkpoint**: se instala, se versiona solo la selección y un clon la reproduce. Detenerse y reportar.

---

## Phase 5: User Story 3 - Verificar, actualizar y quitar (Priority: P3)

**Goal**: saber si lo instalado está intacto y al día, y cambiarlo sin perder nada por accidente.

**Independent Test**: instalar dos skills, alterar una y verificar. Traer un catálogo de prueba con una versión nueva de la otra, actualizarla y quitar la alterada (`quickstart.md` §4).

- [X] T032 [US3] Agregar a `.claude/third-party-skills/tests/test_third_party_skills.py` las pruebas de `verify`, `update`, `remove` y `refresh`: los seis estados y su orden, cada tipo de alteración, manifiesto local adulterado, cambios locales con y sin `--discard-changes`, reposición tras una falla, y un catálogo nuevo con alta, versión, retiro y cambio de licencia. Deben fallar
- [X] T033 [US3] Implementar `verify` en `.claude/scripts/third-party-skills.py`, sin red y sin escribir. Clasifica según `data-model.md`, `Skill instalada y manifiesto.Clasificación al verificar`, e informa la fecha del catálogo y lo que falte en `settings.json` (FR-020)
- [X] T034 [US3] Implementar `update` en `.claude/scripts/third-party-skills.py` según `contracts/cli.md` §5: muestra los cambios, agrupa las skills que comparten una variable y repone la versión anterior si algo falla. Respeta las transiciones de `data-model.md`, `Versión.Estado` (FR-021, FR-023)
- [X] T035 [US3] Implementar `remove` en `.claude/scripts/third-party-skills.py` según `contracts/cli.md` §5, borrando solo lo que la instalación creó (FR-022, FR-023)
- [X] T036 [US3] Implementar `refresh` en `.claude/scripts/third-party-skills.py` según `contracts/cli.md` §5, con `--from` para una copia local (FR-005, FR-036, D14)
- [X] T037 [US3] Correr en vivo `quickstart.md` §4 en un proyecto temporal, y medir `verify` con las skills instaladas contra la meta de 2 segundos del plan. `refresh` se prueba con `--from`, porque el catálogo no está en `main` hasta integrar
- [X] T038 [US3] Registrar la fase en `specs/006-catalogo-skills-externas/evidence.md` y commitear con `feat: verificar, actualizar y quitar skills de terceros`

**Checkpoint**: los nueve comandos del script funcionan. Detenerse y reportar.

---

## Phase 6: User Story 4 - Convivir con lo que ya existe (Priority: P3)

**Goal**: sumar una skill no cambia cómo se trabaja, y cada límite declara qué lo sostiene.

**Independent Test**: con las skills de método instaladas, pedir una feature en lenguaje natural y comprobar que ninguna fase parte sola. Repetir la instalación con un plugin equivalente activo (`quickstart.md` §5).

- [X] T039 [US4] Crear `.claude/rules/10-skills-de-terceros.md` con el contenido obligatorio de `contracts/settings-and-coexistence.md` §3, en no más de 4 KB (FR-026, FR-027, FR-028, FR-035). Si `archify` o `anatomy` quedó excluida, resolver antes con el dueño qué se recomienda en su fila del criterio visual
- [X] T040 [P] [US4] Agregar en `.claude/rules/05-ramas-y-flujo-sdd.md`, sección "Ejecución manual de cada fase", el puntero de `contracts/settings-and-coexistence.md` §4
- [X] T041 [P] [US4] Agregar en `.claude/rules/06-nomenclatura-agentica.md`, sección "Excepciones", la categoría de skills de terceros de `contracts/settings-and-coexistence.md` §4 (FR-029)
- [X] T042 [P] [US4] Agregar en `.claude/skills/visual-docs/SKILL.md` el puntero al criterio visual de la regla 10 y correr su suite de pruebas, que debe pasar
- [X] T043 [US4] Correr las sesiones de `quickstart.md` §5 en un proyecto temporal, con los plugins personales desactivados solo ahí: cinco pedidos de feature, ocho sobre las skills por comando, diez visuales y los dos comandos (SC-009, SC-010, SC-015). Una skill excluida se registra como no aplicable. Si una prueba falla, corregir `.claude/rules/10-skills-de-terceros.md` y repetirla completa
- [X] T044 [US4] Instalar la selección con un plugin equivalente activo y comprobar el aviso, la omisión y que la configuración personal queda igual, según `quickstart.md` §5 (SC-008, FR-025). Registrar en `specs/006-catalogo-skills-externas/evidence.md`
- [X] T045 [US4] **(dueño)** Con su aprobación, crear en su equipo un video de tres segundos con HyperFrames y comprobar lo que pide `quickstart.md` §5 (SC-013, SC-014). Cierra el vacío de `research.md` §6 sobre `HYPERFRAMES_SKIP_SKILLS` y `HYPERFRAMES_NO_UPDATE_CHECK`. Si algo se envía, corregir los controles antes de seguir. Registrar en `specs/006-catalogo-skills-externas/evidence.md`
- [X] T046 [US4] Contrastar la tabla de `contracts/settings-and-coexistence.md` §2 con lo observado y corregir la regla 10 si algún límite declara más de lo que sostiene. Registrar la fase en `specs/006-catalogo-skills-externas/evidence.md` y commitear con `feat: delimitar el uso de skills de terceros`

**Checkpoint**: límites probados con las skills reales. Detenerse y reportar.

---

## Phase 7: User Story 5 - Adoptar el catálogo sin pasos ocultos (Priority: P4)

**Goal**: el README basta para elegir, instalar y mantener estas skills.

**Independent Test**: seguir el README en un proyecto vacío hasta usar una skill instalada, sin otra fuente (`quickstart.md` §6).

- [ ] T047 [US5] Actualizar en `README.md` lo existente: tablas de "Qué incluye" (configuración, reglas 00-10, scripts y la carpeta nueva) y copia de la base con `git archive`, que solo lleva lo ya commiteado, más el borrado de la selección (FR-031, D16)
- [ ] T048 [US5] Agregar en `README.md` la sección de skills de terceros con todo lo que pide FR-030 y los avisos que la spec le asigna en "Edge Cases": nube o sin red, retiros que se conocen al traer el catálogo, límites que no alcanzan a plugins ni a una terminal propia, y Linux sin probar. Incluye qué copiar en un proyecto que adoptó la base antes de esta feature, porque aún no tiene `refresh`. Remite a la regla 10 y al catálogo sin copiar sus tablas
- [ ] T049 [US5] Probar la copia desde un clon temporal de la base con skills instaladas y selección local: el proyecto nuevo no las trae (`quickstart.md` §6). Registrar en `specs/006-catalogo-skills-externas/evidence.md`
- [ ] T050 [US5] **(dueño)** Seguir el README en un proyecto vacío hasta usar `webapp-testing`, con el tiempo medido (SC-011). Todo paso que haya que adivinar se corrige en `README.md`
- [ ] T051 [US5] Registrar la fase en `specs/006-catalogo-skills-externas/evidence.md` y commitear con `docs: explicar el catálogo de skills de terceros`

**Checkpoint**: las cinco historias completas. Detenerse y reportar.

---

## Phase 8: Polish y cierre

- [ ] T052 Revisar `.claude/scripts/third-party-skills.py` con un agente independiente de solo lectura, enfocado en entradas no confiables: catálogo y selección alterados, rutas y nombres hostiles, argumentos que Git pueda tomar como opciones, protocolos distintos de HTTPS y escrituras fuera del proyecto. Cada defecto confirmado se corrige con su prueba
- [ ] T053 Correr las secciones 1, 2 y 7 de `specs/006-catalogo-skills-externas/quickstart.md` sobre el estado final, medir de nuevo SC-003 y comparar el repositorio `Skills` con la línea base de T002 (SC-012). Corregir toda desviación
- [ ] T054 Completar `specs/006-catalogo-skills-externas/evidence.md` con el resultado por criterio SC-001 a SC-016. Dejar `Pendiente` lo no corrido, incluido `refresh` contra `main`, que se prueba después del merge. Actualizar la memoria de continuidad y commitear con `docs: evidencia de validación del catálogo de skills de terceros`
- [ ] T055 **(dueño)** Pedir confirmación para subir la rama `006-catalogo-skills-externas` y abrir el pull request, con `specs/006-catalogo-skills-externas/evidence.md` como respaldo. El merge es otra confirmación

---

## Dependencies

```text
Setup -> Foundational -> US1 -> US2 -> US3 -> US4 -> US5 -> Polish
```

- **Foundational bloquea todo.** US1 necesita `measure` y `validate`, y los límites deben existir antes de instalar algo.
- **US2 necesita al menos una ficha aprobada**, no las once. Puede empezar después de T020. T030 se cierra con el catálogo completo, porque SC-004 se mide con todas las skills disponibles.
- **US3 depende de US2**: verifica y cambia lo que `install` deja.
- **US4 depende de US2 para sus pruebas.** T039 a T042 solo dependen de US1. T045 necesita aprobadas las cuatro de HyperFrames.
- **US5 depende de US3 y US4**: documenta lo que quedó probado.
- **T021 puede cambiar `settings.json`**, así que va antes de cualquier instalación de HyperFrames.
- Las tareas sobre un mismo archivo son secuenciales. `[P]` marca archivos distintos dentro de su fase, una vez cerradas las tareas que la preceden.

## Parallel Execution Examples

- **Foundational**: T003 y T004.
- **US1**: T013 a T018, seis análisis en archivos distintos. Las altas, T019 a T023, van en orden porque comparten el catálogo.
- **US2 y US3**: secuenciales, porque comparten el script y las pruebas.
- **US4**: T040 a T042, después de T039.
- **US5 y Polish**: secuenciales.

## Implementation Strategy

- **MVP: Setup, Foundational y US1.** Entrega once decisiones registradas y los límites activos. Es la parte más larga y no instala nada todavía.
- **Mínimo útil para quien adopta la base: hasta US4.** Integrar solo US2 dejaría skills instalables sin la regla que da prioridad a spec-kit.
- **US1 se puede cortar entre repositorios.** Cada alta tiene su commit, así que una pausa deja un catálogo válido con lo aprobado hasta ahí.
- **Las demás fases llevan un commit cada una**, con su evidencia.

## Cobertura de requisitos

| Requisitos | Tareas |
| --- | --- |
| FR-001, FR-002, FR-003 | T008, T011, T019-T024 |
| FR-004 | T003, T053 |
| FR-005 | T008, T028, T033, T036 |
| FR-006 a FR-011 | T010-T023 |
| FR-012 a FR-019 | T006, T007, T025-T030 |
| FR-020 a FR-023, FR-036 | T032-T037 |
| FR-024, FR-025 | T025, T027, T044 |
| FR-026 a FR-029 | T039-T043, T046 |
| FR-030, FR-031 | T047-T050 |
| FR-032 | T002, T053 |
| FR-033, FR-034 | T004, T015, T021, T028, T045 |
| FR-035 | T004, T009, T039, T043 |

| Criterios | Tareas |
| --- | --- |
| SC-001, SC-002 | T019-T024 |
| SC-003, SC-004, SC-005, SC-007 | T002, T025, T030, T053 |
| SC-006, SC-016 | T025, T032, T037 |
| SC-008, SC-009, SC-010, SC-015 | T043, T044 |
| SC-011 | T050 |
| SC-012 | T002, T053 |
| SC-013, SC-014 | T045 |

## Notes

- Total: 55 tareas. Setup 2, Foundational 7, US1 15, US2 7, US3 7, US4 8, US5 5, Polish 4.
- Nueve tareas requieren al dueño: T010, T019 a T023, T045, T050 y T055. T039 también, si `archify` o `anatomy` quedó excluida.
- Ninguna tarea instala una skill dentro de la base. Las pruebas usan proyectos temporales.
- La constitución no se toca. La enmienda de su principio IV sigue siendo un trabajo aparte.
