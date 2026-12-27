# Feature Specification: Catálogo de skills de terceros

**Feature Branch**: `006-catalogo-skills-externas`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Incorporar a la base un catálogo de skills de terceros instalables a pedido. Incluye archify, anatomy, hyperframes, hyperframes-cli, hyperframes-registry y media-use; systematic-debugging, verification-before-completion y test-driven-development de obra/superpowers; y skill-creator y webapp-testing de anthropics/skills. Cada skill declara repositorio original, commit fijo, licencia, requisitos y huella de integridad, en su última versión revisada. Quien adopta la base elige cuáles instalar, sin que las demás aumenten el peso del proyecto, y puede verificar y actualizar las instaladas. Se instala solo desde el repositorio original, nunca desde directorios como skills.sh, y ninguna entra al catálogo sin un análisis de seguridad registrado. Se delimita el uso de archify y anatomy frente a visual-docs, se evita que alguna skill reemplace el flujo de spec-kit y se resuelven los duplicados con plugins personales. El repositorio Skills de origen no se modifica."

## Contexto

La base trae skills propias para documentar, gestionar Jira y trabajar con spec-kit. No trae ninguna para depurar, probar, crear skills ni producir diagramas interactivos o video. Ya existen skills públicas que lo hacen, y sumarlas plantea dos problemas.

**Peso.** La carpeta `.claude/` pesa cerca de 1 MB y se copia completa a cada proyecto. Las once skills suman unos 57 MB, casi todo en dos de ellas:

| Skill | Para qué | Última versión al 26-12-2026 | Licencia | Peso |
| --- | --- | --- | --- | --- |
| `archify` | Diagramas interactivos y explicaciones de una página | v3.4.0 | Apache-2.0 | 26,3 MB |
| `anatomy` | Ilustraciones isométricas interactivas | `1482e84`, del 18-10-2026 | MIT | 26,4 MB |
| `hyperframes` | Video a partir de HTML | v0.10.75 | Apache-2.0 | 1,2 MB |
| `hyperframes-cli` | Línea de comandos de HyperFrames | v0.10.75 | Apache-2.0 | 136 KB |
| `hyperframes-registry` | Componentes listos para video | v0.10.75 | Apache-2.0 | 83 KB |
| `media-use` | Música, voz e imágenes para video | v0.10.75 | Apache-2.0 | 2,1 MB |
| `systematic-debugging` | Buscar la causa raíz antes de corregir | v7.1.0 | MIT | 28 KB |
| `test-driven-development` | Escribir la prueba antes del código | v7.1.0 | MIT | 17 KB |
| `verification-before-completion` | Probar antes de afirmar que algo está listo | v7.1.0 | MIT | 3 KB |
| `skill-creator` | Crear, probar y mejorar skills | `719bc4d`, del 22-12-2026 | Apache-2.0 | 219 KB |
| `webapp-testing` | Probar aplicaciones web en un navegador | `719bc4d`, del 22-12-2026 | Apache-2.0 | 21 KB |

