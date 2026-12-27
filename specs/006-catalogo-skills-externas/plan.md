# Implementation Plan: Catálogo de skills de terceros

**Branch**: `006-catalogo-skills-externas` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/006-catalogo-skills-externas/spec.md`

## Summary

Agregar a la base un catálogo versionado de once skills de terceros, sus análisis de seguridad y un script que las instala a pedido desde su repositorio original. La base no trae el contenido de ninguna.

El diseño se apoya en cinco decisiones, detalladas en [research.md](research.md) §4:

1. **Skills del proyecto, no plugins** (D1). Es lo que permite elegir una sola y bloquear su activación automática.
2. **Commit fijo y huella SHA-256** (D3, D4). El catálogo guarda una huella por versión, y el script descarga solo la carpeta necesaria.
3. **El catálogo conserva cada versión aprobada** (D5). La selección del proyecto es una lista de nombre y commit, y no puede apuntar a contenido sin revisar.
4. **Límites en `settings.json`** (D8). Activación por comando, versión de HyperFrames y envíos apagados quedan sostenidos por el sistema. Se probó en vivo.
5. **Análisis en cuatro pasadas, sin ejecutar la skill** (D15). El dueño aprueba cada alta.

**La mayor parte del trabajo está en la historia 1**: leer y evaluar once skills, 1.257 archivos y 57 MB. El script es la parte acotada.

## Technical Context

**Language/Version**: Python 3.9 o posterior, solo biblioteca estándar. Markdown y JSON

**Primary Dependencies**: Git, probado con 2.53.0. Claude Code 2.1.352 o posterior, que la base ya exige. Para el análisis, y solo para quien mantiene el catálogo: SkillSpector 2.14.0 en Docker, sujeto a aprobación

**Storage**: archivos. Catálogo, análisis y selección versionados; contenido instalado y manifiestos, locales

**Testing**: `unittest` sin red, con repositorios de Git locales y un `claude` simulado. Pruebas en vivo con sesiones no interactivas. Registro en `evidence.md`

**Target Platform**: Claude Code en macOS o Linux. En Linux no se prueba

**Project Type**: plantilla de configuración agéntica, con un script de línea de comandos

**Performance Goals**: `verify` en menos de 2 segundos con las once instaladas. Instalar una skill de menos de 1 MB en menos de 10 segundos. Referencias medidas: huella en 0,2 segundos y descarga entre 2 y 15

**Constraints**: la base crece a lo más 200 KB (SC-003) y el git de un proyecto, menos de 20 KB (SC-004). `verify` funciona sin red. El script no ejecuta código de terceros ni toca la configuración personal. Sin identificadores de proyectos ni rutas locales

**Scale/Scope**: 11 fichas de 5 repositorios, 11 análisis, 1 script con 9 comandos, 1 regla nueva y 5 archivos editados

Sin puntos `NEEDS CLARIFICATION`. Lo que falta comprobar está en [research.md](research.md) §6, con su tratamiento.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.* Evaluado contra la constitución v1.0.0 (ratificada 2026-09-06).

| Principio | Evaluación | Resultado |
| --- | --- | --- |
| I. Verificación antes de afirmación | Bloqueos, descarga y huella se probaron antes de diseñar. Cada análisis declara lo que no revisó | PASS |
| II. Referenciar, no duplicar | El catálogo es la única autoridad de versiones y orígenes. El criterio visual vive solo en la regla 10. La versión de HyperFrames en `settings.json` es una réplica declarada y comprobada (D9) | PASS |
| III. Trazabilidad SDD | Rama y carpeta propias. La regla 10 impide que una skill de terceros salte el flujo | PASS |
| IV. Escritura con gate | El script escribe solo en el proyecto, con plan y confirmación. Cada límite declara si lo sostiene el sistema o una instrucción | PASS |
| V. Plantilla agnóstica | Sin datos de proyectos. La dirección de la base es el origen de la plantilla, no un tenant. Las skills de terceros conservan su nombre, con categoría propia en la regla 06 | PASS |
| Seguridad y datos | Ninguna credencial. Solo repositorios públicos | PASS |

**Post-diseño (re-check, 2026-12-27)**: sin violaciones. Dos puntos se evaluaron de nuevo:

- **Principio V, nombres en inglés bajo `.claude/`**: el script, las carpetas y los análisis los cumplen. La regla nueva usa nombre en español, que es la excepción vigente para `.claude/rules/`.
- **Principio IV**: su texto define la garantía de permisos como "herramienta no declarada". Aquí el bloqueo viene de la configuración, y así se declara. La enmienda pendiente de ese principio sigue siendo un trabajo aparte.

## Project Structure

### Documentation (this feature)

```text
specs/006-catalogo-skills-externas/
├── spec.md                              # Hecha
├── plan.md                              # Este archivo
├── research.md                          # Fase 0: evidencia, decisiones D1-D17, mapa de cambios, vacíos
├── data-model.md                        # Fase 1: entidades, estados y validaciones
├── contracts/
│   ├── catalog.md                       # Fase 1: catálogo, selección, manifiesto y exclusión de git
│   ├── cli.md                           # Fase 1: comandos, códigos de salida y garantías
│   ├── settings-and-coexistence.md      # Fase 1: configuración, regla 10 y qué sostiene cada límite
│   └── security-review.md               # Fase 1: método, gravedad y plantilla del análisis
├── quickstart.md                        # Fase 1: validación con resultados esperados
├── checklists/requirements.md           # Hecho (16/16)
├── evidence.md                          # Implement: registro de pruebas
└── tasks.md                             # Fase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
.claude/
├── settings.json                        # Base: límites, variables, vetos y confirmación
├── scripts/
│   └── third-party-skills.py            # Base y US1: medir y validar; US2: instalar; US3: mantener
├── third-party-skills/
│   ├── catalog.json                     # US1: once fichas
│   ├── reviews/<skill>-<commit7>.md     # US1: un análisis por versión
│   ├── tests/test_third_party_skills.py # Base, US2 y US3
│   └── .gitignore                       # Base: installed/ y .work/
├── rules/
│   ├── 10-skills-de-terceros.md         # US4: nueva
│   ├── 05-ramas-y-flujo-sdd.md          # US4: puntero
│   └── 06-nomenclatura-agentica.md      # US4: categoría de terceros
└── skills/visual-docs/SKILL.md          # US4: puntero
README.md                                # US5: sección nueva y copia con git archive

