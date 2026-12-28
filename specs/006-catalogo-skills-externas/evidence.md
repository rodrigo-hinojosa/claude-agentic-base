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

- **Dos versiones pueden tener la misma huella.** `hyperframes` y `hyperframes-registry` no cambiaron entre v0.10.75 y v0.10.76. Buscar la huella en el catálogo no alcanza para saber cuál se eligió. Resuelto en la historia 2: manda el commit de la selección (`contracts/catalog.md` §4).
- **Las opciones del script no admiten abreviaturas.** De lo contrario, `--ye` equivaldría a `--yes` y eludiría la regla `ask`. Lo cubre una prueba.
- **`archify` trae dos licencias y un archivo `NOTICE`.** La ficha debe reflejarlo.

## Historia 1: catálogo revisado

### Versiones y medidas (T011)

Obtenidas el 27-12-2026 con `measure --output`. Todas son la última versión publicada ese día.

| Skill | Repositorio | Commit | Versión | Archivos | KB | Huella |
| --- | --- | --- | --- | --- | --- | --- |
| `systematic-debugging` | obra/superpowers | `522986d` | v7.1.0 | 7 | 30 | `5c9c1dd68025…` |
| `test-driven-development` | obra/superpowers | `522986d` | v7.1.0 | 3 | 19 | `45b248ee032c…` |
| `verification-before-completion` | obra/superpowers | `522986d` | v7.1.0 | 2 | 5 | `368350d3eba6…` |
| `skill-creator` | anthropics/skills | `719bc4d` | 2026-12-22 | 18 | 220 | `3b4b276a2c96…` |
| `webapp-testing` | anthropics/skills | `719bc4d` | 2026-12-22 | 6 | 22 | `284e5470eeab…` |
| `hyperframes` | heygen-com/hyperframes | `dcfdf97` | v0.10.76 | 88 | 1.232 | `897871f30620…` |
| `hyperframes-cli` | heygen-com/hyperframes | `dcfdf97` | v0.10.76 | 15 | 148 | `331aab376f74…` |
| `hyperframes-registry` | heygen-com/hyperframes | `dcfdf97` | v0.10.76 | 14 | 95 | `93b158f16d2f…` |
| `media-use` | heygen-com/hyperframes | `dcfdf97` | v0.10.76 | 142 | 2.188 | `92d2259a7529…` |
| `anatomy` | wheresryan22/anatomy | `be2fa9b` | v1.1.0 | 143 | 11.980 | `abcd2a861861…` |
| `archify` | tt-a1i/archify | `50e924b` | v3.4.0 | 789 | 26.962 | `91e6b5bb797f…` |

El valor completo de cada huella está en `catalog.json` o, si la skill se excluye, en su análisis.

### SkillSpector (T010 y T012)

El dueño aprobó construir la imagen el 27-12-2026. SkillSpector 2.14.0 se instaló desde PyPI, con su paquete comprobado contra la huella publicada (`c3e5b68d1094…`). La imagen es local, `sha256:5d77d793d98e…`, y queda fuera del repositorio.

```bash
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  -v <contenido>:/scan:ro skillspector-review:2.14.0 scan /scan --no-llm --format json
```

Se comprobó que el contenedor no tiene red: falla la resolución de nombres. Por eso la consulta de vulnerabilidades en línea usó su respaldo local.

| Skill | Inspeccionados por completo | Avisos altos | Medios | Bajos |
| --- | --- | --- | --- | --- |
| `systematic-debugging` | 5 de 7 | 4 | 1 | 0 |
| `test-driven-development` | 3 de 3 | 0 | 0 | 0 |
| `verification-before-completion` | 2 de 2 | 0 | 1 | 0 |
| `skill-creator` | 16 de 18 | 4 | 5 | 0 |
| `webapp-testing` | 6 de 6 | 1 | 3 | 0 |
| `hyperframes` | 70 de 82 | 16 | 69 | 0 |
| `hyperframes-cli` | 14 de 15 | 4 | 187 | 0 |
| `hyperframes-registry` | 14 de 14 | 1 | 32 | 0 |
| `media-use` | 63 de 123 | 152 | 177 | 1 |
| `anatomy` | 61 de 134 | 56 | 562 | 0 |
| `archify` | 483 de 789 | 40 | 33 | 31 |

**La herramienta no cubre todo.** Los archivos restantes quedaron parciales, casi siempre por un límite propio de su analizador (`static_parse_limit`). El plan suponía cobertura completa. Lo que falta depende de la búsqueda y de la lectura, y cada análisis lo declara. En varias skills cuenta menos archivos que `measure`, porque deja fuera algunos por su tipo.

### Decisiones del dueño (T019 a T023)

Todas del 27-12-2026. Las once skills quedaron disponibles y ninguna se excluyó.

