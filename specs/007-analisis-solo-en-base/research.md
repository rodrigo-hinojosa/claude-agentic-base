# Research: Análisis de seguridad solo en la base

**Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Fecha**: 2026-12-28

## 1. Cómo se investigó

Se leyó el script completo, sus pruebas, el README y los contratos de la feature 006. Después se armó un prototipo en un clon temporal, fuera del repositorio, y se probó en proyectos creados con las tres versiones publicadas que ya traen el catálogo. El prototipo no se versiona ni reemplaza a la implementación: sirvió para elegir entre alternativas con resultados y no con supuestos.

Entorno: macOS, Python 3.9.6, Git 2.50.1.

## 2. Hechos comprobados

| Hecho | Cómo se comprobó |
| --- | --- |
| La base agrega hoy 198.471 bytes: 1.111.304 en `a7313c4` contra 912.833 en `c30b88d` | `git archive` de `.claude .specify .mcp.json .worktreeinclude`, suma de sus archivos. La 006 suma además los 690 bytes de `.gitignore` en ambos lados, y la diferencia es la misma |
| Con el cambio agrega unos 129.300 bytes, 69.100 menos | La misma medición sobre el prototipo, que sumó 80 líneas al script |
| La ficha de una versión pesa 2,0 KB en promedio y 4,5 a lo más (`archify`) | Cada versión del catálogo, con su sangría |
| Consultar la base publicada tarda entre 2,2 y 2,4 segundos. Desde una carpeta, menos de 0,1 | Tres corridas de `refresh` y una con `--from` |
| La carpeta de pruebas no viaja a ningún proyecto, ni en las tres versiones publicadas | `git archive` de cada una: 0 archivos. Las dos fusiones del README ya la excluyen |
| Las dos fusiones del README llevan hoy 11 análisis. Con una exclusión más, 0 | `git diff --name-only` desde `c30b88d` y `e980fed` |
| El script, el catálogo y los análisis son idénticos en `ddf08c5`, `de3950b` y `a7313c4` | Identificador de sus objetos en Git |
| El script descarga siempre sin credenciales | Función `git` del script y contrato de la 006, `cli.md` §6 |
| Una skill excluida no puede tener versiones en el catálogo | Función `check_skill` |
| El script anterior funciona contra la base nueva | Copia de `a7313c4`: `validate`, `refresh` y `list`, conformes |
| De las 149 pruebas actuales, 148 pasan si la preparación común marca la carpeta como base | Suite completa sobre el prototipo |

## 3. Decisiones

### D1. La base se reconoce por su carpeta de pruebas

**Decisión**: una copia es la base si tiene pruebas, `test_*.py`, en `.claude/third-party-skills/tests/`. Si no, es un proyecto. No basta la carpeta: Git la deja si dentro quedó algo que ignora, como `__pycache__` (ajuste de T032). Si la carpeta existe y no se puede leer, el comando se detiene con código 2: tomar la base por un proyecto llevaría a borrar sus análisis (ajuste de la segunda revisión).

**Por qué**: las pruebas solo sirven para mantener la base, y ya quedan fuera de todas las formas de copiarla: `git archive`, por `.gitattributes`, y las dos fusiones del README. Las copias que existen tampoco la tienen. No hace falta un archivo nuevo ni otra exclusión que recordar. No depende de los análisis, así que borrar uno o todos sigue siendo un error (FR-010).

**Límite**: si alguien borra las pruebas en la base, esa copia pasa a tratarse como proyecto. Lo hace visible `validate`, que siempre dice cuál de las dos reglas aplicó. Al revés, quien puede escribir en un proyecto puede hacerlo pasar por la base y falsificar una ficha con su análisis. Es el mismo riesgo que cambiar la dirección de la base o el propio script: la comparación protege de un catálogo alterado, no de quien controla el proyecto.

**Alternativas descartadas**:

| Alternativa | Motivo |
| --- | --- |
| Un archivo marcador nuevo | Hay que excluirlo de cada ruta de copia. Quien siga un README anterior lo llevaría a su proyecto |
| Un campo en `catalog.json` | El catálogo viaja igual a todos los proyectos |
| Comparar el remoto de Git con la dirección de la base | Falla en una bifurcación, en un clon sin remoto y en una copia sin Git |
| Que exista `reviews/` | Es lo que FR-010 prohíbe |

### D2. Los análisis se excluyen de la copia igual que las pruebas

**Decisión**: una línea más en `.gitattributes`, con `export-ignore`, y `':(exclude).claude/third-party-skills/reviews'` en las dos fusiones del README.

