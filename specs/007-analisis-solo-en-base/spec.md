# Feature Specification: Análisis de seguridad solo en la base

**Feature Branch**: `007-analisis-solo-en-base`

**Created**: 2026-12-28

**Status**: Draft

**Input**: User description: "Dejar los análisis de seguridad de las skills de terceros solo en la base, para que no se copien a cada proyecto. Hoy la base agrega 198 KB de los 200 permitidos por SC-003 de la feature 006, y 74 son análisis; además crecen con cada versión, porque ninguna se borra del catálogo. Un proyecto nuevo parte sin análisis y conserva en su catálogo los hallazgos graves aceptados, con su motivo. La ficha de cada skill muestra un enlace al análisis completo en el repositorio de la base, que se puede leer sin instalar nada. En la base, la validación sigue exigiendo un análisis por versión, del mismo commit y huella; en un proyecto, su ausencia no es un error, y la validación dice que no los comprobó. Al traer el catálogo, se comprueban los análisis contra la base antes de aceptar cualquier cambio, pero no se guardan en el proyecto. Los proyectos que ya tienen análisis copiados pueden actualizarse sin pasos manuales, y antes de borrar algo se muestra y se confirma. Una prueba vigila el peso y falla si se pasa el tope. El tope de 200 KB no cambia, ninguna versión se borra del catálogo y no se relaja ninguna comprobación de seguridad."

## Contexto

La feature 006 fijó que un proyecto que no elige ninguna skill pese a lo más 200 KB más que antes del catálogo (su SC-003). Hoy pesa 198 KB más, y ninguna prueba vigila ese tope.

| Medida al 28-12-2026 | Peso |
| --- | --- |
| Lo que el catálogo agrega a un proyecto nuevo | 198,5 KB |
| De eso, los once análisis de seguridad | 73,8 KB |
| Sin los análisis | 124,6 KB |
| Lo que suma una versión nueva de una skill, en promedio | 8,7 KB: 6,7 del análisis y 2,0 de la ficha |

Medido sobre `a7313c4` contra `c30b88d`, la última versión sin catálogo, copiando la base como indica el README. 1 KB son 1.000 bytes.

El análisis sirve a quien decide si una versión entra al catálogo, y eso ocurre solo en la base. En un proyecto casi nadie lo lee, pero cumple una función: si alguien altera la ficha de una skill, deja de calzar con su análisis y la instalación se detiene. Esa protección tiene que mantenerse por otra vía.

| Momento | Hoy se compara con | Con este cambio |
| --- | --- | --- |
| Validar en la base | Los análisis de la base | Igual |
| Traer el catálogo a un proyecto | Los análisis de la base | Igual, sin guardarlos |
| Instalar o actualizar una skill en un proyecto | La copia del proyecto | Los análisis de la base, y si la base retiró esa versión |
| Validar en un proyecto | La copia del proyecto | Los que aún tenga. Si faltan, dice que no los comprobó |

## Clarifications

### Session 2026-12-28

Decisiones del dueño en ronda interactiva, antes de escribir la spec:

- Q: ¿Qué reemplaza, al instalar, la comparación con el análisis que el proyecto ya no tiene? → A: La comparación con el análisis publicado en la base. Si no coincide, o si la base no responde, no se instala nada.
- Q: ¿Cómo recibe el script nuevo un proyecto que ya tiene el catálogo? → A: Con una fusión documentada en el README, una sola vez. Traer el catálogo no reemplaza el script. Desde ahí, la limpieza de los análisis copiados no tiene pasos manuales.

Decisiones del dueño en `/speckit-clarify`:

