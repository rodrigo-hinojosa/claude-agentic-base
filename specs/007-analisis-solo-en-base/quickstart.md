# Quickstart: validar que los análisis quedan solo en la base

**Spec**: [spec.md](spec.md) | **Contratos**: [cli.md](contracts/cli.md), [copy-and-weight.md](contracts/copy-and-weight.md)

Cada fila es una verificación con su resultado esperado. Los resultados se anotan en `evidence.md`.

## Preparación

- Git, Python 3.9 o posterior e internet.
- `BASE` es tu clon de la base, en la rama de esta feature. `TPS` es solo una abreviatura de este documento: escribe siempre `python3 .claude/scripts/third-party-skills.py`. Una variable no funciona en zsh, y Claude Code reconoce el comando completo para pedir confirmación.
- Todo corre en carpetas temporales. Las alteraciones a la base se hacen en un clon, nunca en `BASE`.
- **Proyecto nuevo**: carpeta vacía con `git init` y el bloque de copia del README.
- **Proyecto anterior**: lo mismo, con `git archive <commit>` en vez de `HEAD`, para `ddf08c5`, `de3950b` y `a7313c4`.

## 1. Pruebas automáticas

```bash
python3 -m unittest discover -s .claude/third-party-skills/tests
```

| Verificación | Esperado | Cubre |
| --- | --- | --- |
| Suite completa en la base | Sin fallas | SC-009, SC-010 |
| `git diff a7313c4 -- .claude/third-party-skills/tests/test_third_party_skills.py` | En las pruebas de la 006 solo cambian la preparación común, `test_warns_about_what_would_be_lost` y `test_each_rule`, que suma dos casos | SC-010 |

## 2. Partir un proyecto

| Verificación | Esperado | Cubre |
| --- | --- | --- |
| Contar los archivos de `reviews/` y `tests/` en un proyecto nuevo | 0 y 0 | SC-001, FR-001 |
| Comparar su `catalog.json` con el de la base | Idéntico | FR-003 |
| Medir la copia contra `c30b88d` | Agrega 200 KB a lo más, y al menos 60 menos que los 198,5 de hoy | SC-001 |
| Sin red: `list`, `show` de las once, `verify` y `validate` | Código 0 en todas. `validate` dice que no comprobó 11 análisis y dónde están | SC-004 |
| `show archify`, sin red | Muestra el hallazgo grave aceptado con su motivo y el enlace | FR-003, FR-004 |
| Abrir los once enlaces | Los once responden y su commit coincide con la ficha | SC-005 |
| Peso de cada versión en el catálogo | Todas bajo 5 KB | SC-002 |

## 3. Instalar con la misma protección

En proyectos nuevos, con `TPS install webapp-testing --yes`. Claude Code pide confirmar cada llamada.

| Verificación | Esperado | Cubre |
| --- | --- | --- |
| Catálogo intacto | Se instala. El plan muestra la base y su commit | US2-1 |
| Repetir, sin red | Código 0, sin consultar la base | FR-015 |
| Alterar la huella de otra skill | Código 1. Nombra la ficha. 0 archivos cambiados | SC-006 |
| Alterar el commit, y quitar el hallazgo aceptado de `archify` | Lo mismo, en cada caso | SC-006 |
| Cambiar la dirección de la base por una que no existe | Código 2. Dice la dirección y cómo usar `--from`. 0 archivos cambiados | SC-006 |
| Lo mismo, con `--from` a un clon | Se instala | SC-012 |
| Lo mismo, con una ficha alterada | Código 1 | SC-012 |
| `--from` a un clon con esa versión retirada, pidiendo otra skill más | La retirada no se instala y muestra el motivo. La otra sí. Código 1 | SC-011 |
| `--from` a un clon con la skill excluida | Igual que la anterior | SC-011 |
| `--from` a un proyecto sin análisis | Código 1. 0 archivos cambiados | FR-018 |

## 4. Mantener la exigencia en la base

En un clon de la base, con `TPS validate`:

| Verificación | Esperado | Cubre |
| --- | --- | --- |
| Sin cambios | Conforme. Dice que se exigió un análisis por versión | FR-007 |
| Borrar cada análisis por separado | Código 1 en los once casos. Nombra el archivo | SC-003 |
| Borrar todos, y borrar la carpeta | Código 1. Los once | SC-003 |
| Alterar skill, commit, huella y agregar un hallazgo grave | Código 1 en los cuatro | SC-003 |
| `refresh --yes` desde una base que ya no cita un análisis | El archivo sigue ahí | FR-019 |

## 5. Actualizar un proyecto que ya los tiene

En un proyecto anterior por cada versión publicada, con un cambio propio en `.claude/CLAUDE.md`, un análisis editado y un archivo ajeno en `reviews/`:

| Verificación | Esperado | Cubre |
| --- | --- | --- |
| Pegar el bloque del README | Código 0. Solo cambia el script | US4-1 |
| `TPS refresh`, sin confirmar | Lista los once y señala el editado. Código 3. 0 archivos cambiados | SC-007 |
| `TPS refresh`, y confirmar en la terminal | Quedan 0 análisis. El archivo ajeno sigue. Nada más cambió | SC-007 |
| Repetir `refresh` | El catálogo ya está al día | FR-020 |
| Otra copia, sin traer el script: `validate`, `list` y `refresh --from "$BASE"` | Igual que hoy | SC-008 |
| Proyectos de `c30b88d` y `e980fed`, con su fusión del README | 0 análisis y 0 pruebas. `validate` conforme | FR-002 |

## 6. Cierre

| Verificación | Esperado |
| --- | --- |
| Tiempo que agrega la comparación al instalar, tres corridas | Menos de 5 segundos |
| `git diff --stat a7313c4 -- specs/006-catalogo-skills-externas .claude/settings.json .claude/rules .claude/third-party-skills/catalog.json .claude/third-party-skills/reviews` | Vacío |
| Buscar en lo versionado rutas locales y datos personales | 0 |
| Una persona sigue el bloque del README sin ayuda | Llega a 0 análisis sin preguntar nada |

La instalación desde la base publicada solo se puede probar con el script de la rama y los análisis que ya están en `main`, que son los mismos. Después de integrar conviene repetir la primera fila de la sección 3.