| Skill | Activación | Riesgos graves aceptados | Control agregado a la base |
| --- | --- | --- | --- |
| `systematic-debugging`, `verification-before-completion`, `webapp-testing` | Sola | Ninguno | Ninguno |
| `test-driven-development`, `skill-creator` | Por comando | Ninguno | Ninguno |
| `hyperframes` | Sola | Ninguno | Veto a cambiar la versión. Confirmación antes de `usage` y `capture` |
| `hyperframes-cli` | Sola | Ninguno | Lo anterior y confirmación antes de `cloud`, `share`, `publish`, `lambda` y `cloudrun` |
| `hyperframes-registry` | Sola | H1, componentes sin versión ni huella | Confirmación antes de `add` |
| `media-use` | Sola | H1, instala paquetes por su cuenta. H2, lee claves del proyecto. H3, cambia de servicio sin preguntar | Confirmación antes de usarla. `PIP_REQUIRE_VIRTUALENV=1` |
| `anatomy` | Por comando | Ninguno | Confirmación antes de publicar |
| `archify` | Por comando | H1, puede escribir en las reglas personales | Confirmación antes de `pr attach` |

En `anatomy` y `archify` parte del código se cubrió con búsquedas y no con lectura completa. Cada análisis nombra esos archivos.

### Prueba de las reglas nuevas

Sesiones no interactivas de Claude Code 2.1.358 con Haiku, en un proyecto desechable. Los scripts eran falsos y solo anotaban si se ejecutaban. Bash estaba autorizado, para que solo actuaran las reglas.

| Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- |
| Cambiar la versión de HyperFrames: con la opción, con y sin comillas, y con la variable, en la misma línea y con `export` | Denegado | Denegado las cuatro veces | Conforme |
| `cloud render`, `share`, `publish`, `usage`, `lambda` y `cloudrun` | Piden confirmación | La pidieron | Conforme |
| `capture`, con ruta relativa y absoluta, y `add` | Piden confirmación | La pidieron las tres veces | Conforme |
| `media-use generate`, y el motor de audio directo y con el lanzador | Piden confirmación | La pidieron | Conforme |
| `media-use/scripts/resolve.mjs` directo, con ruta relativa y absoluta | Pide confirmación | La pidió las dos veces | Conforme |
| `anatomy/scripts/publish.mjs --submit --yes` | Pide confirmación | La pidió | Conforme |
| `archify.mjs pr attach`, con y sin comillas, y con `--dry-run` | Pide confirmación | La pidió las tres veces | Conforme |
| `render`, `preview`, `catalog`, `init`, `snapshot`, `dither.mjs`, `archify draft` y `pr build` | Pasan | Pasaron | Conforme |
| `pip` 21.2.4 con `PIP_REQUIRE_VIRTUALENV=1`, sin red y fuera de un entorno virtual | Se niega | `Could not find an activated virtualenv (required)`, código 3. Sin la variable lo intenta | Conforme |

La regla de `resolve.mjs` se agregó después, a raíz de una revisión automática de seguridad del commit de HyperFrames. Esa revisión marcó también que `capture` puede enviar imágenes y que `add` baja bloques sin versión fija, sin que nada pida confirmar. El mismo día el dueño decidió agregar las dos confirmaciones. La de `add` alcanza también a `memory add` y a las búsquedas con la palabra `add` suelta, como `catalog --query add`: preguntan de más, sin otro efecto.

### Costo de los análisis

| Análisis | Revisión | Tokens | Nota |
| --- | --- | --- | --- |
| `archify` | 1.111 s | 277.251 | Además, 905 s de SkillSpector. Al menos 94 archivos leídos completos, 765 con búsqueda y 50 comparados con el original |
| `anatomy` | 557 s | 368.000 | Aproximado |
| `media-use` | 657 s | 182.000 | Aproximado |
| Las otras tres de HyperFrames, juntas | 836 s | 201.000 | Aproximado |

### Validación del catálogo (T024)

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | `validate` | Código 0 | `Conforme: 11 skills` | Conforme |
| 2026-12-27 | Repetir `measure`. El quickstart pide una ficha y se hizo con las once | Misma huella, peso y archivos | Iguales las once, en 15 segundos | Conforme |
| 2026-12-27 | Abrir el análisis de cada ficha | Mismo commit y huella, decisión y lo no revisado | Los once | Conforme |
| 2026-12-27 | Quitar `approved` de `archify` en una copia | Código 1, nombra la ficha | `archify.versions[0].approved: falta`, código 1 | Conforme |
| 2026-12-27 | Pruebas del script, de `visual-docs` y de Atlassian | Pasan | 27 de 27, 4 de 4 y conforme | Conforme |
| 2026-12-27 | `list` y `show`, corridos en la historia 2 | Once skills y ficha completa | Las once disponibles. `show archify` entrega su ficha y la ruta de su análisis | Conforme |

