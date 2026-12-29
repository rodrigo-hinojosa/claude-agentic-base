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
| `Case.setUp`, preparación común | Crea la carpeta `tests` con un archivo de prueba vacío | Así se reconoce la base (D1) |
| `test_warns_about_what_would_be_lost` | Al final exige que la carpeta de análisis quede igual | Antes exigía que `refresh` borrara dos, y FR-019 lo prohíbe en la base |
| `Refresh`, su preparación | Pasa a la clase `Published`, sin cambios | La usan también las pruebas de la historia 4 |
| `test_each_rule` | Suma dos casos. Los anteriores no cambian | La rama de la base ya no admite `..` ni `/.` (T032) |

## Historia 2: instalar con la misma protección

Las pruebas en vivo usaron copias de la rama en carpetas temporales, con el script nuevo y sin `reviews/`, contra la base publicada en `a7313c4`.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-28 | T011 a T013, 15 pruebas antes del código | Fallan | Fallan 14. La otra comprueba qué diferencias no deben detener a un proyecto, y ya pasaba | Conforme |
| 2026-12-28 | T014 a T017, suite completa | Pasan | 174 de 174. Las de `refresh` no cambiaron | Conforme |
| 2026-12-28 | T017, seis errores provocados en la comparación, uno por vez | Las pruebas los detectan | Los seis | Conforme |
| 2026-12-28 | T019, instalar con el catálogo intacto | Se instala, y el plan muestra la base y su commit | Código 0. El plan dice con qué dirección y commit se comparó | Conforme |
| 2026-12-28 | T019, repetir sin red | Código 0, sin consultar la base | Código 0 y 0 cambios, con la red bloqueada por el sistema | Conforme |
| 2026-12-28 | T019, huella alterada en otra skill, commit alterado, y `archify` sin su hallazgo aceptado (SC-006) | Código 1 y 0 cambios | Código 1 en los tres. Nombra la ficha y el dato. 0 archivos cambiados | Conforme |
| 2026-12-28 | T019, dirección de la base que no existe (SC-006) | Código 2 y 0 cambios | Código 2. Dice la dirección y cómo usar `--from`. 0 archivos cambiados | Conforme |
| 2026-12-28 | T019, lo mismo con `--from` a un clon (SC-012) | Se instala | Código 0 | Conforme |
| 2026-12-28 | T019, lo mismo con una ficha alterada (SC-012) | Código 1 | Código 1 y 0 cambios | Conforme |
| 2026-12-28 | T019, versión retirada solo en la base, junto con otra skill (SC-011) | Esa no se instala, la otra sí | Código 1, con fecha y motivo. Solo se instaló la otra | Conforme |
| 2026-12-28 | T019, skill excluida solo en la base, junto con otra (SC-011) | Igual | Igual | Conforme |
| 2026-12-28 | T019, `--from` a un proyecto sin análisis (FR-018) | Código 1 y 0 cambios | Código 1, nombra los que faltan. 0 archivos cambiados | Conforme |

Tiempo de `install` hasta mostrar el plan, tres corridas: 2,2, 2,9 y 2,5 segundos contra la base publicada, y 0,1 contra un clon.

El mensaje de una versión retirada se corrigió después del recorrido, porque era confuso cuando la versión es una fecha. Se repitió ese caso y la suite completa.

## Historia 1: partir un proyecto sin los análisis

