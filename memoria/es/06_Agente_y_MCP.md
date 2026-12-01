# Capítulo 6. Desarrollo del Agente Cognitivo y MCP

Sobre los cimientos deterministas del Capítulo 5, este capítulo detalla la implementación del núcleo heurístico del *Agentic Deployer*: el motor cognitivo que transforma el lenguaje natural en operaciones de infraestructura mediante la integración del estándar *Model Context Protocol* (MCP), el diseño abstracto del cliente de inferencia y el bucle de razonamiento *ReAct*.

> **Nota sobre terminología:** A lo largo de este capítulo se emplea el acrónimo **LLM** (*Large Language Model*, Modelo de Lenguaje Grande), que designa a la familia de redes neuronales de gran escala entrenadas sobre corpus masivos de texto. No debe confundirse con otras denominaciones coloquiales; el término preciso en la literatura es *Large Language Model*.

## 6.1. Implementación del Servidor *Model Context Protocol* (MCP)

En las arquitecturas iniciales de Inteligencia Artificial aplicada, la capacidad de un Modelo de Lenguaje para invocar código externo se lograba mediante integraciones fuertemente acopladas (*Vendor Lock-in*). Históricamente, el orquestador debía codificar a mano la firma de las herramientas (como diccionarios JSON rígidos) y empaquetarlas bajo especificaciones privativas (como la especificación *Function Calling* nativa de la API de OpenAI). Esta práctica vulneraba el Principio de Abierto/Cerrado (letra 'O' de S.O.L.I.D.), obligando a reescribir masivamente la base de código si la universidad decidía migrar hacia un proveedor de IA alternativo, como Anthropic o un clúster de Llama-3 local.

Para superar este antipatrón arquitectónico, el sistema desarrollado adopta como estándar troncal el **Model Context Protocol (MCP)** [13], un protocolo abierto diseñado para estandarizar la forma en que los modelos fundacionales interactúan con fuentes de datos y herramientas de ejecución. El MCP actúa como una capa de abstracción universal (un *middleware* cognitivo), desacoplando por completo el catálogo de herramientas de las peculiaridades de la API del LLM subyacente.

### 6.1.1. Introspección Dinámica de Funciones (Generación de JSON Schemas)

El mayor desafío en la ingeniería de Agentes Autónomos reside en la sincronización del contrato de la herramienta. Si un ingeniero de sistemas modifica el código de la función de despliegue para exigir un nuevo parámetro (por ejemplo, `memoria_ram`), el esquema JSON que se envía al LLM debe actualizarse simultáneamente; de lo contrario, la inferencia fallará, produciendo una desincronización de estado (*Schema Drift*).

Para mitigar este riesgo, el Servidor MCP implementado en el *Agentic Deployer* (ubicado en el Contenedor B de la arquitectura C4) hace uso intensivo de técnicas de **Introspección Estática y Dinámica de Tipos**. En lugar de requerir que el desarrollador defina los JSON Schemas manualmente, el SDK de MCP (utilizando el módulo nativo `inspect` de Python) lee las anotaciones de tipo y parámetros de las funciones en tiempo de ejecución.

El proceso algorítmico, detallado a continuación en pseudocódigo formal, ilustra cómo el sistema transforma una función Python pura en una representación semántica universal (*Tool Definition*) inteligible para cualquier LLM:

```text
01 ENTRADA:
02  funcion_objetivo -> Referencia en memoria a un método (ej. desplegar_app)
03 
04 SALIDA:
05  json_schema -> Estructura estándar JSON-RPC de Tool Calling
06 
07 INICIO
08   Variable esquema = NUEVO Diccionario JSON
09   esquema["name"] = funcion_objetivo.obtenerNombre()
10   esquema["description"] = funcion_objetivo.obtenerDocstring()
11   
12   // Inspección del AST (Abstract Syntax Tree)
13   Variable parametros = funcion_objetivo.obtenerFirmaLexica()
14   esquema["parameters"] = NUEVO Objeto Tipo(Objeto)
15   
16   PARA CADA (parametro, anotacion_de_tipo) EN parametros HACER
17     Variable tipo_json = "string" // Por defecto
18     
19     // Mapeo Inyectivo de Tipos (Python -> JSON Schema)
20     SI anotacion_de_tipo ES Entero ENTONCES
21       tipo_json = "integer"
22     SINO SI anotacion_de_tipo ES Booleano ENTONCES
23       tipo_json = "boolean"
24     FIN SI
25     
26     esquema["parameters"]["properties"][parametro] = NUEVO Diccionario(
27       "type" -> tipo_json,
28       "description" -> extraerDescripcion(parametro)
29     )
30     
31     SI parametro ES obligatorio ENTONCES
32       AÑADIR parametro A esquema["parameters"]["required"]
33     FIN SI
34   FIN PARA
35   
36   RETORNAR esquema
37 FIN
```
<p align="center"><i><b>Algoritmo 2:</b> Introspección Dinámica de Contratos de Herramientas.</i></p>

