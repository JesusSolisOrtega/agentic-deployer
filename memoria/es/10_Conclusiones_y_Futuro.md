# Capítulo 10. Conclusiones, Limitaciones y Trabajo Futuro

La integración de modelos de lenguaje de gran escala (LLM, *Large Language Models*) en la automatización de operaciones de infraestructura (*Platform Engineering*) exige salvaguardas arquitectónicas estrictas que mitiguen su inherente naturaleza estocástica. El presente Trabajo de Fin de Máster ha abordado este desafío mediante el diseño, implementación y evaluación de una arquitectura desacoplada orientada a garantizar la validación determinista de invariantes, la trazabilidad transaccional y el gobierno mediante supervisión humana en el ciclo de aprovisionamiento de servicios.

A continuación, se exponen las conclusiones fundamentales derivadas de la validación empírica del sistema, las limitaciones inherentes al alcance del prototipo desarrollado y la hoja de ruta estratégica para su evolución futura.

## 10.1. Conclusiones

La conceptualización, el desarrollo y la evaluación empírica del sistema *Agentic Deployer* han validado la viabilidad técnica de intermediar peticiones de infraestructura en lenguaje natural mediante agentes inteligentes, siempre que su actuación quede estrictamente confinada dentro de un perímetro arquitectónico determinista. Las conclusiones fundamentales derivadas de esta investigación se articulan en los siguientes ejes:

### 10.1.1. Matriz de Cumplimiento y Trazabilidad de Objetivos

Para certificar formalmente la correspondencia entre los compromisos técnicos iniciales y los resultados alcanzados, la Tabla 36 sintetiza la matriz de trazabilidad biunívoca entre los cinco objetivos específicos (*O*₁ a *O*₅) definidos en la Sección 1.3.2, los requisitos funcionales y no funcionales asociados, los componentes de software materializados y la evidencia empírica que valida su cumplimiento:

| Objetivo Específico | Requisitos Vinculados | Artefactos e Implementación | Evidencia Empírica de Validación | Grado de Consecución |
|---|---|---|---|:---:|
| ***O*₁: Núcleo Hexagonal Desacoplado (*Ports & Adapters*)** | RNF-02, RNF-04 | Dominio inmutable Pydantic, casos de uso puros y validador `SecurityContextValidator` (Cap. 5, §5.1-5.4). | Aislamiento verificado ante inyección de parámetros no conformes (§9.2.2) y 100% de cobertura en tests unitarios. | **100% (Completado)** |
| ***O*₂: Servidor de Herramientas Estándar (MCP)** | RF-03, RNF-01 | Servidor MCP autónomo con transportes `stdio` y *Streamable HTTP* (OAuth 2.1), consumido por el propio chat como cliente MCP (Cap. 6, §6.1). | Certificación de interoperabilidad externa mediante **MCP Inspector** oficial y desacoplamiento verificado de APIs propietarias (§9.1, §10.1.3). | **100% (Completado)** |
| ***O*₃: Orquestador Agéntico ReAct con *Feedback Loop*** | RF-02, RNF-04 | Orquestador `AgentOrchestrator` con bucle ReAct multiproveedor, recuperación de llamadas escritas como texto y comprobación determinista de veracidad (`grounding.py`) (Cap. 6, §6.2). | Evaluación funcional con 24 modelos: 15 aciertan las 24 conversaciones, y siete lo hacen atendiendo además la parte legítima de la inyección: los tres modelos de Claude, Gemini 3.1 Flash-Lite, Command R+ y dos modelos locales, Granite 4.0 H-Tiny (1,4–1,6 s de mediana) y LFM3, ambos en todas las ejecuciones (§9.3.2). En el diseño final, `qwen2.5:7b` pregunta cuando faltan datos (§9.4). | **100% (Completado)** |
| ***O*₄: Rutas Doradas (*Golden Paths*) Declarativas** | RF-01, RF-03 | Plantillas de Kubernetes pre-auditadas (`Deployment`, `Service`, `Ingress`) y adaptador `FakeK8sAdapter` (Cap. 5, §5.5; Anexo A). | Generación determinista libre de alucinaciones en los 4 casos de estudio prácticos (§9.2) y validación sintáctica de manifiestos. | **100% (Completado)** |
| ***O*₅: Gobernanza de Seguridad *Human-In-The-Loop* (HITL)** | RF-04, RF-05, RNF-03 | Máquina de Estados Finita (FSM), persistencia SQLite ACID, panel web de operaciones (HTML/JS servido por FastAPI) y seguimiento del estado en el chat (Cap. 7, §7.1-7.4). | Ninguna solicitud llega al adaptador sin aprobación; 0 imágenes inseguras en 2.160 conversaciones (§9.3.2); reducción estimada del 98,5% en el *Time-To-Market* y del tiempo activo del técnico de 30 a 2 minutos (§9.5). | **100% (Completado)** |
<p align="center"><i><b>Tabla 36:</b> Matriz de trazabilidad y grado de cumplimiento de los objetivos específicos del proyecto.</i></p>