- Q: ¿Cómo se instala una skill cuando el script no puede leer la base publicada, por ejemplo porque es privada? → A: La persona indica otra copia de la base al instalar o actualizar, igual que hoy al traer el catálogo. El plan muestra con cuál se comparó. El script sigue sin usar credenciales.
- Q: ¿Qué pasa al instalar una versión que la base ya retiró, si el catálogo del proyecto todavía la muestra vigente? → A: No se instala. Se muestra el motivo y se indica traer el catálogo y actualizar.
- Q: Si una ficha del catálogo del proyecto no coincide con la base, ¿qué se bloquea al instalar? → A: Todo, como hoy, aunque la ficha sea de una skill que no se pidió.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Partir un proyecto sin los análisis (Priority: P1)

Como persona que adopta la base, quiero que mi proyecto parta sin los análisis de skills que quizás nunca instale, y poder leerlos igual cuando me interesen, para no cargar en mi repositorio algo que solo se usa en la base.

**Why this priority**: Es el objetivo del cambio. Libera más de un tercio del peso permitido y detiene la parte que más crece.

**Independent Test**: Copiar la base a un proyecto vacío siguiendo el README, contar los análisis copiados, medir el peso y recorrer el catálogo sin red.

**Acceptance Scenarios**:

1. **Given** un proyecto vacío, **When** la persona copia la base como indica el README, **Then** el proyecto queda con 0 análisis y su catálogo tiene las mismas fichas que la base.
2. **Given** ese proyecto, sin red, **When** la persona lista las skills, ve una ficha, verifica o valida, **Then** todo funciona y nada falla porque falten los análisis.
3. **Given** ese proyecto, **When** la persona valida, **Then** el resultado es conforme y dice cuántos análisis no se comprobaron y dónde están.
4. **Given** una skill con hallazgos graves aceptados, **When** la persona ve su ficha en el proyecto, **Then** lee cada hallazgo aceptado con su motivo, sin abrir el análisis.
5. **Given** la ficha de cualquier skill, **When** la persona abre el enlace del análisis en un navegador, **Then** lee el análisis de esa versión exacta en el repositorio de la base, sin instalar nada.

---

### User Story 2 - Instalar con la misma protección (Priority: P1)

Como persona que instala una skill, quiero que se compruebe su análisis en la base antes de instalarla, para que una ficha alterada en mi proyecto no termine en una skill que nadie revisó.

**Why this priority**: Sin esto, quitar los análisis del proyecto relajaría una protección que hoy existe. Va junto con la historia 1.

**Independent Test**: En un proyecto sin análisis, alterar el commit y la huella de una ficha, intentar instalar esa skill y comprobar que nada cambió. Repetir con la base inaccesible.

**Acceptance Scenarios**:

1. **Given** un proyecto sin análisis y una ficha intacta, **When** la persona instala la skill, **Then** se comprueba contra la base antes de pedir confirmación, y el plan indica con qué base se comparó.
2. **Given** una ficha cuyo commit o huella no coincide con ningún análisis de la base, **When** la persona intenta instalar esa skill o cualquier otra, **Then** no se instala nada y el mensaje dice qué ficha no coincide.
3. **Given** una ficha a la que le falta un hallazgo grave aceptado, **When** la persona intenta instalar, **Then** no se instala nada y el mensaje nombra el hallazgo.
4. **Given** la base no responde, **When** la persona intenta instalar o actualizar, **Then** no se instala nada, el proyecto queda como estaba y el mensaje lo distingue de una ficha alterada.
5. **Given** una skill ya instalada e intacta, **When** la persona repite la instalación, **Then** no hace falta consultar la base.
6. **Given** una versión que la base retiró y que el proyecto todavía muestra vigente, **When** la persona intenta instalarla o actualizar a ella, **Then** no se instala, y el mensaje muestra el motivo e indica traer el catálogo y actualizar.
7. **Given** un proyecto cuya base es privada, **When** la persona instala indicando su clon de la base, **Then** la comparación se hace contra ese clon y el plan lo muestra.

---

### User Story 3 - Mantener la exigencia en la base (Priority: P1)

Como dueño de la base, quiero que ahí siga siendo obligatorio un análisis por versión, para que un análisis borrado o mal escrito no pase como si la base fuera un proyecto más.

