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
    "ARCHIFY_UPDATE_CHECK_DISABLED": "1"
  },
  "skillOverrides": {
    "anatomy": "user-invocable-only",
    "archify": "user-invocable-only",
    "skill-creator": "user-invocable-only",
    "test-driven-development": "user-invocable-only"
  },
  "permissions": {
    "ask": [
      "Bash(python3 .claude/scripts/third-party-skills.py *--yes*)"
    ],
    "deny": [
      "Bash(npx hyperframes *)",
      "Bash(npx * hyperframes *)",
      "Bash(npx skills *)",
      "Bash(npx * skills *)"
    ]
  }
}
```

Las reglas actuales de `permissions` no cambian. `npx hyperframes@<versión> …` sigue permitido.

La versión de HyperFrames es una copia declarada de la ficha. `verify` y `validate` fallan si difieren.

## 2. Qué sostiene cada límite (FR-027)

| Límite | Lo sostiene | Hasta dónde llega |
| --- | --- | --- |
| Cuatro skills se usan solo con su comando | **Bloqueo del sistema** | Agente y subagentes. No alcanza a plugins ni a skills de claude.ai |
| HyperFrames usa la versión de la ficha | **Bloqueo del sistema**, por variable y veto | Dentro de Claude Code. Una forma distinta de escribir el comando podría eludir el veto |
| HyperFrames no envía datos ni reportes | **Bloqueo del sistema**, por variable | Dentro de Claude Code. En una terminal propia, la persona debe definirla |
| No se instala con `npx skills` | **Bloqueo del sistema**, por veto | Igual que el anterior |
| Aplicar cambios con el script requiere confirmar | **Bloqueo del sistema** | Llamadas con la ruta indicada en la regla |
| Spec-kit prevalece sobre las skills de terceros | **Instrucción** | Nada impide que el agente la ignore |
| Un pedido visual usa la skill del criterio | **Instrucción**, salvo `archify` y `anatomy`, que además están bloqueadas | Igual |
| Los paquetes opcionales de `media-use` usan la versión de la ficha | **Instrucción** | Igual |
| `archify` no escribe reglas personales sin un pedido explícito | **Instrucción** | Igual. Claude Code puede pedir permiso para escribir fuera del proyecto, según el modo |

Quien quiera cambiar un límite solo para sí usa `settings.local.json`, que prevalece sobre la configuración del proyecto.

## 3. Regla `.claude/rules/10-skills-de-terceros.md`

Contenido obligatorio, en no más de 4 KB:

1. **Prioridad.** Spec-kit y las reglas de la base prevalecen. Una skill de terceros ayuda dentro de la fase en curso. No inicia fases ni crea specs, planes o listas de tareas paralelos. Crear una skill con `skill-creator` es un artefacto sustantivo y necesita su spec.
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
