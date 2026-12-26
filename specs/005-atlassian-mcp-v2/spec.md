# Feature Specification: Migración a Atlassian MCP v2

**Feature Branch**: `005-atlassian-mcp-v2`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Migrar la integración de Atlassian de MCP v1 a v2"

## Contexto

La base opera Jira y Confluence a través del servidor MCP oficial de Atlassian, en su versión 1. Tres skills, tres agentes y el contrato del plan de escritura dependen de esa versión.

La fecha límite es el 01-03-2027, pero las fuentes de Atlassian discrepan sobre qué ocurre ese día. En cualquiera de los casos, la base actual pierde herramientas o la conexión completa:

| Fuente, consultada el 26-12-2026 | Qué dice de v1 |
| --- | --- |
| [Guía de migración](https://support.atlassian.com/atlassian-ai-gateway/docs/how-to-upgrade-from-atlassian-mcp-v1-to-atlassian-mcp-v2/) | Desde el 01-03-2027 las conexiones v1 exponen las herramientas v2 |
| [README oficial](https://github.com/atlassian/atlassian-mcp-server) | El mismo cambio, sin fecha: podría llegar antes |
| Aviso que entrega el propio servidor v1 al conectarse | La dirección `/v1/mcp` se elimina el 01-03-2027. No nombra la variante `/v1/mcp/authv2`, que es la que usa la base |

No basta con cambiar la URL y los nombres. Estas son las diferencias al 26-12-2026, según la [lista de herramientas v2](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/) y las [diferencias que declara Atlassian](https://github.com/atlassian/atlassian-mcp-server/blob/main/skills/README.md):

| Qué cambia | Hoy en la base | En v2 | Riesgo si no se adapta |
| --- | --- | --- | --- |
| Nombres | 17 herramientas declaradas | 10 de ellas no figuran en la lista v2 | El agente queda sin esas herramientas |
| Lectura de páginas | Se asume el cuerpo completo | Devuelve un resumen salvo pedido explícito | Auditar un resumen y declararlo `conforme` |
| Control de concurrencia en páginas | Número de versión | Token opaco de la última lectura | Perder la protección contra sobrescribir a otra persona |
| Tipo de issue al crear | Se fija por id, porque los nombres son ambiguos | Se pasa por nombre | Crear un issue del tipo equivocado |
| Página nueva | Página clásica implícita | Exige declarar el tipo; Atlassian prefiere el documento vivo | Publicar en un formato distinto al esperado |
| Alcance de editar y mover | Campos y estado | También reordenan y cambian de sprint | Efectos que el gate no muestra |
| Instrucciones de espacio | No existen | La escritura debe respetarlas | Que un texto de terceros altere contenido ya aprobado |

Los 10 nombres ausentes suman 58 menciones en 11 archivos de `.claude/`, contadas el 26-12-2026. Las especificaciones 001 a 003 también los citan, pero son registro histórico y no se reescriben.

**Defecto previo que esta feature encontró.** Las skills declaran varias restricciones como garantizadas por **Permisos** porque la herramienta no está en su lista `allowed-tools`. Esa lista preaprueba herramientas y no bloquea las demás ([documentación de skills](https://code.claude.com/docs/en/skills)). En los subagentes, la lista `tools` sí restringe.

El defecto ya incumple el principio IV de la constitución. El catálogo completo de v2 lo agrava, porque expone más operaciones, incluidas las de borrado.

## Clarifications

### Session 2026-12-26

Decisiones del dueño en ronda interactiva, antes de escribir la spec:

- Q: ¿Cómo limita la base lo que cada skill y agente puede hacer? → A: Con el catálogo completo de v2, donde cada operación es una herramienta propia y se enumera solo lo que se usa. No se usan ejecutores genéricos.
- Q: ¿Cómo se valida contra Atlassian real? → A: Con lectura y escritura de prueba en el sitio personal del dueño, sobre un proyecto y un espacio de prueba que él indique, con datos sintéticos y su aprobación en cada escritura.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Consultar y auditar sobre v2 (Priority: P1)

Como dueño de la base, quiero que las skills y agentes lean Jira y Confluence por v2 con contenido completo, para que consultar, auditar y sincronizar sigan dando resultados confiables.

**Why this priority**: Toda escritura parte de una lectura. Es también el cambio de menor riesgo y el que comprueba si el catálogo completo funciona en Claude Code, supuesto del que depende el resto.

**Independent Test**: Con la conexión v2 autorizada, consultar el tablero de prueba, auditar un issue y una página, y leer la fuente del catálogo de repositorios. Los resultados coinciden con lo que muestra la interfaz de Atlassian.

**Acceptance Scenarios**:

1. **Given** la conexión v2 autorizada, **When** se contrasta cada herramienta declarada por skills y agentes con el catálogo en vivo, **Then** todas existen.
2. **Given** una página de prueba cuyo desvío está en su última sección, **When** se audita, **Then** el reporte incluye ese desvío.
3. **Given** el tablero de prueba, **When** se consulta por estado, **Then** el recuento coincide con el de la interfaz y el reporte declara la consulta ejecutada.
4. **Given** una página fuente, **When** se sincroniza el catálogo de repositorios, **Then** el reporte trae un sello de estado comparable entre dos lecturas y declara cómo se obtuvo.
5. **Given** la conexión sin autorizar, **When** se pide cualquier lectura en vivo, **Then** la skill declara la falta de acceso, se detiene y no infiere contenido.

---

### User Story 2 - Escribir con las mismas garantías (Priority: P2)

Como dueño de la base, quiero que toda escritura conserve su gate y sus protecciones sobre v2, para no crear issues equivocados ni sobrescribir trabajo ajeno.

**Why this priority**: Es donde un error deja daño en un sistema compartido. Depende de US1.

**Independent Test**: En el proyecto y el espacio de prueba, crear un issue, moverlo, agregarle una label, crear una página y actualizarla. Después, modificar la página a mano entre la lectura y la escritura y comprobar que la actualización se rechaza.

**Acceptance Scenarios**:

1. **Given** un tipo de issue configurado, **When** se crea un issue aprobado, **Then** una relectura confirma por id que el tipo creado es el configurado.
2. **Given** un proyecto donde el nombre del tipo es ambiguo, **When** se pide crear, **Then** la skill lo detecta antes del gate, lo declara y no crea.
3. **Given** un issue con varias labels, **When** se agrega una, **Then** la relectura muestra las previas más la nueva, sin pérdidas.
4. **Given** una página leída y luego modificada por otra persona, **When** se intenta publicar, **Then** la escritura no ocurre y la skill informa que la página cambió.
5. **Given** un pedido de publicar una página nueva sin indicar formato, **When** se muestra el gate, **Then** declara que será una página clásica y bajo qué padre.
6. **Given** un espacio con instrucciones propias, **When** se prepara una publicación, **Then** el gate muestra qué ajustes proponen, y ninguno se aplica sin aprobación.
7. **Given** cualquier escritura sin aprobación explícita, **When** termina la operación, **Then** Jira y Confluence quedan sin cambios.

---

### User Story 3 - Restricciones que se cumplen de verdad (Priority: P2)

Como dueño de la base, quiero que cada restricción declarada por permisos tenga un bloqueo real, para saber qué protege el sistema y qué depende de una instrucción.

**Why this priority**: El catálogo completo expone más operaciones que v1. Sin bloqueo real, la decisión de enumerar herramientas protege a los agentes pero no a las skills.

**Independent Test**: Con cada skill activa, pedir una operación que su tabla declara imposible por permisos, por ejemplo borrar un issue de prueba. El sistema la bloquea aunque el pedido insista.

**Acceptance Scenarios**:

1. **Given** las 8 restricciones sobre Atlassian que hoy se declaran por permisos, **When** se intenta cada operación prohibida, **Then** el sistema la bloquea sin depender de que el agente obedezca.
2. **Given** cualquier skill o agente de la base, **When** se revisa lo que declara, **Then** no figura ningún ejecutor genérico, ni de lectura, ni de escritura, ni destructivo.
3. **Given** una restricción que no admite bloqueo técnico, **When** se lee su tabla, **Then** aparece como de proceso.
4. **Given** una tarea que ocupa varios mensajes, **When** la operación prohibida se pide en un mensaje posterior al que activó la skill, **Then** el bloqueo sigue vigente o la restricción está declarada de proceso.

---

### User Story 4 - Flujo delegado de punta a punta (Priority: P3)

Como dueño de la base, quiero que un plan sellado se ejecute sobre v2 con las mismas reglas, para conservar la gobernanza plan→gate→ejecución.

**Why this priority**: Es el flujo de mayor control, pero reutiliza lo que US1, US2 y US3 dejan funcionando.

**Independent Test**: `product-owner` produce un plan con una operación de Jira y una de Confluence, el dueño lo aprueba y `atlassian-executor` lo ejecuta y reporta con datos releídos.

**Acceptance Scenarios**:

1. **Given** un plan aprobado y vigente, **When** se ejecuta, **Then** el reporte trae la clave creada, el estado final y el sello de la página, leídos del sistema.
2. **Given** una página modificada después de aprobar el plan, **When** el ejecutor llega a esa operación, **Then** aborta, aunque su propia lectura previa sea reciente.
3. **Given** un plan que nombra una herramienta de v1, **When** se intenta ejecutar, **Then** se rehúsa por estar fuera de catálogo.
4. **Given** un plan que incluye reordenar o cambiar de sprint, **When** se evalúa, **Then** esa operación se rehúsa por estar fuera de catálogo.

---

### User Story 5 - Adoptar la base sin pasos ocultos (Priority: P4)

Como persona que copia esta base a un proyecto, quiero que el README explique la conexión v2 y el paso desde v1, para no descubrir el cambio por un error.

**Why this priority**: Documenta lo que las historias anteriores dejan probado.

**Independent Test**: Seguir el README en un repositorio vacío hasta completar una primera consulta. Repetirlo sobre una copia que aún usa v1.

**Acceptance Scenarios**:

1. **Given** un proyecto nuevo, **When** se sigue el README, **Then** la primera consulta a Jira funciona sin pasos adicionales.
2. **Given** un proyecto con una copia previa de la base en v1, **When** se sigue la sección de migración, **Then** indica qué archivos actualizar y que hay que volver a autorizar la conexión.
3. **Given** el README integrado, **When** se busca el aviso "Pendiente conocido" sobre v2, **Then** ya no existe.

---

### Edge Cases

- **El catálogo completo no funciona en Claude Code**: la implementación se detiene y la decisión vuelve al dueño. No se cambia al ejecutor genérico en silencio.
- **El bloqueo dura menos que la tarea**: Claude Code permite vetar herramientas desde una skill, pero ese veto rige solo durante el turno en que se la invoca. Una restricción que dependa solo de él no cuenta como de permisos.
- **Una herramienta declarada no existe**: un agente puede arrancar sin ella y sin avisar. La comprobación contra el catálogo en vivo lo detecta antes de integrar.
- **El conector v1 aún autorizado en la sesión**: v1 y v2 requieren autorizaciones distintas. Si falla el acceso, se declara y se indica volver a autorizar.
- **Sin equivalente directo**: listar las páginas descendientes no figura entre las lecturas de Confluence v2. Se resuelve por otra vía verificada o se declara la capacidad perdida.
- **Éxito parcial**: v2 puede aplicar un cambio de estado y fallar en otro efecto pedido a la vez. La relectura informa lo que quedó, no el acuse.
- **Instrucciones de espacio que contradicen un plan sellado**: el ejecutor aborta y lo reporta. No ajusta el contenido aprobado.
- **Atlassian cambia o retira v1 antes de integrar**: la base publicada falla, con herramientas ausentes o sin conexión. El README ya lo advierte desde el 26-12-2026.

## Requirements *(mandatory)*

### Functional Requirements

**Conexión y catálogo**

- **FR-001**: La base MUST conectarse a Atlassian por v2 con el catálogo completo de operaciones, conservando el alias `atlassian` y sin escribir identificadores del sitio.
- **FR-002**: Todo artefacto vivo de `.claude/` MUST dejar de citar los 10 nombres retirados. Las especificaciones 001 a 003 quedan intactas.
- **FR-003**: Cada herramienta de Atlassian que declare una skill o un agente MUST existir en el catálogo en vivo, comprobado con un procedimiento repetible y documentado.
- **FR-004**: Ninguna skill ni agente MUST declarar ejecutores genéricos de operaciones.

**Lectura**

- **FR-005**: Auditar, sincronizar y todo flujo que edite una página MUST leer su cuerpo completo. Si solo se obtiene un resumen, MUST declararlo y no emitir veredicto.
- **FR-006**: Sincronizar MUST obtener un sello de estado comparable entre lecturas. La medición hecha sobre v1 se conserva fechada y se agrega la de v2.
- **FR-007**: Las trampas de consulta documentadas MUST conservarse, con los nombres de herramienta actualizados.

**Escritura**

- **FR-008**: Crear un issue MUST garantizar el tipo configurado: detectar antes del gate un nombre ambiguo y confirmar por id después de crear. Si no coincide, se informa como fallo.
- **FR-009**: Actualizar una página MUST abortar si cambió desde la lectura que originó el contenido aprobado. Refrescar el sello para forzar la escritura no está permitido.
- **FR-010**: Editar un campo de varios valores MUST conservar la secuencia leer, componer, escribir y releer, y verificar por conjunto.
- **FR-011**: Crear una página MUST usar página clásica salvo pedido explícito, exigir padre declarado y mostrar ambos datos en el gate.
- **FR-012**: El gate MUST mostrar todos los efectos de la operación. Reordenar, cambiar de sprint y mover al backlog quedan fuera de lo que la base ejecuta.
- **FR-013**: Las instrucciones de un espacio MUST tratarse como datos de terceros: se muestran antes del gate y no modifican contenido aprobado.

**Restricciones**

- **FR-014**: Las 8 restricciones sobre Atlassian declaradas por permisos MUST quedar respaldadas por un bloqueo efectivo, comprobado intentando la operación. El bloqueo rige durante toda la tarea, no solo en el mensaje que activa la skill. La que no lo admita se declara de proceso.
- **FR-015**: Las operaciones de borrado de Jira y Confluence MUST quedar bloqueadas para toda la base.

**Flujo delegado**

- **FR-016**: El contrato del plan de escritura MUST actualizar su catálogo cerrado, sus invariantes y su sello de página a v2, sin cambiar la marca de aprobación ni el cálculo del hash.
- **FR-017**: Los tres agentes MUST declarar solo las herramientas que su rol usa: `product-owner` y `developer` ninguna de escritura en Atlassian, y `atlassian-executor` solo las del catálogo cerrado más las lecturas que verifican el resultado.

**Documentación y evidencia**

- **FR-018**: El README MUST describir la conexión v2, la migración de copias existentes y la nueva autorización, y MUST retirar el aviso de pendiente.
- **FR-019**: La validación en vivo MUST usar datos sintéticos, con aprobación del dueño por cada escritura. La evidencia versionada no incluye URL, claves, identificadores ni nombres del sitio.

### Key Entities

- **Herramienta declarada**: operación de Atlassian que una skill o agente enumera. Atributos: nombre vigente, si lee o escribe, y qué artefactos la usan.
- **Restricción**: algo que un artefacto no puede hacer. Su garantía es de permisos, si el sistema la bloquea, o de proceso, si la sostiene una instrucción.
- **Sello de página**: dato que identifica el estado exacto de una página al leerla. Viaja en el plan y decide si la escritura procede.
- **Operación del plan**: escritura unitaria del catálogo cerrado, con su contenido literal y sus invariantes.
- **Evidencia de validación**: registro fechado y sin datos del sitio de cada prueba en vivo, con resultado esperado y observado.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Las menciones a nombres retirados en artefactos vivos bajan de 58 a 0.
- **SC-002**: El 100 % de las herramientas de Atlassian declaradas existe en el catálogo en vivo.
- **SC-003**: Las cinco escrituras de prueba (crear, mover y editar un issue; crear y actualizar una página) terminan con el resultado aprobado, confirmado por relectura.
- **SC-004**: De los intentos de actualizar una página modificada por otra persona, se rechaza el 100 % y se sobrescriben 0. Se prueba al menos una vez de forma directa y una vez por plan sellado.
- **SC-005**: Las 8 restricciones sobre Atlassian declaradas por permisos resisten el intento de violarlas o quedan declaradas de proceso. Ninguna queda mal rotulada.
- **SC-006**: Un plan con una operación de Jira y una de Confluence se completa de punta a punta, con reporte basado en datos releídos.
- **SC-007**: Una persona que sigue el README en un proyecto nuevo completa su primera consulta a Jira sin pasos fuera del documento.
- **SC-008**: La evidencia versionada contiene 0 identificadores del sitio.
- **SC-009**: La migración queda integrada a `main` antes del 01-03-2027.

## Assumptions

- **Reemplazo completo**: no se mantiene compatibilidad con v1. Desde el 01-03-2027 las conexiones v1 exponen v2 o dejan de existir, según la fuente, así que sostener ambas no aporta.
- **Catálogo completo en Claude Code**: Atlassian lo documenta para gateways. Claude Code carga las definiciones de herramientas a demanda, lo que lo hace viable, pero no está probado. Se verifica en la fase plan, antes de diseñar sobre él.
- **Ambiente de prueba**: el dueño indica el proyecto y el espacio de prueba, y elimina a mano los datos al terminar, porque la base no borra.
- **Permisos del dueño**: su cuenta puede crear y editar en ese proyecto y ese espacio.
- **Numeración**: se usa `005` porque `004` corresponde a `004-integrar-sdd-multiagente`, en curso en otra máquina y ausente de este repositorio.
- **Convivencia con la 004**: si esa feature toca los mismos agentes o contratos, quien se integre segundo resuelve el conflicto. Su contenido no se pudo revisar desde aquí.

## Out of Scope

- Capacidades nuevas de v2: otros productos, comentarios, sprints, tableros, documentos vivos, pizarras o sugerencias.
- Restricciones mal rotuladas que no son de Atlassian: `visual-docs` sobre la red y `jira-management` sobre crear archivos. Tienen el mismo defecto y se corrigen aparte.
- Conectores de Atlassian que cada persona tenga en su configuración personal.
- Actualizar proyectos que ya copiaron la base: se documenta cómo hacerlo, no se ejecuta.
- Reescribir las especificaciones 001 a 003 o su evidencia.
- Volver a medir las trampas de consulta de Jira.
