# Contrato: sello de página

Fija cómo se actualiza una página sin sobrescribir trabajo ajeno (FR-006, FR-009). Decisiones D6, D7, D8 y D12 de [research.md](../research.md).

En los artefactos vivos, este protocolo se escribe una sola vez, en `confluence-docs` §6. El ejecutor y `write-plan.md` lo citan.

## Dos datos, dos tramos

| Dato | De dónde sale | Qué tramo protege | Viaja en el plan |
| --- | --- | --- | --- |
| **Versión sellada** | `listConfluenceContentVersions` con límite 1 | Desde que se compuso el contenido hasta que se escribe | Sí, como "versión esperada" |
| **Token** (`snapshotToken`) | `getConfluenceContent` de lo publicado, sin `draft`, justo antes de escribir | Desde esa lectura hasta la escritura | No |

Ninguno basta solo. El token no sabe qué versión aprobó el dueño. La versión no detecta un cambio ocurrido después de consultarla.

Ninguno de los dos detecta un borrador ajeno: no sube la versión ni vence el token. Por eso el borrador se lee aparte.

## Al componer

1. Leer la **versión**. Es la versión sellada.
2. Leer el **contenido** con `detail: full`. Si `type` no es `page`, declararlo y no seguir. El contenido nuevo parte de ese cuerpo y conserva lo que el cambio no toca.
3. Leer las instrucciones del espacio, si existen.
4. Mostrar en el gate la página, la versión sellada, el contenido exacto y los ajustes que proponen las instrucciones. Ninguno se aplica sin aprobación.

## Al escribir

Solo con aprobación explícita, en vivo o sellada en un plan.

1. Leer el **contenido** publicado con `detail: full` y conservar su token.
2. Leer la **versión**. Si no es la sellada, **abortar**.
3. Leer el borrador, con `draft: true`. Si su título o su cuerpo difieren de lo publicado, **abortar**: alguien tiene cambios sin publicar. La comparación ignora los atributos `data-local-id`, que cambian entre ambas lecturas aunque nadie haya editado.
4. Si la escritura viene de un plan, releer las instrucciones del espacio. Si no son las que transcribe el plan, **abortar**.
5. Escribir con `updateConfluenceContent`, el token del paso 1 y el contenido aprobado, sin ajustes.
6. Si la respuesta trae `ok: false` con `snapshot_stale`, **abortar**. Llega como una respuesta normal, no como un error, y puede incluir un token vigente que no se usa.
7. Releer versión y contenido, e informar lo leído.

**El orden es parte del contrato**, así que las lecturas van una por una, nunca en paralelo. Al componer, la versión va antes que el contenido. Al escribir, el token va antes que la versión. Los otros tres órdenes posibles pierden una edición ajena en al menos una posición ([research.md](../research.md) §2).

## Qué hacer al abortar

- Informar qué cambió: versión sellada y versión encontrada, borrador ajeno, instrucciones distintas o token rechazado.
- No reintentar. Obtener un token nuevo para forzar la escritura está prohibido.
- Para continuar hay que componer de nuevo y pasar otra vez por el gate. Si venía de un plan, se necesita un plan nuevo.

## Sello para sincronizar

`development-repositories` usa solo la versión, leída antes que el contenido. El reporte la declara junto con la operación que la obtuvo. Si no se pudo leer, el resultado es "No se pudo contrastar".

## Límites

- Entre leer el borrador y escribir queda una ventana en la que alguien puede iniciar uno. El token no la cubre: con un borrador pendiente el servidor publica igual y mezcla el texto nuevo dentro de ese borrador.
- Después de publicar, el borrador tarda unos segundos en igualarse. Una comparación en ese lapso puede abortar sin que haya cambios ajenos; el error es hacia el lado seguro.
- Una página que no sea clásica queda fuera de alcance: se declara y no se escribe. Un documento vivo se reconoce por `type: live_doc`.

Los supuestos de este contrato se comprobaron en vivo el 26-12-2026, con seis escrituras sobre páginas de prueba ([evidence.md](../evidence.md), T020).