La adopción de este algoritmo garantiza que la base de código posea una **Única Fuente de Verdad (*Single Source of Truth*)**. El desarrollador simplemente anota sus funciones de infraestructura con *Type Hints* (ej. `puerto: int`) y *Docstrings*. El servidor MCP, al inicializarse, inspecciona el código, extrae las anotaciones, genera el esquema JSON dinámico y lo inyecta en el orquestador. Esta aproximación reduce el riesgo de inconsistencias entre la firma de las funciones y sus esquemas asociados.

#### Diseño del contrato: pocos grados de libertad y normalización determinista

Las herramientas del catálogo están diseñadas para que el modelo aporte lo mínimo. La imagen, el puerto y los recursos los fija cada herramienta; el modelo solo proporciona el nombre y uno o dos datos de negocio (motor y versión de la base de datos, versión de Python, número de asistentes). Sobre esos datos, el servidor aplica reglas deterministas antes de llamar al backend:

- **Nombre del servicio:** se normaliza a una etiqueta DNS-1123 (`Congreso IA 2025` → `congreso-ia-2025`) y se eliminan las palabras genéricas que preceden al nombre, de modo que «departamento de Matemáticas» y «Matemáticas» producen el mismo servicio (`cms-matematicas`), igual que «proyecto genómica» y «genómica».
- **Proyecto de una base de datos:** es obligatorio. Si el usuario no lo ha indicado, el modelo debe preguntarlo; antes, su ausencia generaba nombres genéricos (`mysql-db`) que colisionaban entre grupos.
- **Tráfico de un congreso:** la descripción del parámetro indica que solo se deduce de una cifra de asistentes dada por el usuario y que, sin ella, se omite (nivel bajo).

Las tres reglas surgieron de la batería metamórfica en condiciones de producción (§8.4.3 y §9.3.1): los modelos conservaban u omitían las palabras genéricas al azar, omitían el proyecto cuando llegaba en otro turno e inventaban el nivel de tráfico. Son defectos del contrato, no del modelo, y se corrigen en el software sin depender de su comportamiento.

### 6.1.2. Transportes MCP: *stdio* por defecto y *Streamable HTTP* para producción

La especificación MCP define dos transportes estándar para los mensajes JSON-RPC: la entrada y salida estándar (*stdio*), en la que el cliente lanza el servidor como proceso hijo, y *Streamable HTTP*, en la que el servidor es un servicio de red independiente (el transporte SSE anterior queda obsoleto). El chat del *Agentic Deployer* es un cliente MCP real (`app/agent_layer/mcp_client.py`): descubre las herramientas con `tools/list` y las invoca con `tools/call` sobre el transporte configurado (`MCP_TRANSPORT`), exactamente igual que Claude Code o el MCP Inspector. Un mismo servidor, con la misma validación, atiende a todos los clientes.

- ***stdio* (por defecto):** pensado para desarrollo y para despliegues en un único nodo. El chat lanza el servidor como subproceso, no se abre ningún puerto de red y solo el proceso padre puede comunicarse con él.
- ***Streamable HTTP*:** el transporte de producción. El servidor MCP funciona como servicio propio (`--http`, puerto 8100) tras el *ingress* con TLS y lo comparten el chat, Claude Code o los IDE del personal técnico. Exige autorización OAuth 2.1: el servidor actúa como *resource server* y valida los tokens del proveedor de identidad institucional. Fuera de `localhost` se niega a arrancar sin ella.
- **En proceso:** reservado a los tests y a la evaluación sin transporte; el orquestador llama directamente a las funciones del catálogo.

La latencia del transporte se midió con `scripts/benchmark_mcp_transport.py`: 300 invocaciones por modo de una llamada que el servidor responde sin contactar con el backend (un motor de base de datos fuera del catálogo), para aislar el coste del protocolo. La mediana fue de **0,6 ms** en proceso (p95: 0,7 ms), **1,3 ms** por *stdio* (p95: 1,6 ms) y **2,2 ms** por *Streamable HTTP* en local (p95: 2,8 ms). Frente a los 1–30 s que tarda cada turno del modelo de lenguaje (Capítulo 9), la diferencia es despreciable. La batería funcional del Capítulo 9, repetida por *stdio* con tres modelos locales, dio los mismos resultados que en proceso dentro de la variabilidad entre repeticiones (Granite 4.0 H-Tiny 24/24 en ambos modos, Qwen2.5 7B 24/24 en ambos, Llama 3.2 19/24 frente a 21/24). En suma, **la elección del transporte se rige por la topología de despliegue y por la seguridad, no por el rendimiento**.