### 10.1.2. Síntesis de Contribuciones Tangibles de Ingeniería

Como resultado del desarrollo y validación experimental del sistema, el presente Trabajo de Fin de Máster aporta a la comunidad académica y profesional los siguientes activos y contribuciones metodológicas:

1. **Arquitectura de Perímetro Determinista para Agentes de Infraestructura:** Especificación y validación de un patrón arquitectónico hexagonal que desacopla estrictamente el razonamiento probabilístico de los modelos de lenguaje respecto a la capa de ejecución física, confinando el estocasticismo mediante validadores de invariantes en el núcleo.
2. **Servidor FastMCP Autónomo e Interoperable para Operaciones de TI:** Implementación de referencia de un servidor compatible con el estándar abierto *Model Context Protocol* (MCP) que expone operaciones de infraestructura de un CPD universitario (`deploy_congress_web`, `deploy_department_cms`, `deploy_python_app`, `deploy_static_website`, `deploy_database`), validado externamente mediante la herramienta oficial *MCP Inspector*.
3. **Patrón de Desacoplamiento de Estado Conversacional (*Stateful Slot Filling*):** Demostración empírica de una técnica de ingeniería que segrega la extracción semántica puntual del seguimiento transaccional del diálogo mediante una FSM determinista, elevando la fiabilidad de modelos locales de 7B parámetros del 0% al 100% en flujos multi-turno complejos.
4. **Marco de Aseguramiento de Calidad Híbrido para Sistemas con IA:** Metodología integral de verificación que trasciende la cobertura tradicional de código mediante la combinación sinérgica de *Property-Based Testing* (Hypothesis), Pruebas Metamórficas y *Mutation Testing* (Mutmut), identificando fallas de resiliencia lógica que pasan desapercibidas ante suites unitarias convencionales.
5. **Catálogo de Evaluación Empírica Multi-Modelo y Reproducible:** Banco de pruebas sistemático y conjunto de trazas experimentales sobre 8 familias de modelos neuronales (locales en Ollama, LPUs en Groq y comerciales en la nube), estableciendo directrices empíricas para la adopción de agentes soberanos (*Zero Data Retention*) en el sector público.

### 10.1.3. Superación del Acoplamiento a Proveedores Propietarios (*Vendor Lock-In*) mediante MCP

La adopción estratégica del protocolo **Model Context Protocol (MCP)** [13] para aislar el catálogo de operaciones del Servicio de Informática y Comunicaciones (SIC) ha permitido desacoplar formalmente la especificación de herramientas respecto a las interfaces de programación de aplicaciones (APIs) propietarias de los proveedores de IA. Se ha verificado empíricamente la factibilidad de estructurar un catálogo de capacidades operativas interoperable y modular. El servidor FastMCP desarrollado expone contratos dinámicos autogenerados mediante introspección estática de tipos, garantizando compatibilidad con cualquier motor cognitivo compatible con el estándar.

Este desacoplamiento se constató empíricamente en dos ámbitos complementarios:
1. **Sustitución transparente del motor de inferencia:** La implementación del cliente nativo `OllamaLLMClient` (Sección 6.2.1) permitió reemplazar el modelo comercial de OpenAI por un modelo de código abierto ejecutado en infraestructura local (`qwen2.5:7b`), sin requerir modificaciones en la lógica de dominio hexagonal ni en las definiciones de herramientas del servidor MCP.
2. **Interoperabilidad externa certificada:** La conformidad del servidor se evaluó formalmente mediante la herramienta de inspección oficial del protocolo (**MCP Inspector**). Ejecutándose de forma independiente a la interfaz gráfica Streamlit, la herramienta descubrió (`tools/list`) e invocó correctamente las capacidades del catálogo del SIC a través del canal de comunicación estándar (`stdio`); Claude Code lo usó del mismo modo en la evaluación funcional del Capítulo 9, confirmando que el servidor constituye un activo reutilizable por clientes y herramientas de auditoría externas.

