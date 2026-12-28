# Análisis de seguridad: anatomy

- **Skill**: anatomy
- **Repositorio**: https://github.com/wheresryan22/anatomy
- **Commit**: be2fa9b47a7e4b05dec468be9ffc42e830c2101c
- **Versión**: v1.1.0
- **Huella**: abcd2a861861be4e91a3bd29408c5ffa16d00bc08bec594c1baebbf5a6315ead
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Crea ilustraciones isométricas interactivas en HTML y SVG, con código propio y sin instalar nada. Para dibujar y revisar no usa internet: solo ejecuta Node y un Chrome sin ventana. El riesgo está en su función opcional de publicar figuras en una galería pública de GitHub. No se encontraron hallazgos graves. Se propone aprobarla y agregar a la base una regla que pida confirmar antes de publicar.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí, parcial | 61 de 134 archivos por completo (45,5 %) y 73 parciales. Los 73 chocan con un límite del analizador. De ellos, 5 agotaron además el tiempo y 2 se marcaron como texto ofuscado. 618 avisos |
| 2. Búsqueda por categoría | Sí | 132 archivos de texto. Sin caracteres invisibles ni textos que dirijan a quien revisa |
| 3. Lectura | Sí, parcial | Completos: `SKILL.md`, las 9 referencias, los 12 scripts de uso y 10 de los 15 archivos de `kit/`. En los otros 5 y en el código de los ejemplos se revisaron todos los nombres externos que usan. Ver "Qué no se revisó" |
| 4. Comparación con el paquete oficial | No aplica | No se encontró ninguna librería de terceros incluida, así que no hay paquete de npm que comparar. Se comparó el código incrustado en las páginas con sus fuentes |

**Resultado de la pasada 4**

| Qué | Resultado |
| --- | --- |
| `iso-kit.mjs`, `gl.mjs` y `turn.mjs` dentro de las 14 páginas de ejemplo | Idénticos a `kit/`, salvo `export` y el escape de `</script>` |
| Resto del código de esas páginas | Viene de los fuentes del ejemplo o del kit. Quedan de 2 a 9 líneas por página con datos que calcula la construcción |
| `kit/iso-kit.ts` y `kit/iso-kit.mjs` | Idénticos al quitar los tipos |
| `kit/gl-shared.mjs` y `kit/gl.mjs` | Distintos solo en una opción de tamaño |
| `kit/turn-fixed.mjs` y `kit/turn.mjs` | Distintos en unas 200 líneas, leídas. Son de dibujo. Es una variante experimental que los ejemplos no usan |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| SC3, código ofuscado (7) | `turning-dial.html:3963` y otras páginas de ese ejemplo | Se descarta. Es una tabla de números en base64. La escribe `kit/turn-build.mjs:26` y la lee `kit/turn.mjs:425`. Se decodificó: no contiene texto y nunca se ejecuta |
| Texto ofuscado, sin línea (2) | Las dos páginas de `examples/arcade-cabinet/` | No se halló nada oculto en sus textos, atributos ni código. La causa probable es la letra de píxeles de `screen.mjs`, escrita con ceros y unos |
| AS1, lee la carpeta del agente | `README.md:163` | Se descarta: es un consejo manual para Codex. El aviso no vio la lectura real, que está en H3 |
| P6, expone instrucciones (12) | `kit/turn.mjs:3582` y copias | Se descarta. `return rules` devuelve estilos de la página |
| AE1, archivo sin inspeccionar (36) | Archivos que cita `SKILL.md` | Es un límite de la herramienta. Se cubrió con la pasada 3, con lo pendiente declarado abajo |
| MP2, texto repetido (546) | Páginas de ejemplo | Se descarta. Son coordenadas de dibujo |
| RP1, `npx` sin versión (5) | `README.md:48` y `:102-105` | Se confirma, pero es texto de instalación. La base bloquea `npx skills` |
| AE4, alfabetos mezclados (5) | `SKILL.md`, `ripple-tank` y `references/3d.md` | Se descarta. Son letras griegas y símbolos matemáticos |
| RA2, persistencia (2) | `README.md:142` y `:148` | Se descarta. Es la instalación manual |
| TM3, opción insegura (2) | `kit/turn-build.mjs:997`, `references/3d.md:96` | Se descarta. `verify` es una opción de dibujo |
| LP3 y EA2 | `SKILL.md:1` y `:59` | Se descartan como riesgo. Claude Code pide los permisos de siempre, y "sin preguntar" se refiere a empezar un dibujo de 30 a 90 minutos |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Media | `scripts/publish.mjs:78-88`, `:151-157`, `:208-227` y `:296` | Publica en GitHub, a la vista de todos, los archivos de texto de la carpeta de la figura y sus subcarpetas, aunque la figura no los use: `.md`, `.txt`, `.json`, `.js` y otros. Agrega el pedido original, el usuario de GitHub, el modelo, los minutos y los tokens. El plan que muestra antes no lista los archivos ni el pedido | Ocurre solo si la persona pide publicar y confirma. Se declara en la ficha. Publicar desde una carpeta que solo tenga la figura, y revisar el pedido |
| H2 | Media | `scripts/publish.mjs:238-246` y `:280` | Con `--submit --yes` crea una copia pública del repositorio en la cuenta, hace el commit y lo sube con `--force`. Todo corre dentro de `node`, así que la confirmación de la base para `git commit` y `git push` no lo ve. También deja a git usando la credencial de `gh`, de forma permanente | La base pide confirmación antes de `Bash(*anatomy/scripts/publish.mjs*)`. El 27-12-2026 la regla se probó con un script falso y Claude Code 2.1.358: pidió confirmación incluso con `--submit --yes`. Además, la skill se activa solo por comando y manda esperar un sí |
| H3 | Media | `scripts/session.mjs:34-41`, `scripts/publish.mjs:202` y `:274` | Al preparar una publicación lee el registro completo de la conversación de Claude Code, que está fuera del proyecto. Lo hace incluso con `--dry-run` | Solo salen de ahí los minutos y los tokens. `--no-session` lo apaga |
| H4 | Media | `scripts/capture.mjs:96-113`, `scripts/drive.mjs:113-120`, `scripts/turn-check.mjs:41` | Las revisiones abren Chrome con acceso a los archivos locales y, en Linux, sin su aislamiento. Aceptan direcciones de internet y `drive.mjs` ejecuta código en la página. Una página maliciosa podría leer archivos del equipo | Usarlas solo con figuras propias. Chrome parte con un perfil temporal y se controla por un puerto al azar en `127.0.0.1`. La propia skill lo advierte en `SECURITY.md` |
| H5 | Baja | `references/publish.md:16`, `scripts/publish.mjs:319` | Para publicar pide clonar la galería sin versión fija, y sugiere ejecutar un script de ese clon | El script no se ejecuta solo. Revisarlo antes de correrlo |
| H6 | Baja | `SKILL.md:173` | Dice que no se sube nada en nombre de la persona, pero `references/publish.md:26` hace que el script suba la figura y abra el pull request | Se aclara en la ficha |
| H7 | Baja | `SKILL.md:14`, `examples/dial-indicator/build.mjs:274` y los demás ejemplos | Construir un ejemplo escribe la página dentro de la skill instalada, que puede dejar de coincidir con su huella | Copiar el ejemplo al proyecto antes de construirlo |
| H8 | Baja | `SKILL.md:3` | Pide usarse para casi cualquier diagrama o ilustración, y se cruza con `visual-docs` | La base la activa solo por comando. No se presenta como reemplazo de otras skills |