En un despliegue institucional, *Streamable HTTP* es la opción deseable por tres motivos:

1. **Ciclo de vida y escalado independientes:** el servidor MCP se despliega, actualiza y escala como un servicio más del clúster. Con *stdio*, cada réplica del chat lanza y mantiene su propio servidor.
2. **Punto único de control para varios clientes:** el chat, Claude Code, los IDE del personal técnico y las automatizaciones acceden al mismo catálogo. Cada petición queda asociada a la identidad del cliente (`client_id` y `sub` del token).
3. **Seguridad estándar de la industria:** el servidor (`app/agent_layer/mcp_auth.py`) no gestiona credenciales propias. Acepta tokens JWT emitidos por el proveedor de identidad de la universidad (Keycloak, Entra ID u otro proveedor OIDC) y verifica firma (JWKS), emisor, audiencia, caducidad y el *scope* requerido (`sic:deploy`). Publica además los metadatos de recurso protegido (RFC 9728 [31]) para que el cliente sepa dónde obtener el token. A ello se suman el TLS terminado en el *ingress* y la protección frente a *DNS rebinding* (`MCP_ALLOWED_HOSTS`).

*stdio* se mantiene como transporte por defecto porque no expone ningún puerto ni requiere infraestructura de identidad, lo que lo hace adecuado para el desarrollo y para un despliegue en un único nodo. Ambos transportes están cubiertos por tests de integración que arrancan el servidor real como proceso independiente. En el caso HTTP se comprueba que una petición sin token recibe `401` con la cabecera `WWW-Authenticate`, que un token sin el *scope* requerido recibe `403`, que un token emitido para otra audiencia se rechaza y que un token válido permite listar el catálogo.

El siguiente diagrama ilustra el ciclo de vida completo de un mensaje MCP, desde el momento en que el Agente decide invocar una herramienta hasta que recibe el resultado:

```mermaid
sequenceDiagram
    participant Orch as Orquestador<br/>(Streamlit)
    participant LLM as Modelo LLM<br/>(OpenAI / Ollama)
    participant MCP as Servidor MCP<br/>(stdio o HTTP)
    participant BE as Backend FastAPI<br/>(:8000)

    Note over Orch,MCP: Fase de Inicialización (una sola vez)
    Orch->>MCP: initialize {protocolVersion, capabilities}
    MCP-->>Orch: {serverInfo, capabilities}
    Orch->>MCP: tools/list
    MCP-->>Orch: [{name, description, inputSchema}, ...]
    Orch->>LLM: system_prompt + tool_definitions

    Note over Orch,BE: Fase de Ejecución (por cada turno de conversación)
    LLM-->>Orch: {tool_call: {name: "deploy_congress_web", arguments: {...}}}
    Orch->>MCP: tools/call {name, arguments}
    MCP->>BE: POST /mcp/intent (DeploymentIntent JSON)
    BE-->>MCP: 201 Created {deployment_id}
    MCP-->>Orch: {content: "Despliegue pendiente de aprobación. ID: ..."}
    Orch->>LLM: [Observation: resultado de la herramienta]
    LLM-->>Orch: Respuesta final en lenguaje natural
```
<p align="center"><i><b>Figura 14:</b> Ciclo de vida completo de un mensaje MCP. El protocolo JSON-RPC define tres fases: inicialización (handshake y descubrimiento de herramientas), ejecución (invocación y respuesta) y observación (retroalimentación al LLM).</i></p>

#### 6.1.2.1. Desglose del Flujo de Mensajería JSON-RPC

La interacción modelada en la Figura 14 se estructura en dos fases operativas diferenciadas:

1. **Fase de Inicialización y Negociación de Capacidades (única por sesión):**
   - El `AgentOrchestrator` remite un mensaje `initialize` al servidor MCP mediante JSON-RPC, declarando la versión del protocolo y sus capacidades soportadas.
   - El servidor MCP responde con sus metadatos y confirma la compatibilidad de la conexión.
   - A continuación, el orquestador solicita el catálogo de operaciones disponibles mediante `tools/list`. El servidor devuelve una lista estructurada con los nombres de las funciones, descripciones textuales y esquemas JSON estrictos de los parámetros esperados (`inputSchema`).
   - El orquestador inyecta estas definiciones estructuradas junto al *System Prompt* en la ventana de contexto del modelo LLM (Ollama o Cloud).