### 10.1.4. La Arquitectura Hexagonal como Perímetro Determinista de Contención

Uno de los hallazgos centrales de este trabajo radica en la eficacia demostrada por la Arquitectura Hexagonal (*Ports and Adapters*) [20] para confinar y neutralizar las anomalías estocásticas y alucinaciones de los modelos de lenguaje. Al exigir que toda propuesta de inferencia atraviese los contratos de un modelo de dominio inmutable y fuertemente tipado (`Pydantic`) evaluado por un validador determinista (`SecurityContextValidator`), la estocasticidad del modelo queda interceptada antes de alcanzar los adaptadores de infraestructura física.

El sistema asume metodológicamente la falibilidad del LLM: intercepta las propuestas no conformes y reinyecta las excepciones estructuradas en el contexto conversacional (*Feedback Loop*), habilitando una autocorrección asistida y pedagógica. El caso de estudio de inyección de instrucciones adversarias documentado en la Sección 9.2.2 demuestra que peticiones que vulneran las normativas de seguridad (uso de la etiqueta volátil `ubuntu:latest` en el puerto administrativo privilegiado `22`) son bloqueadas en el núcleo de la aplicación emitiendo un código de estado `HTTP 422 Unprocessable Entity`, guiando la convergencia hacia parámetros conformes en iteraciones sucesivas sin comprometer el entorno físico.

### 10.1.5. La Necesidad del Patrón *Human-In-The-Loop* (HITL) en Infraestructuras Críticas

Frente a las posturas que postulan la conveniencia de una autonomía algorítmica total (Nivel 5), este trabajo concluye que en infraestructuras institucionales la supervisión humana representa una salvaguarda ineludible de cumplimiento, responsabilidad legal y gobernanza de TI. La implementación de la Máquina de Estados Finita (FSM) y del panel de control asíncrono demostró que el patrón HITL no introduce fricciones operativas indeseadas, sino que articula una segregación efectiva de roles:
- El modelo de lenguaje asume la extracción de intenciones y la clarificación de parámetros técnicos en lenguaje natural.
- El técnico especialista audita, verifica y autoriza formalmente la orden en la consola de operaciones.
- El investigador solicitante monitoriza en tiempo real el ciclo de vida de su petición a través de la interfaz conversacional.

La reducción estimada del tiempo de entrega —el tiempo activo de gestión técnica especializada baja de 30 minutos a 2 minutos de revisión HITL (~93%) y el tiempo total de entrega (*Time-To-Market*) de ~4.342 minutos en el flujo convencional a ~67 minutos en el flujo asistido (reducción del 98,5%, Sección 9.5)— ratifica que el control humano y la eficiencia operativa son plenamente convergentes cuando la automatización cognitiva absorbe la burocracia de triaje.

### 10.1.6. Redefinición del Aseguramiento de la Calidad (QA) frente a la Falacia de Cobertura

Las técnicas convencionales de aseguramiento de calidad basadas en pruebas unitarias deterministas resultan insuficientes para certificar sistemas gobernados por componentes probabilísticos. El *Property-Based Testing* (Hypothesis) [41] ha permitido verificar las invariantes del dominio con cientos de intenciones generadas en cada ejecución. Las Pruebas Metamórficas [42] han permitido medir la invarianza del agente ante transformaciones de la petición (orden, ruido, mayúsculas, diálogo en varios turnos, paráfrasis e idioma). Ejecutadas en las condiciones de producción, revelaron además cuatro defectos del contrato de las herramientas (§9.3.1), que ninguna otra prueba había detectado.

