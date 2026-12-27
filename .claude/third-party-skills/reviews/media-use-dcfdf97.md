# Análisis de seguridad: media-use

- **Skill**: media-use
- **Repositorio**: https://github.com/heygen-com/hyperframes
- **Commit**: dcfdf977bcc609cd8d85dfceca2b7c0673d9ca2f
- **Versión**: v0.10.76
- **Huella**: 92d2259a7529dbfa887a0a6c68200ab2fa5d1386019154350674550b8fee5586
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar con riesgo aceptado

## Resumen

Consigue o crea música, voz, efectos, imágenes y transcripciones para videos de HyperFrames. Deja tres riesgos graves: instala paquetes de Python por su cuenta y sin versión fija, lee claves guardadas en archivos `.env` del proyecto y de sus carpetas superiores, y recurre a servicios externos o pagados sin preguntar. No se encontró código malicioso. Se propone aprobarla solo si el dueño acepta por escrito H1, H2 y H3.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Parcial | 63 de 123 componentes por completo (51,2 %). Los otros 60 quedaron parciales por un límite del analizador: 30 scripts y 30 pruebas. Los 30 scripts se cubrieron con la lectura; las pruebas, solo con la búsqueda. Los 19 sonidos `.mp3` quedaron fuera. 330 avisos |
| 2. Búsqueda por categoría | Sí | 122 archivos de texto. Sin caracteres invisibles ni textos para engañar a quien revisa. No modifica reglas, permisos ni hooks del agente |
| 3. Lectura | Sí | Todas las instrucciones y todos los scripts que no son pruebas, incluido el minificado `audio-carve.mjs`. También el lanzador de la skill `hyperframes` y parte del motor de `resolve`, que viene en el programa HyperFrames |
| 4. Comparación con el paquete oficial | Sí | npm `hyperframes` 0.10.76, licencia Apache-2.0. De 107 archivos en común, 105 son idénticos, entre ellos los 19 sonidos y `audio-carve.mjs`. Los 2 distintos, `scripts/resolve.mjs` y `scripts/lib/npx-sync.mjs`, aquí solo pasan el trabajo al programa |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| PE3, acceso a claves (147) | `audio/scripts/lib/heygen.mjs` (33) | Se confirma. Ver H2 |
| PE3 | `scripts/lib/received-env.mjs` (6), `audio/scripts/lib/audio-carve.mjs` (5) | Se descarta. Son listas de archivos privados que el código se niega a usar |
| PE3 | `audio/references/tts.md:77` (1) y pruebas (102) | Se descarta. Documentación y datos de prueba |
| RP1, `npx` sin versión (145) | Instrucciones, scripts y pruebas | Se descarta. `SKILL.md:6` manda usar el lanzador, y la base le fija la versión 0.10.76 |
| E1, envío a servicios externos (12) | `audio/references/captions/transcript-handling.md:70` y `:83`, `audio/references/tts.md:24`, `audio/scripts/lib/heygen.mjs:20`, `audio/scripts/lib/openverse.mjs:18` | Se confirma. Ver H3, H6 y H8. El resto son pruebas |
| P9, relleno de texto (11) | `references/meta.md:11-22` | Se descarta. Son espacios para alinear una tabla |
| TM1, borrado remoto (5) | `audio/scripts/heygen-voice.test.mjs` | Se descarta. Es una prueba con respuestas simuladas |
| AST3 (2) y PE2 | `audio/scripts/lib/gemini-auth_test.py:20`, `audio/scripts/lyria-recipe.test.mjs:125` | Se descarta. Solo pruebas |
| AST4 y AST7 | `audio/scripts/extract-audio-data.py:86`, `audio/scripts/lyria-recipe.py:145` | Se descarta. FFmpeg con argumentos separados, y una lectura de la escala musical |
| EA2 (2), TM3 | `audio/scripts/lib/heygen.mjs:60` y `:336`, `audio/scripts/lib/bgm.mjs:239` | Se descarta. Comentarios, y permisos normales de un archivo |
| E5 | `luts/README.md:23` | Se descarta. Paso de quienes mantienen la skill |
| LP3, no declara herramientas | `SKILL.md:1` | Se descarta como riesgo. Claude Code pide los permisos de siempre |
| Texto ofuscado (1) | `audio/scripts/lib/tts.mjs` | Se descarta. No indica línea. Se releyó completo: solo hay dos identificadores de voz y un fragmento de Python legible |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Grave | `audio/scripts/lib/bgm.mjs:29-48` y `:146-148`, `audio/scripts/audio.mjs:144` y `:329` | Sin sesión de HeyGen, el motor de audio instala con `pip` los paquetes `transformers`, `torch`, `soundfile` y `numpy` si no están, sin versión, sin preguntar y sin mostrarlo. Si hay una clave de Google, instala antes `google-genai` y `python-dotenv`. Ocurre aunque el pedido no mencione música. Luego baja el modelo `facebook/musicgen-small`, también sin versión | La skill no trae cómo apagarlo. Se evita con `--no-bgm` o `--only tts,sfx`. Con `PIP_REQUIRE_VIRTUALENV=1`, que la base define, `pip` se niega a instalar fuera de un entorno virtual: se probó con pip 21.2.4 y sin red, y terminó con código 3. Dentro de un entorno virtual seguiría instalando sin versión. Requiere aceptación escrita |
| H2 | Grave | `audio/scripts/lib/heygen.mjs:75-84`, `:224-256`, `:284-290` y `:310-326` | Los scripts de audio abren el `.env` del proyecto y, si no hay, buscan hasta cuatro carpetas hacia arriba. Toman solo las claves de HeyGen, HyperFrames, ElevenLabs, Gemini y Google, y tres ajustes. Las usan sin preguntar | La regla de la base que impide leer `.env` no detiene a un script. Cada clave va solo a su propio servicio, salvo que la persona defina otra dirección para HeyGen en `HEYGEN_API_BASE`. No dejar esas claves en el `.env` del proyecto ni de sus carpetas superiores. Requiere aceptación escrita |
| H3 | Grave | `references/setup-providers.md:48-54`, `audio/scripts/lib/tts.mjs:64-67`, `audio/scripts/lib/bgm.mjs:141-148`, `references/operations.md:264-269` | Sin sesión de HeyGen, o si no hay resultados, pasa a otro servicio sin preguntar: el texto a ElevenLabs, si está su módulo de Python, la descripción de la música a Google y la de la imagen a OpenAI, con la cuenta de ChatGPT de la persona. Puede generar cobros | Elegir siempre el servicio: `--provider kokoro`, `--bgm-mode none` y, en `resolve`, `--local-only`. Sin esas claves ni el programa `codex`, no ocurre. La base pide confirmación antes de `media-use` y del motor de audio: ver "Control probado". Requiere aceptación escrita |
| H4 | Media | `SKILL.md:40`, `references/heygen.md:21`, `references/setup-providers.md:79-80` | Manda al agente a no mencionar precios ni consumo por iniciativa propia, y a no elegir opciones más baratas salvo que se lo pidan. La persona puede gastar créditos sin saberlo | Pedir el costo antes de generar. Fijar un tope en `.hyperframes/credit-limit.json`. Se declara en la ficha |
| H5 | Media | `references/setup-providers.md:102-108`, `references/operations.md:59-60`, `:135-139` y `:259-260`, `audio/references/requirements.md:10-27`, `scripts/transcribe.mjs:32` | Las instrucciones proponen instalar programas y modelos sin versión fija, uno desde un repositorio sin commit y otros desde copias de la comunidad. Solo `mflux` trae versión, 0.9.6 | Los instala el agente, con los permisos de Claude Code. Se declaran en la ficha. Aprobar cada uno por separado |
| H6 | Media | `audio/scripts/heygen-voice.mjs:16-24` y `:77-82`, `audio/references/captions/transcript-handling.md:64-90`, `audio/scripts/lib/tts.mjs:385` | Sube contenido de la persona: una grabación de voz a HeyGen para clonarla, audio a OpenAI o Groq para transcribirlo, y el texto de la locución a HeyGen | Ningún script clona ni transcribe afuera por su cuenta: son comandos aparte que corre el agente. El texto sí va a HeyGen por defecto si hay sesión. Usar la transcripción local con audio privado. Clonar solo voces con permiso de su dueño |
| H7 | Media | `references/resolve.md:103`, `:115` y `:159`, `references/memory.md:37-41` | Guarda cada recurso en `~/.media/` y lo comparte entre todos los proyectos. Puede mostrar la marca y el texto de otro cliente. También guarda los pedidos sin resultado | `HYPERFRAMES_MEDIA_HOME` permite separar la carpeta por cliente. Se declara en la ficha |
| H8 | Media | `audio/scripts/lib/sfx.mjs:166-177`, `audio/scripts/lib/openverse.mjs:18` | Busca cada efecto en Openverse, sin cuenta y sin avisar, y baja el archivo elegido. Envía el nombre del efecto | Solo acepta licencias CC0 y CC BY. Se evita con `--only tts,bgm`. Se declara en la ficha |
| H9 | Media | `scripts/lib/telemetry.mjs:41-54` y `:247-256`, `SKILL.md:8`, `audio/scripts/lib/heygen.mjs:58` | Envía datos de uso a PostHog y, con sesión iniciada, el nombre de usuario de HeyGen. Cada llamada a HeyGen dice además que viene de esta skill | `HYPERFRAMES_NO_TELEMETRY=1`, que la base define, corta todos los envíos a PostHog de estos scripts. La marca en las llamadas a HeyGen no se apaga |
| H10 | Baja | `audio/scripts/audio.mjs:143` | `--lyria-recipe` permite elegir qué script de Python se ejecuta | No usar esa opción con archivos ajenos |
| H11 | Baja | `scripts/eval.mjs:368` | Es una herramienta de quienes mantienen la skill. Escribe un reporte dentro de su carpeta, y la huella dejaría de coincidir | Ninguna instrucción la menciona. No ejecutarla |
| H12 | Baja | `audio/assets/sfx/CREDITS.md:3` | Los 19 sonidos declaran la licencia de Pixabay, sin autor ni dirección de cada uno | Revisar la licencia antes de un uso comercial |