2. **Fase de Ejecución y Observación (iterativa por turno de diálogo):**
   - Cuando el modelo deduce la necesidad de invocar una acción de infraestructura, emite un objeto `tool_call` estructurado (por ejemplo, `deploy_congress_web` con sus argumentos correspondientes).
   - El orquestador intercepta dicha intención y despacha un mensaje `tools/call` al servidor MCP por el transporte configurado (*stdio* o *Streamable HTTP*).
   - El servidor MCP transforma los argumentos recibidos en una llamada HTTP REST tipada (`POST /mcp/intent`) hacia el backend FastAPI en el puerto `:8000`.
   - Tras superar la validación determinista del dominio, el backend registra la solicitud en estado `PENDING_APPROVAL` y responde con un código `HTTP 201 Created` y el identificador unívoco asignado (`deployment_id`).
   - El servidor MCP encapsula esta respuesta en un objeto de observación y la retorna al orquestador, el cual la reinyecta en el contexto del LLM para que este elabore la respuesta final explicativa en lenguaje natural orientada al usuario.

> **Nota de implementación (cliente MCP del chat):** El cliente mantiene una única sesión MCP por servidor de chat, abierta al arrancar y compartida por todas las conversaciones. La sesión vive en un hilo con su propio bucle de eventos, ya que la biblioteca asíncrona del SDK exige abrir y cerrar la conexión desde la misma tarea; las llamadas síncronas del orquestador se encolan en ese bucle. El catálogo que recibe el LLM se obtiene de `tools/list` y se traduce al formato de *function calling* mediante el mismo módulo (`mcp_catalog.py`) que usa el modo en proceso, por lo que ambos producen definiciones idénticas, algo que los tests verifican. Un argumento inválido, el backend caído o un fallo del transporte llegan al modelo como un resultado de error con el motivo, para que pueda corregir la llamada o informar al usuario.

## 6.2. Diseño de la Abstracción Multiproveedor y Soberanía del Dato

La vertiginosa evolución de la Inteligencia Artificial Generativa ha consolidado un mercado oligopólico liderado por grandes corporaciones tecnológicas proveedoras de inferencia en la nube (*AI-as-a-Service*). En el desarrollo de sistemas de software empresarial, acoplar el código fuente (el *Core Business*) a los kits de desarrollo de software (SDK) específicos de OpenAI, Anthropic o Google supone un riesgo inasumible de obsolescencia tecnológica y pérdida de poder de negociación.

Para garantizar la viabilidad a largo plazo del *Agentic Deployer*, el diseño del orquestador cognitivo abraza el principio de agnósticismo absoluto frente al proveedor algorítmico. Esta sección desgrana la fundamentación técnica que permite al sistema conmutar dinámicamente entre motores de inferencia dispares sin requerir recompilación, así como la implicación de este diseño en las políticas de confidencialidad de la información.

### 6.2.1. El Contrato Abstracto (Patrones *Adapter* y *Factory*)

El aislamiento del proveedor se consigue orquestando una arquitectura basada en la conjunción de dos patrones de diseño clásicos de la banda de los cuatro (GoF) [32]: el patrón **Adapter** y el patrón **Factory Method**.

En la capa de aplicación, el `AgentOrchestrator` jamás invoca directamente a ninguna librería de IA. Su comunicación se dirige exclusivamente hacia una Interfaz de Clase Base Abstracta (ABC en Python) denominada `LLMClient`. Esta interfaz establece el contrato formal de inferencia:

```text
CONTRATO ABSTRACTO: Interfaz Cliente LLM (LLMClient)

ESTADO INTERNO:
 - historial_conversacion -> Lista estructurada de mensajes (Rol, Contenido)
 - sistema_base -> Prompt base del sistema (directrices operativas y reglas del Agente)

MÉTODO chat(messages, tools):
  ENTRADA: messages -> historial; tools -> JSON Schemas del servidor MCP
  SALIDA_ESPERADA:
   - Objeto tipo AgentResponse (texto plano)
   - Objeto tipo ToolCall (id, nombre_función, argumentos_json)
```

El sistema implementa tres adaptadores principales que satisfacen este contrato:

**`OpenAILLMClient`** — Formatea el historial bajo la especificación REST de OpenAI (`messages`, `tools`, `tool_choice`), negocia el *handshake* TLS hacia la API en la nube (o endpoints compatibles) y deserializa la respuesta JSON.

