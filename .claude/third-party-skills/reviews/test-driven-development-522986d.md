# Análisis de seguridad: test-driven-development

- **Skill**: test-driven-development
- **Repositorio**: https://github.com/obra/superpowers
- **Commit**: 522986dabe61efd8bee711a6ffe30df679cf6195
- **Versión**: v7.1.0
- **Huella**: 45b248ee032c1559ffc623892fe21542e5162a98d359b6f81040076f075efc7c
- **Fecha**: 2026-12-27
- **Resultado propuesto**: aprobar

## Resumen

Es un método escrito para desarrollar con pruebas primero. Son dos documentos, sin código ejecutable, sin red y sin descargas. Su único riesgo es una instrucción: manda borrar el código que se haya escrito antes de su prueba. La base la deja solo por comando, así que nadie la activa sin querer. Se propone aprobarla.

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y sin red | Sí | 3 archivos, sin avisos |
| 2. Búsqueda por categoría | Sí | 3 archivos de texto. Sin direcciones, descargas, envíos ni caracteres invisibles |
| 3. Lectura | Sí | Los 3 archivos, completos |
| 4. Comparación con el paquete oficial | No aplica | No incluye código de terceros |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |
| H1 | Media | `SKILL.md:37-45` y `:254` | Ordena borrar el código escrito antes de su prueba y empezar de cero, "sin excepciones". El agente podría eliminar trabajo que aún no está en Git | Solo se activa cuando la persona escribe `/test-driven-development`. La regla 03 de la base exige confirmar antes de borrar. Conviene guardar los cambios en Git antes de usarla |

## Qué no se revisó

- El efecto de la instrucción de H1 en una sesión real. Se evaluó leyendo.
- `writing-skills`, otra skill de superpowers que el texto menciona y que no está en el catálogo.
- El resto del repositorio de superpowers, que no se instala.

## Decisión del dueño

Aprobada el 2026-12-27, solo por comando. Sin riesgos graves que aceptar.
