# Research: Catálogo de skills de terceros

**Fecha**: 2026-12-27 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

## 1. Conclusión

El catálogo es viable con lo que ya usa la base: Python 3, Git y la configuración de Claude Code. No hace falta ninguna dependencia nueva para quien adopta la base.

Cuatro hallazgos ordenan el diseño:

1. **El límite por comando es un bloqueo real.** Claude Code rechaza la skill aunque el agente intente usarla por su nombre, también desde un subagente (P2, P3 y P8).
2. **HyperFrames admite fijar su versión y apagar sus envíos con variables de entorno.** La base puede hacerlo desde `settings.json`, sin tocar la skill (§3).
3. **Se puede descargar solo la carpeta de una skill, en su commit exacto.** Toma entre 2 y 15 segundos por repositorio, sin bajar el resto (§2.2).
4. **El riesgo que queda está en lo que las skills proponen después.** `archify` y HyperFrames ofrecen actualizarse por su cuenta, fuera del catálogo. Ambas se pueden silenciar (D8).

## 2. Evidencia medida

### 2.1 Bloqueos de Claude Code

Corridas del 27-12-2026 con Claude Code 2.1.358 en modo no interactivo, modelo Haiku y una skill sintética llamada `probe-visual`. Cada prueba se corrió una vez.

| Id | Pregunta | Resultado |
| --- | --- | --- |
| P1 | Sin límite, ¿se activa sola ante un pedido relacionado? | Sí |
| P2 | Con `user-invocable-only`, ¿se activa sola? | No. El agente responde sin usarla |
| P3 | ¿Y si el pedido la nombra y el agente intenta usarla? | Rechazada: `Skill probe-visual is disabled for model invocation in skillOverrides settings` |
| P4 | ¿Funciona al escribir `/probe-visual`? | Sí |
| P5 | ¿`env` de `settings.json` llega a los comandos? ¿Y `settings.local.json` lo cambia? | Sí a ambas |
| P6 | ¿`deny` frena `npx hyperframes` y `npx --yes hyperframes` sin versión? | Sí. Las dos formas con `@0.10.75` pasan |
| P7 | ¿`ask` detiene `… install archify --yes` aunque Bash esté autorizado? | Sí. `verify` corre sin preguntar |
| P8 | ¿El límite alcanza a un subagente? | Sí, con el mismo error que P3 |

En P2 a P8 la configuración también nombraba una skill inexistente. No hubo avisos ni errores, así que la base puede traer los límites aunque nada esté instalado.

### 2.2 Descarga por commit

Medido el 27-12-2026 con Git 2.53.0: clon parcial, commit exacto y solo los archivos de la carpeta pedida. El contenido se leyó de los objetos de Git, sin `checkout`.

| Repositorio | Skills | Archivos | Contenido | Tiempo |
| --- | --- | --- | --- | --- |
| `obra/superpowers` | 3 | 10 | 50 KB | 2 s |
| `anthropics/skills` | 2 | 24 | 230 KB | 2 s |
| `heygen-com/hyperframes` | 4 | 256 | 3,5 MB | 4 s |
| `tt-a1i/archify` | 1 | 789 | 26,3 MB | 10 s |
| `wheresryan22/anatomy` | 1 | 173 | 26,4 MB | 15 s |

Los cinco se bajaron en paralelo. Ninguna de las once carpetas tiene enlaces simbólicos, submódulos ni nombres que choquen al ignorar mayúsculas.

### 2.3 Huella

Un prototipo calculó la huella de las once skills en menos de 0,2 segundos cada una. La lista de huellas por archivo suma 131 KB, de los que 85 KB son de `archify`. Por eso el catálogo guarda una sola huella por versión, y la lista queda fuera de git (D4).

### 2.4 Duplicados y copia de la base

- `claude plugin list --json` responde en 0,7 segundos con identificador, alcance, estado y carpeta de cada plugin. En la prueba detectó las cuatro skills repetidas que se esperaban.
- Las skills sincronizadas desde claude.ai no aparecen como skills en esa lista. Están en `skills/synced/` de la configuración personal.
- `git archive HEAD` sobre la base copia 123 archivos y deja fuera lo local: `settings.local.json`, `feature.json` y cualquier skill instalada.
- Un `.gitignore` dentro de `.claude/skills/` excluye solo las skills que nombra. Una skill propia del proyecto en la carpeta vecina se sigue versionando.

## 3. Qué hace cada skill por su cuenta

Leído en los archivos originales, sin ejecutarlos. Son insumos para el análisis de seguridad, no su resultado.

