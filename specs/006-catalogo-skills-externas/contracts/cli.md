# Contrato: `third-party-skills.py`

**Spec**: [../spec.md](../spec.md) | **Formatos**: [catalog.md](catalog.md)

```bash
python3 .claude/scripts/third-party-skills.py <comando> [opciones]
```

Se puede ejecutar desde cualquier carpeta del proyecto. Mensajes en español. Sin colores ni emojis.

## 1. Comandos para quien adopta la base

| Comando | Qué hace | Red | Escribe |
| --- | --- | --- | --- |
| `list` | Muestra el catálogo: nombre, para qué sirve, versión, peso, activación y si está instalada | No | No |
| `show <skill>` | Muestra la ficha completa y la ruta de su análisis | No | No |
| `install` | Instala la selección del proyecto. Es el comando después de clonar | Sí | Sí |
| `install <skill>…` | Suma skills a la selección y las instala en su versión vigente | Sí | Sí |
| `install --all` | Lo mismo, con todas las disponibles | Sí | Sí |
| `verify` | Clasifica cada skill de la selección y revisa la configuración | No | No |
| `update [<skill>…]` | Lleva las instaladas a la versión vigente del catálogo | Sí | Sí |
| `remove <skill>…` | Borra la copia instalada y su línea en la selección | No | Sí |
| `refresh` | Trae el catálogo vigente de la base | Sí | Sí |

## 2. Comandos para quien mantiene la base

| Comando | Qué hace |
| --- | --- |
| `measure <repositorio> <commit> [--path <carpeta>] [--license <archivo>] [--output <carpeta>]` | Calcula archivos, peso y huella para armar una ficha. Se niega si el commit no es una etiqueta ni está en la rama principal, porque GitHub también entrega los de cualquier fork. Con `--output`, deja el contenido en una carpeta vacía fuera del proyecto para analizarlo |
| `validate` | Comprueba el catálogo con las reglas de [catalog.md](catalog.md) §2 |

## 3. Opciones

| Opción | En | Efecto |
| --- | --- | --- |
| `--yes` | `install`, `update`, `remove`, `refresh` | Aplica sin preguntar. Claude Code pide confirmar toda llamada que la lleve |
| `--include-duplicates` | `install` | Instala también las que la persona ya tiene. Equivale a la confirmación de FR-024 |
| `--discard-changes` | `update`, `remove` | Permite perder cambios locales. Sin ella, una skill modificada no se toca, aunque se use `--yes` |
| `--from <carpeta o dirección>` | `refresh` | Usa otra copia de la base |

`--yes` nunca implica las otras. Aceptar un plan no autoriza a duplicar ni a perder cambios.

## 4. Códigos de salida

| Código | Significado |
| --- | --- |
| 0 | Hecho, o todo conforme. Una omitida por duplicado cuenta como conforme |
| 1 | Hay algo que corregir: una skill modificada, faltante, desactualizada o retirada, una configuración incompleta o un catálogo inválido |
| 2 | No se pudo completar: red, Git, commit inexistente o huella distinta. No quedó ningún cambio |
| 3 | Falta confirmación. Mostró el plan y no cambió nada |

Con varias skills, cada una se resuelve por separado y el código es el más grave: 2, 1, 3 y 0, en ese orden.

## 5. Comportamiento obligatorio

### `install`

1. Rechaza lo que no está en el catálogo, lo excluido y lo retirado, con su motivo.
2. Comprueba que `settings.json` tenga las variables y los límites de la versión que va a instalar. Si falta algo, muestra el fragmento que hay que agregar y no instala. También lo comprueba, y termina con código 1, cuando la skill ya estaba instalada.
3. Busca duplicados e informa qué carpeta de configuración revisó. Si no pudo consultar los plugins, dice "no comprobado".
4. Muestra peso, licencia, requisitos, servicios, envíos, avisos y relacionadas que faltan. Ofrece sumarlas. Dice qué requisitos no encuentra en la máquina: busca el comando, sin ejecutarlo ni comprobar su versión. Que falte uno no impide instalar.
5. Pide confirmación.
6. Descarga en `.claude/third-party-skills/.work/`, comprueba la huella y recién entonces mueve la skill a su carpeta.
7. Escribe la exclusión de git antes de mover, y la selección al final.