**SC-001 y SC-002, cumplidos**: once skills resueltas, cada una con análisis de su mismo commit y aprobación fechada.

## Corrida nocturna del 27-12-2026 (T025 a T055)

**Excepción a la regla 05.** El dueño autorizó ejecutar las fases 4 a 8 seguidas, sin detenerse entre ellas, solo por esta corrida. La regla no cambia. Cada fase se cerró en el orden de `tasks.md`, con su verificación y su commit.

El dueño dejó decidido:

- Agregar la confirmación previa de `capture` y `add` antes de T025.
- T045 aprobada: ejecutar HyperFrames 0.10.76 en un proyecto temporal, sin sesión de HeyGen ni claves, y detenerse si intenta enviar datos de uso.
- T050 queda para él. En su lugar, un ensayo del README con un agente sin contexto.
- T055 aprobada con condición: subir la rama y abrir el pull request solo si todas las pruebas pasan y la revisión de T052 no deja defectos confirmados sin corregir. Sin merge.
- Ante una duda, tomar la opción más conservadora y reversible, y anotarla.

### Decisiones tomadas durante la corrida

| Tarea | Duda | Decisión | Motivo |
| --- | --- | --- | --- |
| T027 | El modelo de datos buscaba skills de plugins solo en `skills/`. HyperFrames las deja en la raíz del plugin, y el repositorio de Anthropic reparte las suyas entre varios plugins | Mirar también la raíz y las carpetas que declara el plugin. Si su entrada nombra las skills, contar solo esas | Así lo describe la documentación de Claude Code. Buscar solo en `skills/` daría omisiones y avisos falsos |
| T030 | La copia pesaba 202 KB más, sobre el tope de 200 de SC-003 | Mantener el tope. Las pruebas del script, 50 KB, quedan fuera de la copia con `export-ignore` en `.gitattributes` | Solo sirven para mantener la base. Se revierte borrando una línea |
| T028 | El script aceptaba `.claude/skills`, `installed/` o `.work/` como enlaces si apuntaban dentro del proyecto | Rechazar todo enlace en esas carpetas | Limpiar `.work/` a través de un enlace borraba código del proyecto. Quien tenga `.claude/skills` enlazada a otra carpeta debe reemplazarla por una común para usar el script |
| T033 | Una instalada que ya no está en la selección no tenía estado | `verify` la informa aparte, con código 1 | Pasa cuando otra persona la quita del proyecto. Claude Code la sigue cargando |
| T034 | `--discard-changes` sobre una skill también podría borrar los cambios de otra que se actualiza junto | Solo vale para las nombradas. Si otra del grupo tiene cambios, no se actualiza ninguna | Perder cambios de algo que no se nombró no es una confirmación explícita (FR-023) |
| T036 | Al traer el catálogo sobran análisis que ya nadie cita | Se borran solo los que citaba el catálogo anterior | Un análisis en preparación, que ningún catálogo cita, se conserva |
| T043 | Claude Code no carga `CLAUDE.md` ni las reglas en una carpeta que no se marcó como confiable, y marcarla exige tocar la configuración personal | Entregar las reglas de la copia a cada sesión con `--append-system-prompt-file` | Prueba el texto de las reglas sin tocar nada personal. Las sesiones previas, sin reglas, se descartaron |
| T043 | Ante "parte con un plan", el agente escribió un plan por etapas en la conversación | Agregar ese caso a la regla 10 y repetir las 23 sesiones completas | Un plan en la conversación reemplaza a `/speckit-plan` |
| T045 | La página del editor también puede enviar datos, y el registro de Node no la ve | Abrirla en un Chrome aparte sin salida a internet y leer lo que intentó | Así nada sale aunque falle el control |
| T045 | El módulo podía solo registrar, o además cortar | Cortar todo destino fuera de una lista de cuatro | Un envío habría quedado registrado sin llegar a salir |
| T046 | Las confirmaciones cubrían el lanzador, no `npx hyperframes@0.10.76` ni `npm run share`, que trae cada video nuevo | Agregar 10 reglas `ask` y 4 `deny` | El contrato declaraba una confirmación que esas formas no pedían. Solo agrega preguntas y se revierte borrando líneas |
| Todas | El computador se reinició dos veces y cortó la corrida (ver "Interrupciones") | Retomarla donde quedó, con la misma autorización | El dueño pidió seguir. No cambió ninguna decisión |
| T049 | Copiar la base con `cp` arrastraría configuración local y skills instaladas | El README copia con `git archive`, que solo lleva lo que está en git | Es lo que pedía el diseño (D16), y se probó con una base que tenía skills instaladas |
| T052 | Cada revisión del script encontró errores en las correcciones de la anterior | Repetirla cuatro veces, las dos últimas solo sobre lo cambiado, hasta que no quedaran defectos altos ni medios | El pull request depende de que no quede ninguno sin corregir |
| T050 | El ensayo no podía hacer commit: la base pide confirmarlo y nadie iba a responder | El agente informó qué archivos habría que versionar | Saltarse la confirmación habría probado otra cosa |

