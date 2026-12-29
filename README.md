# Base agéntica para Claude Code — Rodrigo Hinojosa

Configuración reutilizable de Claude Code en **dos carpetas**: `.claude/` (reglas de trabajo, skills, subagentes, output styles y plantillas) y `.specify/` (andamiaje de spec-kit, del que dependen las skills `speckit-*`). Cópialas junto con los dotfiles de raíz en cualquier proyecto nuevo y arrancas con tus estándares. Alineada con la estructura oficial del directorio `.claude` (https://code.claude.com/docs/es/claude-directory).

> La base es **config de proyecto** (se versiona y se comparte con el equipo). Tu identidad personal (rol, stack, preferencias que aplican a todos tus proyectos) vive en `~/.claude/CLAUDE.md`, no aquí. Ver "Identidad personal" más abajo.

---

## Qué incluye

### `.claude/` (la base)

| Ruta | ¿Git? | Qué hace |
| --- | --- | --- |
| `.claude/CLAUDE.md` | Sí | Plantilla de contexto y estándares del proyecto (reemplaza los `[marcadores]`) |
| `.claude/settings.json` | Sí | Permisos del proyecto (allow/ask/deny), compartidos con el equipo. Incluye las reglas de Atlassian y los límites de las skills de terceros |
| `.claude/settings.local.json.example` | Sí | Ejemplo de overrides personales (copiar a `settings.local.json`) |
| `.claude/rules/` | Sí | Once reglas 00-10: lenguaje y formato, anti-alucinación, documentación y entregables, seguridad, flujo y método, ramas y flujo SDD, nomenclatura agéntica, continuidad y contexto, interacción y decisiones, punteros y réplicas, skills de terceros |
| `.claude/skills/` | Sí | Estándar transversal: `confluence-docs`, `jira-management`, `visual-docs`, `development-repositories`; motor SDD `speckit-*` más `speckit-git-commit` |
| `.claude/agents/` | Sí | Los tres agentes de rol del patrón plan→gate→ejecución: `product-owner`, `developer`, `atlassian-executor` |
| `.claude/contracts/` | Sí | Autoridad runtime del patrón de escritura gobernada: `write-plan.md` (plan sellado por hash) y `publish-authorization.md` (autorización de push por rama) |
| `.claude/scripts/` | Sí | `check-atlassian-tools.py`: comprueba que la conexión, los permisos y las herramientas de Atlassian que declaran skills y agentes calcen con MCP v2. `third-party-skills.py`: instala y mantiene las skills de terceros |
| `.claude/third-party-skills/` | Sí | Catálogo de skills de terceros. No trae su contenido, y sus análisis de seguridad quedan solo en la base |
| `.claude/output-styles/` | Sí | Estilos `socio-estrategico` y `redaccion-producto` |
| `.claude/commands/` | Sí | README: formato de comandos heredado (se recomienda skills) |
| `.claude/workflows/` | Sí | README: cómo se generan y guardan los dynamic workflows |
| `.specify/` | Sí | Andamiaje de spec-kit (templates, scripts, memoria de constitución); la versión instalada es `speckit_version` en `.specify/init-options.json`. `feature.json` es estado local de cada copia y no se versiona |
| `specs/` | Sí | Trazas SDD por feature (`<NNN-slug>/`: spec, plan, tasks, evidencia) |

### Raíz del repo (acompañan a `.claude/`)

| Ruta | ¿Git? | Qué hace |
| --- | --- | --- |
| `.mcp.json` | Sí | Servidores MCP del proyecto: trae `atlassian` (MCP v2 oficial, OAuth). **Debe** ir en la raíz, no dentro de `.claude/` |
| `.worktreeinclude` | Sí | Archivos gitignored a copiar en cada worktree (**debe** ir en la raíz) |
| `.gitignore` | Sí | Exclusiones de Claude Code (`settings.local.json`, `agent-memory-local/`, `worktrees/`, etc.) |

---

## Instalación en un proyecto nuevo

Requisitos: Claude Code 2.1.352 o posterior (`claude --version`), Git y Python 3.9 o posterior. Para usar Jira o Confluence, también una cuenta de Atlassian con acceso a tu sitio. Si tu proyecto ya usa esta base con Atlassian MCP v1, sigue "Migrar una copia desde MCP v1".

En la raíz de un repo nuevo. La base tiene que ser un clon de git, y se copia su último commit. Ajusta la ruta a donde tienes la base, o a donde quieres tenerla:

```bash
BASE="$HOME/ruta/a/claude-agentic-base"
```

Si aún no la tienes, clónala:

```bash
git clone https://github.com/rodrigo-hinojosa/claude-agentic-base.git "$BASE"
```

Cópiala a tu proyecto, una sola vez. Repetir este bloque borra lo que ya hayas adaptado, como `CLAUDE.md` y la constitución, y duplica las exclusiones en `.gitignore`:

```bash
git -C "$BASE" archive HEAD .claude .specify .mcp.json .worktreeinclude | tar -xf -
rm -f ./.claude/third-party-skills/selection.json ./.claude/skills/.gitignore
cp ./.specify/templates/constitution-template.md ./.specify/memory/constitution.md
{ echo; cat "$BASE/.gitignore"; } >> ./.gitignore
```

En orden, cada línea:

- Copia solo lo que la base tiene en git, sin configuración local ni skills de terceros instaladas.
- Quita la selección de skills de terceros, si la base tenía una.
- Deja la constitución sin llenar, en vez de la de esta base.
- Suma las exclusiones de la base a tu `.gitignore`, o lo crea si no existe.

Opcional, para tener overrides locales. El ejemplo deja correr `docker compose up` sin preguntar, así que ajústalo antes de usarlo:

```bash
cp ./.claude/settings.local.json.example ./.claude/settings.local.json
```

Con eso la base ya funciona. Los pasos siguientes la adaptan a tu proyecto y puedes hacerlos de a poco. Sin Atlassian, omite el 4, el 6 y el 7.

1. Edita `.claude/CLAUDE.md` y reemplaza los `[marcadores]`. O ejecuta `/init` para que Claude proponga un borrador a partir del código y refínalo.
2. Ajusta los permisos de `.claude/settings.json` según tu stack. En `allow` (git de solo lectura) usa formas exactas: un comodín amplía lo que corre sin preguntar. En `ask` (commit y push) usa el comodín final, porque una regla sin `*` calza solo con el comando exacto y `Bash(git push)` no cubre `git push origin main`. El bloque `deny` de lectura de secretos es universal y conviene mantenerlo. Las reglas `mcp__atlassian__*` acompañan a la conexión: consérvalas mientras uses Atlassian.
3. Edita o elimina los ejemplos: `output-styles/redaccion-producto`, `commands/README.md`, `workflows/README.md`.
4. Conecta Atlassian. El sitio y el `cloudId` se resuelven en cada sesión y nunca se escriben en el repo.
   1. Abre `claude` en la raíz del proyecto y aprueba el servidor `atlassian` cuando lo pida.
   2. Escribe `/mcp`, elige `atlassian` y autoriza el acceso en el navegador. Si figura como conectado, ya está autorizado.
   3. Prueba con una lectura: "Lista los proyectos de Jira que puedo ver con el servidor `atlassian`". Claude Code puede pedirte permiso para leer.
   4. En otra terminal, en la raíz del proyecto, corre `python3 .claude/scripts/check-atlassian-tools.py --live`. Debe terminar con `Conforme`. Las opciones y los códigos están en "Verificador".

   Agrega otros servidores según tu stack, por ejemplo:

   ```json
   "mi-servidor-stdio": {
     "type": "stdio",
     "command": "npx",
     "args": ["-y", "@paquete/mcp-server@1.0.0"],
     "env": { "API_KEY": "${MI_API_KEY}" }
   }
   ```

5. Ratifica la constitución del proyecto con `/speckit-constitution`: la copia parte con el template sin llenar.
6. Configura los parámetros por proyecto de las skills de Atlassian (sección "Parámetros por proyecto" en `confluence-docs/SKILL.md` y `jira-management/SKILL.md`): espacio de Confluence, proyecto y tablero de Jira, tipo de issue gestionado, labels. En la plantilla vienen como `Pendiente de configurar`.
7. Si vas a usar el patrón plan→gate→ejecución, completa la misma sección "Parámetros por proyecto" en `agents/product-owner.md` (tablero de gestión, tablero secundario opcional, espacio Confluence, página de roster), las skills propias del proyecto en ese agente y en `agents/developer.md`, si las hay, y las filas de tablero del catálogo de `.claude/contracts/write-plan.md`.
8. Si vas a usar `developer`, puebla el catálogo `skills/development-repositories/repositories.md` siguiendo su §9 (viene vacío, con procedimiento).
9. Haz commit de lo copiado, para que el resto del proyecto también lo tenga.
10. Opcional: elige skills de terceros. Ver "Skills de terceros".

Verifica dentro de una sesión de Claude Code:

- `/context all` → `.claude/CLAUDE.md` aparece bajo **Memory files**. `/memory` sirve para abrirlo y editarlo.
- Escribe `/` → deberían aparecer `confluence-docs`, `jira-management`, `visual-docs`, `development-repositories` y las `speckit-*` (son skills).
- Escribe `@` → el autocompletado ofrece `product-owner`, `developer` y `atlassian-executor`. Desde v2.1.198, `/agents` solo imprime un recordatorio y no los lista.
- `/mcp` → `atlassian` figura como conectado.
- `/config` → **Output style** → `Socio estratégico` y `Redacción de producto` seleccionables.

> Reinicia Claude Code tras copiar las carpetas para que detecte los directorios nuevos. La primera vez pregunta si confías en la carpeta: hasta que aceptes, no carga `CLAUDE.md` ni las reglas.

---

## Skills incluidas (comandos `/`)

La invocación `/<nombre>` proviene del nombre del directorio (`skills/visual-docs/` → `/visual-docs`).

### Estándar transversal

| Skill | Para qué |
| --- | --- |
| `/confluence-docs [modo + insumo]` | Estándar de documentación en cuatro modos: genera, audita, consulta y publica en Confluence con gate de aprobación. Trae catálogo de reglas (`rules.md`) y plantillas de entregable (`templates.md`) |
| `/jira-management [modo + insumo]` | Gestión del tablero Jira en seis modos: redactar, crear, mover, editar, auditar y consultar, con gate por operación de escritura y trampas de JQL documentadas (`references/jql-traps.md`) |
| `/visual-docs [tema + destino]` | Sitios HTML de revisión técnica navegables por `file://`, con sistema de diagramas y wireframes; incluye scripts y suite de tests propia |
| `/development-repositories [modo + insumo]` | Catálogo de repositorios de desarrollo y QA del proyecto, en cuatro modos: consultar (repositorios y specs abiertas), preparar/actualizar el workspace multi-repo local (8 scripts bash), especificar (abre la spec de un desarrollo) y sincronizar (divergencias contra la fuente, sin aplicarlas) |
| `/speckit-git-commit` | Commit disciplinado de la feature SDD activa: staging acotado, bloqueo en `main`, detención ante secretos, sin push |

Las skills de Atlassian usan el servidor `atlassian` de `.mcp.json` y declaran sus parámetros por proyecto como `Pendiente de configurar`. Los permisos y la verificación están en "Conexión con Atlassian".

Las skills utilitarias (`/ticket`, `/resumen`, `/documentar`, `/bitacora`, `/decision`) no viven en esta base: si existen en la configuración personal de quien trabaja, las reglas las citan solo como **atajo opcional** — su ausencia no exime de cumplir el formato de `confluence-docs/templates.md` y su presencia no lo reemplaza (regla `06-nomenclatura-agentica.md`, Excepciones).

Hay además un catálogo de skills de otros autores que se instalan a pedido. Ver "Skills de terceros".

### Flujo SDD (spec-kit)

El repo integra spec-kit con sus skills `speckit-*`: `constitution`, `specify`, `clarify`, `plan`, `tasks`, `analyze`, `checklist`, `implement` y `converge`. El motor eliminó `taskstoissues` en la 1.3.0; su reemplazo es la extensión `github`, que la base no instala. Cada feature nace con `/speckit-specify`, vive en su rama `<NNN-slug>` y queda trazada en `specs/<NNN-slug>/` (regla `05-ramas-y-flujo-sdd.md`).

Para actualizar el andamiaje, en una rama propia: `specify self upgrade` y luego `specify integration upgrade claude --force`. El CLI debe ser igual o más nuevo que la versión del repo; uno más viejo lo degradaría. Ese comando no toca `.specify/workflows/speckit/`: compáralo aparte contra un `specify init` limpio.

## Subagentes incluidos

Esta plantilla versiona **tres agentes de rol**, el patrón de gobernanza plan→gate→ejecución para escritura delegada a Jira y Confluence:

| Agente | Rol | Para qué |
| --- | --- | --- |
| `product-owner` | Productor de planes | Revisa el tablero de gestión y la documentación de Confluence con criterio de producto; nunca escribe directo — produce un plan de escritura |
| `developer` | Productor de planes | Abre desarrollos de punta a punta (rama, spec, commit acotado, índice); gestiona su ciclo de vida; publica solo con autorización de publicación válida |
| `atlassian-executor` | Ejecutor | Ejecuta un plan ya sellado por hash contra el catálogo cerrado de `.claude/contracts/write-plan.md`; nunca decide contenido |

`product-owner` y `developer` conservan su nombre en cada proyecto. Renómbralos a `<rol>-<proyecto>` solo si chocan con otro agente o si tu proyecto tiene un roster propio (regla `06-nomenclatura-agentica.md`), y actualiza los archivos que los citan. `atlassian-executor` no hace falta renombrarlo. Si lo haces, conserva ese comienzo, por ejemplo `atlassian-executor-acme`: el verificador lo reconoce por el nombre del archivo y es el único al que le admite escrituras. `product-owner` trae la sección "Parámetros por proyecto" con los valores `Pendiente de configurar`; `developer` los toma de ahí y de las skills.

**Esta plantilla no versiona subagentes genéricos de exploración o revisión** (tipo `revisor-codigo`, `documentador`, `arquitecto`). Si tu configuración personal de Claude Code los provee (`~/.claude-personal/agents/` o equivalente), siguen disponibles en cualquier proyecto sin que este repositorio los duplique; la regla `04-flujo-y-metodo.md` los cita por esa procedencia, declarando que no son artefactos garantizados de la plantilla.

Invócalos por lenguaje natural ("usa el agente developer para abrir el desarrollo de ABC-123") o con `@`.

---

## Skills de terceros

La base trae un catálogo de once skills de otros autores. Ninguna viene instalada: eliges las que necesitas y se descargan desde su repositorio original, en la versión que se analizó. Su contenido no entra al git de tu proyecto, solo tu selección.

- Versiones, licencias y avisos: [catálogo](.claude/third-party-skills/catalog.json), o el comando `show`.
- Cuál usar para un pedido visual y cómo conviven con spec-kit: [regla 10](.claude/rules/10-skills-de-terceros.md).

Requisitos: Git, Python 3.9 o posterior e internet. Se probó en macOS. En Linux no se ha probado.

### Elegir e instalar

Si usas perfiles de Claude Code, define antes `CLAUDE_CONFIG_DIR` con la carpeta del tuyo. Ahí busca el script si ya tienes la skill. Sin esa variable, revisa `~/.claude`.

En tu terminal, desde la raíz del proyecto:

```bash
python3 .claude/scripts/third-party-skills.py list
python3 .claude/scripts/third-party-skills.py show webapp-testing
python3 .claude/scripts/third-party-skills.py install webapp-testing
```

`list` muestra las once con su peso; `show`, los requisitos, envíos de datos y avisos de una; e `install`, el plan, y pregunta antes de instalar. Antes del plan compara tu catálogo con el de la base, así que necesita acceso a ella. Si una ficha no coincide, no instala nada.

1. Revisa el plan y responde `s`. Acepta varios nombres, o `--all`.
2. Instala tú los requisitos que muestra la ficha. El script avisa cuáles no encuentra, pero no los instala. Si dice "no comprobado", no tiene cómo saberlo, aunque ya esté instalado.

   Los de `webapp-testing` se instalan así. Chromium ocupa unos 500 MB en una carpeta compartida, fuera del proyecto:

   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   python3 -m pip install playwright && python3 -m playwright install chromium
   ```

3. Abre una sesión nueva de Claude Code en el proyecto y usa la skill. Para `webapp-testing`, ábrela desde esa misma terminal, con el entorno activo:

   ```text
   /webapp-testing Crea una página con un botón que cambie un texto, comprueba que funciona y guarda una captura en esta carpeta
   ```

4. Haz commit de los dos archivos que cambió el script: `.claude/third-party-skills/selection.json` y `.claude/skills/.gitignore`.

No edites una skill instalada, porque `verify` la marcaría como modificada. Si un aviso habla de cambiar algo, como una ruta, dilo en tu pedido.

Cuatro skills se usan solo cuando escribes su comando: `/anatomy`, `/archify`, `/skill-creator` y `/test-driven-development`. Las demás también las puede usar el agente cuando calzan con tu pedido.

**Si ya tienes una por otra vía**, como un plugin, una skill personal o claude.ai, el script avisa y la omite en tu computador. Para instalarla igual, agrega `--include-duplicates`. Necesita `claude` en el PATH para revisar los plugins; si no, dice "no comprobado".

`.claude/skills` debe ser una carpeta común. Si es un enlace, el script no instala nada.

### Mantener

| Para | Comando |
| --- | --- |
| Instalar las del proyecto después de clonarlo | `install`, o `install --from <carpeta>` para compararlas con tu clon de la base |
| Comprobar que nadie las cambió y que siguen vigentes | `verify` |
| Traer el catálogo vigente, desde el repositorio publicado de la base | `refresh`, o `refresh --from <carpeta>` para usar tu clon |
| Pasar a la versión vigente del catálogo | `update`, o `update <skill>`. También acepta `--from <carpeta>` |
| Quitar una | `remove <skill>` |

Todos van después de `python3 .claude/scripts/third-party-skills.py`. `install`, `update`, `remove` y `refresh` muestran el plan y preguntan. Sin una terminal que responda, no cambian nada y piden `--yes`. Si cambiaste a mano una skill instalada, `update` y `remove` no la tocan, salvo que agregues `--discard-changes`.

Para actualizar: `refresh`, que muestra en su plan qué cambia, luego `update` y `verify`. Al final haz commit. `refresh` cambia `catalog.json`, y borra los análisis si tu proyecto todavía los tiene copiados; los demás cambian los mismos dos archivos que al instalar.

| Código | Significado |
| --- | --- |
| 0 | Hecho, o todo conforme |
| 1 | Hay algo que corregir; lo indica |
| 2 | No se pudo completar, por ejemplo sin red, o el comando está mal escrito. No quedó ningún cambio, salvo en lo que el mensaje nombre |
| 3 | Falta confirmar. No cambió nada |

**Sin red o en la nube.** Al clonar, las skills no están hasta que corras `install`, que necesita internet y acceso a la base. Lo mismo vale para una sesión de Claude Code en la nube.

**Si tu base es privada o no responde**, `install`, `update` y `refresh` se detienen sin cambiar nada, porque el script nunca usa credenciales. Indica tu clon de la base, actualizado. Vale solo para ese comando:

```bash
python3 .claude/scripts/third-party-skills.py install webapp-testing --from ~/ruta/a/claude-agentic-base
```

### Qué cubre la seguridad y qué no

Cada versión se analizó antes de entrar al catálogo, y el script comprueba que lo descargado sea exactamente eso. Los análisis están solo en la base: no se copian a tu proyecto, y `show` da el enlace al de cada versión. Los hallazgos graves que la base aceptó, con su motivo, sí están en tu catálogo.

Qué se comprueba depende de la copia, y `validate` dice cuál es:

| Copia | Qué se comprueba |
| --- | --- |
| La base | Que cada versión y cada skill excluida tenga su análisis, del mismo commit y la misma huella |
| Un proyecto | Que el catálogo no tenga errores. `install`, `update` y `refresh` comprueban además que la base tenga todos sus análisis, y los dos primeros, que tus fichas coincidan con las suyas |

Conviene saber:

- **Lo que una skill descarga al usarse no se analizó por dentro.** La ficha dice qué es y en qué versión. Tampoco los requisitos que instalas tú.
- **Un retiro no te avisa solo.** Si aparece un problema, la ficha se marca como retirada en la base. Desde ahí `install` y `update` no la instalan, aunque tu catálogo todavía la muestre vigente. De una que ya tienes instalada te enteras al correr `refresh` y `verify`. Si pasa, usa `update` para pasar a la versión vigente, o `remove` si no hay otra.
- **Los límites rigen solo dentro de Claude Code**, y están en `.claude/settings.json`. No alcanzan a un plugin que traiga la misma skill, a las skills de claude.ai ni a tu propia terminal.
- **Las confirmaciones reconocen formas conocidas de cada comando.** Escrito de otra manera podría pasar sin preguntar. La regla 10 dice qué está bloqueado y qué es solo una instrucción.

La base cambia tres cosas en todas las sesiones de Claude Code del proyecto, uses o no estas skills: `pip` instala solo dentro de un entorno virtual; `npm run share`, con el que HyperFrames publica un video, pide confirmación; y `npx skills`, que instala skills sin revisar, está bloqueado. Para cambiar la primera en tu computador, define `"PIP_REQUIRE_VIRTUALENV": "0"` en el bloque `env` de `.claude/settings.local.json`.

**Datos de uso de HyperFrames.** Vienen apagados. Para enviarlos a su fabricante, define `"HYPERFRAMES_NO_TELEMETRY": "0"` en ese mismo bloque. Fuera de Claude Code no están apagados: define `HYPERFRAMES_NO_TELEMETRY=1` en tu terminal antes de usar el programa.

### Sumar el catálogo a un proyecto que ya usa la base

Si tu proyecto no tiene la carpeta `.claude/third-party-skills/`, tampoco tiene `refresh`: esa primera vez el catálogo se trae como una fusión. Si la URL de `.mcp.json` contiene `/v1/`, no sigas estos pasos: "Migrar una copia desde MCP v1" trae también el catálogo. Parte en una rama nueva y sin cambios pendientes, desde la raíz de tu proyecto. `BASE` es la ruta de tu clon de esta base, con su rama `main` al día. Si no la definiste en esta terminal:

```bash
BASE="$HOME/ruta/a/claude-agentic-base"
```

En el bloque que sigue, `git status` no debe mostrar nada:

```bash
git status --short
git fetch "$BASE" main
git diff c30b88d FETCH_HEAD -- .claude ':(exclude).claude/third-party-skills/reviews' ':(exclude).claude/third-party-skills/tests' | git apply --3way
```

`c30b88d` es la última versión sin catálogo. Si hay conflictos, `git apply` termina con código 1 y aplica el resto. Lo normal es que aparezcan en `.claude/settings.json`: conserva tus permisos y agrega los bloques `env` y `skillOverrides` y las reglas nuevas de `ask` y `deny`. Si ya tenías un bloque `env`, une los dos en uno. Cuando los resuelvas:

```bash
git diff FETCH_HEAD -- .claude/settings.json
python3 .claude/scripts/third-party-skills.py validate
```

El primero debe mostrar solo tus propios cambios, y el segundo, terminar con `Conforme`. `validate` no revisa `ask` ni `deny`, y de esas reglas dependen las confirmaciones. Por eso importa leer ese `git diff`. Después haz commit, integra la rama y sigue en "Elegir e instalar".

### Quitar los análisis de un proyecto que ya los tiene

Si tu proyecto tiene la carpeta `.claude/third-party-skills/reviews/`, copió la base cuando todavía incluía los análisis. Sigue funcionando así, pero su `refresh` los vuelve a guardar. Para quitarlos necesitas el script nuevo, y traerlo se hace una sola vez. Corre todo en tu terminal, en la raíz de tu proyecto, que es la carpeta que contiene `.claude/`.

1. En tu rama principal, comprueba que no tengas cambios pendientes: este comando no debe mostrar nada. Si muestra algo, haz commit de esos cambios antes de seguir:

   ```bash
   git status --short
   ```

   Crea una rama para este cambio:

   ```bash
   git switch -c chore/quitar-analisis
   ```

2. En tu clon de esta base, corre `git pull` en la rama `main`, para que esté al día. Después define `BASE` con la ruta de ese clon, salvo que ya lo hayas hecho en esta terminal:

   ```bash
   BASE="$HOME/ruta/a/claude-agentic-base"
   ```

3. Trae el script nuevo:

   ```bash
   git fetch "$BASE" main
   git diff ddf08c5 FETCH_HEAD -- .claude/scripts/third-party-skills.py | git apply --3way
   ```

   Cambia solo el script, y conserva lo que hayas modificado en él. `ddf08c5` es la primera versión con catálogo, y sirve aunque hayas copiado una posterior. Si el mensaje dice `with conflicts`, tu cambio choca con el nuevo. En ese caso abre el script, deja una sola versión en cada parte marcada entre `<<<<<<<` y `>>>>>>>`, borra las marcas y sigue.

4. Quita los análisis. El script consulta la base publicada, muestra los que va a borrar y pregunta:

   ```bash
   python3 .claude/scripts/third-party-skills.py refresh
   ```

   - Si uno "Es distinto al de la base" y es porque le anotaste algo, responde `n`, copia ese archivo fuera de tu proyecto, repite el comando y responde `s`.
   - Si no, responde `s`. Los demás archivos de esa carpeta no se tocan.

   Sin internet, o si tu base es privada, agrega `--from "$BASE"`. Dentro de Claude Code no puede preguntar y termina con código 3: revisa la lista, guarda lo que hayas anotado y repite con `--yes`.

5. Revisa y guarda el cambio. Antes del commit, `git status` debe mostrar el script modificado y los análisis borrados, y también `catalog.json` si la base tenía uno más nuevo:

   ```bash
   git status --short
   git add -A
   git commit -m "chore: quitar los análisis copiados de la base"
   ```

Para comprobarlo, repite el comando del paso 4: debe decir que el catálogo ya está al día. Después integra la rama como siempre lo haces.

### Antes de publicar un cambio en la base

Solo para quien mantiene la base. Los proyectos comparan su catálogo con el que está en `main`: si ahí queda uno inválido, ninguno puede instalar ni actualizar. No hay integración continua, así que corre esto a mano:

```bash
python3 .claude/scripts/third-party-skills.py validate
python3 -m unittest discover -s .claude/third-party-skills/tests
```

Las pruebas no usan la red y tardan unos 2 minutos. También fallan si una copia nueva se lleva los análisis, o si la base agrega más de 200 KB a un proyecto.

---

## Conexión con Atlassian

La base usa el servidor oficial de Atlassian, MCP v2, con permisos para leer, buscar y escribir en Jira y Confluence. No pide permisos de borrado ni de administración.

### Qué pide confirmación y qué queda bloqueado

Lo fija `.claude/settings.json` y rige en toda la sesión, también para los subagentes:

| Operación | Regla | Qué verás |
| --- | --- | --- |
| Crear, editar o mover un issue; crear o actualizar una página | `ask` | Claude Code pide confirmar cada llamada, además del gate donde apruebas el contenido. Un plan sellado pide una confirmación por operación |
| Borrar, archivar o usar un ejecutor genérico | `deny` | La operación no está disponible |
| Cambiar el sprint, el orden o el backlog con esas mismas herramientas | `deny` | La llamada se rechaza |

Sin una persona que confirme, por ejemplo con `claude -p`, las escrituras se deniegan.

**Tres límites que conviene conocer:**

- **Otros conectores de Atlassian.** Las reglas cubren solo el servidor llamado `atlassian`. Un conector de tu cuenta de claude.ai tiene otro nombre, queda fuera de ellas y puede apuntar a otro sitio. Si lo tienes, puedes desactivarlo desde `/mcp`.
- **El campo Sprint escrito dentro de `fields`.** Ninguna regla lo detecta. Lo impiden solo las instrucciones de las skills y del ejecutor.
- **Versiones anteriores a Claude Code 2.1.352.** Las reglas de sprint, orden y backlog [exigen esa versión](https://code.claude.com/docs/en/permissions). No se probó qué hace una anterior con ellas.

### Verificador

```bash
python3 .claude/scripts/check-atlassian-tools.py
python3 .claude/scripts/check-atlassian-tools.py --live
```

El primero revisa los archivos, sin red. El segundo además los contrasta con el servidor. `--live` necesita la conexión autorizada y no llama a ninguna operación de Atlassian. Si usas perfiles de Claude Code, define `CLAUDE_CONFIG_DIR` con la carpeta del perfil. Si `claude` no está en el PATH, indica su ruta con `--claude`.

| Código | Significado |
| --- | --- |
| 0 | Todo conforme |
| 1 | Hay incumplimientos; lista uno por línea, con su archivo |
| 2 | No se pudo contrastar con el servidor. No cuenta como aprobado |

Córrelo al instalar, al migrar y cada vez que edites las herramientas de una skill o de un agente. Un agente ignora sin aviso una herramienta que no existe.

### Migrar una copia desde MCP v1

Tu copia usa v1 si la URL de `.mcp.json` contiene `/v1/`. [Atlassian anuncia](https://support.atlassian.com/atlassian-ai-gateway/docs/how-to-upgrade-from-atlassian-mcp-v1-to-atlassian-mcp-v2/) que desde el 01-03-2027 esas conexiones expondrán las herramientas de v2. Diez de las que cita una copia en v1 cambiaron de nombre, así que cambiar solo la URL no basta.

**Desde que cambies `.mcp.json` hasta que vuelvas a autorizar no tendrás acceso a Atlassian.** Haz la migración en una rama nueva y parte sin cambios pendientes.

1. Si renombraste los agentes, devuelve a cada archivo su nombre original con `git mv`, sin hacer commit. El campo `name` no se toca.
2. Trae los cambios de la base como una fusión, para conservar tus parámetros. `e980fed` es la última versión con v1. Corre esto desde la raíz de tu proyecto. `BASE` es la ruta de tu clon de esta base, con su rama `main` al día. Si no la definiste en esta terminal:

   ```bash
   BASE="$HOME/ruta/a/claude-agentic-base"
   ```

   `git status` solo debe mostrar los archivos que hayas renombrado en el paso anterior:

   ```bash
   git status --short
   git fetch "$BASE" main
   git diff e980fed FETCH_HEAD -- .claude .mcp.json ':(exclude).claude/third-party-skills/reviews' ':(exclude).claude/third-party-skills/tests' | git apply --3way
   ```

   Si hay conflictos, termina con código 1 y aplica el resto: es lo esperado. Si dice `does not exist in index`, no aplicó nada, porque falta un archivo con su nombre original.

3. Resuelve los conflictos. Aparecen donde escribiste tus propios valores, y en más archivos si tu copia es antigua. Quédate con el texto nuevo y repón lo tuyo:

   | Archivo | Qué conservar de tu copia |
   | --- | --- |
   | `.mcp.json` | Tus otros servidores. El bloque `atlassian` queda igual al de `$BASE/.mcp.json` |
   | `.claude/settings.json` | Tus permisos, junto a las reglas nuevas y los bloques `env` y `skillOverrides` |
   | `SKILL.md` de `confluence-docs`, `jira-management` y `development-repositories` | La sección "Parámetros por proyecto" |
   | `.claude/agents/`, los tres | Los parámetros y el campo `name`. Sin `mcpServers`: esa clave le entrega al agente el servidor completo |
   | `.claude/contracts/write-plan.md` | Los identificadores de tus tableros |
   | `visual-docs/SKILL.md`, `jql-traps.md` y `provenance.md` y `examples/` de `development-repositories` | Nada, salvo que los hayas editado |
   | `.claude/scripts/` y `.claude/third-party-skills/` | Son nuevos |

4. Corre `git diff --check`, que avisa si quedó una marca de conflicto, y el verificador sin red. Con código 1, corrige lo que liste; por cada nombre de v1 indica su reemplazo.
5. Vuelve a renombrar los agentes si corresponde y haz el commit con `git add -A`.
6. Reinicia Claude Code, aprueba el servidor si lo pide y autoriza de nuevo con `/mcp` → `atlassian`. La autorización de v1 no sirve para v2.
7. Corre el verificador con `--live`. La migración termina con código 0.

Si tienes un plan de escritura aprobado con v1 y sin ejecutar, prepáralo de nuevo. El ejecutor rehúsa los nombres retirados y exige datos que ese plan no trae.

---

## Notas de diseño

- **Idioma:** fija `"language": "spanish"` en `~/.claude/settings.json` (tu config personal) para responder en español por defecto.
- **Sin emojis:** reforzado en las reglas y los output styles; los commits salen sin emojis ni atribución automática (`attribution` vacío en tu `settings.json` personal).
- **Anti-alucinación:** `rules/01-prevencion-alucinaciones.md` exige distinguir hecho de inferencia y citar fuentes.
- **Permisos en tres niveles:** lectura e inspección en `allow`; commit, push y escrituras en Atlassian en `ask`; lectura de secretos y borrado en Atlassian en `deny`. Las skills de terceros suman sus propias reglas en `ask` y `deny`. `deny` siempre gana. Otras acciones con efecto (instalar dependencias, borrar) no traen regla: agrégalas a `ask` según tu stack.
- **Reglas duras vs. guía:** lo que debe bloquearse de verdad va en `settings.json` (`permissions.deny`) o en hooks; `CLAUDE.md` y las reglas son contexto que orienta, no una capa de cumplimiento forzado.
- **El output style es opcional:** actívalo con `/config` → **Output style** (la selección se guarda en `.claude/settings.local.json`), o con la clave `outputStyle` en `settings.json`. Desde v2.1.269 también puedes usar `/output-style <estilo>`.

## Memoria y archivos autogenerados

- **CLAUDE.md se concatena, no se anula.** El `~/.claude/CLAUDE.md` (personal) y el `.claude/CLAUDE.md` (proyecto) se cargan juntos; el de proyecto aparece después. En conflicto directo **no hay un ganador determinista**: evita reglas contradictorias entre ambos.
- **Auto memory (la escribe Claude).** Notas por proyecto en `~/.claude/projects/<proyecto>/memory/MEMORY.md` (primeras 200 líneas / 25KB). Local de la máquina, **no se versiona**, activa por defecto; se desactiva con `autoMemoryEnabled: false` o `/memory`.
- **Memoria de subagente (opt-in).** Un subagente solo persiste conocimiento si añades `memory: project | user | local` a su frontmatter (genera `agent-memory/`, o `agent-memory-local/` con `local`). La base la deja documentada pero **desactivada**.
- **No fabricar autogenerados.** `projects/`, `agent-memory/`, `~/.claude.json`, `themes/`, `keybindings.json` los crea Claude Code; no son archivos autorables de esta base.

## Identidad personal (no en la base)

Tu identidad personal de Claude Code (quién eres, tu stack, preferencias que aplican a **todos** tus proyectos) va en `~/.claude/CLAUDE.md`, no en una base de proyecto que se commitea por repo. No la incluyas en repos de equipo.

---

## Referencias oficiales

- Directorio `.claude`: https://code.claude.com/docs/es/claude-directory
- Memoria y reglas (`CLAUDE.md`, `rules/`): https://code.claude.com/docs/es/memory
- Skills y comandos: https://code.claude.com/docs/es/skills
- Subagentes: https://code.claude.com/docs/es/sub-agents
- Settings: https://code.claude.com/docs/es/settings
- Permisos: https://code.claude.com/docs/es/permissions
- MCP en Claude Code: https://code.claude.com/docs/en/mcp
- Diferencias entre Atlassian MCP v1 y v2: https://github.com/atlassian/atlassian-mcp-server/blob/main/skills/README.md
- Output styles: https://code.claude.com/docs/en/output-styles
- spec-kit: https://github.com/github/spec-kit