**Por qué**: es el mecanismo que la 006 ya usa para las pruebas. `git diff` no respeta `export-ignore`, así que las fusiones necesitan su propia exclusión. Los archivos no se mueven: el script anterior los busca en la misma ruta (FR-023).

**Alternativa descartada**: mover los análisis fuera de `.claude/`. Rompería a los proyectos con el script anterior y los enlaces de la evidencia de la 006.

### D3. En un proyecto, un análisis ausente no es un incumplimiento

**Decisión**: las reglas de `validate` no cambian. Solo la ausencia de un análisis deja de contar fuera de la base. Uno presente se comprueba completo.

**Por qué**: todos los comandos validan el catálogo antes de actuar, así que con un solo cambio funcionan todos sin análisis y sin red (FR-011). La forma de la ficha, sus rutas y sus versiones se siguen exigiendo en ambos casos.

### D4. Al instalar, el catálogo completo se compara con el de la base

**Decisión**: antes de mostrar el plan, el script descarga una vez la carpeta del catálogo de la base, la valida igual que `refresh` y compara cada versión del proyecto. La versión tiene que estar en el catálogo de la base, y su análisis tiene que calzar en skill, commit, huella y hallazgos graves aceptados.

**Por qué**: es la misma protección de hoy con otro origen. Mirar también el catálogo, y no solo el archivo del análisis, cierra un caso: un análisis que quedó en la carpeta sin aprobarse no respalda ninguna versión.

**Alcance de la comparación**: una diferencia legítima, como que la base tenga versiones más nuevas, no cuenta. Los demás datos de la ficha tampoco se comparan, porque hoy no se detectan y la base puede corregirlos. Una skill que el proyecto tiene como excluida no se compara: no tiene versiones y no se puede instalar.

**Alternativa descartada**: descargar solo los análisis citados. Ahorra poco, porque toda la carpeta tarda 2,3 segundos, y no permite saber qué retiró la base.

### D5. Los retiros se leen del catálogo de la base

**Decisión**: si la base retiró la versión que se va a instalar, o excluyó la skill, esa no se instala y las demás siguen. Los hallazgos graves se comprueban con el estado que la versión tiene en la base, no en el proyecto.

**Por qué lo segundo**: un retiro suele venir con un hallazgo grave nuevo que nadie aceptó. Con el estado del proyecto, eso parecería una ficha alterada y frenaría todo, contra lo que pide la spec.

### D6. Cuándo se consulta la base

| Comando | Se consulta |
| --- | --- |
| `install` | Si hay que descargar al menos una skill. No, si todo está instalado o si solo cambia la selección |
| `update` | Si al menos una cambia de versión, aunque no esté instalada en esa máquina |
| `refresh` | Siempre, como hoy |
| `list`, `show`, `verify`, `remove`, `validate` | Nunca |

**Por qué `update` difiere**: cambia la versión que instalará el resto del equipo. Es mejor detenerse ahí que en la máquina de otra persona.

En la base, `install` y `update` usan sus propios análisis, que ya se validaron. Si se indica `--from`, se compara también con esa copia.

### D7. `--from` en `install` y `update`

**Decisión**: la misma opción de `refresh`, con las mismas formas: una carpeta o una dirección de GitHub. No se guarda.

**Por qué**: resuelve la base privada, la que aún no se publica y la caída de GitHub, sin credenciales. Toda llamada con `--yes` ya pide confirmación en Claude Code, y sin `--yes` el script exige una terminal. Por eso un agente no puede cambiar de base sin que la persona lo vea.

### D8. `refresh` en un proyecto borra los análisis y no guarda ninguno

**Decisión**: comprueba el catálogo recibido contra los análisis de la base, como hoy. Después propone borrar los que cita el catálogo del proyecto o el de la base, y señala los que difieren. Lo hace aunque el catálogo no tenga cambios. En la base conserva su comportamiento, salvo que ya no borra análisis (FR-019).

**Por qué**: reutiliza el plan, la confirmación y la forma de deshacer que ya existen. Un archivo ajeno en esa carpeta no está citado, así que nunca entra al plan.

### D9. El enlace se arma con la dirección del catálogo

**Decisión**: `<repositorio>/blob/<rama>/.claude/third-party-skills/<análisis>`, con los datos de `source`. Se muestra para cada versión y para las excluidas.

**Por qué**: el nombre del archivo lleva el commit de la skill y ninguna versión se borra, así que el enlace a la rama siempre abre el análisis correcto. En la base, el de una versión todavía sin publicar no abre hasta integrarla.

### D10. El script nuevo llega con una fusión desde `ddf08c5`

