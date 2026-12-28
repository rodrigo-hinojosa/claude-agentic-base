# Implementation Plan: Análisis de seguridad solo en la base

**Branch**: `007-analisis-solo-en-base` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/007-analisis-solo-en-base/spec.md`

## Summary

Los once análisis dejan de copiarse a los proyectos. La base los sigue exigiendo, y un proyecto compara su catálogo con ella al instalar, actualizar o traerlo.

El diseño se apoya en cinco decisiones, detalladas en [research.md](research.md) §3:

1. **La base se reconoce por su carpeta de pruebas** (D1). Ya queda fuera de todas las formas de copiarla, así que no hace falta un marcador nuevo.
2. **Los análisis se excluyen igual que las pruebas** (D2). No cambian de ruta, y los proyectos con el script anterior siguen funcionando.
3. **Al instalar se compara el catálogo completo, con una sola consulta** (D4). Es la protección de hoy con otro origen.
4. **Los retiros se leen de la base** (D5). Una versión retirada no se instala, y las demás siguen.
5. **`refresh` borra los análisis copiados** (D8), con el plan y la confirmación que ya tiene.

Se probó con un prototipo en un clon temporal: la copia agrega 129,3 KB en vez de 198,5, y las tres versiones publicadas se actualizan sin conflictos.

## Technical Context

**Language/Version**: Python 3.9 o posterior, solo biblioteca estándar. Markdown

**Primary Dependencies**: Git, probado con 2.50.1. Ninguna nueva

**Storage**: archivos versionados. Sin formatos nuevos: cambia dónde vive cada uno ([data-model.md](data-model.md) §2)

**Testing**: `unittest` sin red, con repositorios de Git locales. Recorridos en vivo en proyectos temporales. Registro en `evidence.md`

**Target Platform**: macOS o Linux. En Linux no se prueba

**Project Type**: plantilla de configuración agéntica, con un script de línea de comandos

**Performance Goals**: la comparación agrega menos de 5 segundos a una instalación. Medido: entre 2,2 y 2,4. Los comandos de lectura no usan red

**Constraints**: tope de 200 KB sobre `c30b88d`, sin cambios. El script nunca usa credenciales. El catálogo no cambia de formato. Los artefactos de la 006 no se tocan. El repositorio es público: sin rutas locales ni datos de proyectos

**Scale/Scope**: 11 fichas y 11 análisis. 4 archivos editados y 1 nuevo. El script suma unas 80 líneas

Sin puntos `NEEDS CLARIFICATION`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.* Evaluado contra la constitución v1.0.0 (ratificada 2026-09-06).

| Principio | Evaluación | Resultado |
| --- | --- | --- |
| I. Verificación antes de afirmación | Cada cifra tiene su método. Las decisiones se probaron antes de escribirlas. `validate` dice lo que no comprobó | PASS |
| II. Referenciar, no duplicar | Es el principio que motiva el cambio: cada análisis vive en un solo lugar y los proyectos lo enlazan. El enlace se deriva de la dirección del catálogo | PASS |
| III. Trazabilidad SDD | Rama y carpeta propias. Las reglas de la 006 que cambian se listan sin editar su registro | PASS |
| IV. Escritura con gate | Nada se borra sin mostrarlo y confirmarlo. Si la base no responde, el script se detiene y lo dice | PASS |
| V. Plantilla agnóstica | Sin datos de proyectos. El archivo nuevo tiene nombre en inglés | PASS |
| Seguridad y datos | Ninguna comprobación se relaja al instalar. Sin credenciales | PASS |

**Post-diseño (re-check, 2026-12-28)**: sin violaciones. Se evaluaron de nuevo dos puntos:

- **Principio II**: la línea base de 912.833 bytes es una cifra copiada. Se declara junto a su commit y su método, y ese commit no puede cambiar.
- **Seguridad**: `validate` detecta menos en un proyecto. La spec lo asume, y el dueño lo aceptó. La alteración se detecta antes de instalar.

## Project Structure

### Documentation (this feature)

```text
specs/007-analisis-solo-en-base/
├── spec.md                       # Hecha
├── plan.md                       # Este archivo
├── research.md                   # Fase 0: hechos, decisiones D1-D12, reglas reemplazadas, riesgos
├── data-model.md                 # Fase 1: tipo de copia, estados y comparación
├── contracts/
│   ├── cli.md                    # Fase 1: qué cambia en cada comando
│   └── copy-and-weight.md        # Fase 1: rutas de copia, bloque del README y pruebas de peso
├── quickstart.md                 # Fase 1: validación con resultados esperados
├── checklists/requirements.md    # Hecho (16/16)
├── evidence.md                   # Implement: registro de pruebas
└── tasks.md                      # Fase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
.gitattributes                                # US1: excluir los análisis de la copia
.claude/
├── scripts/third-party-skills.py             # Base: reconocer la base y tolerar la ausencia.
│                                             # US2: comparar y --from. US1: enlace.
│                                             # US4: borrar al traer el catálogo
└── third-party-skills/
    ├── catalog.json                          # Sin cambios
    ├── reviews/                              # Sin cambios
    └── tests/
        ├── test_third_party_skills.py        # Base, US1 a US4
        └── test_copy.py                      # Nuevo. US1: rutas de copia. US5: peso
README.md                                     # US1, US2 y US4
```

**Structure Decision**: no se agregan carpetas. Las pruebas de la copia van en un archivo aparte porque miran el repositorio real, y las demás usan proyectos de prueba.

Orden de trabajo:

| Etapa | Contenido | Decisión del dueño |
| --- | --- | --- |
| Base | Reconocer la base, tolerar la ausencia en un proyecto y marcar la preparación de las pruebas | Ninguna |
| US3 | Pruebas de que la base sigue exigiendo todo | Ninguna |
| US2 | Comparación al instalar y actualizar, retiros y `--from` | Ninguna |
| US1 | Enlace, exclusión de la copia y README | Ninguna |
| US4 | Borrado al traer el catálogo, bloque del README y recorrido con las tres versiones | Ninguna |
| US5 | Prueba de peso | Ninguna |
| Cierre | Quickstart completo, revisión y evidencia | Seguir el bloque del README. Push y PR |

**La protección entra antes que la exclusión**: US3 y US2 van primero para que ningún commit de la rama deje proyectos sin análisis y sin comparación. Las tres son P1 y se integran juntas.

## Complexity Tracking

Sin violaciones de constitución. Riesgos asumidos:

| Riesgo | Tratamiento |
| --- | --- |
| Un catálogo inválido publicado en `main` frenaría la instalación en todos los proyectos. Hoy solo frena a `refresh` | Correr las pruebas antes de cada PR, porque no hay integración continua. Salida de emergencia: `--from` con un clon anterior |
| Corregir un análisis ya publicado frena a los proyectos atrasados hasta que traigan el catálogo | Es la protección que se pidió. El mensaje indica `refresh` |
| Si alguien borra las pruebas de la base, esa copia se trataría como proyecto | `validate` dice qué regla aplicó |
| Quien controle la dirección de la base en el catálogo controla la comparación | Igual que hoy, porque podría alterar ficha y análisis a la vez. El plan muestra la dirección |
| Conflicto con la feature 004, en otra máquina | Archivo en común probable: README. Resuelve quien se integre segundo |