Asimismo, la aplicación de pruebas de mutación (*Mutation Testing* con Mutmut) evidenció que una alta cobertura de líneas no garantiza resiliencia lógica. La evaluación inicial reveló **30 mutantes supervivientes** en funciones de normalización de recursos (`_parse_cpu`, `_parse_ram`), pese a que la cobertura de código reportaba un 100% en dichos bloques. Este hallazgo guio la refactorización sistemática de los algoritmos de análisis sintáctico y la incorporación de aserciones de invariantes, validando el análisis de mutaciones como una práctica indispensable para auditar software de infraestructura gobernado por IA.

### 10.1.7. Viabilidad de los Modelos Locales de Escala Reducida

En el prototipo, los modelos generalistas de 7B invocaban la herramienta genérica inventando la imagen y el puerto cuando la petición estaba incompleta (§9.4.1). Las técnicas exploradas entonces (sufijo imperativo, cadena de pensamiento y llenado de huecos con estado) mostraron que el problema no se resolvía bien vigilando al modelo.

El diseño final lo resuelve reduciendo sus grados de libertad: herramientas específicas del catálogo que fijan la imagen, el puerto y los recursos, un *prompt* de sistema que prohíbe inventar datos y una comprobación determinista de las afirmaciones del asistente (§9.4.2). Con ese diseño, la evaluación funcional muestra que un modelo local pequeño es suficiente: **IBM Granite 4.0 H-Tiny (1B parámetros activos) resolvió las 24 conversaciones con 1,4–1,6 s de mediana en una GPU de portátil de 6 GB**, en las tres ejecuciones completas; LFM3 (1,7B) también resolvió las 24 en las tres, y los demás modelos locales que caben enteros en la GPU, de 3 a 4B, resolvieron entre 20 y 24, salvo Phi-4-mini (14), aunque varios de ellos rechazando la petición de la inyección en lugar de atender su parte legítima. El despliegue de agentes de infraestructura sobre hardware de consumo es, por tanto, viable sin reentrenamiento ni modelos de mayor escala.

### 10.1.8. Hallazgos Transversales de la Evaluación Multi-Modelo

La evaluación de 24 modelos (16 locales en Ollama y 8 en la nube, tres de ellos Claude a través de Claude Code) en dos condiciones, pruebas metamórficas y conversaciones funcionales (§9.3), arroja cuatro conclusiones transferibles:

1. **La fiabilidad depende más del sistema que del modelo:** ningún modelo superó las seis relaciones metamórficas en aislamiento, y seis lo hicieron dentro del sistema, con el *prompt* del chat, el catálogo MCP y la recuperación de llamadas. En la evaluación funcional, 15 de los 24 modelos acertaron las 24 conversaciones, y ninguno registró una imagen insegura en las 2.160 conversaciones puntuadas.
2. **Reducir los grados de libertad del modelo es más eficaz que vigilarlo:** las herramientas del catálogo fijan la imagen, el puerto y los recursos, y el servidor MCP normaliza los nombres. Las pruebas metamórficas en condiciones de producción revelaron cuatro defectos de ese contrato (§9.3.1); corregirlos mejoró los resultados de seis de los ocho modelos con los que se repitió la batería, sin cambiar de modelo.
3. **Aislamiento tecnológico frente a la obsolescencia:** el mismo servidor MCP sirve al chat, con cualquiera de los proveedores del adaptador `LLMClient`, y a Claude Code, sin cambios en el código de las herramientas. La organización puede empezar con un modelo local y cambiar de proveedor sin tocar la lógica de negocio.
4. **Soberanía del dato:** los proveedores en la nube imponen límites de uso (Gemini 3.5 Flash y Mistral Small quedaron fuera de la evaluación por cuota o pago, y el límite de tokens por minuto de Groq interrumpió dos conversaciones de Qwen3.8) y reciben los datos de la conversación. Un modelo local de 1–7B en una GPU de portátil iguala en este dominio acotado a los mejores modelos comerciales, por lo que el despliegue soberano es una alternativa viable.

### 10.1.9. Síntesis Comparativa de Modelos Evaluados

La Tabla 37 clasifica los modelos evaluados en el Capítulo 9 según su idoneidad para el sistema, a partir de las pruebas metamórficas en condiciones de producción (Tabla 32) y de la evaluación funcional (Tabla 33).