**Why this priority**: Es el riesgo principal del cambio. Si la base se confunde con un proyecto, entrarían versiones sin análisis y nadie lo notaría.

**Independent Test**: En una copia completa de la base, borrar un análisis, luego todos, y luego alterar el commit de uno. Los tres casos deben fallar.

**Acceptance Scenarios**:

1. **Given** la base, **When** falta el análisis de una versión, **Then** la validación falla y nombra el archivo.
2. **Given** la base, **When** faltan todos los análisis, **Then** la validación falla por cada uno. No la toma por un proyecto.
3. **Given** la base, **When** un análisis no coincide en skill, commit o huella, o tiene un hallazgo grave sin aceptar, **Then** la validación falla igual que hoy.
4. **Given** una versión anterior o retirada que sigue en el catálogo, **When** se valida la base, **Then** su análisis se exige igual.

---

### User Story 4 - Actualizar un proyecto que ya tiene los análisis (Priority: P2)

Como dueño de un proyecto que copió la base con los análisis, quiero recibir el cambio sin borrar archivos a mano y sin perder nada por sorpresa.

**Why this priority**: Esos proyectos ya existen. Funcionan igual sin el cambio, así que no bloquea a las historias anteriores.

**Independent Test**: Tomar una copia hecha con cada versión publicada que ya trae el catálogo (`ddf08c5`, `de3950b` y `a7313c4`), seguir el README para traer el script nuevo, traer el catálogo y revisar el plan, la confirmación y el resultado.

**Acceptance Scenarios**:

1. **Given** un proyecto con análisis copiados, **When** la persona sigue el bloque del README que trae el script nuevo, **Then** no se agregan análisis y sus archivos adaptados se conservan.
2. **Given** ese proyecto, ya con el script nuevo, **When** la persona trae el catálogo, **Then** el plan muestra los análisis que se borrarán y no borra nada hasta que confirme, aunque el catálogo no tenga otros cambios.
3. **Given** un análisis que la persona modificó en su proyecto, **When** se muestra el plan, **Then** aparece señalado como distinto al de la base, para que decida antes de confirmar.
4. **Given** que la persona no confirma, **When** termina el comando, **Then** no cambió ningún archivo.
5. **Given** un proyecto que todavía usa el script anterior, **When** la persona trae el catálogo nuevo, instala o verifica, **Then** funciona como hoy, con sus análisis copiados.

---

### User Story 5 - Vigilar el peso (Priority: P3)

Como dueño de la base, quiero que una prueba falle cuando la copia pase el tope, para enterarme antes de publicar el cambio y no midiendo a mano.

**Why this priority**: Evita volver a este punto, pero no es necesaria para obtener el beneficio.

**Independent Test**: Ejecutar las pruebas con la base actual, que deben pasar, y con un archivo agregado que supere el tope, que deben fallar.

**Acceptance Scenarios**:

1. **Given** una copia dentro del tope, **When** se ejecutan las pruebas, **Then** pasan.
2. **Given** un cambio que lleva la copia sobre 200 KB, **When** se ejecutan las pruebas, **Then** fallan e indican el peso medido y el tope.
3. **Given** un análisis que vuelve a quedar dentro de la copia, **When** se ejecutan las pruebas, **Then** fallan aunque el peso siga bajo el tope.

### Edge Cases

