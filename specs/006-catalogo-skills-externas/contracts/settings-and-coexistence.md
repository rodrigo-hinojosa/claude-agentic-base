# Contrato: configuración y convivencia

**Spec**: [../spec.md](../spec.md) | **Evidencia**: [../research.md](../research.md) §2.1 y §3

## 1. Lo que se agrega a `.claude/settings.json`

```json
{
  "env": {
    "HYPERFRAMES_NO_TELEMETRY": "1",
    "HYPERFRAMES_STANDALONE_CLI_VERSION": "<versión de la ficha>",
    "HYPERFRAMES_SKIP_SKILLS": "1",
    "HYPERFRAMES_NO_UPDATE_CHECK": "1",
    "ARCHIFY_UPDATE_CHECK_DISABLED": "1",
    "PIP_REQUIRE_VIRTUALENV": "1"
  },
  "skillOverrides": {
    "anatomy": "user-invocable-only",
    "archify": "user-invocable-only",
    "skill-creator": "user-invocable-only",
    "test-driven-development": "user-invocable-only"
  },
  "permissions": {
    "ask": [
      "Bash(python3 .claude/scripts/third-party-skills.py *--yes*)",
      "Bash(*plugin-cli.mjs* cloud *)",
      "Bash(*plugin-cli.mjs* share*)",
      "Bash(*plugin-cli.mjs* publish*)",
      "Bash(*plugin-cli.mjs* usage*)",
      "Bash(*plugin-cli.mjs* lambda *)",
      "Bash(*plugin-cli.mjs* cloudrun *)",
      "Bash(*plugin-cli.mjs* media-use *)",
      "Bash(*plugin-cli.mjs* capture *)",
      "Bash(*plugin-cli.mjs* add *)",
      "Bash(*hyperframes@* cloud *)",
      "Bash(*hyperframes@* share*)",
      "Bash(*hyperframes@* publish*)",
      "Bash(*hyperframes@* usage*)",
      "Bash(*hyperframes@* lambda *)",
      "Bash(*hyperframes@* cloudrun *)",
      "Bash(*hyperframes@* media-use *)",
      "Bash(*hyperframes@* capture *)",
      "Bash(*hyperframes@* add *)",
      "Bash(npm *run share*)",
      "Bash(*media-use/audio/scripts/*)",
      "Bash(*media-use/scripts/resolve.mjs*)",
      "Bash(*anatomy/scripts/publish.mjs*)",
      "Bash(*archify.mjs* pr attach *)"
    ],
    "deny": [
      "Bash(npx hyperframes *)",
      "Bash(npx * hyperframes *)",
      "Bash(npx hyperframes@latest*)",
      "Bash(npx * hyperframes@latest*)",
      "Bash(*plugin-cli.mjs* --cli-version *)",
      "Bash(*HYPERFRAMES_STANDALONE_CLI_VERSION=*)",
      "Bash(npx skills *)",
      "Bash(npx * skills *)",
      "Bash(npx skills@*)",
      "Bash(npx * skills@*)"
    ]
  }
}
```

Las reglas actuales de `permissions` no cambian. `npx hyperframes@<versión> …` sigue permitido, con las mismas confirmaciones que el lanzador.

La versión de HyperFrames es una copia declarada de la ficha. `verify` y `validate` fallan si difieren.

Las reglas sobre `plugin-cli.mjs`, `media-use`, `anatomy` y `archify`, y `PIP_REQUIRE_VIRTUALENV`, se agregaron el 27-12-2026. Nacen de los análisis y de la decisión del dueño (T021 a T023, y antes de T025 las de `capture` y `add`). La regla de `add` pide confirmar también `memory add` y toda búsqueda que lleve la palabra `add` suelta.

Las reglas sobre `hyperframes@`, `npm run share`, `hyperframes@latest` y `skills@` se agregaron ese mismo día, al cerrar US4. La prueba en vivo mostró que cada video nuevo trae un `package.json` con esas formas, y que `npm run share` subía sin preguntar. `npm run share` pide confirmar en cualquier proyecto, aunque no use HyperFrames.

`PIP_REQUIRE_VIRTUALENV` alcanza a todo `pip` que corra dentro de Claude Code en el proyecto, aunque no se instale ninguna skill. Quien no quiera ese límite lo cambia en `settings.local.json`.

## 2. Qué sostiene cada límite (FR-027)

