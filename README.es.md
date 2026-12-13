# Agentic Deployer

<p align="center">
  <b><a href="README.md">English</a></b> | <b>Español</b>
</p>
<p align="center">
  <a href="https://github.com/JesusSolisOrtega/agentic-deployer/actions/workflows/ci.yml"><img src="https://github.com/JesusSolisOrtega/agentic-deployer/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" /></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/license-AGPL--3.0-green" alt="AGPL-3.0" />
  <a href="https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0"><img src="https://img.shields.io/github/v/release/JesusSolisOrtega/agentic-deployer" alt="Release" /></a>
</p>

Una plataforma interna de despliegue en la que el personal investigador pide
infraestructura en lenguaje natural y un agente LLM convierte la petición en un
despliegue que un técnico de sistemas aprueba antes de que llegue al clúster.

El agente nunca toca el clúster ni sus credenciales. Solo accede a la plataforma a
través de un catálogo acotado de herramientas
[Model Context Protocol](https://modelcontextprotocol.io); un código determinista valida
cada petición y una persona la aprueba.

<p align="center">
  <img src="docs/img/chat_hitl_notification.png" alt="Chat con el panel de seguimiento de solicitudes" width="49%" />
  <img src="docs/img/dashboard_hitl.png" alt="Panel de operaciones HITL" width="49%" />
</p>

## Funcionalidades

- **Peticiones conversacionales.** Un chat en Streamlit con un agente ReAct que pide los
  datos que faltan, sigue las solicitudes del usuario y avisa cuando se aprueban o
  rechazan.
- **Catálogo de herramientas MCP.** Herramientas por tipo de servicio (web de congreso,
  CMS departamental, aplicación Python, web estática, base de datos, baja y consulta de
  estado). La imagen, el puerto y los recursos los fija la herramienta, así que una
  imagen o un puerto privilegiado inyectados no se pueden expresar.
- **Validador de seguridad determinista.** Nombres DNS-1123, puertos no privilegiados,
  imágenes con versión fija de registros de confianza, cuotas de CPU y memoria, sin
  secretos en variables de entorno.
- **Supervisión humana (HITL).** Cada solicitud espera en `PENDING_APPROVAL` hasta que un
  técnico la aprueba o la rechaza en el panel.
- **Respuestas verificadas.** El chat advierte de cualquier respuesta que afirme un
  registro o cite un identificador que ninguna herramienta devolvió.
- **Cualquier LLM, primero en local.** Ollama por defecto (IBM Granite 4.0 H-Tiny), u
  OpenAI, Gemini, Groq, Mistral y Cohere. Claude Code y otros clientes MCP usan el mismo
  servidor.
- **Transporte para producción.** MCP por stdio por defecto, o Streamable HTTP como
  servidor de recursos OAuth 2.1 (validación de JWT, metadatos RFC 9728).

## Inicio rápido

Requiere Python 3.12 o superior.

```bash
./scripts/install.sh                                   # venv, dependencias, Chromium, .env
source .venv/bin/activate

uvicorn app.infrastructure.main:app --port 8000        # backend + panel
streamlit run app/agent_layer/chat_app.py              # chat (motor de demostración determinista)
```

Abre el chat en <http://localhost:8501>, pide «la web del congreso de IA, 300
asistentes» y aprueba la solicitud en el panel, en <http://localhost:8000>.

Con un modelo local:

```bash
ollama pull hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M
LLM_PROVIDER=ollama streamlit run app/agent_layer/chat_app.py
```

Los proveedores en la nube, los transportes MCP y la autorización se describen en
[Configuration](docs/configuration.md).

## Cómo funciona

```mermaid
flowchart LR
  U((Investigador)) --> UI["Chat<br>agente ReAct"]
  UI <--> LLM[LLM]
  UI <-->|MCP| MCP["Servidor MCP<br>catálogo"]
  MCP -->|intención| CORE["Backend<br>validador + máquina de estados"]
  T((Técnico)) --> DASH["Panel HITL"] --> CORE
  CORE -->|al aprobar| K8S[(Clúster)]
```

1. El agente elige una herramienta y rellena unos pocos datos de negocio; el servidor MCP
   los normaliza y envía una intención al backend.
2. El backend la valida y la guarda como `PENDING_APPROVAL`, o devuelve un error con el
   que el agente puede corregirla.
3. Un técnico revisa el manifiesto generado y la aprueba o la rechaza.
4. El investigador sigue el estado desde el chat.

Más detalle en [Architecture](docs/architecture.md) y en las
[decisiones de diseño](docs/decisions/README.md).

## Evaluación

Se evaluaron de extremo a extremo 24 modelos locales y en la nube: 8 conversaciones de
investigadores (incluida una inyección de *prompt*), 3 repeticiones cada una, puntuadas
automáticamente contra el backend real.

- 15 modelos acertaron las 24 conversaciones, 8 de ellos locales.
- Ningún modelo registró una imagen insegura en 2.160 conversaciones puntuadas.
- El modelo local por defecto, Granite 4.0 H-Tiny, obtuvo 24/24 en todas las ejecuciones,
  con una mediana de 1,5 s por conversación en la GPU de 6 GB de un portátil.
- Las pruebas metamórficas con 21 modelos encontraron cuatro defectos en el contrato de
  las herramientas, todos corregidos; seis modelos son invariantes dentro del sistema y
  ninguno aislado.

Método, resultados completos y cómo reproducirlos: [Evaluation](docs/evaluation.md).

## Estado del proyecto

La plataforma es un prototipo funcional. El clúster está simulado (`FakeK8sAdapter`
escribe en disco los manifiestos Deployment, Service e Ingress) y solo el servidor MCP
está autenticado.

## Hoja de ruta

- Adaptador para Kubernetes/OpenShift y una alternativa GitOps (Argo CD, Flux).
- Autenticación y roles en el backend y el panel, con la identidad del usuario llevada
  desde el chat hasta el historial de auditoría.
- Repositorio en PostgreSQL y varios procesos de trabajo.
- Edición de una solicitud en el panel antes de aprobarla.
- Registro y aviso de peticiones sospechosas.
- Políticas como código (OPA o Kyverno) para las reglas del validador.

## Documentación

La documentación técnica está en inglés, en [`docs/`](docs/README.md):

| | |
|---|---|
| [Architecture](docs/architecture.md) | Componentes, ciclo de vida, capas de seguridad, API |
| [Design decisions](docs/decisions/README.md) | Registros de decisiones de arquitectura |
| [Configuration](docs/configuration.md) | Proveedores, modelos, transportes MCP, OAuth |
| [Evaluation](docs/evaluation.md) | Método, resultados, reproducción |
| [Development](docs/development.md) | Pruebas, controles de calidad, CI, versiones |
| [Extending](docs/extending.md) | Clúster real, políticas, nuevas herramientas, persistencia |
| [Changelog](CHANGELOG.md) | Cambios por versión |

## Origen

La versión [1.0.0](https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0)
acompaña al Trabajo Fin de Máster del autor en Ingeniería del Software en la Universidad
de Sevilla. Su árbol de código contiene la memoria en español e inglés (`memoria/`, con
licencia CC BY-NC-SA 4.0) y congela el código, los datos y el entorno de sus resultados.
La versión entregada originalmente está etiquetada como
[`tfm-submission`](https://github.com/JesusSolisOrtega/agentic-deployer/tree/tfm-submission).
El desarrollo continúa aquí como proyecto personal. Para citarlo, usa
[`CITATION.cff`](CITATION.cff).

## Licencia

Copyright (C) 2026 Jesús Solís Ortega.

El software se distribuye bajo la
[GNU Affero General Public License v3.0](LICENSE). Las organizaciones que quieran usarlo
sin las obligaciones de la AGPL, o necesiten ayuda para integrarlo, pueden contactar con
el autor en [jesussolisortega@gmail.com](mailto:jesussolisortega@gmail.com).