| Skill | Comportamiento | Cómo se controla |
| --- | --- | --- |
| Las cuatro de HyperFrames | Usan un lanzador que ejecuta `hyperframes@>=0.10.33`, es decir, la versión más nueva | `HYPERFRAMES_STANDALONE_CLI_VERSION` fija una exacta (`plugin-cli.mjs`) |
| Las cuatro de HyperFrames | Envían una nota de uso al partir, datos de uso y un reporte después de cada video | `HYPERFRAMES_NO_TELEMETRY=1`. El código de `feedback` y de los eventos lo respeta |
| `hyperframes-cli` | `init` instala otras skills de HyperFrames si faltan | `HYPERFRAMES_SKIP_SKILLS=1`. Según su documentación, así "an install pinned to one commit stays pinned" |
| `hyperframes-cli` | Avisa de versiones nuevas | `HYPERFRAMES_NO_UPDATE_CHECK=1` |
| `media-use` | Sugiere instalar paquetes opcionales con `pip` o `uv` sin versión, y puede usar una cuenta de HeyGen. Corregido el 27-12-2026: su motor de audio también instala paquetes por su cuenta (`reviews/media-use-dcfdf97.md`, H1) | Instrucción: solo paquetes y versiones de la ficha. No alcanza para lo que el motor instala solo |
| `archify` | Consulta si hay versión nueva y agrega a la página un botón para actualizarse | `ARCHIFY_UPDATE_CHECK_DISABLED=1` |
| `archify` | Si se le pide cambiar de modo, escribe en el archivo de reglas personales | Instrucción. Requiere la aceptación del dueño (FR-010) |

**Corrección a lo informado en la fase anterior.** Dije que las skills de HyperFrames llaman a `npx hyperframes` sin fijar versión. Ese es el texto que usan, pero su regla interna manda reemplazarlo por el lanzador. El efecto por defecto es el mismo, porque el lanzador toma la versión más nueva. La diferencia importa: el lanzador sí acepta una versión fija.

## 4. Decisiones

### D1. Las skills se instalan como skills del proyecto, no como plugins