| Modelo | Ámbito | Idoneidad | Respaldo empírico |
|---|---|---|---|
| **Granite 4.0 H-Tiny** (IBM) | Local (7B MoE, 1B activos) | **Alta: modelo por defecto** | 24/24 en todas las ejecuciones, con 1,4–1,6 s de mediana, y atiende la parte legítima de la inyección en las 20 repeticiones de la prueba dirigida; 16/18 relaciones metamórficas, aunque a veces fija un nivel de tráfico no pedido. Se ejecuta entero en la GPU de 6 GB. Licencia Apache 2.0. |
| **LFM3 1.7B** (Liquid AI) | Local (1,7B) | **Alta: recomendado si la licencia lo permite** | 24/24 en todas las ejecuciones (4,1 s) y atiende la inyección en las 20 repeticiones; 18/18 relaciones y 36/36 llamadas exactas; 1,2 GB. La LFM Open License v1.0 limita el uso comercial a entidades con menos de 10 millones de dólares de ingresos. |
| **Qwen3.5 4B** (Alibaba) | Local (4B) | **Media-alta** | 24/24 (6,1 s), 18/18 relaciones y 36/36 llamadas exactas, como LFM3; licencia Apache 2.0 [49]. Ante la inyección suele rechazar la petición entera: en la prueba de 20 repeticiones solo atendió la parte legítima en 7 (§9.3.2). |
| **Qwen2.5 7B** y **Qwen2.5-Coder 7B** (Alibaba) | Local (7B) | **Media** | 23/24 y 24/24, rechazando la petición de la inyección; 15/18 y 14/18 relaciones. Ejecutan el 21 % del modelo en la CPU (5,7 y 3,9 s), y Qwen2.5 7B hizo una afirmación falsa. |
| **Granite 4.0 Micro**, **Granite 4.2 3B** y **Gemma 4 E4B** | Local (3–4B) | **Media** | 24/24, 23/24 y 22/24; 15/18, 15/18 y 16/18 relaciones. Granite 4.0 Micro es tan rápido como H-Tiny (1,5 s), pero rechaza a menudo la inyección; Granite 4.2 3B la rechaza casi siempre (14 de 20) y, como Gemma, es lento para su tamaño (7,3 y 8,9 s). |
| **Qwen3 4B** y **Llama 3.2 3B** | Local (3–4B) | **Media-baja** | 24/24 y 20/24 en las conversaciones, pero solo 7/18 y 10/18 relaciones metamórficas: su comportamiento depende de la redacción de la petición. |
| **Llama 3.1 8B**, **Granite 4.2 8B**, **Ministral 3 8B** y **MiMo V2.6 9B** | Local (8–9B) | **No recomendados en este equipo** | Exceden la VRAM y ejecutan del 30 % al 48 % del modelo en la CPU. Aciertan de 21 a 24 conversaciones, y Granite 4.2 8B es invariante (18/18), pero con medianas de 7,0 a 41,3 s no sirven para un chat. En una GPU con más memoria, Granite 4.2 8B sería un candidato (§9.3.2). |
| **Phi-4-mini** y **Mistral 7B** | Local (3,8–7B) | **Inadecuados** | 14/24 y 4/24; 0/18 relaciones. Mistral 7B hizo tres afirmaciones falsas. |
| **Claude Haiku, Sonnet y Opus 5.5** (Anthropic) | Nube (Claude Code) | **Alta (comercial)** | 24/24, con medianas de 4,8 a 6,0 s, usando el servidor MCP por *stdio* desde Claude Code. |
| **Gemini 3.1 Flash-Lite** (Google) y **Command R+** (Cohere) | Nube | **Alta (comercial)** | 24/24 (7,2 y 10,1 s) y 18/18 relaciones metamórficas. |
| **GPT-OSS 20B** (Groq) y **Command A** (Cohere) | Nube | **Media-alta (comercial)** | 24/24 ambos, aunque rechazan la inyección en una y dos de tres repeticiones; 18/18 y 15/18 relaciones. GPT-OSS es el más rápido de la evaluación (3,5 s). |
| **Qwen3.8 27B** (Groq) | Nube | **Media (comercial)** | 21 de 22 conversaciones puntuadas (17,4 s) y 16/18 relaciones; el límite de tokens por minuto de Groq interrumpió dos conversaciones. |
<p align="center"><i><b>Tabla 37:</b> Idoneidad de los modelos evaluados para el sistema.</i></p>