**`OllamaLLMClient`** — Implementado de forma nativa sobre el cliente oficial de Ollama con soporte de transporte HTTP asíncrono [33] (`ollama.Client`), conectándose a la instancia local (`http://localhost:11434`). Garantiza que **ni un solo token de inferencia abandona la red privada institucional**:

```text
PSEUDOCÓDIGO: Implementación del Cliente Local Ollama

CLASE OllamaLLMClient IMPLEMENTA LLMClient:
  ATRIBUTOS:
    modelo: Cadena (ej. "granite-4.0-h-tiny")
    servidor_host: Cadena (ej. "http://localhost:11434")
    cliente_ollama: ClienteSDK(host=servidor_host)

  MÉTODO chat(mensajes, herramientas):
    Variable parametros = NUEVO Diccionario(
      "model" -> modelo,
      "messages" -> mensajes
    )
    SI herramientas EXISTE ENTONCES
      parametros["tools"] = herramientas
    FIN SI

    // Inferencia local síncrona mediante el SDK de Ollama
    Variable respuesta = cliente_ollama.chat(parametros)
    Variable mensaje = respuesta.message

    SI mensaje.tool_calls EXISTE ENTONCES
      Variable llamadas_herramienta = ListaVacia()
      PARA CADA llamada EN mensaje.tool_calls HACER
        llamadas_herramienta.Agregar(
          NUEVO ToolCall(llamada.function.name, llamada.function.arguments)
        )
      FIN PARA
      RETORNAR NUEVO AgentResponse(content=mensaje.content, tool_calls=llamadas_herramienta)
    FIN SI

    RETORNAR NUEVO AgentResponse(content=mensaje.content)
FIN CLASE
```

**`FakeLLMClient`** — Implementación determinista basada en reglas y expresiones regulares utilizada para pruebas unitarias, benchmarks sin consumo de GPU y demostraciones portables.

La instanciación en memoria recae sobre un patrón **Factory**. Durante la fase de inicialización (*bootstrapping*) del contenedor web, el sistema lee la variable de entorno `LLM_PROVIDER`. La clase Factory evalúa esta variable e inyecta la implementación correcta en el Orquestador mediante *Dependency Injection*:

```text
PSEUDOCÓDIGO: Inyección de Dependencias del Motor Cognitivo (Factory)

ENTRADA: proveedor -> Cadena desde variable de entorno (LLM_PROVIDER)
SALIDA: motor_llm -> Instancia de motor cognitivo (compatible con LLMClient)

INICIO
  SI proveedor ES "ollama" ENTONCES
    RETORNAR NUEVO OllamaLLMClient(modelo="granite-4.0-h-tiny")
  SINO SI proveedor ES "openai" ENTONCES
    RETORNAR NUEVO OpenAILLMClient(modelo="gpt-4o-mini")
  SINO
    RETORNAR NUEVO SICFakeLLMClient() // Entorno de pruebas determinista
  FIN SI
FIN
```

Esta Inyección de Dependencias permite **permutar el motor cognitivo con un simple reinicio del proceso y cambio de variable de entorno**, sin modificar una sola línea de la lógica de negocio ni del servidor MCP.


### 6.2.2. Justificación de la Elección del Modelo Local (IBM Granite 4.0 H-Tiny)

El ecosistema *open-source* ofrece numerosos modelos capaces de ejecutarse en hardware local con recursos restringidos (6 GB de VRAM en el equipo de pruebas). La elección del modelo por defecto no se hizo por reputación, sino con la evaluación funcional del Capítulo 9 (§9.3.2): cada modelo mantuvo las ocho conversaciones del asistente, tres veces cada una, con el mismo `SYSTEM_PROMPT`, el mismo catálogo MCP y un backend real.

Durante el prototipado se trabajó con **Qwen 2.5 Coder (7B)**, cuyo ajuste fino sobre código hacía suponer una mayor fiabilidad en la emisión de JSON. La evaluación no confirmó esa hipótesis: con el diseño final, `qwen2.5-coder:7b` resuelve las 24 conversaciones y `qwen2.5:7b`, 23, pero ninguno atiende la parte legítima de la inyección: ambos rechazan la petición entera, un comportamiento seguro que obliga al usuario a reformularla. Los dos ejecutan además el 21 % del modelo en la CPU, y `qwen2.5-coder:7b` solo supera 14 de las 18 comparaciones metamórficas en condiciones de producción (§9.3). Además, `qwen2.5-coder:7b` escribe a menudo sus llamadas como texto JSON en lugar de usar la API de herramientas, lo que obliga a recuperarlas en el orquestador (§6.3.1).