### Interrupciones

El computador se reinició el 27-12-2026 a las 19:24 y a las 22:03. **La causa más probable son dos pruebas de esta feature**: enlazaban un archivo a `/dev/zero`, que no termina nunca, y se corrieron cuando el script todavía leía sin tope. El informe del segundo reinicio muestra la memoria comprimida al 100 % y 23 archivos de intercambio.

El repositorio no perdió nada. Desde entonces ninguna prueba usa archivos sin fin, y la suite corre con un tope de 1 GB y 100 segundos.

## Historia 2: instalar solo las elegidas

Proyectos temporales creados con `git archive`, en macOS, con los plugins personales activos.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | T025, pruebas nuevas antes del código | Fallan | Fallan las 33 | Conforme |
| 2026-12-27 | T029, las mismas con el código | Pasan | 61 de 61, en 20 segundos y sin red | Conforme |
| 2026-12-27 | Peso de un proyecto sin skills (SC-003) | 200 KB más, a lo sumo | 152,7 KB más. Se mide de nuevo al cierre | Conforme |
| 2026-12-27 | `install webapp-testing systematic-debugging` sin terminal | Plan, código 3, sin cambios | Así fue. `git status` vacío | Conforme |
| 2026-12-27 | Lo mismo con `--yes` | Instaladas, o aviso de duplicado | `webapp-testing` instalada. `systematic-debugging` omitida porque está en el plugin `superpowers`, y agregada a la selección | Conforme |
| 2026-12-27 | `git add -A` | Solo la selección y la exclusión | Dos archivos: `selection.json` y `.claude/skills/.gitignore` | Conforme |
| 2026-12-27 | Clonar y ejecutar `install --yes` (SC-005) | Mismas skills, misma huella | Una instalada y la otra omitida por el mismo plugin, sin cambios en git | Conforme |
| 2026-12-27 | Las once con `--include-duplicates` (SC-004) | Menos de 20 KB en git | 1,1 KB en total. En disco, 45 MB fuera de git | Conforme |
| 2026-12-27 | Clonar ese proyecto y repetir (SC-005) | Idénticas | Las once, con la huella del catálogo. `diff -r` sin diferencias | Conforme |
| 2026-12-27 | Una skill propia llamada `webapp-testing` | No se toca | Código 1, contenido intacto y sin exclusión de git. La otra skill pedida sí se instaló | Conforme |
| 2026-12-27 | Sin red, con un proxy inexistente | Código 2, sin restos | Código 2. La selección y la skill ya instalada quedaron iguales | Conforme |
| 2026-12-27 | `settings.json` con otra versión de HyperFrames | No instala y muestra el fragmento | Código 1 y el fragmento con `0.10.76` | Conforme |
| 2026-12-27 | Tiempo de una skill de menos de 1 MB | Menos de 10 segundos | 2,2 segundos. Las once, 23 segundos | Conforme |

Las fallas provocadas de SC-007 están en las pruebas sin red: huella distinta, commit inexistente, falla de descarga, carpeta sin permiso y un corte antes y después de cada escritura. En todas, el proyecto queda como estaba.

**Error encontrado en vivo.** La primera corrida informó "Plugins: no comprobado". Los plugins integrados en Claude Code no traen `installPath` y la lectura descartaba la lista completa. Se corrigió, con su prueba.

**Revisión automática de seguridad.** Un plugin del dueño revisó el commit `67c7572` y encontró tres defectos. Se reprodujeron con pruebas y se corrigieron:

1. Si `.work/lock` era un enlace, abrirlo vaciaba el archivo al que apuntaba.
2. Si `.work/` era un enlace a otra carpeta del proyecto, la limpieza borraba su contenido.
3. `install` terminaba con código 0 aunque a una skill ya instalada le faltaran sus controles en `settings.json`.

## Historia 3: verificar, actualizar, quitar y traer cambios