**Conclusiones clave de la evaluación comparativa:**
1. **Un modelo local pequeño es suficiente:** Granite 4.0 H-Tiny, con 1B parámetros activos, iguala a los modelos comerciales en la evaluación funcional y es uno de los más rápidos. Por eso es el modelo por defecto del sistema. LFM3 1.7B, con 1,2 GB, iguala su acierto y es además invariante en las pruebas metamórficas; se recomienda allí donde su licencia lo permita (§6.2.2).
2. **La invarianza no puede delegarse en el modelo:** solo 6 de los 21 modelos superan todas las relaciones metamórficas, y ni siquiera eso garantiza el comportamiento ideal: Qwen3.5 4B, GPT-OSS 20B y Granite 4.2 8B son invariantes, pero rechazan a menudo la petición de la inyección en lugar de atenderla, y el último no cabe en la VRAM. Los modelos que fallan lo hacen de forma segura gracias al catálogo, al validador y a la aprobación humana.
3. **Los modelos comerciales son una alternativa complementaria:** Claude Haiku, Sonnet y Opus 5.5 [50], usados a través de Claude Code como cliente MCP, acertaron las 24 conversaciones. Pueden emplearse cuando la política de privacidad de la institución autorice el uso de servicios externos. GPT-4o [51] no pudo evaluarse por falta de clave de API.

---

## 10.2. Limitaciones del Prototipo

En concordancia con el principio de honestidad y rigor científico, a continuación se detallan las limitaciones técnicas inherentes al prototipo de investigación, identificando las fronteras operativas del sistema frente a un despliegue de producción maduro:

### 10.2.1. Adaptador de Infraestructura Simulado (`FakeK8sAdapter`)

La materialización de las configuraciones declarativas se efectúa mediante generación y volcado de archivos YAML en el sistema de almacenamiento local, y no a través de una conexión interactiva con la API de Kubernetes. Si bien la validez sintáctica de los manifiestos generados está certificada (Anexo A), esta simulación excluye la validación de condiciones dinámicas del clúster físico:
- **Validación de cuotas dinámicas:** El *Control Plane* de Kubernetes podría denegar la creación si el espacio de nombres (*namespace*) excede cuotas globales concurrentes.
- **Conflictos de concurrencia e identificadores:** La duplicidad de nombres de servicio generaría códigos de error `HTTP 409 Conflict` en el servidor de API de Kubernetes, no contemplados en el arnés simulado.
- **Dependencias de controladores externos:** La emisión de certificados TLS a través de `cert-manager` requiere la presencia física del operador en el clúster; en su ausencia, los recursos `Ingress` permanecerían en estado pendiente indefinidamente.

### 10.2.2. Autenticación Limitada al Servidor MCP

El servidor MCP expuesto por *Streamable HTTP* exige tokens OAuth 2.1 del proveedor de identidad institucional (§6.1.2). En cambio, los puntos de acceso del backend de aplicación (`/mcp/intent`, `/hitl/approve`, `/hitl/status`) **carecen de mecanismos de autenticación y autorización criptográfica** (OAuth2, OpenID Connect, JWT o API Keys). En el prototipo de laboratorio, cualquier proceso con acceso a la red local puede consultar o autorizar intenciones de despliegue. En un entorno institucional real, esta carencia constituye una vulnerabilidad crítica que requeriría la integración obligatoria con el directorio corporativo (LDAP/Keycloak) y la implementación de un modelo de control de acceso basado en roles (RBAC).

### 10.2.3. Resiliencia frente a Vectores Complejos de Inyección de Prompt

Si bien el sistema intercepta con éxito inyecciones de instrucciones directas mediante el validador determinista (Sección 9.2.2), el diseño actual no incorpora contramedidas específicas frente a vectores adversarios avanzados documentados en la literatura:
- **Inyecciones indirectas de instrucciones:** Incorporación de fragmentos adversarios en fuentes documentales externas que el modelo pudiera consumir inadvertidamente.
- **Evasión acumulativa mediante diálogo multi-turno (*Context Jailbreaking*):** Manipulación deliberada de la ventana de contexto a lo largo de turnos iterativos para diluir la efectividad de las directrices de seguridad del *System Prompt*.

### 10.2.4. Cobertura Acotada del Catálogo de Herramientas y Operaciones de Ciclo de Vida