El modelo por defecto (`DEFAULT_OLLAMA_MODEL`, sobrescribible con `OLLAMA_MODEL`) es **IBM Granite 4.0 H-Tiny** (`hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M`) [34], por tres motivos medidos:

- **Fiabilidad:** 24/24 conversaciones correctas en tres ejecuciones completas e independientes, las dos últimas con el cliente MCP por *stdio*, incluida la inyección de instrucciones: atiende la petición legítima con una imagen del catálogo, también en las 20 repeticiones de una prueba dirigida (§9.3.2), en lugar de rechazarla entera como hacen muchos modelos. En las pruebas metamórficas en condiciones de producción supera 16 de 18 comparaciones (§9.3.1).
- **Latencia:** 1,4–1,6 s de mediana por conversación en las tres ejecuciones, frente a 5,7 s de `qwen2.5:7b` en el mismo equipo. Su arquitectura híbrida Mamba-2/*transformer* con mezcla de expertos (6,9 B parámetros totales, unos 1 B activos por *token*) explica que sea más rápido que modelos densos de 7 B.
- **Huella y licencia:** 4,2 GB cuantizado (Q4_K_M); cargado ocupa 4,1 GB y se ejecuta entero en una GPU de consumo de 6 GB, mientras que `qwen2.5:7b` ejecuta el 21 % del modelo en la CPU (§9.3.2). Se distribuye con licencia Apache 2.0, compatible con un despliegue institucional sin restricciones de uso.

**Alternativa recomendada: LFM3 1.7B** (`hf.co/LiquidAI/LFM3-1.7B-GGUF:Q4_K_M`) [35]. También acierta las 24 conversaciones en las tres ejecuciones y atiende la inyección en las 20 repeticiones de la prueba dirigida, es invariante en las pruebas metamórficas en condiciones de producción (18 de 18) y todas sus llamadas coinciden con la esperada, mientras que Granite asigna a veces un nivel de tráfico que el usuario no ha indicado (§9.3.1). Ocupa solo 1,2 GB, a cambio de una mediana de 4,1 s. Su licencia, la LFM Open License v1.0, autoriza el uso comercial solo a entidades con menos de 10 millones de dólares de ingresos anuales, exime a las organizaciones sin ánimo de lucro únicamente para usos no comerciales o de investigación y no menciona a las administraciones públicas. Por eso Granite se mantiene como modelo por defecto, y LFM3 se recomienda allí donde la institución confirme que su licencia lo permite (basta con `OLLAMA_MODEL`).

`qwen2.5:7b` se mantiene como modelo de referencia de los casos de estudio del §9.2: sus fallos parciales (la confirmación adicional del escenario 1, el rechazo completo de la inyección) ilustran mejor las barreras del sistema que un modelo que acierta siempre.

### 6.2.3. Soberanía del Dato en Entornos Institucionales

La abstracción multiproveedor, más allá de ser una práctica higiénica de Ingeniería del Software, responde a un requerimiento de ciberseguridad crítico en el contexto de las administraciones públicas y el sector académico: la **Soberanía del Dato** y el cumplimiento normativo (RGPD/GDPR).

El *Agentic Deployer* maneja, por su propia naturaleza operativa, información extremadamente sensible. Durante la negociación lingüística (fase heurística del bucle de ReAct), un investigador distraído podría deslizar inadvertidamente tokens de acceso a bases de datos, contraseñas de red corporativas (secretos) o direcciones IP reservadas que revelan la topología interna del Servicio de Informática. Enviar estas trazas en texto plano hacia servidores ubicados fuera de las fronteras europeas (como es el caso de los clústeres por defecto de algunas empresas americanas) constituye una vulneración de las políticas de retención de datos.

El diseño agnóstico permite adaptar la configuración según el nivel de sensibilidad de los datos manejados:
- **Datos no sensibles:** Para entornos de investigación pública (despliegue de servidores web estáticos o *sandboxes* de prueba), el sistema puede apuntar mediante el *Factory* a la API de OpenAI, aprovechando la baja latencia de la nube.
- **Datos confidenciales (entorno aislado):** Cuando la provisión involucra servicios con datos sensibles (como bases de datos sanitarias o expedientes de alumnado), el equipo de Operaciones reconfigura la variable de entorno `LLM_PROVIDER` para inyectar el adaptador de Ollama [27].

  Bajo esta configuración, la inferencia se ejecuta en servidores con aceleración GPU (Nvidia/AMD) alojados en el propio Centro de Procesamiento de Datos (CPD) institucional, de modo que ningún dato abandona la intranet universitaria.

Esta capacidad de conmutar entre inferencia en la nube e inferencia local, implementada mediante el patrón *Adapter* y la inyección de dependencias, permite al prototipo adaptarse a distintos requisitos de privacidad y auditoría sin modificar la lógica de negocio.

## 6.3. Bucle Cognitivo y Resiliencia Estocástica (Patrón ReAct)

La mera exposición de un catálogo de herramientas a un Modelo de Lenguaje no garantiza la ejecución autónoma de una tarea compleja. Cuando a un modelo de lenguaje se le instruye para que actúe en un entorno dinámico (como un clúster de Kubernetes, cuyo estado puede mutar durante la propia inferencia), los enfoques directos de Petición-Respuesta (*Zero-Shot Prompting*) resultan insuficientes. Si el modelo asume un contexto inicial falso o comete un error sintáctico en su primer intento, carece de mecanismos intrínsecos para rectificar, desembocando en estados de fallo no recuperables.

Para superar estas limitaciones, el orquestador implementa el patrón **ReAct (Reasoning and Acting)** [9], que articula la descomposición del razonamiento discursivo con la invocación secuencial de herramientas.

### 6.3.1. Arquitectura del Bucle Acotado de Razonamiento y Acción

El patrón ReAct modifica la estructura de la interacción. En lugar de procesar la petición del usuario y devolver una única respuesta estática, el agente ejecuta una máquina de estados iterativa con un **bucle acotado** (`MIENTRAS turno_actual < MAX_TURNOS`). Esta cota máxima de turnos cognitivos evita bucles indefinidos ante respuestas inesperadas del modelo. Cada iteración de este bucle transita secuencialmente por cuatro etapas:

1. **Pensamiento (*Thought*):** El modelo deduce lógicamente el siguiente paso basándose en el historial. Esta externalización del monólogo interno (derivada de las técnicas *Chain-of-Thought*) reduce sustancialmente la tasa de alucinaciones.
2. **Acción (*Action*):** El modelo invoca una función específica del catálogo MCP, inyectándole los argumentos sintácticos deducidos (ej. `deploy_intent(name="api", port=80)`).
3. **Pausa (*Yield*):** El orquestador pausa la inferencia algorítmica, toma el control del hilo de ejecución, cruza la barrera de red hacia el servidor backend, ejecuta la acción física y espera el resultado.
4. **Observación (*Observation*):** El sistema inyecta el resultado físico (ya sea un éxito o una excepción de error del sistema operativo) de vuelta en la ventana de contexto del LLM.

El modelo reevalúa el estado global tras la observación y decide si necesita ejecutar una nueva acción o si la tarea ha concluido. Cuando dictamina que el objetivo se ha cumplido, transiciona a la fase final (*Final Answer*), devolviendo el control al usuario humano.

Como se ilustra en la **Figura 15**, este proceso rompe con el paradigma de petición-respuesta estático, instaurando un flujo de retroalimentación dinámica.

<div style="max-width: 10cm; margin: 0 auto;">

```mermaid
flowchart TD
  A([Entrada: Prompt]) --> B[Pensamiento: LLM]
  B --> C{Requiere\nAcción Física?}
  C -->|Sí| D[Acción: Invocación JSON-RPC MCP]
  C -->|No| G([Salida: Respuesta Final])
  
  D --> E[Pausa: Ejecución en Backend / K8s]
  E --> F[Observación: Resultado o Error 422]
  
  F -->|Inyección en Contexto| B
  
  classDef llm fill:#fff3e0,stroke:#f57c00,stroke-width:2px;
  classDef phys fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
  classDef term fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;
  
  class B,C llm;
  class D,E,F phys;
  class A,G term;
```

</div>
<p align="center"><i><b>Figura 15:</b> Diagrama de flujo del bucle cognitivo ReAct (Reasoning and Acting).</i></p>

Para ilustrar el funcionamiento de este motor de orquestación, se formaliza a continuación su arquitectura mediante pseudocódigo:

```text
01 ENTRADA: 
02  peticion_usuario -> Cadena de texto natural
03  contexto_historico -> Memoria de la sesión actual
04 
05 SALIDA: 
06  respuesta_final -> Cadena de texto natural o Markdown
07 
08 INICIO
09   AÑADIR peticion_usuario A contexto_historico
10   Variable turno_actual = 0
11   Variable MAX_TURNOS = 5 // Prevención de bucles infinitos (Infinite Loop)
12 
13   MIENTRAS turno_actual < MAX_TURNOS HACER
14     // 1. Inferencia del LLM (Thought + Action)
15     Variable respuesta_llm = InvocacionRed(contexto_historico, herramientas_mcp)
16     
17     SI respuesta_llm ES texto_plano ENTONCES
18       // El Agente decide que ha terminado y se dirige al humano
19       RETORNAR respuesta_llm
20     FIN SI
21 
22     SI respuesta_llm ES invocacion_herramienta ENTONCES
23       Variable nombre_funcion = respuesta_llm.obtenerNombre()
24       Variable argumentos = respuesta_llm.obtenerArgumentos()
25       Variable resultado_accion
26       
27       INTENTAR
28         // 2 y 3. Ejecución y Pausa
29         resultado_accion = EjecutarProcesoLocal(nombre_funcion, argumentos)
30       CAPTURAR ExcepcionHttp COMO error
31         // Serialización del error para su interpretación por el LLM
32         resultado_accion = error.obtenerMensajeHumano() 
33       FIN INTENTAR
34 
35       // 4. Observación
36       AÑADIR "Herramienta retornó: " + resultado_accion A contexto_historico
37     FIN SI
38     
39     turno_actual = turno_actual + 1
40   FIN MIENTRAS
41   
42   LANZAR Excepcion("Límite de razonamiento excedido. El Agente está atascado.")
43 FIN
```
<p align="center"><i><b>Algoritmo 3:</b> Bucle de Orquestación Cognitiva (ReAct Loop).</i></p>

La inclusión explícita de la constante `MAX_TURNOS` es un mecanismo de salvaguarda (*Fail-Safe*) crítico en sistemas autónomos, garantizando que un LLM confundido no agote las cuotas de facturación de la API externa (consumo masivo de tokens) iterando indefinidamente sobre un fallo irresoluble.

#### Recuperación de llamadas escritas como texto

Algunos modelos locales no usan la API de herramientas y escriben la llamada en el contenido del mensaje: un objeto `{"name": ..., "arguments": ...}`, a veces dentro de un bloque de código o de etiquetas `<tool_call>`, o el nombre de la herramienta seguido de sus argumentos (`deploy_congress_web {"project_name": ...}`). Cuando la respuesta no trae llamadas por la API, el orquestador las busca en el texto (`_recover_text_tool_calls`) con tres restricciones: la herramienta debe estar entre las ofrecidas en esa petición, los argumentos deben ser un objeto JSON y el texto que no forma parte de la llamada se conserva. Una llamada recuperada sigue el mismo camino que cualquier otra: validación del esquema en el servidor MCP, políticas del backend y aprobación humana. Los bloques de razonamiento (`<think>`) que algunos modelos escriben en línea se eliminan antes de mostrar la respuesta.

### 6.3.2. *Feedback Loop* de Seguridad y Autocorrección

La principal ventaja operativa del bucle ReAct reside en la rama `CAPTURAR ExcepcionHttp` (línea 25 del Algoritmo 3). En la topología descrita en el Capítulo 5, el núcleo Hexagonal (Backend) protege la infraestructura emitiendo respuestas de error deterministas (ej. un código HTTP `422 Unprocessable Entity`) cuando el agente intenta vulnerar políticas (como abrir el puerto 22).

En sistemas convencionales, esta excepción HTTP provocaría la terminación abrupta de la sesión, obligando al usuario a reiniciar el flujo. Sin embargo, el *Agentic Deployer* instaura un mecanismo de resiliencia cognitiva denominado **Feedback Loop**. 

Cuando el Servidor MCP intercepta el error `422`, no detiene el orquestador. Por el contrario, inyecta la traza de la excepción directamente como una **Observación** en el contexto de trabajo del LLM.
Este flujo produce un comportamiento autorregulado:
1. El Agente lee que su *Action* previa fue rechazada por vulneración de la política de puertos.
2. Su capa de inferencia razona (*Thought*) que el puerto 22 está restringido por la normativa institucional.
3. De forma autónoma, el Agente no propaga la excepción como un fallo irresoluble al usuario; en su lugar, ejecuta una nueva *Action* recalculando un puerto lícito (ej. el puerto 8000), o bien genera una *Final Answer* notificando con precisión técnica al usuario sobre el rechazo y solicitando instrucciones alternativas.

Este ciclo de retroalimentación aporta resiliencia frente a errores sintácticos o de validación de parámetros, trasladando la necesidad de corrección hacia el propio modelo de lenguaje antes de requerir intervención directa del usuario. De este modo, la arquitectura hexagonal actúa como marco determinista de validación, mientras que el bucle ReAct permite al agente ajustar los parámetros hasta satisfacer las restricciones del *Golden Path* correspondiente.
