# Data Model: Catálogo de skills de terceros

**Fecha**: 2026-12-27 | **Spec**: [spec.md](spec.md) | **Formatos exactos**: [contracts/catalog.md](contracts/catalog.md)

## Dónde vive cada cosa

| Entidad | Archivo | ¿En la base? | ¿En el git del proyecto? |
| --- | --- | --- | --- |
| Catálogo y fichas | `.claude/third-party-skills/catalog.json` | Sí | Sí |
| Análisis de seguridad | `.claude/third-party-skills/reviews/<skill>-<commit7>.md` | Sí | Sí |
| Selección del proyecto | `.claude/third-party-skills/selection.json` | No | Sí |
| Exclusión de git | `.claude/skills/.gitignore` | No | Sí |
| Skill instalada | `.claude/skills/<skill>/` | No | No |
| Manifiesto local | `.claude/third-party-skills/installed/<skill>.manifest` | No | No |

## Ficha

Una por skill. Su autoridad es el catálogo.

| Campo | Regla |
| --- | --- |
| Nombre | Único. Igual a la carpeta original y al `name` de su `SKILL.md` |
| Para qué sirve | Una frase en español |
| Repositorio | `https://github.com/<dueño>/<repo>`, el original. No se acepta un directorio de skills |
| Estado | `available` o `excluded`. Si está excluida, lleva motivo y análisis, y no tiene versiones instalables |
| Activación | `auto` o `command` (FR-035) |
| Relacionadas | Skills del catálogo en las que se apoya |
| No incluidas | Skills que cita y que el catálogo no tiene |
| Avisos | Lo que la persona debe saber y no cabe en otro campo |
| Versiones | Lista, con la más nueva primero |

## Versión

| Campo | Regla |
| --- | --- |
| Commit | 40 caracteres. Nunca una rama ni una etiqueta |
| Nombre visible | Release publicado, o la fecha del commit si no hay |
| Ruta | Carpeta dentro del repositorio. Vacía si la skill es el repositorio completo |
| Licencia | Identificador, archivo y si se agregó desde fuera de la carpeta |
| Requisitos | Programas que la persona debe tener, con el comando que permite encontrarlos |
| Servicios | Cuentas y sitios que puede usar |
| Envíos | Qué datos manda, a quién y cómo se encienden |
| Descargas | Programa y versión exacta. Declara que no se analizó por dentro |
| Ajustes | Variables que `settings.json` debe tener para instalarla |
| Peso y archivos | Medidos sobre el commit |
| Huella | SHA-256 del manifiesto |
| Análisis | Archivo que la respalda, del mismo commit |
| Aprobación | Fecha en que el dueño la aprobó |
| Riesgos aceptados | Hallazgos graves aceptados, con motivo y fecha |
| Estado | `current`, `previous` o `retired` |

Una versión cambia de estado así:

```text
(análisis + aprobación) → current ──(entra otra versión)──→ previous
                             │                                 │
                             └────(problema de seguridad)──────┴──→ retired
```

- A lo más una versión `current` por ficha.
- Una ficha sin `current` no se puede instalar.
- `previous` se instala solo si la selección del proyecto ya la fija.
- `retired` no se instala nunca y lleva fecha y motivo.
- Ninguna versión se borra del catálogo.

## Análisis de seguridad

Un archivo por versión. Declara skill, commit, fecha, medios, hallazgos con gravedad y decisión, y lo que no se revisó. Respalda una sola versión. Plantilla y criterios en [contracts/security-review.md](contracts/security-review.md).

## Selección del proyecto

Lista de nombre y commit. No lleva direcciones, huellas ni datos de la persona.

- Todo nombre y commit debe existir en el catálogo del proyecto. Si no, se rechaza.
- Es igual para todo el equipo. Una omisión por duplicado no la cambia.

## Skill instalada y manifiesto

El manifiesto tiene una línea por archivo: SHA-256, permiso y ruta, ordenadas por ruta. Su propio SHA-256 debe ser la huella del catálogo.

**Clasificación al verificar.** Se aplica la primera que calce:

| Orden | Estado | Condición |
| --- | --- | --- |
| 1 | Retirada | El commit seleccionado, o el que está instalado, figura como `retired`, o la skill quedó excluida |
| 2 | Omitida por duplicado | Su carpeta no existe y la persona la tiene por otra vía |
| 3 | Faltante | No está instalada. Si hay una carpeta que el script no instaló, lo dice |
| 4 | Modificada | Algún archivo difiere, sobra o falta. Nombra cada uno |
| 5 | Desactualizada | Intacta, pero el catálogo tiene otra versión `current`, o el proyecto ya pide otra |
| 6 | Conforme | Ninguna de las anteriores |

Una modificada que además está desactualizada se informa como modificada, con una nota.

Aparte de la selección, informa las instaladas que ya no están en ella, porque Claude Code las sigue cargando. Pasa cuando otra persona quita una skill del proyecto.

## Duplicado

| Origen | Dónde se busca | Efecto si se instala igual |
| --- | --- | --- |
| Personal | `skills/<skill>/` de la configuración personal | Claude Code usa la personal. La del proyecto no tiene efecto |
| Plugin activo | `claude plugin list --json` y, en cada uno, `skills/`, su raíz y las carpetas que declara. Si es parte de un repositorio, solo las que nombra su entrada | Cargan ambas: `/<skill>` y `/<plugin>:<skill>` |
| claude.ai | `skills/synced/*/<skill>/` de la configuración personal | `/<skill>` usa la del proyecto. La de claude.ai queda con su nombre completo, como `/anthropic-skills:<skill>` |
| Proyecto | `.claude/skills/<skill>/` sin manifiesto del script | No se toca. La instalación se rechaza |

Un plugin cuenta si está activo y su alcance es la persona, la organización, claude.ai o este mismo proyecto. Uno instalado para otro proyecto no cuenta.

## Trazabilidad con los requisitos

| Dónde se resuelve | Requisitos |
| --- | --- |
| Ficha y versión | FR-001 a FR-005, FR-011, FR-033, FR-034, FR-035 |
| Análisis | FR-006 a FR-010 |
| Selección y exclusión de git | FR-017, FR-031 |
| Instalada y manifiesto | FR-014 a FR-016, FR-018, FR-020 a FR-023 |
| Duplicado | FR-024, FR-025 |
| [Script](contracts/cli.md) | FR-012, FR-013, FR-019, FR-036 |
| [Configuración, regla 10 y punteros](contracts/settings-and-coexistence.md) | FR-026 a FR-029, FR-033 a FR-035 |
| README y cierre del [quickstart](quickstart.md) | FR-030 a FR-032 |