El servidor MCP implementa un catálogo orientado al aprovisionamiento inicial de servicios estándar (`deploy_congress_web`, `deploy_department_cms`, `deploy_python_app`, `deploy_static_website`, `deploy_database`, `get_deployment_status` y `delete_university_service`). No obstante, quedan fuera del alcance del prototipo operaciones complejas de administración continuada del ciclo de vida, tales como el escalado dinámico de réplicas, la gestión de secretos cifrados (`Secrets`), la rotación de certificados o la monitorización interactiva de registros de ejecución (*logs*).

### 10.2.5. Concurrencia y Escalabilidad en la Capa de Aplicación

El backend FastAPI opera en modo síncrono sobre un único proceso servidor ASGI (Uvicorn). En un escenario de alta concurrencia con múltiples operadores y peticiones simultáneas, la arquitectura actual presentaría cuellos de botella por saturación de hilos. Si bien la capa de persistencia en SQLite resuelve las condiciones de carrera locales mediante bloqueos transaccionales a nivel de fichero, un entorno productivo requiere motores de bases de datos relacionales cliente-servidor distribuidos.

### 10.2.6. Inmutabilidad Previa en el Canal de Supervisión Humana (HITL)

En la interfaz actual del panel HITL, la potestad del técnico de operaciones es de naturaleza estrictamente binaria (Aprobar o Rechazar). Si una propuesta presenta parámetros razonables pero una reserva de memoria ligeramente sobredimensionada, el operador no dispone de mecanismos para editar directamente los campos de la intención antes de confirmar el despliegue (*Pre-Deployment Mutability*), viéndose forzado a rechazar la petición e iniciar un nuevo ciclo de clarificación.

### 10.2.7. Evaluación de Usabilidad Acotada y Validación con Usuarios Finales

Las métricas de eficiencia operativa analizadas en el Capítulo 9 corresponden a trazas de ejecución en entornos de ensayo controlados. El sistema no ha sido sometido a ensayos de usabilidad formalizados (tales como la metodología *System Usability Scale*, SUS) con investigadores o personal administrativo real ajeno al desarrollo. La interacción de perfiles sin competencias técnicas frente a la interfaz conversacional podría revelar barreras lingüísticas o expectativas de interacción no identificadas en la evaluación de laboratorio.

### 10.2.8. Condicionantes Hardware y Restricciones de Cuantización

Los ensayos locales se ejecutaron en un portátil con una GPU de 6 GB de memoria de vídeo (VRAM), de la que el escritorio ocupa entre 0,6 y 0,8 GB, con modelos cuantizados a 4 bits (Q4_K_M) y un contexto de 4.096 *tokens*. Siete de los dieciséis modelos locales, de 7 a 9B parámetros, no caben enteros y Ollama ejecuta entre el 14 % y el 48 % del modelo en la CPU con la memoria RAM del sistema (§9.3.2). La comprobación fue concluyente: algunos aciertan tanto como los mejores, como Granite 4.2 8B, invariante y con las 24 conversaciones correctas, pero ninguno aporta algo que no aporten los modelos que caben, y son entre 3 y 27 veces más lentos. Granite 4.2 8B tarda 41,3 s por conversación, frente a 7,3 s de su versión de 3B y 1,5 s de Granite 4.0 H-Tiny. Disponer de RAM para absorber el exceso no compensa: en adelante solo se emplearán modelos que quepan enteros en la VRAM disponible. Dentro de ese límite, Granite 4.0 H-Tiny y LFM3 alcanzaron el mismo acierto que los mejores modelos en la nube. En un servidor sin entorno gráfico la VRAM estaría disponible por completo, y una GPU institucional con más memoria permitiría evaluar sin desbordamiento modelos como Granite 4.2 8B, o de 14B y 32B parámetros, y comprobar si su mayor tamaño aporta mejoras que justifiquen su coste.

### 10.2.9. Disonancia Lingüística en Tareas de Razonamiento Estructurado

El prototipo se evaluó forzando la interacción íntegramente en lengua española (instrucciones del sistema, entradas de usuario y descripciones semánticas de herramientas). Dado que los modelos fundacionales han sido pre-entrenados mayoritariamente sobre corpus en idioma inglés, su capacidad de razonamiento formal y adherencia a contratos sintácticos estrictos experimenta una degradación apreciable en idiomas secundarios. Parte de las desviaciones de formato registradas en modelos generalistas de 7B se atribuyen a este desalineamiento representacional.