**Decisión**: un bloque en el README que aplica solo la diferencia del script entre `ddf08c5` y la base actual, con `git apply --3way`. Después, `refresh`.

**Por qué**: sirve para las tres versiones publicadas, porque su script es idéntico. Se probó también con un script adaptado, que conservó su cambio, y repetido, que no hizo nada. Traer además los otros textos de la base causaría conflictos donde cada proyecto los adaptó, y esta feature no los necesita.

**Alternativa descartada**: `git checkout` del archivo. Es más corto, pero pisa cualquier adaptación.

### D11. El peso se mide sobre el árbol de trabajo

**Decisión**: la prueba arma un índice temporal, con sus objetos en una carpeta temporal, y mide lo que entregaría `git archive`. La línea base es una constante, 912.833 bytes, con su commit y su método al lado.

**Por qué**: medir `HEAD` daría por bueno un cambio sin commit. Con el índice temporal ve también archivos nuevos y no escribe en el repositorio. Tarda 0,1 segundos. `c30b88d` no puede cambiar, así que la constante no caduca y la prueba funciona en un clon sin historial completo.

### D12. Las pruebas actuales corren como base, y se agrega un grupo como proyecto

**Decisión**: la preparación común crea la carpeta `tests` y las pruebas existentes quedan sin tocar. Las nuevas usan un proyecto sin análisis y una base aparte. Las que miran la copia y el peso van en otro archivo, porque trabajan sobre el repositorio real.

**Por qué**: cumple SC-010 con el menor cambio. Cambia una sola prueba, `test_warns_about_what_would_be_lost`, porque comprueba que `refresh` borre análisis en la base, y FR-019 lo prohíbe.

## 4. Reglas de la feature 006 que se reemplazan

Los artefactos de la 006 no se tocan (FR-028). Desde esta feature rige lo de la derecha:

| Dónde está en la 006 | Qué decía | Qué rige ahora |
| --- | --- | --- |
| `spec.md`, casos borde | Un proyecto se entera de un retiro al traer el catálogo y verificar, no antes | También al instalar o actualizar (D5) |
| `contracts/cli.md` §1 | `show` muestra la ruta del análisis | Muestra su enlace (D9) |
| `contracts/cli.md` §3 | `--from` solo en `refresh` | También en `install` y `update` (D7) |
| `contracts/cli.md` §5, `refresh` | Reemplaza el catálogo y los análisis, y borra los que ya no se citan | En un proyecto borra los análisis y no guarda ninguno. En la base no borra (D8) |
| `contracts/cli.md` §6 | Consulta la base solo en `refresh` | También en `install` y `update` (D6) |
| `contracts/catalog.md` §2, regla 6 | El análisis de cada versión existe | Se exige en la base (D3) |
| `data-model.md`, artefactos | Los análisis viajan a los proyectos | Quedan solo en la base (D2) |

## 5. Mapa de cambios

| Archivo | Cambio | Historia |
| --- | --- | --- |
| `.gitattributes` | Excluir `reviews` de la copia | 1 |
| `.claude/scripts/third-party-skills.py` | Reconocer la base, tolerar la ausencia, enlace, comparación, `--from` y borrado al traer el catálogo | 1 a 4 |
| `.claude/third-party-skills/tests/test_third_party_skills.py` | Marca en la preparación, una prueba ajustada y el grupo de proyecto | 1 a 4 |
| `.claude/third-party-skills/tests/test_copy.py` | Nuevo: rutas de copia y peso | 1 y 5 |
| `README.md` | Exclusión en las dos fusiones, bloque del script nuevo, dónde están los análisis, `--from` y retiros | 1 a 4 |

No cambian el catálogo, los análisis, `settings.json` ni las reglas.

## 6. Vacíos y riesgos

| Punto | Tratamiento |
| --- | --- |
| **Un catálogo inválido publicado en la base frena toda instalación en los proyectos** | Es nuevo: hoy solo frena a `refresh`. `main` exige pull request, pero no hay integración continua que corra las pruebas. Mientras tanto se puede instalar con `--from` y un clon anterior |
| **Subir el formato del catálogo (`schema`) frena a los scripts anteriores** | Igual que el punto anterior. Un cambio de formato futuro tiene que decidir cómo convive |
| El tiempo de consulta depende de la conexión | Medido en una sola red. Se vuelve a medir al cierre |
| Linux sin probar | Igual que en la 006. El README ya lo dice |
| Una base privada | Se prueba con una dirección que no existe, porque GitHub responde igual en ambos casos. No se prueba con un repositorio privado real |