El recorrido usó un clon temporal cuya `main` lleva estos cambios, y los comandos se tomaron de su README. Sin red quiere decir con la red bloqueada por el sistema.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-28 | T020, rutas de copia antes del cambio | Fallan | Once análisis de más en cada una de las tres rutas (FR-025) | Conforme |
| 2026-12-28 | T021, enlace antes del código | Fallan | Fallan las dos pruebas | Conforme |
| 2026-12-28 | T020 a T024, suite completa | Pasan | 179 de 179. No cambió ninguna prueba de la 006 | Conforme |
| 2026-12-28 | T020, seis errores provocados: quitar cada exclusión, documentar una ruta nueva y cambiar un comando | Las pruebas los detectan | Los seis. Nombran el comando y los archivos que sobran. Un análisis nuevo tampoco se copia | Conforme |
| 2026-12-28 | T021, seis errores provocados en el enlace, uno de ellos en el plan de `refresh` | Las pruebas los detectan | Los seis | Conforme |
| 2026-12-28 | T025, bloque de instalación del README en un proyecto nuevo (SC-001) | 0 análisis y 0 pruebas | 0 y 0 | Conforme |
| 2026-12-28 | T025, su `catalog.json` contra el de la base (FR-003) | Idéntico | Idéntico | Conforme |
| 2026-12-28 | T025, peso de la copia contra `c30b88d` (SC-001) | A lo más 200 KB, y al menos 60 menos que los 198,5 | Agrega 130,8 KB, 67,7 menos | Conforme |
| 2026-12-28 | T025, sin red: `list`, `show` de las once, `verify` y `validate` (SC-004) | Código 0 | Código 0 en las 14. `validate` dice que no comprobó 11 análisis y dónde están | Conforme |
| 2026-12-28 | T025, `show archify` sin red (FR-004) | El hallazgo aceptado, su motivo y el enlace | Los tres | Conforme |
| 2026-12-28 | T025, abrir los once enlaces en la base publicada (SC-005) | Responden, y su commit coincide con la ficha | Los once, y también coincide la huella | Conforme |
| 2026-12-28 | T025, cuánto agrega al catálogo otra versión igual a cada una (SC-002) | Menos de 5 KB | De 0,7 a 4,5 KB. La mayor es la de `archify` | Conforme |
| 2026-12-28 | T025, fusiones del README desde `c30b88d` y `e980fed`, en un proyecto con un cambio propio (FR-002) | 0 análisis y 0 pruebas. `validate` conforme | 0 y 0 en ambas, sin conflictos, y el cambio propio sigue. `validate` conforme | Conforme |

El enlace también aparece en los planes de `install`, `update` y `refresh`, que antes mostraban una ruta que un proyecto ya no tiene.

## Historia 4: actualizar un proyecto que ya tiene los análisis

El bloque del README se corrió contra un clon temporal cuya `main` lleva estos cambios. `refresh` consultó la base publicada, en `a7313c4`. Las filas "en las tres" son `ddf08c5`, `de3950b` y `a7313c4`, con un cambio propio, un análisis editado y un archivo ajeno en `reviews/`.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-28 | T026, 9 pruebas antes del código | Fallan | Fallan 7. Las otras dos cuidan algo que ya se cumplía: rechazar un origen sin análisis y no tocar archivos ajenos | Conforme |
| 2026-12-28 | T027 y T028, suite completa | Pasan | 188 de 188. No cambió ninguna prueba de la 006 | Conforme |
| 2026-12-28 | T027, diez errores provocados en `refresh` | Las pruebas los detectan | Los diez | Conforme |
| 2026-12-28 | T028, la prueba de las rutas de copia con el bloque nuevo | Lo reconoce, y no lleva análisis | Lo reconoce, y solo lleva el script | Conforme |
| 2026-12-28 | T029, bloque del README, en las tres | Código 0. Solo cambia el script | Igual en las tres | Conforme |
| 2026-12-28 | T029, `refresh` sin confirmar, y respondiendo que no, en las tres (SC-007) | Lista los once, señala el editado, código 3 y 0 cambios | Igual en las tres | Conforme |
| 2026-12-28 | T029, `refresh` confirmado en la terminal, en las tres (SC-007) | 0 análisis. Sigue el archivo ajeno y nada más cambia | 11 borrados y ningún otro cambio | Conforme |
| 2026-12-28 | T029, repetir `refresh`, en las tres (FR-020) | Ya está al día | Código 0, al día. `validate` conforme | Conforme |
| 2026-12-28 | T029, repetir el bloque, en las tres | No cambia nada | Código 0 y 0 cambios | Conforme |
| 2026-12-28 | T029, script adaptado (FR-022) | Conserva la adaptación | Un cambio aparte se conserva, con código 0. Uno que choca deja una marca de conflicto, con código 1 | Conforme |
| 2026-12-28 | T029, sin traer el script: `validate`, `list`, `verify` y `refresh`, en las tres (SC-008) | Igual que hoy | Código 0 en todos, contra la base publicada y contra el clon. 0 cambios | Conforme |
| 2026-12-28 | T029, instalar `webapp-testing` con el script anterior y con el nuevo | Se instala | Código 0 en ambos. El nuevo la instala sin tener su análisis | Conforme |
| 2026-12-28 | T029, bloque y `refresh` con esa skill ya instalada | Queda igual | Sus archivos y la selección no cambian. `verify` conforme | Conforme |

