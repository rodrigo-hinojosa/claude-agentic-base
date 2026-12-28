# Contrato: catálogo, selección y manifiesto

**Spec**: [../spec.md](../spec.md) | **Entidades y estados**: [../data-model.md](../data-model.md)

Este contrato fija el diseño. Después de integrar, la autoridad es `catalog.json` y el comando `validate`.

## 1. `catalog.json`

JSON en UTF-8, con sangría de dos espacios. Textos para personas en español; claves en inglés.

```json
{
  "schema": 1,
  "updated": "2026-12-27",
  "source": {
    "repository": "https://github.com/rodrigo-hinojosa/claude-agentic-base",
    "ref": "main"
  },
  "skills": [
    {
      "name": "hyperframes-cli",
      "purpose": "Línea de comandos de HyperFrames",
      "repository": "https://github.com/heygen-com/hyperframes",
      "status": "available",
      "activation": "auto",
      "related": ["hyperframes"],
      "not_included": ["slideshow"],
      "notes": [],
      "versions": [
        {
          "status": "current",
          "commit": "<40 caracteres>",
          "label": "v0.10.75",
          "path": "skills/hyperframes-cli",
          "license": { "id": "Apache-2.0", "file": "LICENSE", "added": true },
          "requires": [
            { "name": "Node.js 22.19 o posterior", "command": "node" },
            { "name": "FFmpeg", "command": "ffmpeg" }
          ],
          "services": ["HeyGen, opcional"],
          "sends": [
            {
              "what": "Datos de uso y reportes",
              "to": "HeyGen, a través de PostHog",
              "enable": "HYPERFRAMES_NO_TELEMETRY=0 en settings.local.json"
            }
          ],
          "downloads": [{ "name": "hyperframes", "from": "npm", "version": "0.10.75" }],
          "settings": {
            "HYPERFRAMES_NO_TELEMETRY": "1",
            "HYPERFRAMES_STANDALONE_CLI_VERSION": "0.10.75",
            "HYPERFRAMES_SKIP_SKILLS": "1",
            "HYPERFRAMES_NO_UPDATE_CHECK": "1"
          },
          "files": 15,
          "size_kb": 146,
          "fingerprint": "<64 caracteres>",
          "review": "reviews/hyperframes-cli-<commit7>.md",
          "approved": "2026-12-27",
          "accepted_risks": []
        }
      ]
    }
  ]
}
```

Los valores son ilustrativos. Los reales se fijan al revisar cada skill.

Algunos campos dependen del caso:

| Caso | Campo |
| --- | --- |
| `status: "excluded"` | `excluded: { "reason", "date", "review" }`, y `versions` vacío. Una ficha disponible no lleva `excluded` |
| Versión `retired` | `retired: { "date", "reason" }` |
| Riesgo aceptado | `accepted_risks: [{ "finding", "reason", "date" }]` |
| `license.added: true` | `file` es la ruta en la raíz del repositorio. Se instala con ese mismo nombre |
| Requisito sin un comando que lo delate, como un navegador | Se omite `command`, y el script lo informa como "no comprobado" |
| Aviso para la persona que no cabe en otro campo | `notes`: una frase por aviso. Por ejemplo, que la skill cita a otra con el nombre de su plugin |

## 2. Reglas que comprueba `validate`

1. `schema` conocido. Uno mayor detiene el script y pide actualizar la base.
2. Nombres únicos, en minúsculas, dígitos y guiones.
3. `repository` con la forma `https://github.com/<dueño>/<repo>`.
4. `commit` de 40 caracteres y `fingerprint` de 64, hexadecimales.
5. A lo más una versión `current`, y es la primera de la lista. Una skill disponible tiene al menos una versión.
6. Cada versión tiene `review`, un archivo de `reviews/` que existe y declara el mismo skill, commit y huella. La de una ficha excluida cumple la misma forma.
7. `approved` presente en toda versión, con fecha `AAAA-MM-DD`. Todo hallazgo grave del análisis aparece en `accepted_risks` con motivo. Para que ninguno se pierda, el análisis tiene una sola sección "Hallazgos", que solo lleva su tabla, con Id únicos como `H1`.
8. `related` solo nombra skills del catálogo.
9. Cada `downloads` lleva versión exacta. No acepta `latest` ni rangos. En npm y otros registros exige tres números, porque ahí `1.2` es un rango. En PyPI, Python y GitHub basta con dos.
10. Los textos y los ajustes no llevan caracteres de control, que podrían alterar lo que se ve en la terminal.
11. `settings.json` contiene las variables de cada versión `current` y el límite de cada skill con `activation: "command"`.

## 3. `selection.json`

```json
{
  "schema": 1,
  "skills": {
    "archify": "<40 caracteres>",
    "webapp-testing": "<40 caracteres>"
  }
}
```

Ordenada por nombre, para que dos personas que agregan skills distintas tengan conflictos fáciles de resolver.

## 4. Manifiesto y huella

Una línea por archivo, terminada en salto de línea:

```text
<sha256 del archivo> <644|755> <ruta relativa con />
```

- Ordenado por ruta, comparando bytes en UTF-8.
- Incluye la licencia agregada desde fuera de la carpeta.
- Ignora solo `.DS_Store`.
- Todo archivo o permiso fuera de esa forma cambia la huella: enlaces, permisos especiales, carpetas vacías y nombres con salto de línea.
- **Huella** = SHA-256 del manifiesto completo.

El archivo local `installed/<skill>.manifest` guarda exactamente ese texto. Que exista indica que la carpeta la instaló el script.

La versión instalada se obtiene midiendo la carpeta y buscando su huella en el catálogo. No se confía en el manifiesto local, porque se puede editar. **Dos versiones pueden tener la misma huella** si la skill no cambió entre ambas, como `hyperframes-registry` entre v0.10.75 y v0.10.76. En ese caso se toma la del commit de la selección y, si no es ninguna, la más nueva.

## 5. `.claude/skills/.gitignore`

```text
# inicio: skills de terceros (lo mantiene third-party-skills.py)
/archify/
/webapp-testing/
# fin: skills de terceros
```

Lista solo lo que instaló el script. Una carpeta propia con el mismo nombre queda visible para git.

El script solo cambia lo que está entre las marcas. Si el archivo ya existía, conserva el resto. Si queda vacío, lo borra.