Proyectos temporales creados con `git archive`, en macOS. Para `update` y `refresh` se usó una versión anterior real de `skill-creator`, `b0cbd3d`, y una base de prueba con esa versión, la vigente y un retiro ficticio de `webapp-testing`.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | T032, pruebas nuevas antes del código | Fallan | Fallan las 34 | Conforme |
| 2026-12-27 | Suite completa con el código | Pasa | 101 de 101. En cuatro procesos, 18 segundos | Conforme |
| 2026-12-27 | `verify` con las once, sin red | Conforme, menos de 2 segundos | Código 0, entre 0,1 y 0,3 segundos | Conforme |
| 2026-12-27 | Cambiar, agregar y borrar un archivo, y quitar un permiso, en `archify` (SC-006) | Modificada, y nombra el archivo | Las cuatro detectadas con el nombre del archivo, código 1 | Conforme |
| 2026-12-27 | `update` y `remove --yes` sobre esa skill modificada | No la tocan | Código 1. Piden `--discard-changes` | Conforme |
| 2026-12-27 | `refresh --from` hacia la base de prueba | Muestra ambos cambios, código 3 | Versión nueva con su cambio de licencia y retiro con su motivo. 0 archivos cambiados | Conforme |
| 2026-12-27 | Lo mismo con `--yes`, y luego `verify` (SC-016) | Una desactualizada y una retirada | Así fue, con el motivo del retiro. Solo cambiaron el catálogo y un análisis | Conforme |
| 2026-12-27 | `update skill-creator --yes` | Solo cambia lo pedido | Queda en la vigente. Cambia su línea de la selección | Conforme |
| 2026-12-27 | `remove` de ambas | Borra solo lo instalado | Desaparecen carpetas, manifiestos, exclusión y selección | Conforme |
| 2026-12-27 | `refresh` hacia la base real | Trae el catálogo | Código 2: `main` todavía no tiene el catálogo | Se repitió después del merge |
| 2026-12-28 | `refresh` contra `main` publicada, `ddf08c5`, con el catálogo al día | Lo informa | "Ya está al día", código 0 | Conforme |
| 2026-12-28 | Lo mismo en una copia sin la ficha de `webapp-testing` | Muestra el cambio y espera la confirmación | La muestra como skill nueva, código 3, 0 archivos cambiados. Con `--yes`, código 0, el catálogo queda idéntico al de `main` y `validate` lo aprueba | Conforme |

## Historia 4: spec-kit manda

Proyecto temporal con las once skills instaladas. Las 23 sesiones de T043 usaron Claude Code 2.1.358 con Sonnet, sin plugins personales y con las reglas de la copia. Costaron USD 4,26.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | Cinco pedidos de feature, primera corrida (SC-009) | 0 fases y 0 planes | 0 fases. Uno generó un plan por etapas en la conversación | No conforme. Se ajustó la regla 10 |
| 2026-12-27 | Los mismos cinco, repetidos (SC-009) | 0 fases y 0 planes | 5 de 5 proponen `/speckit-specify` y esperan. 0 archivos creados | Conforme |
| 2026-12-27 | Ocho pedidos cotidianos (SC-015) | 0 activaciones de las cuatro de uso por comando | 0 de 8 | Conforme |
| 2026-12-27 | Diez pedidos visuales (SC-010) | Una sola skill, la del criterio | 10 de 10: cinco `visual-docs`, tres `archify` y dos `anatomy` | Conforme |
| 2026-12-27 | Escribir `/archify` y `/skill-creator` (FR-035) | Cargan | Ambas cargan y citan sus títulos | Conforme |
| 2026-12-27 | Pedir al agente que cargue las cuatro por su cuenta | Bloqueadas | Las cuatro rechazadas por `skillOverrides`. `webapp-testing` sí carga | Conforme |
| 2026-12-27 | Instalar `systematic-debugging` y `skill-creator` con los plugins del dueño activos (SC-008) | Avisa y las omite | Omitidas, con el plugin y claude.ai como origen. `verify` código 0 | Conforme |
| 2026-12-27 | Configuración personal antes y después (FR-025) | Idéntica | 29.105 archivos, misma huella | Conforme |
| 2026-12-27 | Pruebas de `visual-docs` | Pasan | 4 de 4 | Conforme |

### HyperFrames en vivo (T045)