- **Se corta la red mientras se trae el catálogo o se instala**: el proyecto queda como estaba, incluidos los análisis que aún tenga.
- **Se trae el catálogo desde una carpeta que es un proyecto y no la base**: se rechaza, porque no tiene los análisis con que comprobarlo.
- **Se trae el catálogo estando en la base**: nunca borra sus análisis.
- **Hay archivos propios en la carpeta de los análisis**: no se borran. El plan solo incluye los análisis que cita el catálogo del proyecto o el de la base.
- **El proyecto conserva solo algunos análisis**: los presentes se siguen comprobando, y uno que no calza con su ficha es un error. Los ausentes se informan como no comprobados.
- **La persona clonó o bifurcó la base completa**: esa copia es otra base. Conserva los análisis y se le exigen.
- **La base cambió de dirección**: el enlace y la comparación usan la dirección que declara el catálogo del proyecto. Si ya no responde, instalar se detiene, y el mensaje indica la dirección usada y cómo señalar otra copia de la base.
- **La base ya tiene una versión más nueva que el proyecto**: el análisis de la versión anterior sigue publicado, porque ninguna versión se borra. Instalar la versión que el proyecto eligió funciona. Esa diferencia no cuenta como ficha alterada.
- **Se piden varias skills y la base retiró una**: esa no se instala y las demás siguen su curso, como hoy con una retirada en el propio catálogo. Una ficha alterada, en cambio, detiene todo.
- **La base excluyó una skill que el proyecto todavía ofrece**: se trata igual que una retirada. En el catálogo, una skill excluida ya no tiene versiones, así que las del proyecto no se pueden comparar. Eso no cuenta como ficha alterada ni frena a las demás.
- **La base corrigió un análisis ya publicado**, por ejemplo con un hallazgo grave nuevo: la ficha del proyecto deja de coincidir sin que nadie la altere. Instalar se detiene igual, y se resuelve al traer el catálogo.
- **Alguien clona un proyecto cuya selección tiene una versión retirada en la base**: no puede instalarla hasta que el proyecto traiga el catálogo y actualice.
- **La copia de la base que se indica no tiene los análisis**: se rechaza, igual que al traer el catálogo.
- **Una skill excluida del catálogo**: su ficha también enlaza al análisis que explica la exclusión.

## Requirements *(mandatory)*

### Functional Requirements

**Copia a un proyecto**

- **FR-001**: Un proyecto nuevo, copiado como indica el README, MUST NOT recibir ningún análisis.
- **FR-002**: Toda ruta del README que lleve la base a un proyecto MUST dejar fuera los análisis: la copia inicial, sumar el catálogo, migrar desde Atlassian v1 y traer el script nuevo.
- **FR-003**: El catálogo del proyecto MUST conservar todas las fichas y versiones de la base, y cada hallazgo grave aceptado con su motivo y su fecha.

**Lectura de los análisis**

- **FR-004**: La ficha de cada skill MUST mostrar un enlace al análisis de esa versión en el repositorio de la base, legible en un navegador. Vale también para versiones anteriores, retiradas y skills excluidas.
- **FR-005**: El enlace MUST obtenerse de la dirección de la base que declara el catálogo, sin repetirla en otro lugar.
- **FR-006**: Ver una ficha MUST funcionar sin red.

**Validación**

- **FR-007**: En la base, la validación MUST exigir un análisis por versión y por skill excluida, con todas las comprobaciones que hace hoy.
- **FR-008**: En un proyecto, la validación MUST NOT fallar porque falte un análisis. MUST decir cuántos no comprobó y dónde están.
- **FR-009**: Un análisis presente en un proyecto MUST seguir comprobándose contra su ficha.
- **FR-010**: Distinguir la base de un proyecto MUST NOT depender de que los análisis existan. Borrar uno o todos en la base es un error.
- **FR-011**: Listar, ver una ficha, verificar, quitar y validar MUST funcionar en un proyecto sin análisis y sin red.

**Instalación y actualización de skills**

- **FR-012**: En un proyecto, antes de instalar o actualizar una skill, el script MUST comprobar cada ficha del catálogo del proyecto, no solo las pedidas: la base tiene un análisis de esa misma skill, commit y huella, y la ficha acepta sus hallazgos graves. Las skills que la base excluyó siguen FR-030. En la base usa sus propios análisis.
- **FR-013**: Si una ficha no pasa la comprobación o la base no responde, el script MUST NOT instalar ninguna skill y MUST dejar el proyecto como estaba. El mensaje distingue ambos casos, y en el primero nombra la ficha e indica traer el catálogo.
- **FR-014**: La comprobación MUST hacerse contra la base que declara el catálogo del proyecto, salvo que la persona indique otra. El plan muestra cuál se usó.
- **FR-015**: Si no hay nada que instalar, el script MUST NOT exigir acceso a la base.
- **FR-029**: Al instalar o actualizar, la persona MUST poder indicar otra copia de la base, con las mismas formas que acepta traer el catálogo. Vale solo para ese comando. El script MUST NOT pedir ni usar credenciales.
- **FR-030**: El script MUST NOT instalar una versión que la base tenga retirada, ni una skill que tenga excluida, aunque el catálogo del proyecto la muestre vigente. MUST mostrar el motivo e indicar cómo actualizar.