## Detalle

**Qué se ejecuta y qué no**

- **Al trabajar**: `node` para construir y auditar la figura, y Chrome para revisarla. No levanta servidores web ni instala paquetes.
- **Páginas generadas**: las 14 de ejemplo no cargan nada de internet y usan letras del sistema. El kit tampoco agrega direcciones externas.
- **Solo de los autores**: 34 pruebas en `scripts/*.test.mjs`, `tests/`, `evals/` y `.github/`. La integración continua instala React, TypeScript y esbuild. Nada de eso se activa al usar la skill.
- **Reglas y permisos**: no trae ganchos, configuración de Claude Code, plugins ni una segunda skill. `agents/openai.yaml` solo tiene el nombre para Codex.
- **Peso**: los ejemplos ocupan 10,6 de los 12 MB. Sus páginas no conviene cargarlas en la conversación.

## Qué no se revisó

- Línea por línea, cinco módulos de geometría: `kit/audit.mjs`, `kit/turn.mjs`, `kit/turn-build.mjs`, `kit/turn-audit.mjs` y `kit/turn-fixed.mjs`. `SKILL.md` manda ejecutar o copiar los cuatro primeros. Se comprobó dos veces, por separado, que solo importan archivos del kit y que no usan red, archivos, procesos ni ejecución de texto. La segunda vez se buscaron unos 70 nombres del entorno de Node.js y del navegador: los que corren en Node.js solo leen los argumentos del comando y definen el código de salida, y el que va en la página solo cambia los atributos y el orden del dibujo. Sin esas puertas, un error en ellos puede estropear una figura, pero no alcanzar el equipo.
- Línea por línea, el código de los ocho ejemplos, salvo `live.js` y `screen.mjs` de `arcade-cabinet`. Con la misma comprobación: sin red ni procesos, y solo leen y escriben en su carpeta y en `kit/`.
- Línea por línea, las 34 pruebas de los autores. Se revisaron sus importaciones y direcciones.
- El funcionamiento real: no se ejecutó ningún script ni se abrieron las páginas. Lo dicho sobre internet sale de leer el código.
- Lo que Chrome haga por su cuenta con la red al abrirse.
- La galería `anatomy-community`, su script de validación y lo que hace con las figuras recibidas.
- Chrome, GitHub CLI y los paquetes que instala la integración continua.

## Decisión del dueño

Aprobada el 2026-12-27, solo por comando y con la confirmación de la base antes de publicar (H2). No tiene riesgos graves.

El dueño acepta que los módulos de `kit/` se comprobaron con búsquedas y no con una lectura completa, como declara la sección anterior.
