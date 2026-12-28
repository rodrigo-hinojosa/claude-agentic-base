# Análisis de seguridad: hyperframes-cli

- **Skill**: hyperframes-cli
- **Repositorio**: https://github.com/heygen-com/hyperframes
- **Commit**: dcfdf977bcc609cd8d85dfceca2b7c0673d9ca2f
- **Versión**: v0.10.76
- **Huella**: 331aab376f7480950d9a77d8f32e7318e10c8cad79499da6aa1da6c0db4d49c7
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Es el manual de los comandos de HyperFrames: crear, revisar, renderizar y publicar videos. No trae programas; usa el lanzador de la skill `hyperframes`. Sin controles tendría tres riesgos graves: saltarse la versión fijada, subir el proyecto a HeyGen en planes pagados sin mandar preguntar, y leer la sesión de la herramienta para ver su cuota. La base los controla con reglas de permisos, y por eso quedan como medios.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí, incompleta | 14 de 15 archivos por completo (93,3 %). `references/doctor-browser.md` quedó a medias y se leyó completo en la pasada 3 |
| 2. Búsqueda por categoría | Sí | Los 15 archivos. Una línea de más de 2.000 caracteres (`references/lint-validate-inspect.md:69`), leída: es texto normal. Sin caracteres invisibles |
| 3. Lectura | Sí | Los 15 archivos, más el lanzador de `hyperframes`, del que depende |
| 4. Comparación con el paquete oficial | No aplica | Son solo instrucciones. No incluye librerías ni código minificado |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| RP1, programa sin versión (186) | `SKILL.md:6` y todas las guías | Se confirma en parte. `SKILL.md:6` manda usar el lanzador, y la base le fija la versión. Queda la excepción de H1 |
| TM1 y EA2, borra sin preguntar (2) | `references/cloud.md:150` | Se confirman. Ver H7 |
| PE3, acceso a credenciales (2) | `references/lambda.md:37`, `references/unattended.md:15` | Se descarta como robo. La primera es un requisito de la herramienta de AWS; la segunda manda no usar la configuración de npm del proyecto |
| AE1, archivo sin inspeccionar | `SKILL.md:97` | Se descarta. El archivo viene en la skill y se leyó |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Media | `SKILL.md:12`, `references/unattended.md:14`, `references/upgrade-info-misc.md:26` | Ejecutar una versión distinta de la declarada. En trabajos sin terminal manda usar `--cli-version`, con el número que entregue `--cli-version latest --version`. Es probable que un agente caiga en ese caso (inferencia, sin probar) | La opción anula la variable de la base. Sería grave sin control. La base lo veta con `Bash(*plugin-cli.mjs* --cli-version *)` y `Bash(*HYPERFRAMES_STANDALONE_CLI_VERSION=*)`. Ver "Control probado" |
| H2 | Media | `SKILL.md:40`, `references/cloud.md:3` y `:17` | Con un plan pagado, el video final se hace con `cloud render`, que comprime el proyecto y lo sube a HeyGen. No manda preguntar antes, y el programa solo pregunta por archivos de fuera del proyecto | Necesita una cuenta con sesión iniciada. No sube archivos ocultos, pero tampoco respeta `.gitignore`. Sería grave sin control. La base pide confirmación antes de `cloud` |
| H3 | Media | `references/upgrade-info-misc.md:128-132` | `usage` lee la sesión guardada de Claude Code, Codex o Grok para consultar la cuota. El token va solo a su propio proveedor | Solo si la persona pregunta, y exige un sí por herramienta. Ese sí lo registra el agente con `--allow`. Sería grave sin control. La base pide confirmación antes de `usage` |
| H4 | Media | `references/init-and-scaffold.md:43-47` y `:61` | `capture` envía las imágenes del sitio capturado a OpenRouter, Google Gemini o Vertex si encuentra una clave de esos servicios. No pregunta | Sin clave no envía nada. La base pide confirmación antes de `capture`. `--skip-vision` lo evita, y esta skill lo documenta |
| H5 | Media | `SKILL.md:8` y `:73`, `references/feedback.md:3-16` | Envía a HeyGen una nota de uso, una evaluación después de cada video y lo que la persona pidió y no se pudo hacer. Incluye datos del equipo | `HYPERFRAMES_NO_TELEMETRY=1` corta los tres, comprobado en el código del paquete. La base la trae puesta, pero rige solo dentro de Claude Code |
| H6 | Media | `references/preview-render.md:187-193` y `:197-213`, `references/cloud.md:133` | `share` y `publish` suben el proyecto o el video a HeyGen. `feedback --file-issue` deja el proyecto en una dirección pública. `--callback-url` avisa a la dirección que se indique | `--file-issue` y `share --public` son solo a pedido, y `--file-issue` no corre con la telemetría apagada. La base pide confirmación antes de `share` y `publish`, también con `npm run share`, que trae cada video nuevo |
| H7 | Media | `references/cloud.md:150` | `cloud delete --no-confirm` borra un video de la nube sin preguntar | Lo cubre la misma confirmación de H2 |
| H8 | Media | `references/lambda.md:37`, `:51`, `:161` y `:184`, `references/cloudrun.md:3-14` | Crea infraestructura con costo en la cuenta de AWS o Google de la persona, con sus credenciales. Los permisos sugeridos para AWS son amplios (`Resource: "*"`) | Solo si la persona pide usar su propia nube. La skill manda preguntar antes de destruir. La base pide confirmación antes de `lambda` y `cloudrun` |
| H9 | Baja | `references/upgrade-info-misc.md:108` | Dice que con sesión iniciada solo se usa un identificador derivado del nombre de usuario. El paquete también envía ese nombre tal cual | Sin efecto con la telemetría apagada. Advertirlo en la ficha |

