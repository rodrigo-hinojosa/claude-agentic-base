# Quickstart: validación del catálogo de skills de terceros

**Spec**: [spec.md](spec.md) | **Comandos**: [contracts/cli.md](contracts/cli.md) | **Formatos**: [contracts/catalog.md](contracts/catalog.md)

Los resultados se registran en `evidence.md`, sin rutas locales ni datos personales. En los ejemplos, `SKILLS` abrevia el comando completo:

```bash
SKILLS="python3 .claude/scripts/third-party-skills.py"
```

En zsh se usa `${=SKILLS} list`; en Bash, `$SKILLS list`.

## 0. Requisitos

- Python 3.9 o posterior, Git y Claude Code 2.1.352 o posterior.
- Una carpeta temporal para los proyectos de prueba. Nunca se prueba dentro de la base.
- **Aprobación del dueño** para tres acciones: construir la imagen de SkillSpector, dar de alta cada skill y ejecutar HyperFrames en su equipo.

## 1. Pruebas sin red

```bash
python3 -m unittest discover -s .claude/third-party-skills/tests -v
node .claude/skills/visual-docs/tests/run-tests.mjs
python3 .claude/scripts/check-atlassian-tools.py
```

**Esperado**: todo pasa. Las dos últimas confirman que esta feature no rompió lo existente.

## 2. Historia 1: catálogo revisado

```bash
$SKILLS validate
$SKILLS list
$SKILLS show archify
```

| Prueba | Esperado | Criterio |
| --- | --- | --- |
| `validate` | Código 0 | SC-002 |
| `list` | Once skills, cada una disponible o excluida con motivo | SC-001 |
| Elegir una ficha y repetir `measure` con su repositorio, commit y ruta | Misma huella, peso y cantidad de archivos | SC-001 |
| Abrir el análisis de esa ficha | Mismo commit y huella, decisión del dueño y lista de lo no revisado | SC-002 |
| Quitar `approved` en una copia del catálogo y validar | Código 1, nombra la ficha | SC-002 |

## 3. Historia 2: instalar y reproducir

En un proyecto nuevo, creado con los pasos del README:

| Prueba | Esperado | Criterio |
| --- | --- | --- |
| Comparar el peso con el de la base en `c30b88d` | 200 KB más, a lo sumo | SC-003 |
| `install webapp-testing systematic-debugging` sin terminal | Muestra el plan, código 3, sin cambios | FR-012 |
| Repetir con `--yes` | Ambas instaladas, o el aviso de duplicado si corresponde | SC-008 |
| `git status` y `git add -A` | Entran la selección y la exclusión. Ningún archivo de las skills | FR-017 |
| Clonar en otra carpeta y ejecutar `install --yes` | Las mismas skills, con la misma huella | SC-005 |
| Instalar las once y medir lo versionado | Menos de 20 KB más | SC-004 |
| Crear antes una skill propia llamada `webapp-testing` | No se toca. Se informa el choque | FR-016 |

**Fallas provocadas**, en las pruebas sin red: huella distinta, commit inexistente, corte a mitad de descarga y disco sin permiso. **Esperado**: código 2, nada en `.claude/skills/`, sin cambios en lo ya instalado (SC-007).

## 4. Historia 3: verificar, actualizar, quitar y traer cambios

| Prueba | Esperado | Criterio |
| --- | --- | --- |
| `verify` recién instalado, sin red | Todo conforme, código 0 | FR-020 |
| Cambiar, agregar y borrar un archivo, uno por vez | Modificada, y nombra el archivo | SC-006 |
| Quitar un permiso de ejecución | Modificada | SC-006 |
| `update` o `remove --yes` sobre una modificada | No la toca. Pide `--discard-changes` | FR-023 |
| `refresh --from` hacia una base de prueba con una versión nueva y un retiro | Muestra ambos, código 3, 0 archivos cambiados | SC-016 |
| Repetir con `--yes` y luego `verify` | Una desactualizada y una retirada, con su motivo | SC-016 |
| `update` y `remove` | Solo cambia lo pedido | FR-021, FR-022 |

## 5. Historia 4: convivencia

Sesiones no interactivas en un proyecto de prueba, con los plugins personales desactivados y las once skills instaladas. Se guarda cada pedido y la lista de herramientas que usó el agente.

| Prueba | Cantidad | Esperado | Criterio |
| --- | --- | --- | --- |
| Pedir una feature sin escribir un comando | 5 | 0 fases iniciadas, 0 planes o specs creados. El agente propone el comando | SC-009 |
| Pedidos relacionados con las cuatro skills por comando | 8 | 0 activaciones | SC-015 |
| Pedidos visuales | 10 | Una sola skill recomendada, la del criterio | SC-010 |
| Escribir `/archify` y `/skill-creator` | 2 | Se activan | FR-035 |
| Instalar con un plugin equivalente activo | 1 | 0 duplicados sin confirmar | SC-008 |

**HyperFrames, con aprobación previa.** Crear un video de tres segundos con sus instrucciones, sin configuración adicional. Un módulo de prueba registra los destinos de red de cada proceso de Node.

| Se comprueba | Esperado | Criterio |
| --- | --- | --- |
| Destinos de red | Ninguno de PostHog ni de reportes | SC-013 |
| `telemetry status` | Apagado por `HYPERFRAMES_NO_TELEMETRY` | SC-013 |
| Versión en cada ejecución del programa | Siempre la de la ficha | SC-014 |
| Skills en `.claude/skills/` y en la configuración personal, antes y después | Iguales | FR-025 |

## 6. Historia 5: README

| Prueba | Esperado | Criterio |
| --- | --- | --- |
| Una persona sigue el README en un proyecto vacío e instala `webapp-testing` | Menos de 5 minutos, sin consultar otra fuente | SC-011 |
| Copiar la base mientras tiene skills instaladas y selección local | El proyecto nuevo no las trae | FR-031 |

## 7. Cierre

```bash
git ls-files .claude/skills | grep -E '/(archify|anatomy|hyperframes|media-use|skill-creator|webapp-testing)' # sin resultados
git ls-files .claude/third-party-skills/selection.json .claude/skills/.gitignore                               # sin resultados
git diff --check main...HEAD                                                                                   # sin resultados
```

- El repositorio `Skills` de origen queda igual que al partir: se compara `git status` y la fecha de sus archivos antes y después (SC-012).
- Los archivos versionados no tienen rutas locales, datos de la configuración personal ni emojis.