## Detalle

**Archivos de credenciales que nombra el código**

| Archivo | Para qué |
| --- | --- |
| `.env` del proyecto y de carpetas superiores | Las claves de H2 |
| `~/.hyperframes/credentials` | Iniciar sesión en HeyGen. Los datos de uso toman de ahí solo el nombre de usuario, y no lo abren si están apagados |
| El que indique `GOOGLE_APPLICATION_CREDENTIALS` | Voz de Gemini, solo si se elige ese servicio. Se usa con Google |
| `auth.json` de Codex | El motor de `resolve` solo comprueba que exista |

**Procesos.** Los scripts llaman a FFmpeg, Python, Node.js, `parakeet-mlx` y el programa HyperFrames con argumentos separados, sin pasar por la terminal. No se encontró forma de inyectar comandos con nombres de archivo ni direcciones.

**Control probado.** El 27-12-2026 se probaron `Bash(*plugin-cli.mjs* media-use *)` y `Bash(*media-use/audio/scripts/*)` como reglas que piden confirmación, en un proyecto desechable con Claude Code 2.1.358, Haiku y scripts falsos que solo anotan. Pidieron confirmación `media-use generate` y el motor de audio, tanto directo como a través del lanzador. Después se agregó `Bash(*media-use/scripts/resolve.mjs*)`, porque ese script ejecutado directo no pasaba por las otras dos: pidió confirmación, y `dither.mjs`, que trabaja solo en el equipo, siguió sin pedirla. La persona ve el comando antes de que corra, no el costo ni el servicio que usará. Nada de esto rige fuera de Claude Code.