**Traer el catálogo**

- **FR-016**: Al traer el catálogo, el script MUST comprobar cada ficha contra los análisis de la base antes de mostrar el plan. Un solo incumplimiento detiene todo el cambio.
- **FR-017**: El script MUST NOT guardar análisis en un proyecto.
- **FR-018**: Un origen sin los análisis que cita su catálogo MUST rechazarse.
- **FR-019**: En la base, traer el catálogo MUST NOT borrar análisis.

**Proyectos que ya tienen los análisis**

- **FR-020**: Con el script nuevo, traer el catálogo MUST proponer el borrado de los análisis copiados, aunque el catálogo no tenga otros cambios. El plan los lista y señala los que difieren de los de la base.
- **FR-021**: El script MUST NOT borrar nada sin confirmación, ni borrar archivos que no sean análisis citados por el catálogo del proyecto o el de la base.
- **FR-022**: El README MUST explicar cómo trae el script nuevo un proyecto que ya tiene el catálogo, en un solo bloque para pegar y sin perder lo que ese proyecto adaptó.
- **FR-023**: El catálogo y los análisis de la base MUST seguir sirviendo a los proyectos que aún usan el script anterior.

**Peso**

- **FR-024**: Una prueba MUST medir cuánto agrega la base a un proyecto nuevo, con el mismo método de SC-003 de la feature 006, y fallar si pasa de 200 KB. El mensaje indica el peso y el tope.
- **FR-025**: Una prueba MUST fallar si la copia incluye algún análisis.
- **FR-026**: El tope de 200 KB MUST NOT cambiar, y ninguna versión MUST borrarse del catálogo para cumplirlo.

**Documentación**

- **FR-027**: El README MUST decir dónde están los análisis, qué se comprueba en la base y qué en un proyecto, que instalar necesita acceso a la base, cómo indicar otra copia si es privada, y que un retiro se detecta al instalar o al traer el catálogo.
- **FR-028**: Los artefactos de la feature 006 MUST quedar sin cambios, por ser registro histórico. Esta feature declara cuáles de sus reglas reemplaza. Entre ellas: guardar los análisis al traer el catálogo, consultar la base solo en ese momento, y enterarse de un retiro solo después de traerlo.

### Key Entities

