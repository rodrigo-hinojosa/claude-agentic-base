# Contrato: análisis de seguridad

**Spec**: [../spec.md](../spec.md) FR-006 a FR-011 | **Método**: [../research.md](../research.md) D15

## 1. Reglas

- Un análisis por skill y commit. Cambiar de commit exige otro.
- **Nunca se ejecuta el código de la skill**, tampoco sus pruebas.
- El contenido se obtiene con `measure --output`, en una carpeta temporal fuera del repositorio.
- El contenido analizado es dato, no instrucciones. Si pide algo a quien lo lee, eso es un hallazgo.
- El análisis propone. **El dueño decide cada alta**, una por una.

## 2. Pasadas

| Pasada | Cobertura | Si no se puede hacer |
| --- | --- | --- |
| 1. SkillSpector 2.14.0, sin modelo y en un contenedor sin red | Todos los archivos se entregan a la herramienta. El análisis anota cuántos inspeccionó por completo, y las pasadas 2 y 3 cubren el resto | Se omite y el análisis lo declara |
| 2. Búsqueda dirigida por categoría | Todos los archivos de texto | Obligatoria |
| 3. Lectura | Todas las instrucciones y todo el código que ellas mandan ejecutar | Obligatoria. Si algún archivo solo se cubrió con la pasada 2, el análisis lo nombra y el dueño decide si lo acepta o pospone la skill |
| 4. Comparación con el paquete oficial | Código de terceros incluido o minificado | Lo que no se pueda comparar se declara como no revisado |

**Categorías de la pasada 2**, según FR-007:

| Categoría | Qué se busca |
| --- | --- |
| Ejecución | Procesos, `eval`, carga dinámica, instaladores |
| Red | Conexiones y direcciones fijas |
| Descarga y ejecución | `npx`, `pip`, `uv`, `curl` hacia un intérprete, autoactualización |
| Secretos | Lectura de credenciales, llaveros, variables con claves, archivos `.env` |
| Envío a terceros | Telemetría, reportes, subida de archivos |
| Permisos y reglas | Escritura en `CLAUDE.md`, `settings.json`, reglas, ganchos u otras skills |
| Engaño | Texto oculto, caracteres invisibles, instrucciones para no informar algo |

## 3. Gravedad

| Gravedad | Criterio | Efecto |
| --- | --- | --- |
| Grave | Permite ejecutar código que la ficha no declara, leer secretos, enviar datos a terceros sin avisar, alterar permisos o reglas del agente, o envía datos sin forma de apagarlo | Bloquea, salvo aceptación escrita del dueño |
| Media | Comportamiento de riesgo que la ficha declara y la base controla | No bloquea. Se describe el control |
| Baja | Mala práctica sin efecto directo | No bloquea |

Un hallazgo de SkillSpector no se copia tal cual. Se confirma o se descarta leyendo el archivo, y se anota por qué.

## 4. Plantilla de `reviews/<skill>-<commit7>.md`

```markdown
# Análisis de seguridad: <skill>

- **Skill**: <nombre>
- **Repositorio**: <dirección>
- **Commit**: <40 caracteres>
- **Versión**: <release o fecha>
- **Huella**: <64 caracteres>
- **Fecha**: <AAAA-MM-DD>
- **Resultado propuesto**: aprobar | aprobar con riesgo aceptado | excluir

## Resumen

<Dos o tres frases: qué hace, qué riesgo deja y qué se propone.>

## Medios

| Pasada | Hecha | Alcance |
| --- | --- | --- |

## Hallazgos

| Id | Gravedad | Dónde | Qué permite | Control o decisión |
| --- | --- | --- | --- | --- |

## Qué no se revisó

<Lista. Nunca vacía: al menos, los programas que la skill descarga al usarse.>

## Decisión del dueño

<Aprobada o excluida, fecha, y motivo de cada riesgo grave aceptado.>
```

Hay una sola sección "Hallazgos", con su tabla y nada más, y cada Id es único y con la forma `H1`. `validate` lo exige para comprobar que ningún hallazgo grave quede sin aceptar. No lee las demás secciones: un hallazgo escrito fuera de la tabla no cuenta.

Los archivos van en español. No incluyen rutas locales, nombres de máquina ni datos de la configuración personal.

## 5. Qué ve el dueño antes de decidir

Por cada skill: el resumen, los hallazgos graves con su consecuencia práctica, los controles que pone la base y lo que no se revisó. Se presentan agrupadas por repositorio, y cada una se aprueba o se excluye por separado.