| Límite | Lo sostiene | Hasta dónde llega |
| --- | --- | --- |
| Cuatro skills se usan solo con su comando | **Bloqueo del sistema** | Agente y subagentes. No alcanza a plugins ni a skills de claude.ai |
| HyperFrames usa la versión de la ficha | **Bloqueo del sistema**, por variable y veto | Dentro de Claude Code. `npx hyperframes@<otra versión>` no está vetado, salvo `@latest`. Una forma distinta de escribir el comando podría eludir el veto. Ninguna regla detecta que se quite la variable con `unset` o `env -u`, y en ese caso se usaría la versión más nueva |
| HyperFrames no envía datos de uso ni reportes | **Bloqueo del sistema**, por variable | Dentro de Claude Code. En una terminal propia, la persona debe definirla. No alcanza a `capture`, que envía imágenes del sitio a un servicio de IA si encuentra su clave: por eso pide confirmar |
| Subir, publicar o consultar el consumo con HyperFrames, capturar un sitio, agregar un bloque, usar `media-use`, publicar con `anatomy` y publicar en un pull request con `archify` requieren confirmar | **Bloqueo del sistema**, por regla `ask` | Dentro de Claude Code, y solo con las rutas y comandos que nombra cada regla: en HyperFrames, el lanzador, `npx hyperframes@<versión>` y `npm run share`. La persona ve el comando, no el costo ni el destino |
| `pip` no instala fuera de un entorno virtual | **Bloqueo del sistema**, por variable | Dentro de Claude Code. En un entorno virtual sí instala, y no fija la versión |
| No se instala con `npx skills` | **Bloqueo del sistema**, por veto | Igual que el anterior |
| Aplicar cambios con el script requiere confirmar | **Bloqueo del sistema** | Llamadas con la ruta indicada en la regla |
| Spec-kit prevalece sobre las skills de terceros | **Instrucción** | Nada impide que el agente la ignore |
| Un pedido visual usa la skill del criterio | **Instrucción**, salvo `archify` y `anatomy`, que además están bloqueadas | Igual |
| Los paquetes opcionales de `media-use` usan la versión de la ficha | **Instrucción** | Nada impide que el agente la ignore |
| Los bloques de HyperFrames se revisan antes de previsualizarlos | **Instrucción**. Agregarlos pide confirmar | Igual. Se bajan sin versión ni huella: riesgo aceptado por el dueño |
| `archify` no escribe reglas personales sin un pedido explícito | **Instrucción** | Igual. Claude Code puede pedir permiso para escribir fuera del proyecto, según el modo |

Quien quiera cambiar un límite solo para sí usa `settings.local.json`, que prevalece sobre la configuración del proyecto.

## 3. Regla `.claude/rules/10-skills-de-terceros.md`

Contenido obligatorio, en no más de 4 KB:

1. **Prioridad.** Spec-kit y las reglas de la base prevalecen. Una skill de terceros ayuda dentro de la fase en curso. No inicia fases ni crea specs, planes o listas de tareas paralelos. Un plan por etapas pedido en la conversación también lo produce `/speckit-plan`. Crear una skill con `skill-creator` es un artefacto sustantivo y necesita su spec.
2. **Criterio visual.** La tabla de FR-028. Es su único lugar.
3. **Uso por comando.** Las cuatro skills, y que el agente sugiere el comando cuando corresponde.
4. **Versiones y actualizaciones.** Los programas se usan en la versión de la ficha. Los avisos de actualización de una skill se informan, pero se actualiza solo con el script.
5. **Paquetes que no están en la ficha.** El agente pregunta antes de instalarlos.
6. **Resultados.** Lo producido con estas skills sigue las reglas de idioma, formato y seguridad de la base.
7. **Qué sostiene cada límite.** La tabla de §2, resumida.

La regla cita el catálogo para nombres, versiones y orígenes. No los repite.

## 4. Punteros en archivos existentes

| Archivo | Cambio |
| --- | --- |
| `05-ramas-y-flujo-sdd.md` | Una línea en "Ejecución manual de cada fase": ninguna skill de terceros inicia una fase. Remite a la regla 10 |
| `06-nomenclatura-agentica.md` | Excepción "Skills de terceros del catálogo": conservan nombre, idioma y estilo. Su origen está en el catálogo. Se distingue de las "Skills externas al repositorio", que son personales |
| `visual-docs/SKILL.md` | Una línea que remite al criterio visual de la regla 10 |
| `README.md` | Remite a la regla y al catálogo. No copia la tabla visual ni la lista de versiones |
