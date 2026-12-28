# [Nombre del proyecto]

<!--
Plantilla de CLAUDE.md de proyecto. Va en la raíz del repo (./CLAUDE.md) o en ./.claude/CLAUDE.md.
Se confirma en git y se comparte con el equipo. Apunta a < 200 líneas.
Aquí van estándares del PROYECTO, no preferencias personales (esas viven en ~/.claude/CLAUDE.md).
Reemplaza los marcadores [entre corchetes] y borra estos comentarios al usarla.
Sugerencia: ejecuta /init para que Claude proponga un primer borrador a partir del código, y luego refínalo con esta estructura.
-->

## Qué es este proyecto

[Una o dos frases: propósito, dominio y a quién sirve.]

## Stack

- Lenguaje(s): [ej. TypeScript, Python]
- Framework(s): [ej. React, Node, FastAPI]
- Base de datos: [ej. PostgreSQL, MongoDB]
- Infraestructura: [ej. Docker, Cloudflare, VPS, AWS]

## Comandos

- Instalar: `[comando]`
- Desarrollo: `[comando]`
- Build: `[comando]`
- Lint: `[comando]`
- Tests: `[comando]`
- [Otros comandos frecuentes]

## Estructura del proyecto

- `[ruta/]` — [qué contiene]
- `[ruta/]` — [qué contiene]
- [Dónde viven los componentes clave: handlers, modelos, configuración, etc.]

## Convenciones

- Estilo de código: [ej. indentación 2 espacios, formateador, linter].
- Nomenclatura: [convenciones de nombres de archivos, funciones, ramas].
- Identificador corto del proyecto: [en minúsculas, ej. `acme`; lo usa la regla 06].
- Commits: [convención, ej. Conventional Commits en español].
- Ramas y PR: [flujo de trabajo, ej. trunk-based, GitFlow].
- Pruebas: [qué se espera antes de mergear].

## Arquitectura y decisiones

- [Decisiones de diseño relevantes que Claude no descubriría leyendo el código.]
- [Patrones a seguir o evitar.]
- Registro de decisiones: [dónde vive, ej. `docs/adr/` o una página del espacio de documentación].

## Reglas específicas

- [Reglas "siempre haz X" propias del proyecto.]
- [Ej. "Ejecuta `npm test` antes de proponer un commit."]
- [Ej. "Los endpoints viven en `src/api/handlers/`."]

## Contexto adicional

<!-- Importa otros archivos con la sintaxis @ruta si ayuda (se cargan al inicio). Ejemplos: -->
<!-- Consulta @README.md para la visión general. -->
<!-- Flujo de trabajo: @docs/contributing.md -->