Si ya existe una carpeta con ese nombre y el script no la instaló, no la toca y lo informa. Tampoco toca una que instaló y tiene cambios locales.

Una skill omitida por duplicado igual se agrega a la selección cuando se pidió por su nombre: la omisión es de esta máquina.

`install` sin nombres usa el commit de la selección aunque sea `previous`. No cambia la selección. Avisa si hay una versión más nueva.

### Los demás

**`verify`** informa la fecha del catálogo, el estado de cada skill y, si está modificada, cada archivo cambiado, agregado o borrado. También informa si a `settings.json` le falta un límite o una variable de la versión seleccionada, y si hay una instalada fuera de la selección. No escribe nada. Consulta los plugins solo si falta alguna skill.

**`update`** muestra versión actual, nueva y cualquier cambio de licencia, envíos, servicios o descargas. Aparta la versión anterior y la repone si algo falla. Las skills que comparten una variable, como las cuatro de HyperFrames, se actualizan juntas: pedir una incluye a las demás instaladas, y el plan lo muestra. Si la versión nueva exige otro valor en `settings.json`, aplica el paso 2 de `install`.

- `--discard-changes` solo vale para las skills nombradas en el comando, o para todas si no se nombra ninguna. Si otra que se actualiza junto tiene cambios locales, no se actualiza el grupo.
- Una que no está instalada en esta máquina, o cuyo contenido no cambia, solo se actualiza en la selección.

**`remove`** borra la carpeta, el manifiesto, la línea de exclusión y la entrada de la selección. Nada más. Una carpeta que el script no instaló no se toca. Funciona aunque la selección pida algo que ya no está en el catálogo: es la forma de repararla.

### `refresh`

1. Descarga `catalog.json` y `reviews/` de la base: de la rama que nombra `source`, o de la principal si `--from` trae una dirección. Toma solo los análisis que el catálogo cita y comprueba todo con las reglas de `validate`. Si algo no cumple, no cambia nada.
2. Muestra skills nuevas, versiones nuevas, retiros, cambios de licencia y cualquier otro dato distinto de las fichas. Dice cuáles están en la selección.
3. Avisa si la copia local tiene versiones que la base no tiene, porque se perderían, o si el catálogo de la base es más antiguo.
4. Pide confirmación y reemplaza solo esos archivos. Borra los análisis que citaba el catálogo anterior y el nuevo no. No toca la selección ni las skills instaladas.
5. Termina recomendando `verify`.

## 6. Lo que el script nunca hace

- Ejecutar código de una skill, instalar requisitos o descargar los programas que una skill usa.
- Modificar `settings.json`, plugins, skills personales u otra configuración de la persona.
- Descargar desde una dirección que no sea la de la ficha o, en `refresh`, la de la base.
- Buscar otra fuente si la original no responde.
- Hacer commit, push o cualquier cambio en el historial de git del proyecto.
- Pedir credenciales. Todos los repositorios son públicos.

## 7. Garantías de escritura

- Una interrupción en cualquier punto deja la skill anterior o la nueva, nunca una mezcla. Si el proceso muere sin poder reponerla, la anterior queda en `.work/previous/` y la siguiente escritura la devuelve a su lugar.
- Los restos de `.work/` se limpian en la siguiente ejecución que pueda escribir.
- Dos ejecuciones no escriben a la vez: la segunda termina con código 2.
- Si alguna de esas carpetas es un enlace, no se escribe, aunque apunte dentro del proyecto: limpiar `.work/` a través de él borraría otros archivos.
- La selección, el catálogo y la exclusión se escriben en un archivo temporal y se reemplazan de una vez.