Pesos y versiones medidos el 26-12-2026 sobre los repositorios originales: [archify](https://github.com/tt-a1i/archify), [anatomy](https://github.com/wheresryan22/anatomy), [hyperframes](https://github.com/heygen-com/hyperframes), [superpowers](https://github.com/obra/superpowers) y [skills de Anthropic](https://github.com/anthropics/skills). Son una referencia para dimensionar. La versión que entra al catálogo se fija al revisarla.

**Seguridad.** Una skill da instrucciones a un agente que puede ejecutar comandos. El 21-12-2026, [JFrog informó](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) de unas 10.000 skills maliciosas en el directorio skills.sh, con instalaciones que parecen infladas. La popularidad en un directorio no sirve como garantía.

## Clarifications

### Session 2026-12-26

Decisiones del dueño en ronda interactiva, antes de escribir la spec:

- Q: ¿Qué guarda en su git un proyecto que instala una skill? → A: Solo la selección, con la versión exacta de cada una. Cada persona las instala después de clonar.
- Q: ¿Qué hace el instalador si la persona ya tiene la misma skill como plugin personal? → A: Avisa y la omite en esa máquina, salvo que la persona confirme. La selección del proyecto no cambia.

### Session 2026-12-27

- Q: ¿Cómo entran al catálogo las skills de HyperFrames, que envían datos de uso y reportes a su fabricante? → A: Con esos envíos apagados por defecto. Encenderlos es una decisión explícita de la persona.
- Q: ¿Qué exige el catálogo cuando una skill descarga un programa al usarse? → A: Fijar la versión exacta en la ficha y ordenar que se use esa. El programa no se analiza por dentro, y la ficha lo dice.
- Q: ¿Qué skills se activan solas y cuáles solo con su comando? → A: `test-driven-development`, `skill-creator`, `archify` y `anatomy`, solo con su comando, porque se cruzan con spec-kit o con `visual-docs`. Las otras siete se activan solas.
- Q: ¿Cómo recibe los cambios del catálogo un proyecto que ya copió la base? → A: Con un comando a pedido, que muestra los cambios y espera confirmación. El catálogo se mantiene solo en la base.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Catalogar solo skills revisadas (Priority: P1)

Como dueño de la base, quiero que cada skill entre al catálogo con su origen, su versión exacta y un análisis de seguridad registrado, para saber qué estoy recomendando instalar.

**Why this priority**: Todo lo demás descansa en esta lista. Por sí sola ya sirve: indica qué versión de cada skill se revisó y con qué resultado.

**Independent Test**: Tomar una entrada del catálogo y, solo con sus datos, llegar al repositorio original, al commit exacto y al análisis de ese mismo commit.

**Acceptance Scenarios**:

1. **Given** el catálogo terminado, **When** se revisan las once skills pedidas, **Then** cada una tiene su ficha completa o figura como excluida con su motivo.
2. **Given** una ficha, **When** se compara el commit que declara con el que cubre su análisis, **Then** son el mismo.
3. **Given** un análisis con un hallazgo grave, **When** se intenta catalogar la skill, **Then** queda fuera hasta que el dueño acepte el riesgo por escrito, con su motivo.
4. **Given** una versión nueva de una skill catalogada, **When** se quiere adoptar, **Then** pasa por un análisis nuevo y por la aprobación del dueño antes de reemplazar a la anterior.
5. **Given** una skill cuya licencia cambió entre versiones, **When** se prepara la actualización, **Then** el cambio de licencia aparece en lo que el dueño aprueba.

---

### User Story 2 - Instalar solo las elegidas (Priority: P2)

Como persona que adopta la base, quiero elegir qué skills instalar y que mi equipo obtenga las mismas, para sumar capacidades sin cargar con las que no uso.

**Why this priority**: Es el beneficio visible de la feature. Depende de US1, porque solo se instala lo catalogado.

**Independent Test**: En un proyecto recién creado, instalar dos skills, subir los cambios y clonar el proyecto en otra carpeta. Con un solo comando, la copia queda con las mismas dos skills, idénticas.

**Acceptance Scenarios**:

1. **Given** un proyecto que copió la base y no eligió nada, **When** se revisa su contenido, **Then** no hay ninguna skill del catálogo instalada, solo sus fichas.
2. **Given** una skill elegida, **When** se pide instalarla, **Then** antes de descargar se informa su peso, licencia, requisitos y servicios externos.
3. **Given** una instalación terminada, **When** se revisa el git del proyecto, **Then** contiene la selección con su versión exacta y no el contenido de la skill.
4. **Given** un clon nuevo de un proyecto con selección, **When** la persona ejecuta la instalación, **Then** obtiene las mismas skills en la misma versión.
5. **Given** un contenido descargado que no coincide con la huella del catálogo, **When** se intenta instalar, **Then** no queda nada disponible para Claude Code y se informa el motivo.
6. **Given** una skill propia del proyecto con el mismo nombre, **When** se pide instalar la del catálogo, **Then** la propia no se toca y se informa el choque.
7. **Given** una skill que se apoya en otra del catálogo, **When** se pide instalarla sola, **Then** se informa cuál falta y se ofrece sumarla.
8. **Given** una skill que envía datos de uso o reportes a su fabricante, **When** se instala, **Then** esos envíos quedan apagados y se informa cómo encenderlos.
9. **Given** una skill que descarga un programa al usarse, **When** el agente lo ejecuta, **Then** usa la versión exacta de la ficha.

---

### User Story 3 - Verificar, actualizar y quitar (Priority: P3)

Como persona que usa skills instaladas, quiero saber si están intactas y al día, y poder actualizarlas o quitarlas, para no depender de copias alteradas ni olvidadas.

**Why this priority**: Cuida lo instalado en el tiempo. Requiere que US2 funcione.

**Independent Test**: Instalar dos skills, alterar un archivo de una y verificar. Después, traer un catálogo con una versión nueva de la otra, actualizarla y quitar la alterada.

**Acceptance Scenarios**:

1. **Given** skills instaladas sin cambios, **When** se verifican, **Then** cada una figura conforme y no se modifica ningún archivo.
2. **Given** una skill con un archivo cambiado, agregado o borrado, **When** se verifica, **Then** figura como modificada y se nombra el archivo.
3. **Given** un catálogo con una versión más nueva que la instalada, **When** se verifica, **Then** figura como desactualizada, con ambas versiones.
4. **Given** una skill desactualizada y sin cambios locales, **When** se actualiza, **Then** queda en la versión del catálogo y la selección del proyecto refleja el cambio.
5. **Given** una skill con cambios locales, **When** se pide actualizarla o quitarla, **Then** no se pierde nada sin confirmación explícita.
6. **Given** una skill sin cambios locales, **When** se quita, **Then** desaparecen su copia y su línea en la selección, y nada más cambia.
7. **Given** una skill que el catálogo retiró por seguridad, **When** se verifica, **Then** figura como retirada, con el motivo.
8. **Given** una base con un catálogo más nuevo que el del proyecto, **When** la persona pide traerlo, **Then** ve las altas, los cambios de versión y los retiros, y nada se aplica hasta que confirma.

---

### User Story 4 - Convivir con lo que ya existe (Priority: P3)

Como dueño de la base, quiero que las skills externas no compitan con las propias, con spec-kit ni con plugins personales, para que sumar una no cambie cómo se trabaja.

**Why this priority**: Varias skills se activan solas y tienen su propia forma de trabajar. Sin límites, podrían saltarse el control por fases de la base.

**Independent Test**: Con las skills de método instaladas, pedir una feature en lenguaje natural y comprobar que ninguna fase parte sola. Después, repetir la instalación en una máquina que tiene una de ellas como plugin.

**Acceptance Scenarios**:

1. **Given** las tres skills de superpowers y `skill-creator` instaladas, **When** se describe una feature sin escribir un comando de spec-kit, **Then** el agente propone el comando y espera, sin crear planes ni archivos.
2. **Given** una fase de implementación en curso, **When** se activa una skill de método, **Then** ayuda dentro de esa fase y no crea una spec, un plan ni una lista de tareas paralelos.
3. **Given** un pedido de sitio de revisión técnica, de diagrama suelto o de ilustración isométrica, **When** se consulta el criterio de elección, **Then** señala una sola skill para cada caso.
4. **Given** una persona que ya tiene la skill como plugin o como skill personal, **When** instala la selección del proyecto, **Then** se le avisa, esa skill se omite en su máquina, y ni la selección ni su configuración personal cambian.
5. **Given** ese mismo aviso, **When** la persona confirma que la quiere igual, **Then** se instala y se le explica cuál de las dos copias se usará.
6. **Given** una skill externa instalada, **When** alguien quiere saber de dónde viene, **Then** la encuentra en el catálogo por su nombre original.
7. **Given** `archify`, `anatomy`, `test-driven-development` y `skill-creator` instaladas, **When** se hace un pedido relacionado sin escribir su comando, **Then** el agente no las activa y, si el criterio las señala, sugiere el comando.

---

### User Story 5 - Adoptar el catálogo sin pasos ocultos (Priority: P4)

Como persona que copia esta base, quiero que el README explique cómo elegir, instalar y mantener estas skills, para no tener que leer su código ni buscar en otros sitios.

**Why this priority**: Documenta lo que las historias anteriores dejan probado.

**Independent Test**: Seguir el README en un proyecto vacío hasta usar una skill instalada, sin consultar otra fuente.

**Acceptance Scenarios**:

1. **Given** un proyecto nuevo, **When** se sigue el README, **Then** la persona elige, instala y usa una skill sin pasos adicionales.
2. **Given** una base en la que su dueño instaló skills para sí, **When** otra persona la copia, **Then** esas skills no llegan al proyecto nuevo.
3. **Given** la documentación, **When** se buscan los límites del control de seguridad, **Then** dice qué se revisó y qué no.

---

### Edge Cases

- **El repositorio original desaparece o borra el commit**: la instalación falla con un mensaje claro, no busca otra fuente y deja intacto lo ya instalado.
- **Se corta la red a mitad de camino**: no queda una skill a medias.
- **La última versión no aprueba el análisis**: se cataloga la más reciente que sí lo apruebe. Si ninguna lo hace, la skill queda excluida y el dueño lo sabe.
- **La skill descarga cosas al usarla**: el commit fijo no cubre lo que la skill baja después, como un programa desde npm. La ficha fija la versión de ese programa y declara que no se analizó por dentro, porque ahí termina la garantía del catálogo.
- **Una skill cita a otra con el nombre de su plugin**: `systematic-debugging` nombra a sus compañeras como `superpowers:...`, un nombre que no existe si se instalan sueltas. Además, `test-driven-development` se usa solo con su comando, así que el agente no puede activarla desde ahí. La ficha advierte ambas cosas.
- **Una skill personal con el mismo nombre**: Claude Code usa la personal y no la del proyecto ([documentación de skills](https://code.claude.com/docs/en/skills)). Instalarla no tendría efecto, así que se trata como duplicado.
- **No se puede saber si existe un duplicado**: se informa que no se comprobó, en vez de afirmar que no hay.
- **Falta un requisito en la máquina**: se informa cuál. La base no lo instala.
- **Sesiones en la nube o sin red**: las skills no están disponibles hasta instalarlas, porque su contenido no viaja en git. El README lo dice.
- **Un problema de seguridad aparece después de catalogar**: la ficha se marca como retirada. Cada proyecto se entera cuando trae el catálogo nuevo y verifica, no antes. El README lo dice.
- **No se puede traer el catálogo nuevo**: el del proyecto queda como estaba y se informa el motivo.
- **El proyecto cambió su copia del catálogo**: se avisa antes de reemplazarla, porque esos cambios se perderían.
- **La persona tiene como plugin una skill que se usa solo con su comando**: el límite de Claude Code no alcanza a los plugins ([documentación de skills](https://code.claude.com/docs/en/skills)). En esa máquina, el plugin puede activarse solo y lo único que lo contiene es la instrucción de FR-026. El aviso de duplicado lo dice.

## Requirements *(mandatory)*

### Functional Requirements

**Catálogo**

- **FR-001**: El catálogo MUST incluir una ficha por cada una de las once skills pedidas, con: para qué sirve, repositorio original y ubicación dentro de él, commit completo, versión publicada si existe, licencia, requisitos, peso, skills en las que se apoya, huella de integridad y análisis que la respalda.
- **FR-002**: Cada ficha MUST declarar los servicios y cuentas externas que la skill puede usar, los datos que envía por su cuenta, si se activa sola o solo con su comando, y lo que descarga al usarse y queda fuera del commit fijo. De cada programa descargado indica la versión exacta y que no se analizó por dentro.
- **FR-003**: Cada skill MUST catalogarse en la última versión disponible al momento de revisarla. Si no aprueba, en la más reciente que sí. Si ninguna aprueba, se registra como excluida con su motivo.
- **FR-004**: La base MUST NOT incluir el contenido de las skills ni traer ninguna instalada.
- **FR-005**: El catálogo MUST poder marcar una ficha como retirada, con fecha y motivo. Una skill retirada no se puede instalar.

**Seguridad**

- **FR-006**: Ninguna skill MUST entrar al catálogo ni cambiar de versión sin un análisis de seguridad registrado sobre ese commit exacto.
- **FR-007**: El análisis MUST cubrir todo el contenido que se instala y buscar al menos: código que se ejecuta, conexiones de red, descarga y ejecución de contenido remoto, acceso a secretos, envío de datos a terceros e instrucciones que alteren permisos o reglas del agente.
- **FR-008**: El análisis MUST hacerse sin ejecutar el código de la skill.
- **FR-009**: El registro MUST decir qué commit se analizó, cuándo, con qué medios, qué se encontró, con qué gravedad y qué se decidió. También MUST decir qué no se revisó.
- **FR-010**: El dueño MUST aprobar cada alta y cada cambio de versión. Un hallazgo grave bloquea la entrada, salvo que el dueño lo acepte por escrito con su motivo. Es grave todo lo que permita ejecutar código que la ficha no declara, leer secretos, enviar datos a terceros sin avisar o alterar permisos o reglas del agente.
- **FR-011**: La licencia MUST verificarse en el repositorio original para la versión catalogada. Todo cambio de licencia se muestra antes de aprobar una actualización.
- **FR-033**: Todo programa que una skill descarga al usarse MUST ejecutarse en la versión exacta de su ficha. Cambiar esa versión requiere la aprobación del dueño, igual que cambiar la de la skill.
- **FR-034**: Los datos de uso y reportes que una skill envía a su fabricante MUST quedar apagados por defecto en el proyecto. Encenderlos es una decisión explícita de la persona, y la ficha explica cómo. Si una skill no permite apagarlos, se trata como hallazgo grave.

**Instalación**

- **FR-012**: La persona MUST poder ver el catálogo e instalar una, varias o todas las skills. Nada se instala sin un pedido explícito.
- **FR-013**: La instalación MUST obtener el contenido solo del repositorio original y del commit del catálogo. No usa directorios de skills como skills.sh, ni ramas o etiquetas que puedan cambiar.
- **FR-014**: La instalación MUST comprobar la huella de todo el contenido antes de dejarlo disponible para Claude Code. Si no coincide, no instala nada y lo informa.
- **FR-015**: Una instalación que falla MUST dejar el proyecto como estaba.
- **FR-016**: La instalación MUST NOT sobrescribir una skill que no haya instalado ella.
- **FR-017**: El proyecto MUST versionar solo su selección, con la versión exacta de cada skill. El contenido instalado queda fuera de git, y un único comando lo reproduce en otro clon.
- **FR-018**: El contenido instalado MUST ser idéntico al original e incluir su licencia. Si la licencia vive fuera de la carpeta de la skill, se agrega y la ficha lo declara.
- **FR-019**: Antes de descargar, la instalación MUST informar peso, licencia, requisitos, servicios externos, datos que la skill envía y skills relacionadas que falten.

**Verificación y mantención**

- **FR-020**: La verificación MUST clasificar cada skill de la selección como conforme, modificada, faltante, omitida por duplicado, desactualizada o retirada. Compara con el catálogo que tiene el proyecto e informa de qué fecha es. No modifica nada y funciona sin red.
- **FR-021**: La actualización MUST llevar la skill solo a la versión del catálogo, mostrando antes la versión actual, la nueva y cualquier cambio de licencia.
- **FR-022**: Quitar una skill MUST borrar solo lo que la instalación creó y sacarla de la selección.
- **FR-023**: Actualizar o quitar una skill con cambios locales MUST pedir confirmación explícita antes de perderlos.
- **FR-036**: Un comando MUST traer al proyecto el catálogo vigente de la base, solo cuando la persona lo pide. Muestra altas, cambios de versión, cambios de licencia y retiros, y no aplica nada sin confirmación. No modifica la selección ni las skills instaladas.

**Convivencia**

- **FR-024**: Si la persona ya tiene la misma skill como plugin o como skill personal, la instalación MUST avisar y omitirla en esa máquina, salvo confirmación. La selección del proyecto no cambia. Si no se pudo comprobar, se informa.
- **FR-025**: La instalación MUST NOT modificar plugins, skills ni configuración personales.
- **FR-026**: La base MUST establecer que spec-kit y sus reglas prevalecen sobre cualquier skill externa. Ninguna inicia una fase, crea specs, planes o tareas paralelos, ni produce artefactos sustantivos fuera del flujo. Esto incluye crear skills con `skill-creator`.
- **FR-035**: `test-driven-development`, `skill-creator`, `archify` y `anatomy` MUST usarse solo cuando la persona escribe su comando. Este límite lo sostiene la configuración de Claude Code del proyecto, no solo una instrucción. Las otras siete pueden activarse solas.
- **FR-027**: La base MUST declarar si cada límite de convivencia lo sostiene un bloqueo del sistema o una instrucción, según el principio IV de la constitución.
- **FR-028**: La base MUST fijar en un solo lugar cuándo usar cada skill visual, y las demás menciones lo citan. Cuando el criterio señala `archify` o `anatomy`, el agente sugiere su comando:

  | Necesidad | Skill |
  | --- | --- |
  | Sitio de varias páginas para revisar una solución técnica, con diagramas y wireframes | `visual-docs` |
  | Un diagrama interactivo suelto o una explicación de una página | `archify` |
  | Una ilustración que explica un concepto como objeto físico | `anatomy` |
  | Un pedido visual sin formato indicado, para revisión técnica | `visual-docs` |

- **FR-029**: La regla de nomenclatura MUST reconocer las skills de terceros como categoría propia: conservan su nombre, su idioma y su estilo originales, y el catálogo permite identificar su origen. Lo que el agente produzca con ellas sigue las reglas de la base.

**Documentación y límites**

- **FR-030**: El README MUST explicar cómo elegir, instalar, verificar, actualizar y quitar skills, cómo traer los cambios del catálogo, cuáles se usan solo con su comando, cómo encender los datos de uso, qué hacer al clonar un proyecto y los límites del control de seguridad.
- **FR-031**: Copiar la base a un proyecto nuevo MUST NOT llevar las skills que su dueño tenga instaladas ni su selección.
- **FR-032**: El repositorio `Skills` de origen MUST quedar sin cambios. Los artefactos versionados no citan rutas locales ni datos de la configuración personal del dueño.

### Key Entities

- **Ficha de catálogo**: descripción de una skill externa revisada. Reúne origen, versión exacta, licencia, requisitos, dependencias, programas que descarga, datos que envía, forma de activación, huella y estado (vigente, excluida o retirada).
- **Análisis de seguridad**: registro fechado de la revisión de un commit. Respalda exactamente una versión de una ficha.
- **Selección del proyecto**: lista versionada de las skills que un proyecto eligió, con su versión exacta. Es igual para todo el equipo.
- **Skill instalada**: copia local e idéntica al original, fuera de git, que se puede comparar con su huella.
- **Huella de integridad**: valor que cambia si cambia, se agrega o se borra cualquier archivo de la skill.
- **Duplicado**: skill de la selección que la persona ya tiene por un plugin o en su configuración personal.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Las once skills pedidas tienen ficha completa o un motivo de exclusión registrado. Ninguna queda sin resolver.
- **SC-002**: El 100 % de las fichas vigentes tiene un análisis del mismo commit y la aprobación del dueño.
- **SC-003**: Un proyecto que no elige ninguna skill pesa a lo más 200 KB más que con la base actual.
- **SC-004**: Con las once skills instaladas, el git del proyecto crece menos de 20 KB.
- **SC-005**: Un segundo clon reproduce la selección con un solo comando, y el 100 % de los archivos es idéntico al original.
- **SC-006**: Al cambiar, agregar o borrar un archivo, la alteración se detecta en el 100 % de las pruebas, tanto al instalar como al verificar.
- **SC-007**: En las fallas provocadas (huella distinta, commit inexistente y corte de red) quedan 0 skills a medias y 0 cambios en lo ya instalado.
- **SC-008**: Con un plugin personal equivalente activo, se instalan 0 duplicados sin confirmación.
- **SC-009**: En cinco pedidos de feature en lenguaje natural, con las skills de método instaladas, se inician 0 fases de spec-kit y se crean 0 planes paralelos.
- **SC-010**: Diez pedidos visuales de ejemplo tienen, cada uno, una sola skill recomendada según el criterio.
- **SC-011**: Una persona que sigue el README instala y usa una de las skills de menos de 1 MB en menos de 5 minutos, sin contar la instalación de requisitos.
- **SC-012**: El repositorio `Skills` de origen termina con 0 archivos modificados.
- **SC-013**: Con las skills de HyperFrames recién instaladas y sin configuración adicional, crear un video de prueba envía 0 datos de uso y 0 reportes al fabricante.
- **SC-014**: En esa misma prueba, el 100 % de las ejecuciones del programa descargado usa la versión de la ficha.
- **SC-015**: En ocho pedidos en lenguaje natural, dos por cada skill de uso por comando, el agente activa 0 de ellas.
- **SC-016**: Al traer un catálogo que retira una skill instalada, la verificación siguiente la muestra como retirada. Antes de confirmar hay 0 archivos modificados.

## Assumptions

- **Última versión revisada**: es la que está disponible cuando se hace el análisis, no la de la tabla de Contexto. Actualizar el catálogo después es una decisión del dueño, no un proceso automático.
- **HyperFrames sin `brag`**: las cuatro skills se conservan aunque `brag` quedó fuera. Ninguna la menciona en v0.9.9, la versión del repositorio de origen. Se vuelve a comprobar en la que se catalogue.
- **Hallazgos ya vistos**: al leer las instrucciones de las versiones del 26-12-2026 aparecieron cuatro puntos que el análisis debe resolver. HyperFrames ejecuta su programa sin fijar versión y envía datos de uso y reportes. `archify` consulta si hay versiones nuevas y ofrece actualizarse por fuera del catálogo. Además, si la persona se lo pide, escribe en el archivo de reglas personales del agente. Esto último calza con la definición de hallazgo grave de FR-010, así que requiere la decisión del dueño.
- **Copia idéntica**: se prefiere no adaptar el contenido de las skills, porque así la huella se puede comparar con el original. Las indicaciones propias viven en la base.
- **Medio de análisis**: se elige en la fase plan. [SkillSpector](https://github.com/NVIDIA/SkillSpector), de NVIDIA, es candidato. Instalarlo ejecuta software de terceros, así que requiere aprobación previa del dueño.
- **Entorno**: Claude Code en macOS o Linux, con acceso a GitHub. Otros agentes y Windows no se prueban.
- **Requisitos de cada skill**: Node, FFmpeg, Chrome o Python los instala la persona. La base solo los informa.
- **Numeración**: se usa `006` porque `004` corresponde a `004-integrar-sdd-multiagente`, en curso en otra máquina y ausente de este repositorio.
- **Convivencia con la 004**: si esa feature toca las mismas reglas o el README, quien se integre segundo resuelve el conflicto.

## Out of Scope

- `brag` y las doce skills de ElevenLabs, descartadas por el dueño.
- Otras skills conocidas, como `grill-me`, `security-audit` o el plugin superpowers completo. Podrán sumarse después por el mismo camino.
- Instalar, desactivar o configurar plugins personales.
- Publicar un directorio o marketplace propio.
- Actualizaciones automáticas o avisos de versiones nuevas.
- Que un proyecto agregue skills propias al catálogo. Las altas se hacen en la base.
- Analizar por dentro los programas que las skills descargan al usarse.
- Traducir, adaptar o mejorar las skills de terceros.
- Evaluar la calidad de lo que cada skill produce.