Dos ajustes que no estaban en el diseño:

- Un análisis local que no calza ya no impide comparar los catálogos. Antes `refresh` decía que el catálogo no se podía comparar, aunque estuviera sano.
- El README pide hacer el commit con `git add -A`. El bloque deja el script preparado, pero los borrados no, y un commit a secas los dejaría fuera.

## Historia 5: vigilar el peso

La copia agrega hoy 131.899 bytes: 1.044.732 menos los 912.833 de la línea base, que se volvió a medir y no cambió. Quedan 68.101 bytes hasta el tope. Los casos provocados se corrieron en clones temporales con archivos reales, y el peso de cada uno se midió aparte, con `git archive` y `tar`.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-29 | T030, suite completa con las dos pruebas nuevas | Pasan | 190 de 190 | Conforme |
| 2026-12-29 | T031, sin cambios, y en un clon sin historial | Pasan | Pasan | Conforme |
| 2026-12-29 | T031, copia justo en el tope, y 1 byte sobre él | Pasa y falla | Con 200.000 pasa. Con 200.001 falla | Conforme |
| 2026-12-29 | T031, 1.000 bytes sobre el tope, sin commit y con commit (SC-009) | Falla, con el peso y el tope | "agrega 201.000 bytes a un proyecto y el tope es 200.000", en ambos casos | Conforme |
| 2026-12-29 | T031, 300 KB fuera de la copia, y en un archivo que Git ignora | Pasan | Pasan, y el peso no cambia | Conforme |
| 2026-12-29 | T031, sin la línea de `reviews` en `.gitattributes` | Falla | Falla y nombra los 11 análisis. También pasa el tope: 205.726 bytes | Conforme |
| 2026-12-29 | T031, un solo análisis en la copia, con el peso bajo el tope (FR-025) | Falla | Con 141.463 bytes falla y lo nombra. La de peso pasa | Conforme |
| 2026-12-29 | T031, tope subido en la prueba, y una ruta menos en el comando del README | Fallan | Fallan | Conforme |
| 2026-12-29 | T031, estado de los clones y de la base antes y después de correrlas | Ningún cambio | Ninguno, contando contenido y fechas de `.git` | Conforme |

Un ajuste a una prueba de la historia 1: Git le cambiaba la fecha a objetos que ya estaban en `.git`, sin tocar su contenido. Ahora la prueba usa solo objetos temporales.

## Cierre: revisión independiente (T032)

La hizo el 29-12-2026 un agente de solo lectura que no participó en la implementación, sobre `89a74fd` y con reproducciones en copias temporales. No encontró forma de instalar sin comparar, salvo hacer pasar el proyecto por la base. Ninguno de sus diez hallazgos es de gravedad alta. Cada corrección tiene una prueba que antes fallaba.

| N.º | Gravedad | Hallazgo | Resultado |
| --- | --- | --- | --- |
| 1 | Media | Si un archivo no se podía escribir ni reponer, `refresh` no deshacía lo demás: se podían perder los 11 análisis, con un código que promete lo contrario | Corregido. También vale para `install`, `update` y `remove` |
| 2 | Baja | Una carpeta `tests` sin pruebas hacía pasar un proyecto por la base | Corregido: tiene que haber pruebas. Falsificarlas queda como riesgo declarado en D1 |
| 3 | Baja | La rama de la base admitía `..`, y el enlace podía llevar a otro repositorio | Corregido |
| 4 | Baja | `--from` vacío se ignoraba sin aviso | Corregido: código 2 |
| 5 | Baja | `--from` con un usuario que no existe terminaba en un error de Python | Corregido: código 2 y qué se esperaba |
| 6 | Baja | El plan no avisaba que faltaba una skill relacionada si la base la había retirado | Corregido |
| 7 | Baja | `refresh` no podía quitar un análisis dañado | Corregido |
| 8 | Baja | Al deshacer, un archivo perdía sus permisos | Corregido |
| 9 | Baja | Si `reviews` se cambiaba por un enlace mientras preguntaba, borraba fuera del proyecto | Corregido: se revisa otra vez después de confirmar |
| 10 | Baja | Un error del sistema al leer la base no decía "No se instaló nada" | Corregido |
| 10 | Baja | `validate` cuenta de menos los análisis sin comprobar si hay fichas rotas | Sin cambio: esa copia ya termina como no conforme y nombra cada ficha |