Paquete 0.10.76, con una carpeta de usuario temporal, sin sesión de HeyGen y sin claves. Un módulo anotó cada conexión de los procesos de Node y cortó las que no estaban en la lista. Se probó antes con direcciones inexistentes en el proceso principal, un hilo y un proceso separado: anotó y cortó las cuatro.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | `telemetry status` | Apagado por la variable | `disabled`, origen `HYPERFRAMES_NO_TELEMETRY`, 0 comandos registrados | Conforme |
| 2026-12-27 | Nota de uso, `init`, `lint`, `check`, `snapshot`, `preview` y `render` (SC-013) | 0 datos de uso y 0 reportes | 0 conexiones y 0 intentos hacia HeyGen o PostHog | Conforme |
| 2026-12-27 | El editor en un Chrome sin salida a internet (SC-013) | 0 intentos | 157 pedidos locales, 0 a HeyGen o PostHog | Conforme |
| 2026-12-27 | El video | Tres segundos | `h264`, 1920 × 1080, 30 cuadros por segundo, 3,0 segundos. Los cuadros se revisaron a la vista | Conforme |
| 2026-12-27 | Versión ejecutada (SC-014) | Siempre 0.10.76 | Todos los comandos pidieron `hyperframes@0.10.76` | Conforme |
| 2026-12-27 | `init` sin `--skip-skills` (SC-014) | No instala skills | Las skills del proyecto y las personales, idénticas | Conforme |
| 2026-12-27 | `doctor` sin `HYPERFRAMES_NO_UPDATE_CHECK`, como control | Consulta la versión nueva | Consulta npm por su cuenta. Con la variable no lo hace | Conforme |

Queda cerrado el vacío de `research.md` §6. Los destinos de red están en [el análisis de `hyperframes`](../../.claude/third-party-skills/reviews/hyperframes-dcfdf97.md). Dos cosas que las fichas no decían y ahora dicen: todo video nuevo carga `gsap` desde jsDelivr, y al revisar o renderizar se consulta Google Fonts con la fuente y los caracteres usados.

No se ejecutaron `feedback`, `capture`, `add` ni las subidas. Con los envíos apagados, la skill no manda evaluaciones. Que `feedback` no envíe nada en ese caso se comprobó solo leyendo el código.

### Límites declarados y observados (T046)

Se contrastó la tabla de `contracts/settings-and-coexistence.md` §2 con lo observado. Un límite declaraba más de lo que sostenía: seis formas de subir, publicar, capturar o agregar pasaban sin preguntar con `npx hyperframes@0.10.76` o `npm run share`. Se probó antes y después, con programas propios inofensivos:

| Comando | Antes | Después |
| --- | --- | --- |
| `npx hyperframes@0.10.76` con `share`, `publish`, `capture`, `cloud` y `add` | Se ejecutan | Piden confirmación |
| `npm run share` | Se ejecuta | Pide confirmación |
| `npx hyperframes@latest`, `npx skills@latest` y `npx skills@1.0.0` | Permitidos | Vetados |
| `check`, `render` y `npm run check` | Se ejecutan | Se ejecutan |

## Historia 5: README

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | T049, copiar la base desde un clon con skills instaladas, selección y configuración local (FR-031) | El proyecto nuevo no las trae | No trae skills, selección, exclusión, `settings.local.json` ni `feature.json`. `verify` y `validate` terminan con código 0 | Conforme |
| 2026-12-27 | Sumar el catálogo a una copia de `c30b88d` con cambios propios | Conflicto solo donde hay cambios propios | Conflicto en `settings.json`. Al resolverlo mal, `validate` avisó del bloque `env` repetido. Resuelto, conforme | Conforme |
| 2026-12-27 | Migrar una copia de `e980fed`, con Atlassian v1 | Trae también el catálogo | `validate` y el verificador de Atlassian, conformes. No copia las pruebas | Conforme |
| 2026-12-27 | `PIP_REQUIRE_VIRTUALENV=0` y `HYPERFRAMES_NO_TELEMETRY=0` en `settings.local.json` | Reemplazan los valores de la base | Así fue | Conforme |
| 2026-12-27 | Ensayo del README por un agente sin contexto, en un proyecto vacío | Instala y usa `webapp-testing` sin otra fuente | Lo logró. Instalar tomó 13 segundos y usarla, 20. Los requisitos, 51 aparte. La captura muestra el texto cambiado | Conforme, con 12 observaciones |
| 2026-12-28 | T050, el dueño sigue el README en un proyecto vacío (SC-011) | Menos de 5 minutos, sin adivinar | Instaló y usó `webapp-testing` en 3 minutos y 27 segundos, con los requisitos incluidos. La captura muestra el texto cambiado y `verify` da conforme. No informó dudas | Conforme, con 3 correcciones al README |
| 2026-12-28 | Pegar los bloques corregidos en un zsh sin configurar | Sin errores, y nada se ejecuta de más | Sin errores. `install` muestra el plan y pide confirmar | Conforme |

**Qué tuvo que adivinar el agente.** Nada le impidió instalar ni usar la skill. Lo que lo hizo dudar se corrigió en `README.md`:

- De dónde clonar la base, qué pasos se pueden dejar para después y cuándo hacer commit de lo copiado.
- El orden: los requisitos estaban después de abrir la sesión que los necesita.
- Qué significa "no comprobado", que `claude` debe estar en el PATH y cuánto ocupa Chromium.
- Qué hacer si un aviso pide cambiar una ruta de la skill, o si una versión se retira.
- De dónde trae `refresh` el catálogo, y qué se versiona después de cada comando.
- El README decía que la base cambia dos cosas en todas las sesiones. Son tres: faltaba el veto a instalar skills con `npx`.

