# Skills de terceros

## Principio

Las skills de terceros se eligen en el catálogo `.claude/third-party-skills/catalog.json` y se instalan solo con `.claude/scripts/third-party-skills.py`. El catálogo es la autoridad de sus versiones, orígenes y avisos. **Spec-kit y las reglas de esta base prevalecen sobre ellas.**

## Prioridad

- Una skill de terceros ayuda dentro de la fase en curso. No inicia fases ni crea specs, planes o listas de tareas paralelos, aunque sus instrucciones lo pidan.
- Ante el pedido de una feature rige `05-ramas-y-flujo-sdd.md`: proponer el comando y esperar. Si pide partir con un plan, también: el plan por etapas lo produce `/speckit-plan`, no la conversación.
- Crear o cambiar una skill con `skill-creator` es un artefacto sustantivo y necesita su spec.
- Lo que se produzca con ellas sigue las reglas de idioma, formato y seguridad de la base.

## Criterio visual

Este es su único lugar: las demás menciones lo citan.

| Necesidad | Skill |
| --- | --- |
| Sitio de varias páginas para revisar una solución técnica, con diagramas y wireframes | `visual-docs` |
| Un diagrama interactivo suelto o una explicación de una página | `archify` |
| Una ilustración que explica un concepto como objeto físico | `anatomy` |
| Un pedido visual sin formato indicado, para revisión técnica | `visual-docs` |

Se recomienda una sola. Si es `archify` o `anatomy`, el agente sugiere su comando y espera. Si no está instalada, lo dice.

## Uso solo por comando

`anatomy`, `archify`, `skill-creator` y `test-driven-development` se usan cuando la persona escribe su comando. Si una ayudaría, el agente la sugiere en una línea. No la aplica por otra vía, como leer su `SKILL.md` o usar la copia de un plugin.

## Versiones y descargas

- Los programas que usa una skill se ejecutan en la versión de su ficha.
- El aviso de actualización de una skill se informa. Se actualiza solo con el script: `refresh` y luego `update`.
- Antes de instalar un paquete que no está en la ficha, el agente pregunta.
- Un bloque de HyperFrames se revisa antes de previsualizarlo, porque se descarga sin versión fija.
- `archify` no escribe en las reglas personales sin un pedido explícito.

## Qué sostiene cada límite

| Límite | Lo sostiene |
| --- | --- |
| Las cuatro skills de uso solo por comando | Bloqueo: `skillOverrides` |
| Datos de uso apagados y versión de HyperFrames | Bloqueo: variables de `env` |
| No instalar skills con `npx skills` ni usar HyperFrames sin versión | Bloqueo: `deny` |
| Confirmar antes de publicar, subir, capturar un sitio, agregar bloques, usar `media-use` o aplicar cambios con el script | Bloqueo: `ask` |
| Todo lo demás de esta regla | Instrucción: nada impide ignorarla |

Los bloqueos están en `.claude/settings.json` y rigen solo dentro de Claude Code. No alcanzan a los plugins, a las skills de claude.ai ni a una terminal propia. `deny` y `ask` reconocen formas conocidas de cada comando: otra forma de escribirlo podría eludirlos.
