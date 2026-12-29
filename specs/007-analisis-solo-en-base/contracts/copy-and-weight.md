# Contrato: qué llega a un proyecto y cuánto pesa

**Spec**: [../spec.md](../spec.md) | **Decisiones**: [../research.md](../research.md) D1, D2, D10 y D11

## 1. Rutas de copia

Son las únicas que documenta el README. Ninguna lleva `reviews/` ni `tests/`.

| Ruta | Sección del README | Cómo quedan fuera |
| --- | --- | --- |
| Copia inicial, con `git archive` | Instalación en un proyecto nuevo | `export-ignore` en `.gitattributes` |
| Sumar el catálogo, fusión desde `c30b88d` | Skills de terceros | Exclusión en el comando |
| Migrar desde MCP v1, fusión desde `e980fed` | Conexión con Atlassian | Exclusión en el comando |
| Traer el script nuevo, fusión desde `ddf08c5` | Skills de terceros, sección nueva | Trae un solo archivo |

Toda ruta nueva que se documente cumple lo mismo.

## 2. Bloque para traer el script nuevo

Cumple FR-022.

```bash
git fetch "$BASE" main
git diff ddf08c5 FETCH_HEAD -- .claude/scripts/third-party-skills.py | git apply --3way
```

- Antes, el README pide crear una rama, correr `git status --short` y definir `BASE`. Cada cosa va en su propio bloque: dentro de este, la ruta de ejemplo reemplazaba una `BASE` ya definida.
- `git status` muestra si hay cambios pendientes, y actualiza el índice: en una carpeta copiada o restaurada, `git apply` falla sin eso.
- Sirve para un proyecto creado con `ddf08c5`, `de3950b` o `a7313c4`.
- Conserva lo que el proyecto haya cambiado en el script. Si chocan, `git apply` termina con código 1 y deja las marcas.
- Repetirlo no cambia nada.
- Después van `refresh`, que propone borrar los análisis, y un commit.

El README dice que es una sola vez, y que un proyecto que no lo haga sigue funcionando.

## 3. Pruebas de la copia y del peso

Corren con las demás de `.claude/third-party-skills/tests/`, sobre el árbol de trabajo y sin escribir en el repositorio.

| Prueba | Falla si | El mensaje dice |
| --- | --- | --- |
| Copia inicial | Trae un análisis o una prueba | Los archivos que sobran |
| Fusiones del README | Alguna trae un análisis o una prueba. Los comandos se leen del README, no se repiten en la prueba | El comando y los archivos |
| Peso | La copia pasa de 200.000 bytes sobre 912.833 | Cuánto agrega y cuál es el tope |
| Exceso provocado | Con 1.000 bytes sobre el tope, la medición no lo detecta | — |

Cuando la de peso falla, las salidas son reducir otra parte de la copia o que el dueño decida otro tope en una spec. No se borra una versión del catálogo ni se edita la constante.

## 4. Qué dice el README

Cumple FR-027.

| Tema | Contenido |
| --- | --- |
| Dónde están los análisis | Solo en la base. `show` da el enlace |
| Qué se comprueba y dónde | En la base, un análisis por versión. En un proyecto, el catálogo contra la base al instalar, actualizar o traerlo |
| Instalar | Necesita internet y acceso a la base. Con una base privada, `--from` y un clon |
| Retiros | Se detectan al instalar, al actualizar o al traer el catálogo. Una skill ya instalada no avisa sola |
| Tabla de comandos | `--from` en `install` y `update` |
| Commit después de `refresh` | `catalog.json` y, la primera vez, los análisis borrados |
