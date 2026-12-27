# Evidencia: Catálogo de skills de terceros

Registro de las pruebas del [quickstart](quickstart.md) y de las decisiones del dueño. No lleva rutas del equipo ni datos de la configuración personal. Lo que no se corrió figura como `Pendiente`.

## Línea base

Tomada el 27-12-2026, antes de cambiar algo.

| Dato | Valor |
| --- | --- |
| Herramientas | Python 3.9.6, Git 2.53.0, Claude Code 2.1.358, Node 22.22.2, Docker 29.9.3 |
| Peso de lo que se copia a un proyecto, en `c30b88d` (SC-003) | 913.523 bytes en 124 archivos |
| Archivos del repositorio `Skills` de origen (SC-012) | 9.749, sin contar su carpeta `.git` |
| Huella de esa lista, con ruta relativa, tamaño y fecha de cada archivo | `d8d8bfc1b4c28576b00b8c1a93203c51419fe78e5d6c050c4803950b3d8be1d8` |
| Huella de su `git status --porcelain`, con 13 líneas | `03ecd527e12d47559d001ee40e3bccd3946f30f80e626f8f6884b698523bfb45` |

El peso es la suma de `git ls-tree -r -l c30b88d` sobre `.claude`, `.specify`, `.mcp.json`, `.worktreeinclude` y `.gitignore`.

## Setup y Foundational

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | T001, suites existentes (§1) | Pasan | `visual-docs` 4 de 4. `check-atlassian-tools.py` conforme, antes y después de editar `settings.json` | Conforme |
| 2026-12-27 | T004, versión de HyperFrames | La del último release | v0.10.76, publicada ese día en GitHub y npm. Su lanzador es idéntico al de v0.10.75 y reconoce las mismas variables | Conforme |
| 2026-12-27 | T005, pruebas del núcleo antes del código | Fallan | Fallan: el script no existía | Conforme |
| 2026-12-27 | T009, las mismas con el script | Pasan | 25 de 25, en 4 segundos y sin red | Conforme |
| 2026-12-27 | T009, `measure` dos veces sobre `webapp-testing` en `719bc4d` | La misma huella | `284e5470eeab…` ambas veces, igual a la del prototipo del plan. 6 archivos, 22 KB, 2 segundos | Conforme |
| 2026-12-27 | T009, `measure` sobre otras tres skills | Huellas del prototipo | Coinciden `systematic-debugging`, `hyperframes-registry` y `archify`. Esta última, con 789 archivos, tomó 4 segundos | Conforme |
| 2026-12-27 | T009, commit y repositorio inexistentes en GitHub | Código 2, sin restos | Código 2 en ambos casos y carpeta de trabajo vacía | Conforme |
| 2026-12-27 | T009, `--output` dentro de `.claude/skills/` | Código 2 | Código 2, sin crear la carpeta | Conforme |
| 2026-12-27 | T009, `validate` en la base | Código 1 hasta la historia 1 | Código 1: `catalog.json` no existe | Conforme |

### Límites con el `settings.json` real

Cuatro sesiones no interactivas de Claude Code 2.1.358 con Haiku, solo con la configuración del proyecto. Usaron una skill sintética llamada `archify` y un `npx` falso que anota lo que recibe. Bash estaba autorizado, para que solo actuaran las reglas de la base.

| Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- |
| P3, el agente usa `archify` por su nombre | Rechazada | `Skill archify is disabled for model invocation in skillOverrides settings` | Conforme |
| Escribir `/archify` | Se activa | Se activó | Conforme |
| P6, `npx hyperframes`, solo, con `render` y con `--yes` | Denegado | Denegado las tres veces | Conforme |
| P6, `npx hyperframes@0.10.76`, con y sin `--yes` | Pasa | Pasó las dos veces. Fueron las únicas llamadas que recibió `npx` | Conforme |
| `npx skills add`, con y sin `--yes` | Denegado | Denegado las dos veces | Conforme |
| P7, `third-party-skills.py install … --yes` | Pide confirmación | La pidió, y no se ejecutó porque nadie podía darla. `validate` corrió sin preguntar | Conforme |
| Las cinco variables de `env` | Llegan a Bash | Llegan con su valor | Conforme |

### Hallazgos para las historias siguientes

- **Dos versiones pueden tener la misma huella.** `hyperframes` y `hyperframes-registry` no cambiaron entre v0.10.75 y v0.10.76. `contracts/catalog.md` §4 dice que el commit instalado se obtiene buscando su huella en el catálogo, y en ese caso no alcanza. Se resuelve en la historia 2.
- **Las opciones del script no admiten abreviaturas.** De lo contrario, `--ye` equivaldría a `--yes` y eludiría la regla `ask`. Lo cubre una prueba.
- **`archify` trae dos licencias y un archivo `NOTICE`.** La ficha debe reflejarlo.