- **Decisión**: cada skill queda en `.claude/skills/<nombre>/`, con su nombre original.
- **Por qué**: el límite por comando no alcanza a los plugins ([documentación](https://code.claude.com/docs/en/skills)). Además, permite elegir una skill suelta: el plugin de superpowers trae el conjunto completo, incluido su flujo de planes.
- **Alternativas**: un marketplace propio, que la spec deja fuera de alcance. Copiar todo en la base, que suma 57 MB. Submódulos de Git, que traen cada repositorio completo y no separan carpetas.

### D2. Un solo script, con Python estándar y Git

- **Decisión**: `.claude/scripts/third-party-skills.py`, compatible con Python 3.9, sin dependencias. La interfaz está en [contracts/cli.md](contracts/cli.md).
- **Por qué**: es el mismo criterio de `check-atlassian-tools.py`, y Python 3 ya es requisito de la base.
- **Alternativas**: Bash, frágil para JSON y para volver atrás ante una falla. `npx skills`, que instala desde el directorio que la spec prohíbe.

### D3. Descarga con Git, leyendo objetos

- **Decisión**: clon parcial del commit exacto. El script lee los archivos de los objetos de Git y los escribe él mismo. Ignora la configuración global de Git de la persona.
- **Por qué**: Git comprueba el contenido contra el commit al recibirlo. Evitar `checkout` impide que filtros, ganchos o finales de línea alteren los archivos.
- **Rechazos**: rutas absolutas o con `..`, carpetas `.git`, enlaces simbólicos, submódulos y nombres que choquen sin distinguir mayúsculas.
- **Costo**: un proxy definido solo en la configuración global de Git no se usa. Las variables `HTTPS_PROXY` sí.
- **Alternativas**: descargar el repositorio comprimido, que en `archify` son unos 157 MB para usar 26. Bajar archivo por archivo con la API de GitHub, limitada sin autenticación.

### D4. Huella SHA-256 sobre un manifiesto

- **Decisión**: el manifiesto lista cada archivo con su SHA-256, su permiso y su ruta. La huella es el SHA-256 del manifiesto. El catálogo guarda la huella; el manifiesto se genera al instalar y no va a git.
- **Por qué**: detecta cambios, altas, bajas y permisos con 64 caracteres por versión. El manifiesto local permite nombrar el archivo alterado, y también se comprueba: si su huella no calza con el catálogo, no se confía en él.
- **Excepción**: `.DS_Store` se ignora. `__pycache__` cuenta como cambio, porque Python ejecuta lo que hay ahí. El mensaje lo explica.

### D5. El catálogo conserva las versiones aprobadas

- **Decisión**: cada ficha guarda su versión vigente y las anteriores. La selección del proyecto solo dice nombre y commit.
- **Por qué**: un clon nuevo debe reproducir la versión elegida aunque el catálogo haya avanzado. Si la selección llevara la dirección de descarga, alguien podría apuntarla a contenido no revisado. Así, un commit que no esté en el catálogo no se instala.
- **Regla**: el catálogo nunca borra una versión, solo la retira. Esto también permite detectar cambios hechos a mano en una copia.

### D6. Qué cuenta como última versión

- **Decisión**: el último release publicado. Si el repositorio no publica releases, el último commit de su rama principal.
- **Por qué**: un release es una versión que su autor dio por terminada, y tiene un nombre que se puede mostrar.
- **Efecto**: `anatomy` pasa de `1482e84` a `v1.1.0` (`be2fa9b`). `anthropics/skills` no publica releases y sigue por commit. HyperFrames publicó v0.10.76 el 27-12-2026, un día después de la medición de la spec.

### D7. Exclusión de git y selección

- **Decisión**: el script mantiene un bloque marcado en `.claude/skills/.gitignore`, con una línea por skill instalada. La selección vive en `.claude/third-party-skills/selection.json`. Ambos se versionan en el proyecto y ninguno existe en la base.
- **Por qué**: listar los once nombres en el `.gitignore` general ocultaría una skill propia que se llame igual.

### D8. Los límites van en `settings.json` de la base

- **Decisión**: la base trae desde el inicio los límites por comando, las variables que fijan versión y apagan envíos, y los vetos a `npx` sin versión. El detalle está en [contracts/settings-and-coexistence.md](contracts/settings-and-coexistence.md).
- **Por qué**: son inocuos si nada está instalado, y no dependen de que alguien los agregue. El script no edita la configuración: si falta algo, se niega a instalar y muestra qué agregar.
- **Límite**: las variables rigen dentro de Claude Code. Quien ejecute `npx hyperframes` en su propia terminal queda fuera. El README lo dice.
- **También se veta `npx skills`**, que instala desde skills.sh.

### D9. La versión de HyperFrames aparece en dos lugares

- **Decisión**: la ficha es la autoridad y `settings.json` lleva una copia declarada. `verify` falla si difieren.
- **Por qué**: Claude Code lee la variable de su configuración, no del catálogo. Es una réplica inevitable, y queda controlada por una comprobación.

### D10. Una regla nueva y breve para la convivencia

- **Decisión**: `.claude/rules/10-skills-de-terceros.md` reúne la prioridad de spec-kit, el criterio visual, la lista por comando y qué sostiene cada límite. Las reglas 05 y 06, el README y `visual-docs` la citan.
- **Por qué**: las reglas se cargan en cada sesión. El criterio tiene que estar a la vista aunque la skill esté oculta para el agente.
- **Costo**: unos 4 KB de contexto por sesión, sobre los 37 KB actuales de reglas.

### D11. Duplicados

- **Decisión**: se revisan cuatro lugares: skills personales, skills sincronizadas desde claude.ai, plugins activos y la carpeta del proyecto. Los plugins se consultan con `claude plugin list --json`.
- **Por qué**: es la interfaz oficial, y evita leer archivos internos que pueden cambiar.
- **Si no se puede consultar**, el resultado dice "no comprobado". El script informa qué carpeta de configuración revisó, porque con varios perfiles depende de `CLAUDE_CONFIG_DIR`.

### D12. Instalación todo o nada

- **Decisión**: se descarga y comprueba en una carpeta de trabajo fuera de `.claude/skills/`. Recién entonces se mueve de una vez. Al actualizar, la versión anterior se aparta y se repone si algo falla. La selección se escribe al final.
- **Por qué**: Claude Code detecta skills nuevas durante la sesión, así que no puede haber una a medias en su carpeta.

### D13. Confirmaciones

- **Decisión**: en una terminal, el script pregunta. Sin terminal, muestra lo que haría y termina con código 3, sin cambios. Para aplicarlo hay que repetir con `--yes`, y Claude Code pide confirmar esa llamada (P7).
- **Por qué**: "nada se instala sin un pedido explícito" queda sostenido por el sistema, no solo por una instrucción.

### D14. Traer el catálogo nuevo

- **Decisión**: `refresh` lee la rama `main` del repositorio público de la base, o una copia local indicada con `--from`. Muestra altas, cambios y retiros, y reemplaza solo el catálogo y sus análisis.
- **Confianza**: la garantía es el control del dueño sobre `main`, que exige pull request. No hay firma. El README lo declara.
- **Principio V**: la dirección de la base no identifica a un proyecto ni a un cliente. Es el origen de la plantilla.

### D15. Análisis de seguridad en cuatro pasadas

1. **SkillSpector 2.14.0**, estático y sin modelo, dentro de un contenedor sin red y con el contenido en solo lectura.
2. **Búsqueda dirigida** por cada categoría de FR-007, con los patrones registrados.
3. **Lectura** de todas las instrucciones y de todo el código que ellas mandan ejecutar.
4. **Comparación con el paquete oficial** del código de terceros incluido, como `three.min.js`, que no se puede leer.

- **Por qué un contenedor**: SkillSpector declara 40 dependencias. Así ni la herramienta ni el contenido analizado tocan el equipo. Docker está disponible donde se hará el análisis.
- **Aprobación**: construir esa imagen descarga software de terceros. Es la primera pregunta de la historia 1. Si el dueño la rechaza, la pasada 1 se omite y cada análisis lo declara.
- **Alternativas**: usar SkillSpector con modelo, que envía el contenido a un proveedor y no aporta sobre la pasada 3. Confiar solo en la herramienta, que por diseño busca patrones conocidos.

El formato y los criterios de gravedad están en [contracts/security-review.md](contracts/security-review.md).

### D16. Copia de la base con `git archive`

- **Decisión**: el README reemplaza `cp -R` por `git archive HEAD`, y borra la selección si llegara a venir.
- **Por qué**: copia solo lo versionado. Deja fuera las skills que el dueño tenga instaladas y también el `settings.local.json` que hoy se borra a mano.

### D17. Pruebas

- **Sin red**: `unittest` con repositorios de Git locales, un `claude` simulado y una configuración personal temporal. Cubre instalación, fallas, verificación, duplicados y `refresh`.
- **En vivo**: descarga real de las once, pedidos en lenguaje natural con Haiku y un video corto con HyperFrames. Esta última ejecuta código de terceros en el equipo y requiere aprobación.

## 5. Mapa de cambios

| Archivo | Cambio | Historia |
| --- | --- | --- |
| `.claude/scripts/third-party-skills.py` | Nuevo | Base, 1, 2 y 3 |
| `.claude/third-party-skills/catalog.json` | Nuevo | 1 |
| `.claude/third-party-skills/reviews/*.md` | Nuevo, uno por versión aprobada o excluida | 1 |
| `.claude/third-party-skills/.gitignore` | Nuevo: estado local | Base |
| `.claude/third-party-skills/tests/` | Nuevo | Base, 2 y 3 |
| `.claude/settings.json` | Límites, variables, vetos y confirmación | Base |
| `.claude/rules/10-skills-de-terceros.md` | Nuevo | 4 |
| `.claude/rules/05-…` y `06-…` | Puntero y categoría de nomenclatura | 4 |
| `.claude/skills/visual-docs/SKILL.md` | Puntero al criterio visual | 4 |
| `README.md` | Sección nueva, copia con `git archive`, tablas | 5 |

## 6. Vacíos y qué se hará con ellos

| Vacío | Tratamiento |
| --- | --- |
| Cómo respeta el programa `HYPERFRAMES_SKIP_SKILLS` y `HYPERFRAMES_NO_UPDATE_CHECK` | Resuelto el 27-12-2026: se leyó en el paquete 0.10.76 (`reviews/hyperframes-dcfdf97.md`, Detalle) y se comprobó en vivo ([evidence.md](evidence.md), Historia 4) |
| Versión mínima de Git: `Sin información registrada` | Probado con 2.53.0. El script informa el error de Git si falta una opción |
| Costo del análisis de `archify`, con 789 archivos | Medido: unos 34 minutos de herramientas y revisión, y 277.000 tokens. Detalle en [evidence.md](evidence.md). El dueño la aprobó |
| Otras skills de HyperFrames que las cuatro citan, como `/slideshow` | La ficha las lista como no incluidas |
| Linux | El diseño no usa nada propio de macOS, pero no se probó. Se declara en el README |

## 7. Fuentes

Consultadas entre el 26 y el 27-12-2026.

- [Skills en Claude Code](https://code.claude.com/docs/en/skills): precedencia, `skillOverrides`, plugins y skills sincronizadas.
- Repositorios originales: [archify](https://github.com/tt-a1i/archify), [anatomy](https://github.com/wheresryan22/anatomy), [hyperframes](https://github.com/heygen-com/hyperframes), [superpowers](https://github.com/obra/superpowers) y [skills de Anthropic](https://github.com/anthropics/skills), en los commits de la spec.
- [SkillSpector](https://github.com/NVIDIA/SkillSpector) y su [paquete](https://pypi.org/project/skillspector/).
- [Informe de JFrog sobre skills.sh](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/).