| Prueba | Observado | Resultado |
| --- | --- | --- |
| Pruebas nuevas antes de corregir | Fallan todas | Conforme |
| Suite completa después de corregir | 196 de 196 | Conforme |
| Doce errores provocados en las líneas nuevas | Los doce se detectan | Conforme |
| Archivo bloqueado, catálogo bloqueado y carpeta sin escritura, en un proyecto y en la base | Código 2 y 0 archivos distintos, contando permisos | Conforme |
| 25.944 corridas con un catálogo alterado, de la base o del proyecto | Sin excepciones ni caracteres de control en la salida | Conforme |
| 520 combinaciones al azar de estado local, selección, opciones y base | Nunca descargó sin comparar ni instaló algo alterado, retirado o excluido | Conforme |

No se probó en Linux, con disco lleno, con un corte de energía durante `refresh` ni con una base privada real.

## Cierre: recorrido final (T033)

Se corrió el 29-12-2026 sobre el script ya corregido, contra la base publicada en `a7313c4`.

| Sección del quickstart | Observado | Resultado |
| --- | --- | --- |
| 1. Pruebas | 196 de 196. De la 006 cambian solo las de la tabla de SC-010 | Conforme |
| 2. Partir un proyecto | 0 análisis, 0 pruebas y catálogo idéntico. Agrega 132.970 bytes, 65.501 menos que los 198.471 anteriores. Los 14 comandos sin red terminan con código 0. Los 11 enlaces abren y calzan con su ficha. Otra versión agrega entre 0,7 y 4,5 KB | Conforme |
| 3. Instalar | Las diez filas dan lo esperado, con 0 archivos cambiados en las que se detienen | Conforme |
| 4. Exigencia en la base | 55 de 55 alteraciones detectadas, y también borrar todos los análisis o la carpeta | Conforme |
| 5. Actualizar un proyecto | Igual que en la historia 4, en las tres versiones y en las dos fusiones | Conforme |
| 6. Tiempo hasta mostrar el plan, tres corridas | 2,2, 3,0 y 2,5 segundos contra la base publicada, y 0,1 contra un clon | Conforme |
| 6. Artefactos de la 006, configuración, reglas, catálogo y análisis (FR-028) | Sin cambios desde `a7313c4` | Conforme |
| 6. Rutas locales y datos personales en los archivos cambiados | 0 | Conforme |
| 6. Una persona sigue el bloque del README (T035) | Ninguna persona lo completó. Lo siguieron agentes, con autorización del dueño: ver la corrida del 29-12-2026 | Hecho por agentes |

El README suma "Antes de publicar un cambio en la base", con el comando de las pruebas: no estaba escrito en ninguna parte y no hay integración continua que las corra.

Al ensayar T035 en una carpeta copiada, el bloque del README terminó con `does not match index` y no aplicó nada: al copiarla, el índice de Git queda desactualizado. Correr antes `git status` lo resuelve, y además muestra si hay cambios pendientes. Se agregó a los tres bloques del README que traen cambios de la base, y se repitieron las secciones 2 y 5.

## Cierre: corrida del 29-12-2026 sin detenerse entre etapas