- **Base**: el repositorio donde se mantiene el catálogo y se aprueba cada versión. Tiene todos los análisis. Una copia completa de la base, hecha por clon o bifurcación, también es una base.
- **Proyecto**: un repositorio que recibió la base siguiendo el README. Tiene el catálogo y no necesita los análisis.
- **Análisis**: el registro de seguridad de una versión exacta de una skill. Declara skill, commit, huella y hallazgos con su gravedad.
- **Ficha**: los datos de una skill en el catálogo. Cita su análisis y registra los hallazgos graves aceptados.
- **Dirección de la base**: el repositorio y la rama que declara el catálogo. De ahí salen el enlace y, si la persona no indica otra copia, la comparación.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un proyecto nuevo parte con 0 análisis y pesa a lo más 200 KB más que antes del catálogo, y al menos 60 KB menos que hoy.
- **SC-002**: Sumar una versión nueva de una skill agrega menos de 5 KB a un proyecto. Hoy son 8,7 KB en promedio.
- **SC-003**: En la base se detecta el 100 % de los casos provocados: borrar cada análisis por separado, borrarlos todos, y alterar skill, commit, huella o un hallazgo grave.
- **SC-004**: En un proyecto sin análisis y sin red, listar, ver las once fichas, verificar y validar terminan sin errores.
- **SC-005**: El 100 % de los enlaces de las fichas abre el análisis de esa versión exacta.
- **SC-006**: Con una ficha alterada (commit, huella o hallazgo aceptado), sea o no de la skill pedida, o con la base inaccesible, se instalan 0 skills y cambian 0 archivos.
- **SC-007**: Una copia hecha con `ddf08c5`, `de3950b` o `a7313c4` termina con 0 análisis después de seguir un solo bloque del README y traer el catálogo. Antes de confirmar cambian 0 archivos, y no se borra ningún archivo ajeno al catálogo.
- **SC-008**: Una copia hecha con cualquiera de esas tres versiones que no trae el script nuevo sigue pasando las mismas comprobaciones que hoy contra la base publicada.
- **SC-009**: La prueba de peso pasa con la base final y falla con un exceso provocado de 1 KB sobre el tope.
- **SC-010**: Todas las pruebas de la feature 006 que no se refieren a tener los análisis en el proyecto siguen pasando sin modificarse. Las que cambian quedan listadas con su motivo.
- **SC-011**: De una versión retirada o una skill excluida solo en la base se instalan 0, y el 100 % de los intentos muestra el motivo.
- **SC-012**: Con la base declarada inaccesible, indicar un clon de la base permite instalar, y una ficha alterada se detecta igual contra ese clon.

## Assumptions

- **Numeración**: es la 007. La 004 existe en otra máquina y todavía no se integra.
- **La base es pública.** Se comprobó el 28-12-2026: el enlace a un análisis abre sin sesión. Si alguien mantiene su propia base en un repositorio privado, el enlace pide iniciar sesión, y para instalar o traer el catálogo hay que indicar un clon: el script descarga siempre sin credenciales.
- **Instalar ya necesita red**, porque el contenido se descarga del repositorio original. Lo nuevo es que también tiene que responder la base, o que la persona indique un clon.
- **El script nuevo llega con un paso manual**, una vez por proyecto. "Sin pasos manuales" se cumple desde ahí, porque el script anterior no sabe reemplazarse a sí mismo.
- **La validación de un proyecto detecta menos que hoy.** Sin análisis no advierte por sí sola una ficha alterada. El dueño lo aceptó al pedir que diga que no los comprobó. La alteración se detecta al instalar, al actualizar o al traer el catálogo.
- **La comparación no protege contra quien también cambie la dirección de la base** en el catálogo del proyecto. Hoy tampoco hay protección en ese caso, porque podría alterar la ficha y su análisis a la vez. El plan muestra la dirección usada.
- **Indicar otra copia de la base es confiar en ella.** Ya es así al traer el catálogo. El script comprueba que tenga los análisis, no quién los escribió.
- **Tres versiones publicadas ya traen el catálogo**: `ddf08c5`, `de3950b` y `a7313c4`. El script, el catálogo y los análisis son idénticos en las tres; cambian otros textos de la base.
- **La prueba de peso se ejecuta a mano**, junto con las demás. El repositorio no tiene integración continua.
- **Los 60 KB de SC-001 y los 5 KB de SC-002** son propuesta del agente, a partir de las mediciones de Contexto. El dueño puede ajustarlos.

## Out of Scope

- Cambiar el tope de 200 KB o la línea base con que se mide.
- Resumir, acortar o reescribir los análisis existentes.
- Que traer el catálogo reemplace el script u otros archivos de la base.
- Avisar de un retiro sin que nadie instale, actualice o traiga el catálogo.
- Descargar la base con credenciales.
- Firmar el catálogo o los análisis.
- Agregar integración continua.
- Actualizar las versiones del catálogo, como la de HyperFrames publicada después.
- Reducir el peso del script o de otras partes de la base.