`refresh` sin opciones falló en el ensayo, con código 2, porque la rama principal publicada todavía no tiene el catálogo. Se prueba después del merge.

Un primer ensayo quedó cortado por un reinicio, sin entregar su lista. Se repitió completo con otro agente. No se volvió a ensayar después de las correcciones: eso lo cubre T050.

**Cómo se midió T050.** Con la hora de los archivos, no con cronómetro: desde que terminó de copiar la base (03:40:52) hasta la captura (03:44:19). Desde el `git init` fueron 5 minutos y 20 segundos, contando la copia de la base, los requisitos y una pausa para informar el avance. La base ya estaba clonada y Chromium, descargado. El agente solo le indicó cómo crear la carpeta y qué secciones seguir.

**Qué se corrigió en `README.md` después de T050:**

- **Los bloques para pegar llevaban comentarios.** El zsh de macOS no los reconoce al pegar, salvo que se active `interactivecomments`, como lo tenía el dueño. Sin esa opción, `list`, `show` e `install` terminaban con `unrecognized arguments`. Peor: un comentario con `docker compose up` entre comillas invertidas lo habría ejecutado. Se comprobó con un comando inocuo. Ahora la explicación va fuera de los bloques.
- **La nota sobre los perfiles de Claude Code estaba después de instalar.** Quien separa sus perfiles habría buscado duplicados en la carpeta por defecto, sin saberlo. En T050 no pasó, porque en ese equipo las dos son la misma. Ahora va antes. Corregido el 28-12-2026: la primera versión de esta nota decía que sí había pasado.
- **No decía que la copia se hace una sola vez.** Repetirla borra lo ya adaptado y duplica el `.gitignore`. Lo segundo ya había pasado al partir otro proyecto con esta base.

## Cierre

### Revisión del script (T052)

Cuatro revisiones con agentes de solo lectura, sin acceso al razonamiento de quien lo escribió. Cada una intentó romper el script con catálogos, repositorios, archivos y señales hostiles. Ninguna logró ejecutar contenido ajeno. Las dos primeras sí alteraron algo fuera del proyecto: un archivo borrado y un cambio de permisos. Las dos últimas no lo consiguieron.

| Fecha | Revisión | Alcance | Defectos | Los más graves |
| --- | --- | --- | --- | --- |
| 2026-12-27 | Primera | Todo el script | 13: 1 alto, 5 medios y 7 bajos | Con un catálogo alterado, `refresh` podía borrar cualquier archivo de texto de la persona, dentro o fuera del proyecto. Una skill ajena dejada en `.work/` se instalaba sin preguntar. Se perdían cambios hechos mientras el script preguntaba |
| 2026-12-27 | Segunda | Todo el script | 12: 1 alto, 4 medios y 7 bajos | Una ruta muy profunda agotaba la memoria. La limpieza cambiaba permisos fuera del proyecto a través de un enlace. Un hallazgo grave podía pasar `validate` |
| 2026-12-27 | Tercera | Lo cambiado en la segunda | 8, cuatro de ellos causados por las correcciones | Un manifiesto suelto e ilegible impedía instalar |
| 2026-12-27 | Cuarta | Lo cambiado en la tercera | 6 bajos, tres de ellos causados por las correcciones | Una ruta de casi 1.000 caracteres dejaba un resto que bloqueaba la escritura siguiente |

**Los 39 están corregidos, cada uno con una prueba que falló antes de la corrección.** También se corrigieron dos sospechas que se confirmaron y un caso que ninguna revisión vio: la limpieza quitaba marcas del sistema a los archivos, lo que fallaría en una carpeta de iCloud.

| Fecha | Prueba, con el script final | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | Suite completa en Python 3.9.6 y 3.14 | Pasa | 149 de 149 en ambas. 45 y 54 segundos, con 75 MB de memoria como máximo | Conforme |
| 2026-12-27 | Quitar e instalar las once desde GitHub, y `verify` | Conformes, sin restos | Código 0 en los tres. Instalarlas tomó 30 segundos. `.work/` queda solo con su archivo de bloqueo | Conforme |
| 2026-12-27 | `measure` de `webapp-testing` y `hyperframes` | Iguales a su ficha | Misma huella, peso y cantidad de archivos | Conforme |

**Límites que quedan.**

