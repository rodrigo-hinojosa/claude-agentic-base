# Análisis de seguridad: systematic-debugging

- **Skill**: systematic-debugging
- **Repositorio**: https://github.com/obra/superpowers
- **Commit**: 522986dabe61efd8bee711a6ffe30df679cf6195
- **Versión**: v7.1.0
- **Huella**: 5c9c1dd68025b742939167d792d50434b4eae3ab114831558dada7ea1959465f
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Es un método escrito para depurar: buscar la causa antes de corregir. No se conecta a internet, no descarga nada, no lee claves y no toca reglas ni permisos. Trae un solo script, que corre las pruebas del propio proyecto una por una. Se propone aprobarla.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí | 5 de 7 archivos por completo. `condition-based-waiting.md` y su ejemplo quedaron parciales, y se cubrieron con la lectura. 5 avisos, ninguno quedó como riesgo |
| 2. Búsqueda por categoría | Sí | 7 archivos de texto. Sin direcciones de internet, descargas, envíos ni caracteres invisibles |
| 3. Lectura | Sí | Los 7 archivos, completos |
| 4. Comparación con el paquete oficial | No aplica | No incluye código de terceros |

**Avisos de SkillSpector**

| Regla | Dónde | Conclusión |
| --- | --- | --- |
| PE3, acceso a credenciales (2) | `SKILL.md:98-99` | Se descarta como lectura de secretos. Es un ejemplo para depurar una firma de código. Ver H1 |
| E4, filtración de contexto | `defense-in-depth.md:77` | Se descarta. Es un `logger.debug` local en un ejemplo |
| AE1, archivo sin inspeccionar | `SKILL.md:283` | Se descarta. El archivo citado viene en la skill y se leyó |
| EA4, consumo sin límite | `condition-based-waiting.md:89` | Se descarta. El texto recomienda justo lo contrario: poner siempre un límite de tiempo |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Baja | `SKILL.md:88-103` | Un ejemplo lista los llaveros y las identidades de firma de macOS. Muestra nombres de certificados, no claves. Si el agente lo copia, esos nombres quedan en la conversación | Claude Code pide permiso para esos comandos, salvo que la persona los haya autorizado |
| H2 | Baja | `find-polluter.sh:51` | Corre `npm test` una vez por archivo de prueba. Ejecuta código del proyecto, no de la skill. Falla con nombres que tengan espacios | Solo sirve en proyectos con Node.js. Se declara como requisito opcional |

## Qué no se revisó

- Las pruebas del proyecto donde se use `find-polluter.sh`: el script las ejecuta tal como estén.
- El resto del repositorio de superpowers, que no se instala.
- La consulta de vulnerabilidades en línea de SkillSpector, porque corrió sin red. La skill no trae dependencias.

## Decisión del dueño

Aprobada el 2026-12-27. Sin riesgos graves que aceptar.
