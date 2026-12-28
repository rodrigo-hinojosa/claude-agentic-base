# Evidencia: Análisis de seguridad solo en la base

Registro de las pruebas del [quickstart](quickstart.md) y de las decisiones del dueño. No lleva rutas del equipo ni datos de la configuración personal. Lo que no se corrió figura como `Pendiente`.

## Línea base

Tomada el 28-12-2026, antes de cambiar el script.

| Dato | Valor |
| --- | --- |
| Punto de partida | `a7313c4`, igual a `main` |
| Herramientas | Python 3.9.6, Git 2.53.0, Claude Code 2.1.358, Node 22.22.2 |
| Pruebas del catálogo | 149, todas pasan |
| Peso de la copia en `c30b88d`, sin catálogo | 912.833 bytes en 123 archivos |
| Peso de la copia en `a7313c4` | 1.111.304 bytes en 138 archivos: agrega 198.471 bytes, con 11 análisis |

El peso es la suma de los archivos que entrega `git archive <commit> .claude .specify .mcp.json .worktreeinclude`. Git 2.50.1 de Apple da lo mismo.

## Setup y Foundational

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-28 | T001, suites existentes | Pasan | Catálogo, 149 de 149. `visual-docs`, 4 de 4. `check-atlassian-tools.py` y `validate`, conformes | Conforme |
| 2026-12-28 | T003, suite con la carpeta marcada como base y el script sin cambios | 149 de 149 | 149 de 149 | Conforme |
| 2026-12-28 | T004, grupo de proyecto antes del código | Falla | Fallan 5 de 6. La sexta ya pasaba: un análisis que es un enlace o una carpeta no cuenta como ausente | Conforme |
| 2026-12-28 | T006, suite completa con el script nuevo | Pasan | 155 de 155: las 149 anteriores y 6 nuevas. En el archivo de pruebas solo se agregaron líneas | Conforme |
| 2026-12-28 | T006, `validate` en la base | Conforme, y dice qué regla aplicó | Código 0: "Esta copia es la base: se exige un análisis por versión y por skill excluida" | Conforme |
| 2026-12-28 | T006, copia de `a7313c4` con el script nuevo y sin `reviews/`: `list`, `show` de las once, `verify` y `validate` | Código 0 | Código 0 en las 14. `validate` dice que no comprobó 11 análisis y dónde están | Conforme |
| 2026-12-28 | T006, la misma copia con el análisis de `archify` y su commit alterado | Código 1 | Código 1, nombra el archivo, y cuenta 10 sin comprobar | Conforme |
| 2026-12-28 | T006, cinco errores provocados en el script, uno por vez | Las pruebas los detectan | Detectaron cuatro. El quinto hacía que la base tolerara la ausencia al instalar, y no al validar: se agregó ese caso y ahora se detecta | Conforme |

## Historia 3: mantener la exigencia en la base

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-28 | T007, exigencia en la base, sin tocar el script | Pasan | 3 de 3. Con la base tratada como proyecto, fallan las tres | Conforme |
| 2026-12-28 | T007, base reconocida por tener análisis, que es lo que prohíbe FR-010 | Las pruebas lo detectan | Falla la que borra todos | Conforme |
| 2026-12-28 | T008, `refresh` en la base antes del código | Falla | Fallan la prueba nueva y la ajustada | Conforme |
| 2026-12-28 | T009, suite completa | Pasan | 159 de 159 | Conforme |
| 2026-12-28 | T010, borrar por separado cada análisis real (SC-003) | Código 1 y el archivo | 11 de 11 | Conforme |
| 2026-12-28 | T010, borrar todos, y borrar la carpeta (SC-003) | Código 1, los once | Los once, en ambos casos. Sigue diciendo que es la base | Conforme |
| 2026-12-28 | T010, alterar skill, commit, huella, y agregar un hallazgo grave, en cada análisis (SC-003) | Código 1 y el dato | 44 de 44 | Conforme |
| 2026-12-28 | T010, `refresh` desde una copia de la base que ya no cita el análisis de `anatomy` (FR-019) | El archivo sigue ahí | Sin confirmar, código 3 y 0 cambios. Con `--yes`, cambia el catálogo y quedan los 11 archivos | Conforme |

### Pruebas de la 006 que cambiaron (SC-010)

| Prueba | Cambio | Motivo |
| --- | --- | --- |
| `Case.setUp`, preparación común | Crea la carpeta `tests` | Así se reconoce la base (D1) |
| `test_warns_about_what_would_be_lost` | Al final exige que la carpeta de análisis quede igual | Antes exigía que `refresh` borrara dos, y FR-019 lo prohíbe en la base |