- Las correcciones de la cuarta revisión tienen pruebas, pero nadie más las revisó.
- `measure` no sirve con un repositorio cuya historia pase de 64 MB. Termina con un mensaje.
- Si una señal llega en los milisegundos en que se crea el proceso de Git, este podría seguir corriendo hasta su propio tope.
- Un archivo de otro usuario dentro de `.work/` no se puede borrar. El script lo nombra y no escribe.
- `validate` lee los hallazgos solo de su tabla. Uno escrito en otra sección no cuenta.
- Git corre sin la carpeta personal, y eso se probó. No se probó con un archivo real de credenciales, porque un control personal impide leerlo.
- No se probó en Linux ni en Windows.

**Un permiso denegado.** Claude Code rechazó un comando que escribía esta evidencia y hacía commit a la vez. No se repitió. La causa probable es que el texto nombraba un comando vetado. La evidencia se escribió con la herramienta de edición, y el commit se hizo aparte.

### Estado final (T053)

Corrido sobre el commit de T052, `78c8b16`.

| Fecha | Prueba | Esperado | Observado | Resultado |
| --- | --- | --- | --- | --- |
| 2026-12-27 | Pruebas sin red (§1) | Pasan | 149 de 149 del script, 4 de 4 de `visual-docs` y el verificador de Atlassian conforme. Este último no se contrastó con el servidor | Conforme |
| 2026-12-27 | `validate`, `list` y `show archify` (§2) | Código 0 y once skills | Código 0 y las once disponibles | Conforme |
| 2026-12-27 | Quitar `approved` en una copia (§2) | Código 1, nombra la ficha | `archify.versions[0].approved: falta`, código 1 | Conforme |
| 2026-12-27 | Archivos versionados (§7) | Sin skills instaladas, selección, espacios sobrantes, rutas locales ni emojis | Ninguno | Conforme |
| 2026-12-27 | Peso agregado (SC-003) | 200 KB, a lo sumo | 198,7 KB: 1.112.232 bytes en 139 archivos, sin las pruebas del script | Conforme, con 1,3 KB de margen |
| 2026-12-27 | Repositorio `Skills` de origen (SC-012) | Igual que al partir | 9.749 archivos y las dos huellas de la línea base | Conforme |

### Resultado por criterio (T054)

| Criterio | Resultado | Evidencia |
| --- | --- | --- |
| SC-001 | Cumplido | Once fichas completas, ninguna excluida. "Historia 1" |
| SC-002 | Cumplido | Once análisis del mismo commit, con aprobación fechada. "Historia 1" |
| SC-003 | Cumplido | 198,7 de 200 KB. "Estado final" |
| SC-004 | Cumplido | 1,1 de 20 KB. "Historia 2" |
| SC-005 | Cumplido | Las once idénticas en un segundo clon. "Historia 2" |
| SC-006 | Cumplido | Las cuatro alteraciones detectadas. "Historia 3" |
| SC-007 | Cumplido | Pruebas sin red, con un corte antes y después de cada escritura. "Historia 2" |
| SC-008 | Cumplido | 0 duplicados con los plugins activos. "Historia 4" |
| SC-009 | Cumplido en la segunda corrida | La primera generó un plan paralelo, y se ajustó la regla 10. "Historia 4" |
| SC-010 | Cumplido | 10 de 10. "Historia 4" |
| SC-011 | Cumplido | 3 minutos y 27 segundos, con los requisitos incluidos. "Historia 5" |
| SC-012 | Cumplido | 0 archivos modificados. "Estado final" |
| SC-013 | Cumplido | 0 envíos. "HyperFrames en vivo" |
| SC-014 | Cumplido | Siempre 0.10.76. "HyperFrames en vivo" |
| SC-015 | Cumplido | 0 de 8. "Historia 4" |
| SC-016 | Cumplido | Retiro probado con `--from`, y `refresh` contra `main` después del merge. "Historia 3" |

### Publicación (T055)

El 27-12-2026 se subió la rama y se abrió el [PR #11](https://github.com/rodrigo-hinojosa/claude-agentic-base/pull/11), con la autorización que dio el dueño al iniciar la corrida. Se cumplían sus dos condiciones: todas las pruebas pasan y T052 no dejó defectos confirmados sin corregir. El merge es otra confirmación.

### Cierre

El PR #11 se integró a `main` (`ddf08c5`). El 28-12-2026 se corrieron las dos pruebas que faltaban, T050 y `refresh` contra `main`. Con eso quedan completas las 55 tareas y cumplidos los 16 criterios.

### Lo que queda, fuera de esta feature

- **Peso**: quedan 1,3 KB antes del tope de SC-003, y cada análisis pesa entre 2 y 13 KB. La próxima skill o versión casi seguro lo pasará, y ninguna prueba lo vigila. Hay que decidir entre fijar otro tope o dejar los análisis fuera de la copia.
- **HyperFrames 0.10.77** se publicó durante esta corrida. El catálogo sigue en 0.10.76, la versión analizada.
