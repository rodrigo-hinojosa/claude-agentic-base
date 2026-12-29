# Contrato: cambios en `third-party-skills.py`

**Spec**: [../spec.md](../spec.md) | **Modelo**: [../data-model.md](../data-model.md)

Este contrato solo dice qué cambia. Lo demás sigue como en [cli.md de la feature 006](../../006-catalogo-skills-externas/contracts/cli.md), incluidos los códigos de salida.

## 1. Comandos

| Comando | En un proyecto | En la base |
| --- | --- | --- |
| `list`, `verify`, `remove` | Funcionan sin análisis y sin red | Sin cambios |
| `show` | Muestra el enlace al análisis de cada versión y de una skill excluida. Lo arma con la dirección del catálogo, sin red (FR-005, FR-006) | Igual |
| `validate` | No exige análisis. Comprueba los presentes | Exige uno por versión y por excluida |
| `install`, `update` | Comparan el catálogo con la base antes del plan | Usan sus propios análisis |
| `refresh` | Trae el catálogo, propone borrar los análisis y no guarda ninguno | Trae catálogo y análisis. No borra análisis |

## 2. Opción nueva

| Opción | En | Efecto |
| --- | --- | --- |
| `--from <carpeta o dirección>` | `install`, `update` | Compara con esa copia de la base. Vale para ese comando y no se guarda |

Acepta lo mismo que en `refresh`. Nunca usa credenciales. Vacía se rechaza en los tres comandos, con código 2.

## 3. `validate`

- Dice qué regla aplicó: si la copia es la base, que se exigió un análisis por versión; si es un proyecto, cuántos análisis no comprobó y el enlace a su carpeta en la base.
- La última línea sigue siendo `Conforme` o `No conforme`, con su cantidad.
- En un proyecto con algunos análisis, cuenta solo los que faltan. Uno presente que no calza es un incumplimiento.
- Borrar en la base un análisis, todos o la carpeta completa termina con código 1 y nombra cada uno.

## 4. `install` y `update`

Se agrega un paso, después de revisar la configuración y los duplicados, y antes de mostrar el plan:

1. Si no hay nada que descargar (`install`) ni versión que cambiar (`update`), no consulta la base.
2. Obtiene la copia de la base una sola vez por comando y la valida con las reglas de `refresh`.
3. Compara cada versión del catálogo del proyecto según [data-model.md](../data-model.md) §4.
4. Si alguna no coincide, se detiene y no instala nada, aunque no se haya pedido esa skill.
5. Si la base retiró la versión que se va a instalar, o excluyó la skill, la saca del plan con su motivo. En `update`, sale el grupo completo que comparte una variable.
6. El plan muestra con qué copia de la base se comparó, y su commit si se descargó.
7. Si falta una skill relacionada, el plan aconseja instalarla solo cuando se puede. Si la base la retiró o la excluyó, lo dice.

| Situación | Código | El mensaje dice |
| --- | --- | --- |
| Una ficha no coincide | 1 | Qué ficha y qué dato, con qué base se comparó, que no se instaló nada, y que se arregla con `refresh` |
| Retirada o excluida en la base | 1 | Skill, fecha y motivo, y que se traiga el catálogo |
| La base no responde o no existe | 2 | La dirección usada, que no se instaló nada, y cómo indicar un clon con `--from` |
| La carpeta indicada no es una copia de la base | 2 | Qué se esperaba |
| La copia de la base es inválida o no tiene sus análisis | 1 | Los incumplimientos |

En todos esos casos, salvo las demás skills de una retirada, no cambia ningún archivo del proyecto.

Si algo falla o se interrumpe después de confirmar, `install`, `update` y `remove` dejan todo como estaba. Si la carpeta o el registro de una skill no se puede reponer, tampoco se repone lo que falta de ella ni la selección: queda como estaba o como iba a quedar, nunca sin registro, y el mensaje la nombra. Las demás skills vuelven igual. Sin su registro pasaría por una skill propia, y ningún comando la tocaría.

Una interrupción que llega cuando algo ya terminó no lo deshace, y el mensaje lo dice.

## 5. `refresh` en un proyecto

1. Obtiene y valida la copia de la base, como hoy. Un origen sin los análisis que cita se rechaza con código 1.
2. Muestra los cambios del catálogo. Si no hay, lo dice.
3. Lista los análisis que se borrarán: los que existen y cita el catálogo del proyecto o el de la base. Señala los distintos al de la base y los que ella ya no cita.
4. Si no hay cambios ni análisis que borrar, termina con código 0 sin preguntar.
5. Pide confirmación. Sin ella no cambia nada, código 3.
6. Reemplaza el catálogo y borra esos archivos. Si algo falla o se interrumpe, todo vuelve a como estaba, con sus permisos. Si un archivo no se puede reponer, los demás vuelven igual y el mensaje lo nombra. Interrumpir mientras deshace no corta la reposición. Si un archivo cambió mientras preguntaba, no toca nada.

Si el catálogo del proyecto está roto, solo cuentan los análisis que cita el de la base.

## 6. Garantías que se conservan

- Una versión que no pasó por un análisis de la base no se instala.
- El contenido descargado se compara con la huella de la ficha, y la ficha, con la base.
- El script no pide credenciales, no ejecuta código de una skill y no modifica `settings.json`.
- Claude Code pide confirmar toda llamada con `--yes`, también con `--from`.
- El catálogo no cambia de formato, y los análisis no cambian de ruta. Un proyecto con el script anterior sigue funcionando.
