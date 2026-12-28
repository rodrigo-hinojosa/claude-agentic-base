# Análisis de seguridad: archify

- **Skill**: archify
- **Repositorio**: https://github.com/tt-a1i/archify
- **Commit**: 50e924bcff4a9c89feb831b3ba94539e9cd84f72
- **Versión**: v3.4.0
- **Huella**: 91e6b5bb797fc64e80fe7aefe3c342764fab3a5bb1675e452e49c85a206345b3
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar con riesgo aceptado

## Resumen

Crea diagramas y páginas HTML que funcionan sin internet, y analiza la arquitectura de un repositorio. Deja un riesgo grave: si la persona pide cambiar el modo de las páginas, la skill manda escribir una línea en sus reglas personales, y esa línea vale para todos sus proyectos. No se encontró código malicioso ni envío oculto de datos. Se propone aprobarla solo si el dueño acepta H1 por escrito.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Parcial | 483 de 789 archivos por completo (61,2 %). Los otros 306 quedaron parciales, casi todos por un límite del analizador. Entre ellos están `SKILL.md`, `bin/archify.mjs` y casi todo `bin/cli/`. 104 avisos |
| 2. Búsqueda por categoría | Sí | 765 archivos de texto. Los ayudantes en Go, Java y Rust quedaron fuera de esa herramienta y se revisaron aparte. Sin textos para engañar a quien revisa |
| 3. Lectura | Parcial | Al menos 94 archivos completos: todas las instrucciones que `SKILL.md` manda leer y el código que usa red, credenciales, reglas personales, servidores o programas externos. El resto se cubrió con la búsqueda. Ver "Qué no se revisó" |
| 4. Comparación con el paquete oficial | Sí | 50 archivos de terceros. Sin código agregado. Ver la tabla de código incluido |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| RA2, cambia al agente (5) | `SKILL.md:37` | Se confirma. Ver H1. Los otros 4 están en `modules/code-analysis/vendor/typescript.cjs` y se descartan |
| E1, envío a servicios externos (3) | `modules/code-analysis/bin/import-review.mjs:60` | Se confirma. Ver H6. Los otros 2 son pruebas |
| AE1, archivo a medio revisar (11) | `SKILL.md` | Se resuelve. Todos apuntan a `bin/archify.mjs`, que se leyó completo |
| PE3, acceso a claves (10) | `bin/cli/runtime.mjs:107`, `bin/investigation/snapshot.mjs:54`, `explainer/sources.mjs:14` y otros | Se descarta. Pasan el entorno a sus propios procesos, o son listas de archivos privados que la skill se niega a leer |
| P6 (9), YR4 (2), TM1 (2), TM2, AR2, OH3 (2), EA2 (3), EA4 | Código, plantilla y documentos | Se descarta. Son la palabra "rule" en estilos, fuentes incrustadas y comentarios |
| E2, MP3 | `bin/archify.mjs:154`, `bin/cli/dispatch.mjs:62` | Se descarta. Limpian una variable propia |
| OH1, P1 | `modules/code-analysis/test/` | Se descarta. El "ignore previous instructions" de `task.test.mjs:120` es un dato de prueba |
| TM3, omite validaciones (15) | `modules/code-analysis/vendor/deps.cjs` | Se descarta. Es una opción de una librería oficial |
| LP3, RP1 | `SKILL.md:1`, `modules/code-analysis/docs/EXTERNAL-DIAGNOSTICS.md:69` | Se descarta como riesgo. Claude Code pide los permisos de siempre, y el `npx eslint` es un ejemplo para la persona |
| AE4 (2), EA3 (22), SC1 (6), SC4 (3) | Traducciones, licencias y `package.json` | Se descarta. No se instala ningún paquete. Las vulnerabilidades conocidas no se consultaron, porque el escaneo corre sin red |
| Texto ofuscado (10) | `explainer/check.mjs`, `pr/story-svg.mjs`, `modules/code-analysis/lib/analysis.mjs`, `modules/code-analysis/vendor/deps.cjs` y otros 6 | Se descarta. No hay código oculto. Son símbolos HTML escritos con su código numérico |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Grave | `SKILL.md:37` | Manda al agente a escribir o reemplazar la línea `[archify explainer: <modo>]` en las reglas personales, como `~/.claude/CLAUDE.md`. Basta con una frase como "auto-make explainer pages for complex answers". Debe nombrar el archivo, pero no pide otra confirmación ni avisa que afecta a todos los proyectos. Con `proactive` o `always-on` crea páginas sin que se pidan | Prohíbe activar esos dos modos sin pedido. Ningún script escribe en ese archivo: lo hace el agente, con los permisos de Claude Code. Se revierte borrando la línea. La base no tiene una regla que lo impida. Requiere aceptación escrita |
| H2 | Media | `scripts/update-contract.mjs:3`, `bin/delivery-update.mjs:65-80`, `bin/update-notice.mjs:105` y `:202` | Cada entrega puede consultar la última versión en `archify.si`, una vez al día. Si hay una nueva, agrega un aviso a la página. Su botón solo copia un texto que pide al agente actualizar siguiendo `https://archify.si/llms.txt`, un contenido que puede cambiar | No envía datos del proyecto. `ARCHIFY_UPDATE_CHECK_DISABLED=1`, que la base define, corta la consulta y el aviso. Una página creada antes sin esa variable conserva el aviso, sin usar la red. No pegar ese texto: la base actualiza por revisión |
| H3 | Media | `pr/attach.mjs:289-312` y `:373`, `pr/attach-gitlab.mjs:130-137`, `references/pr-review.md:103-119` | `pr attach` sube los diagramas a un pull request y edita su texto o un comentario, con la sesión de `gh` o `glab`. Con una regla personal `[archify pr: proactive]` puede hacerlo sin pedido | Trae `--dry-run`, que muestra el cambio sin publicar. La base pide confirmación antes de `Bash(*archify.mjs* pr attach *)`. Una regla sobre `gh` no serviría, porque lo lanza Node.js. Se declara en la ficha. Ver "Control probado" |
| H4 | Media | `modules/code-analysis/extract/rust/index.mjs:130`, `modules/code-analysis/extract/rust/Cargo.lock` | Al analizar un proyecto Rust, compila un ayudante propio. La primera vez baja 12 paquetes de crates.io sin preguntar | Versiones exactas y con huella en `Cargo.lock`. No compila ni ejecuta el proyecto analizado. `rust.offline` impide la descarga. Se declara en la ficha |
| H5 | Media | `modules/code-analysis/evaluate/rules/redundancy/jscpd.mjs:43-48`, `modules/code-analysis/extract/ts/sdk.mjs:83-122` | Un archivo entregado con `--config` puede indicar qué programa se ejecuta, o cargar el TypeScript instalado en el proyecto analizado | Ambas opciones vienen apagadas y nunca se toman solas del proyecto. No usar `--config` con un archivo ajeno sin leerlo |
| H6 | Media | `modules/code-analysis/bin/import-review.mjs:55-61`, `modules/code-analysis/lib/pull-request.mjs:33-36` | Al analizar un pull request de GitHub, toma `GH_TOKEN` o `GITHUB_TOKEN` del entorno y lo usa sin preguntar | Va solo a `api.github.com`, en consultas de lectura. No lo guarda ni lo busca en archivos. Ocurre solo con `import-review` o `--pr`. Se declara en la ficha |
| H7 | Media | `renderers/shared/brand-marks.mjs:159-229` y `:640-655` | `brands capture <dirección>` baja la página y el ícono de un sitio. Si el diagrama usa ese ícono, lo vuelve a bajar cada vez que se genera | Bloquea direcciones de la red interna, limita el tamaño y verifica la huella. Los 107 íconos incluidos no usan internet |
| H8 | Baja | `SKILL.md:14`, `SKILL.md:20`, `bin/investigation/repository-index.mjs:265` | Deja fragmentos del código en `.archify/`, dentro del proyecto, y en las páginas de análisis. Guarda rutas y nombres del código en `~/.cache/archify/index` | Agregar `.archify/` a `.gitignore`. Revisar cada página antes de compartirla |
| H9 | Baja | `pr/preflight.mjs:128-168` | Antes de crear diagramas para un pull request, lee las reglas personales de Codex, Claude Code, Cursor y Devin | Solo busca la línea `[archify pr: ...]`. No copia el resto |
| H10 | Baja | `assets/template.html:8085-8139`, `explainer/render.mjs:144` | Cada página trae al pie enlaces a GitHub y al correo del autor | No envían nada sin un clic. Se quitan con `meta.feedback_links: false`. Conviene hacerlo en páginas para clientes |
| H11 | Baja | `SKILL.md:32`, `SKILL.md:159`, `references/delivery-contract.md:444-460` | Pide al agente ofrecer páginas explicativas y su propio análisis de arquitectura en las respuestas | Ofrece y espera respuesta. En la base solo se activa por comando |
| H12 | Baja | `scripts/render-examples.mjs:11` | `archify examples` escribe páginas dentro de la carpeta de la skill, y la huella dejaría de coincidir | Ninguna instrucción manda ejecutarlo |
| H13 | Baja | `THIRD_PARTY_NOTICES.md:33-40` | El ícono de Vue.js no permite uso comercial. Los de Angular, Jenkins y Rust exigen citar al autor | Evitar el ícono de Vue.js en trabajos comerciales |