El dueño autorizó por escrito hacer T035 y T036 seguidas, sin detenerse entre etapas. Es una excepción a "Ejecución manual de cada fase" de la regla 05 y vale solo para esta corrida: no cambia la regla ni alcanza a otras features. También autorizó subir la rama y abrir el pull request si pasaban todas las pruebas y no quedaba ningún defecto confirmado sin corregir. El merge sigue siendo otra confirmación.

### El bloque del README, seguido por agentes (T035)

**Ninguna persona completó este recorrido.** El dueño lo intentó dos veces y no llegó a seguir la sección, así que autorizó que lo hiciera un agente en su lugar. Cada ronda usó un agente nuevo, sin contexto: solo recibió esa sección del README, un clon del proyecto de prueba y la ruta de la base. Llegaron hasta el plan de `refresh`, sin aplicarlo.

| Ronda | Texto | Observado | Lo que tuvo que adivinar |
| --- | --- | --- | --- |
| 1 | El anterior | Llegó al plan, con los 11 análisis | Nueve cosas, entre ellas: cómo confirmar, cómo actualizar el clon, el nombre de la rama, qué hacer con la ruta de ejemplo de `BASE`, cómo resolver un conflicto y con qué comando hacer el commit |
| 2 | Reescrito en cinco pasos | Llegó al plan, con los 11 análisis | Nada |
| 3 | El mismo, con otro agente | Llegó al plan, con los 11 análisis | Nada |

Después de la ronda 3 cambiaron tres frases y el orden de dos comandos del paso 1. Lo que un agente no adivina, una persona podría dudarlo: esta prueba no lo descarta.

En los cuatro bloques del README, `BASE` quedó separada del resto. Antes, pegar el bloque completo pisaba una ruta ya definida con la de ejemplo.

| Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- |
| Seguir la sección completa, con `refresh` confirmado y el commit, en el proyecto de prueba | 0 análisis | De 11 a 0. El commit tiene solo el script y los 11 análisis borrados. Al repetir `refresh`, el catálogo ya está al día, y `validate` da conforme | Conforme |

Ese recorrido completo lo hizo el agente que implementa, no uno sin contexto. El proyecto y el clon de la base se crearon de nuevo ese día, porque un reinicio del equipo borró los anteriores antes de terminar.

### Segunda revisión independiente

Otro agente de solo lectura revisó los cambios desde `48521a7`, incluido ese commit. No encontró defectos altos ni medios. Los dos marcados como nuevos los introdujo `48521a7`. Después revisó dos veces las correcciones y encontró siete defectos más, también bajos: cinco en la segunda pasada y dos en la tercera. Los dos últimos los corrigió y comprobó el agente que implementa, con las herramientas del revisor, sin una cuarta pasada. Cada corrección del script tiene una prueba que antes fallaba.

| Hallazgo, todos de gravedad baja | Origen | Resultado |
| --- | --- | --- |
| Si una carpeta de skill no se podía reponer, quedaba sin registro, y el mensaje nombraba una ruta temporal | Nuevo | Corregido: queda una versión completa con su registro |
| Si `tests/` existía y no se podía leer, la base pasaba por un proyecto | Nuevo | Corregido: código 2 |
| Un Ctrl-C mientras deshacía cortaba la reposición, y el mensaje decía lo contrario | Anterior | Corregido |
| Un archivo de solo lectura que no se podía reponer arrastraba a los demás | Anterior | Corregido |
| El plan aconsejaba instalar una skill retirada en la base | Anterior | Corregido |
| Si `.claude/skills` se cambiaba por un enlace mientras preguntaba, `install`, `update` y `remove` lo seguían | Anterior | Corregido: se revisa otra vez después de confirmar |
| `measure --output` con un usuario que no existe terminaba en un error de Python | Anterior | Corregido: código 2 |
| La copia que guarda `previous` se perdía si el comando seguía con otra skill | Anterior | Corregido |
| `validate` decía "1 incumplimientos" | Anterior | Corregido |
| Segunda pasada: si el registro de una skill no volvía, tampoco volvían las demás | De la primera corrección | Corregido: solo se detiene lo de esa skill y la selección |
| Segunda pasada: el plan decía que una skill sin versión vigente no se podía instalar, y sí se puede | De la primera corrección | Corregido |
| Segunda pasada: con un registro dañado, una sola falla dejaba la skill como si fuera propia | Anterior | Corregido: se reemplaza en su lugar |
| Segunda pasada: una interrupción con el cambio ya hecho decía que todo quedó como antes | Anterior | Corregido: el mensaje dice que lo terminado sigue hecho |
| Segunda pasada: `measure --output=` vacío se ignoraba sin aviso | Anterior | Corregido: código 2 |
| Tercera pasada: una interrupción que llegaba mientras limpiaba decía que todo quedó como antes, justo después de nombrar lo que no volvió | Anterior | Corregido |
| Tercera pasada: con un registro enorme o sin permiso de lectura, y una carpeta que no admite archivos nuevos, la skill quedaba sin registro | Anterior | Corregido: el anterior se conserva hasta que el nuevo está en su lugar |
| Nueve errores provocados que las pruebas no detectaban | Pruebas | Ocho cubiertos. El noveno, aceptar `..` en una de las expresiones, casi no cambia el resultado |
| El quickstart no nombraba `test_each_rule` entre las pruebas de la 006 que cambiaron | Documentos | Corregido |

