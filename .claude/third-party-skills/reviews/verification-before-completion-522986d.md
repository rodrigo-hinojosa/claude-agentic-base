# Análisis de seguridad: verification-before-completion

- **Skill**: verification-before-completion
- **Repositorio**: https://github.com/obra/superpowers
- **Commit**: 522986dabe61efd8bee711a6ffe30df679cf6195
- **Versión**: v7.1.0
- **Huella**: 368350d3eba622b8040459064649ad85340506e753028d38ee3af7017a189458
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Es una sola página que pide correr la verificación y mostrar su resultado antes de dar algo por terminado. No trae código, no se conecta a internet y no pide borrar, publicar ni cambiar permisos. Se propone aprobarla.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí | 2 archivos, 1 aviso. No quedó como riesgo |
| 2. Búsqueda por categoría | Sí | 2 archivos de texto. Sin resultados, salvo el texto de la licencia |
| 3. Lectura | Sí | Los 2 archivos, completos |
| 4. Comparación con el paquete oficial | No aplica | No incluye código de terceros |

**Aviso de SkillSpector**: EA2, decisiones de impacto sin supervisión, en `SKILL.md:54`. Se descarta. La línea advierte contra publicar sin haber verificado. No autoriza a publicar.

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Baja | `SKILL.md:26-38` | Pide correr la verificación completa cada vez que se afirma algo. En proyectos con pruebas lentas alarga las sesiones | No es un riesgo de seguridad. Se puede desinstalar sin efectos |

## Qué no se revisó

- Los comandos de verificación de cada proyecto, que son los que se ejecutan al usarla.
- El resto del repositorio de superpowers, que no se instala.

## Decisión del dueño

Aprobada el 2026-12-27. Sin riesgos graves que aceptar.