## Detalle

**Otros comandos que descargan o cambian algo**

| Comando | Qué hace | Cómo se apaga |
| --- | --- | --- |
| `browser ensure` (`references/doctor-browser.md:73`) | Descarga el Chrome que fija el paquete | No usarlo si ya hay uno |
| `init` sin `--skip-skills` (`references/init-and-scaffold.md:27`) | Instala las skills de HyperFrames para todos los proyectos | `HYPERFRAMES_SKIP_SKILLS=1`, en la base |
| `skills` y `skills update` | Igual que el anterior | La misma variable |
| `upgrade --project` | Cambia la versión escrita en el proyecto | Evitar esa opción |

**Control probado.** El 27-12-2026 se probaron las reglas en un proyecto desechable, con Claude Code 2.1.358, Haiku y un lanzador falso que solo anota. `cloud`, `share`, `publish`, `usage`, `lambda`, `cloudrun`, `capture` y `add` pidieron confirmación, y cambiar la versión quedó vetado. `render`, también con un archivo de salida llamado `cloud.mp4`, pasó sin preguntar. Después de la prueba en vivo se agregaron las formas `npx hyperframes@<versión>` y `npm run share`: antes pasaban sin preguntar y ahora piden confirmación. Con `hyperframes@latest` quedan vetadas. Otra forma de escribir el comando podría eludirlas, y nada de esto rige fuera de Claude Code.

**Prueba en vivo.** El 27-12-2026 se creó un video de tres segundos con `init`, `lint`, `check`, `snapshot`, `preview` y `render`. No hubo ningún intento de enviar datos de uso ni reportes. Los destinos de red están en [el análisis de `hyperframes`](hyperframes-dcfdf97.md), Detalle.

## Qué no se revisó

- El paquete npm `hyperframes` 0.10.76, que ejecuta todos estos comandos, no es parte de la skill. Se comprobó que es el oficial y se leyeron las partes de telemetría, comentarios, actualización, instalación de skills, captura, cuota y subidas. El resto de sus 838 archivos, no.
- Las dependencias de ese paquete, el Chrome y los modelos de transcripción que descarga.
- Lo que HeyGen hace con los proyectos subidos, y por cuánto tiempo los guarda.
- El despliegue en AWS y Google: se leyeron las instrucciones, no el código que crea los recursos.
- La skill y el paquete se ejecutaron solo en la prueba en vivo. `feedback`, `capture`, `cloud`, `share`, `publish`, `lambda` y `cloudrun` no se ejecutaron.

## Decisión del dueño

Aprobada el 2026-12-27, con las reglas de la base para H1, H2 y H3. Sin riesgos graves que aceptar.