### Repetición con los archivos finales

| Prueba | Observado | Resultado |
| --- | --- | --- |
| Suite completa | 221 de 221 | Conforme |
| 41 errores provocados en las líneas nuevas | Los 41 se detectan | Conforme |
| Fallas al azar en cada escritura, movimiento y borrado | 4.165 corridas y 0 problemas | Conforme |
| Dos fallas por corrida al instalar, actualizar y quitar, en todas las combinaciones | 228 corridas y 0 problemas. Con el script anterior, 93 | Conforme |
| 15 señales reales mientras deshacía (INT, TERM y HUP) | Todo vuelve a como estaba | Conforme |
| Señales reales en cualquier momento | 857 corridas, 667 interrumpidas, y 0 problemas | Conforme |
| Quickstart 2 | 0 análisis, 0 pruebas, catálogo idéntico y 11 de 11 enlaces. Agrega 137.323 bytes, 61.148 menos que los 198.471 | Conforme |
| Quickstart 3 | Las diez filas dan lo esperado | Conforme |
| Quickstart 4 | 55 de 55 alteraciones detectadas, y también borrar todos los análisis o la carpeta | Conforme |
| Quickstart 5 | Igual que en la historia 4, en las tres versiones y en las dos fusiones | Conforme |
| Quickstart 6, tiempo hasta el plan, tres corridas | 2,5, 2,6 y 2,6 segundos contra la base publicada, y 0,4 contra un clon | Conforme |
| Peso: tope justo, 1 byte sobre él y un análisis en la copia | Pasa, falla y falla | Conforme |
| Archivos bloqueados de verdad, en un proyecto y en la base | Código 2 y 0 archivos distintos | Conforme |

La copia pesa 4.353 bytes más que en el recorrido final, por las correcciones del script. Quedan 62.677 hasta el tope. El ahorro supera por 1.148 bytes los 60 KB que pide SC-001.

## Resultado por criterio (T034)

| Criterio | Resultado | Dónde |
| --- | --- | --- |
| SC-001 | Conforme: 0 análisis, 137,3 KB agregados, 61,1 menos | Repetición con los archivos finales |
| SC-002 | Conforme: 4,5 KB la que más agrega | Recorrido final, 2 |
| SC-003 | Conforme: 100 % | Historia 3 |
| SC-004 | Conforme | Recorrido final, 2 |
| SC-005 | Conforme: 11 de 11 | Recorrido final, 2 |
| SC-006 | Conforme: 0 skills y 0 archivos | Recorrido final, 3 |
| SC-007 | Conforme en las tres versiones | Recorrido final, 5 |
| SC-008 | Conforme en las tres versiones | Recorrido final, 5 |
| SC-009 | Conforme | Historia 5 |
| SC-010 | Conforme, con las que cambiaron listadas | Historia 3 |
| SC-011 | Conforme | Recorrido final, 3 |
| SC-012 | Conforme | Recorrido final, 3 |

Pendiente después de integrar: repetir la primera fila de la sección 3 contra la base ya publicada.