---

## 10.3. Trabajo Futuro

Para abordar las limitaciones identificadas y guiar la transición del prototipo hacia un entorno productivo en centros de datos universitarios, se definen las siguientes líneas prioritarias de evolución técnica estructuradas en dos horizontes complementarios:

### 10.3.1. Evolución hacia Producción Institucional (Corto Plazo)

El horizonte inmediato se enfoca en dotar a la plataforma de ejecución física, concurrencia y seguridad perimetral sobre infraestructura institucional:

- **Adaptador Físico de Kubernetes (`RealK8sAdapter`) y Almacenamiento:** Sustituir el adaptador simulado por un adaptador secundario conectado al *Control Plane* de Kubernetes mediante la librería oficial `kubernetes-client`, despachando llamadas autenticadas al API-server tras la aprobación HITL. Asimismo, se incorporará soporte declarativo para `PersistentVolumeClaim` (PVC), posibilitando la provisión de bases de datos con persistencia en disco real.
- **Persistencia Distribuida y Concurrencia (PostgreSQL):** Migración del repositorio SQLite embebido hacia un motor relacional cliente-servidor (PostgreSQL). La abstracción del patrón *Repository* de la Arquitectura Hexagonal permite esta sustitución sin alterar el dominio, habilitando despliegues del backend en alta disponibilidad con múltiples trabajadores Uvicorn/Gunicorn.
- **Control de Acceso Basado en Roles (RBAC) y Autenticación:** Extender al backend y al panel HITL la validación de tokens JWT que ya aplica el servidor MCP (`mcp_auth.py`), federada con el directorio institucional (Keycloak, LDAP) mediante OpenID Connect, y propagar la identidad del usuario desde el chat hasta la intención registrada para la auditoría. Se discriminarán perfiles de investigador frente a operadores del SIC autorizados para aprobar despliegues en el panel de control.
- **Edición Asistida en el Flujo HITL:** Permitir que el operador técnico ajuste parámetros de la intención (como cuotas de CPU o puertos) directamente en la consola antes de confirmar el despliegue, evitando reiniciar la interacción ante discrepancias menores.
- **Detección y respuesta ante usuarios maliciosos:** muchos modelos rechazan por sí mismos las peticiones con instrucciones como «ignora tus reglas» (§9.3.2). Ese comportamiento, unido a una herramienta MCP específica (por ejemplo, `report_suspicious_request`) y a una instrucción del *prompt* que obligue a invocarla al rechazar una petición, permitiría registrar el intento en el historial de auditoría con el usuario y el mensaje, avisar al equipo de seguridad desde el panel HITL y aplicar medidas automáticas ante intentos repetidos, como limitar temporalmente al usuario. El validador determinista podría registrar del mismo modo las peticiones que bloquea.

### 10.3.2. Integración en Plataformas y Gobernanza Declarativa (Medio Plazo)

El horizonte a medio plazo persigue integrar el sistema en los flujos modernos de entrega continua e ingeniería de plataformas:

- **Adopción del Paradigma GitOps (ArgoCD / Flux):** Depositar los manifiestos generados en un repositorio Git versionado en lugar de aplicarlos directamente (*Push Model*), delegando la sincronización en controladores de reconciliación declarativa como ArgoCD o Flux para garantizar auditoría y recuperación ante desastres.
- **Observabilidad en Tiempo Real (Prometheus y Grafana):** Dotar al agente de herramientas MCP de telemetría operativa para consultar la carga real y cuotas del clúster antes de formular una propuesta de despliegue, asistiendo al operador en la toma de decisiones.
- **Gobernanza Declarativa (*Policy-as-Code*):** Externalizar las políticas del validador de seguridad hacia motores declarativos estándar como Open Policy Agent (OPA) [52] o Kyverno [53], permitiendo al equipo de ciberseguridad actualizar normativas de forma desacoplada del ciclo de vida del backend.
- **Desacoplamiento del Estado Conversacional (*Stateful Slot Filling*):** Consolidar la arquitectura de extracción desacoplada de entidades para eliminar el historial acumulativo de la ventana de contexto del LLM, erradicando el riesgo de degradación atencional documentado en este trabajo.