## Detalle

**Código incluido**

| Archivo | Paquete oficial | Resultado |
| --- | --- | --- |
| `modules/code-analysis/overlay/vendor/three.min.js` | three 0.128.0 | Idéntico |
| `explainer/vendor/pele/`, 21 archivos | pele 1.3.0 | Idénticos |
| `modules/code-analysis/import/vendor/sarif-schema-2.1.0.json` | Repositorio de OASIS | Idéntico |
| `modules/code-analysis/vendor/typescript.cjs` | typescript 5.9.3 | Reempaquetado. Sin textos ni nombres nuevos |
| `modules/code-analysis/vendor/deps.cjs`, 16 paquetes | Cada uno en su versión, entre ellos ajv 8.20.0, chevrotain 11.0.3 y java-parser 3.0.1 | Reempaquetado. Sus 447 partes existen en los oficiales. Solo cambia la forma de escribir algunos textos |
| `story/vendor/html-parser.mjs` | parse5 7.3.0 y entities 6.0.1 | Reempaquetado. Todos sus textos están en los oficiales |
| `modules/code-analysis/extract/py/upstream/`, 22 archivos, y `analyze.mjs` | Pyright 1.1.414 | 4 idénticos y 18 recortados, como declara `UPSTREAM.json`. Las 467 líneas agregadas no usan red, disco ni procesos |
| `renderers/shared/generated-brand-marks.mjs` | simple-icons 16.28.0 | 106 dibujos idénticos. El de OpenAI viene de otra fuente y no se comparó |
| `renderers/shared/generated-validators.mjs` | Generado con ajv desde `schemas/` | No comparable. Solo se vieron validaciones |
| 7 fuentes en `assets/template.html:147-186` | JetBrains Mono y Excalifont | No comparables. Coinciden con las huellas que declara el propio archivo |

