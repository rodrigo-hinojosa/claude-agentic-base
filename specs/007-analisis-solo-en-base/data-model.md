# Data Model: Análisis de seguridad solo en la base

**Spec**: [spec.md](spec.md) | **Decisiones**: [research.md](research.md) §3

No hay formatos nuevos. El catálogo, el análisis, la selección y el manifiesto conservan los de la feature 006 ([catalog.md](../006-catalogo-skills-externas/contracts/catalog.md)). Cambia dónde vive cada archivo y quién lo exige.

## 1. Tipo de copia

| Tipo | Cómo se reconoce | Análisis |
| --- | --- | --- |
| **Base** | Hay pruebas, `test_*.py`, en `.claude/third-party-skills/tests/` | Uno por versión y por skill excluida, obligatorio |
| **Proyecto** | No las hay | No los necesita. Puede conservar algunos de una copia anterior |

Un clon o una bifurcación de la base completa es otra base. El tipo se calcula en cada ejecución: no se guarda ni se configura.

## 2. Dónde vive cada archivo

Bajo `.claude/`:

| Archivo | En la base | En un proyecto |
| --- | --- | --- |
| `third-party-skills/catalog.json` | Sí, es el original | Sí, copia que trae `refresh` |
| `third-party-skills/reviews/*.md` | Sí | No |
| `third-party-skills/tests/` | Sí | No |
| `third-party-skills/selection.json` | No | Sí, si eligió alguna skill |
| `scripts/third-party-skills.py` | Sí | Sí |

## 3. Análisis en un proyecto

| Estado | Condición | Efecto |
| --- | --- | --- |
| Ausente | El catálogo lo cita y no está | No es error. `validate` lo cuenta como no comprobado |
| Presente y conforme | Calza con su ficha | Ninguno. `refresh` propone borrarlo |
| Presente y no conforme | No calza con su ficha | Error en todos los comandos, como hoy. `refresh` lo repara |
| Distinto al de la base | Su texto no es idéntico | `refresh` lo señala en el plan antes de borrarlo |
| Ajeno | Ningún catálogo lo cita | No se lee ni se toca |

Transición única: presente → ausente, con `refresh` y confirmación. Ningún comando hace lo contrario en un proyecto.

## 4. Comparación con la base

Entradas: el catálogo del proyecto y la copia de la base, declarada o indicada. Primero, la copia de la base tiene que ser válida por sí sola: catálogo conforme y con todos sus análisis.

Cada versión del catálogo del proyecto queda en un solo resultado. Rige la primera condición que calce:

| Orden | Condición en la base | Resultado | Efecto al instalar o actualizar |
| --- | --- | --- | --- |
| 1 | La skill está excluida | Excluida | No se instala esa. Las demás siguen |
| 2 | La skill o el commit no están en su catálogo | No coincide | No se instala ninguna |
| 3 | El análisis no calza en skill, commit o huella | No coincide | No se instala ninguna |
| 4 | La versión está retirada | Retirada | No se instala esa. Las demás siguen |
| 5 | La ficha no acepta un hallazgo grave, o acepta uno que no lo es | No coincide | No se instala ninguna |
| 6 | Ninguna de las anteriores | Coincide | Se instala |

- Una skill que el proyecto tiene como excluida no se compara: no tiene versiones.
- Los resultados 1 y 4 solo importan si la versión es la que se va a instalar.
- El resultado de la comparación no se guarda. Vale para un comando.

## 5. Peso de la copia

| Dato | Valor |
| --- | --- |
| Qué se suma | Los archivos de `.claude`, `.specify`, `.mcp.json` y `.worktreeinclude` que entrega `git archive` |
| Línea base | 912.833 bytes, en `c30b88d` |
| Tope | 200.000 bytes sobre la línea base |
| Otra condición | 0 análisis y 0 pruebas en la copia |

## 6. Requisitos que cubre cada parte

| Parte | Requisitos |
| --- | --- |
| Tipo de copia | FR-007, FR-008, FR-010, FR-019 |
| Dónde vive cada archivo | FR-001, FR-002, FR-003, FR-017, FR-023 |
| Análisis en un proyecto | FR-008, FR-009, FR-011, FR-020, FR-021 |
| Comparación con la base | FR-012 a FR-016, FR-018, FR-029, FR-030 |
| Peso de la copia | FR-024, FR-025, FR-026 |