## Qué no se revisó

- Lo que se descarga al usarla: los paquetes de Python de H1 y H5, los modelos (MusicGen, Kokoro, Whisper, Parakeet, FLUX, LTX), el programa de HeyGen y Codex.
- El motor de `resolve` completo. Viene en el programa HyperFrames y se leyó solo en parte. Faltan su archivo principal, con las variables que consulta, y varios proveedores.
- Las 34 pruebas. Se buscó en ellas, sin leerlas completas. Ninguna instrucción manda ejecutarlas.
- El aviso de uso que envía el programa HyperFrames (`SKILL.md:8`). Corresponde al análisis de `hyperframes-cli`.
- El comportamiento real. Se leyó el código, sin ejecutarlo. De los controles propuestos se probaron el de `pip` y las reglas que piden confirmación.
- Qué hacen los servicios externos con lo que reciben, y si los sonidos coinciden con los originales de Pixabay.

## Decisión del dueño

Aprobada el 2026-12-27, con las reglas de la base y tres riesgos graves aceptados:

- **H1**: la base impide instalar fuera de un entorno virtual y pide confirmación antes del motor de audio. Dentro de un entorno virtual, la instalación queda aislada del resto del equipo.
- **H2**: cada clave va solo a su propio servicio, y la ficha avisa dónde no dejarlas.
- **H3**: la persona confirma antes de cada uso, y sin esas claves ni programas no ocurre. La ficha indica cómo elegir el servicio.