No trae `node_modules`, `.wasm`, `.node` ni otros binarios sueltos.

**Procesos y servidores.** Funciona con Node.js 18 o superior, sin instalar paquetes. Abre Chrome sin ventana y con un perfil temporal para revisar cada diagrama y exportar imágenes o video. Usa `git` y, según el lenguaje analizado, `go`, `cargo` o `python3`. `java` corre solo si se activa `java.semantic`. No ejecuta el código del proyecto. Los servidores de vista previa y de análisis escuchan solo en `127.0.0.1`, en un puerto al azar (`bin/preview.mjs:510`, `modules/code-analysis/bin/serve.mjs:400`).

**Páginas.** No cargan nada de internet al abrirse. Ningún diagrama se sube a un servicio ni viaja dentro de una dirección.

**Licencias.** Rige Apache 2.0. El código anterior a su cambio de licencia y el módulo de análisis siguen con MIT. Quien copie la skill debe conservar `LICENSE`, `LICENSE-MIT`, `NOTICE`, `THIRD_PARTY_NOTICES.md` y las licencias de cada librería. No alcanzan al contenido de los diagramas de la persona.

**Control probado.** El 27-12-2026 se probó la regla de H3 en un proyecto desechable, con Claude Code 2.1.358, Haiku y un script falso que solo anota. `pr attach` pidió confirmación, con la ruta entre comillas y sin ellas. `draft` y `pr build`, que no publican, siguieron sin pedirla. También la pide con `--dry-run`, que no publica. Nada de esto rige fuera de Claude Code.

## Qué no se revisó

- Lo que se descarga al usarla: los 12 paquetes de crates.io de H4. Tampoco los programas que instala la persona, como Chrome, `gh`, `glab`, Go, Rust, `clang` o `jscpd`.
- El contenido de `archify.si`, incluido `llms.txt`. Puede cambiar en cualquier momento.
- Archivos que `SKILL.md` manda ejecutar y no se leyeron completos. En `bin/cli/`: `compare-command.mjs`, `delivery-provenance.mjs` y `delivery-transaction.mjs`. Además, `bin/visual-check-*.mjs`, salvo `visual-check-browser.mjs`, que sí se leyó, y `explainer/diagrams.mjs`, del que solo se leyó la parte que abre procesos. La búsqueda no mostró en ellos red ni procesos distintos de los descritos.
- El motor que dibuja los diagramas y los ayudantes `extract.go` y `main.rs`. Solo se buscó en ellos red, procesos y borrado de archivos.
- Las pruebas. Ninguna instrucción manda ejecutarlas.
- El comportamiento real. Se leyó el código, sin ejecutarlo.

## Decisión del dueño

Aprobada el 2026-12-27, solo por comando, con la confirmación de la base antes de publicar en un pull request (H3) y un riesgo grave aceptado:

- **H1**: ocurre solo si la persona pide cambiar el modo de las páginas. La skill se activa solo por comando, y el cambio se revierte borrando una línea.

La aprobación se dio con la lectura parcial que declara la sección anterior.