# Solo en los proyectos que instalan, nunca en la base:
.claude/third-party-skills/selection.json
.claude/skills/.gitignore
.claude/skills/<skill>/                  # fuera de git
```

**Structure Decision**: el script va junto a `check-atlassian-tools.py`. El catálogo tiene carpeta propia, fuera de `.claude/skills/`, para que Claude Code no lo confunda con una skill.

El trabajo se hace en este orden:

| Etapa | Contenido | Decisión del dueño |
| --- | --- | --- |
| Base | Configuración, núcleo del script (`measure`, `validate`) y sus pruebas | Ninguna |
| US1 | Once análisis y sus fichas, por repositorio, de menor a mayor: superpowers, Anthropic, HyperFrames, `anatomy` y `archify` | SkillSpector al partir. Alta de cada skill |
| US2 | `list`, `show` e `install` | Ninguna |
| US3 | `verify`, `update`, `remove` y `refresh` | Ninguna |
| US4 | Regla 10, punteros y pruebas de convivencia | Ejecutar HyperFrames en su equipo |
| US5 | README y prueba de adopción | Seguir el README y evaluarlo |
| Cierre | Quickstart completo, evidencia y revisión | Push y PR |

Los límites entran antes que cualquier skill, así que nunca hay una instalada sin ellos. US2 y US3 pueden avanzar con las fichas aprobadas hasta ese momento.

## Complexity Tracking

Sin violaciones de constitución. Riesgos asumidos:

| Riesgo | Tratamiento |
| --- | --- |
| Un análisis no garantiza que una skill sea segura | Cada uno dice qué no revisó. El README lo repite |
| `archify` es grande y ya tiene un hallazgo grave: puede escribir reglas personales si se le pide | Se analiza al final. El dueño puede aceptarlo, excluirla o posponerla sin frenar el resto |
| HyperFrames publica versiones casi a diario | El catálogo irá atrasado por diseño. Cada alza de versión cuesta un análisis |
| La prioridad de spec-kit depende de una instrucción | Se declara. Las dos skills que más chocan se usan solo por comando |
| Los límites no alcanzan a plugins ni a una terminal propia | Se informa al detectar duplicados y en el README |
| Si alguien compromete la rama `main` de la base, `refresh` distribuiría un catálogo alterado | `main` exige pull request. `refresh` muestra los cambios y pide confirmar. Sin firma, por ahora |
| Conflicto con la feature 004, en otra máquina | Archivos en común probables: regla 05, `settings.json` y README. Resuelve quien se integre segundo |
