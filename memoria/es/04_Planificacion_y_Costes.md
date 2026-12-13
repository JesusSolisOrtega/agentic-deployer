# Capítulo 4. Gestión y Viabilidad del Proyecto

La construcción de un sistema que hibrida disciplinas clásicas de Ingeniería de Software con dominios emergentes como la Inteligencia Artificial Generativa exige un marco de planificación riguroso pero flexible. Este capítulo documenta las restricciones del proyecto, la estructura de *sprints*, el seguimiento global de desviaciones y un análisis económico completo que evalúa tanto el coste del desarrollo como la viabilidad de adopción institucional. Asimismo, la articulación de este capítulo inmediatamente a continuación del marco metodológico responde al principio de planificación formal de la ingeniería de software: las restricciones, el cronograma de sprints y el presupuesto de desarrollo se definen con carácter previo al diseño de la arquitectura. Por su parte, el estudio de viabilidad de adopción institucional y la proyección de Retorno de Inversión (ROI) se formulan en este capítulo como un modelo analítico ex-ante basado en hipótesis operativas de servicio, cuya confirmación experimental y validez cuantitativa se evalúan y contrastan en el Capítulo 9 (Resultados Experimentales y Evaluación). El desglose pormenorizado de las retrospectivas por sprint se encuentra en el **Anexo B**.

---

## 4.1. Plan de Proyecto — Contexto y Restricciones

### 4.1.1. Restricciones Estructurales

El *Agentic Deployer* se desarrolla en el contexto de un Trabajo de Fin de Máster bajo las siguientes restricciones:

- **Dedicación:** Régimen parcial de investigación (~15–20 horas semanales, compatibles con actividad profesional externa).
- **Equipo:** 1 alumno investigador + 1 tutor académico (sesiones de supervisión periódicas, con cadencia condicionada a la disponibilidad de ambas partes).
- **Infraestructura:** Entorno de desarrollo local (portátil personal), sin coste de nube durante el desarrollo.
- **Metodología:** Iterativa incremental, centrada en el dominio (*Domain-First*).

### 4.1.2. Principio de Flexibilidad y Priorización Adaptativa

> **Nota sobre el carácter de la planificación:** La planificación aquí descrita es de carácter **indicativo y orientativo**, no normativo. Dado que el presente TFM se desarrolla en régimen de dedicación parcial, compatibilizado con compromisos profesionales y personales de carácter variable, se asume *a priori* que los intervalos temporales de cada sprint son permeables: su ejecución puede acelerarse, posponerse o solaparse según la disponibilidad real del investigador y la capacidad de respuesta del tutor en los hitos críticos de revisión.

Esta aproximación es coherente con las recomendaciones de gestión ágil de proyectos de I+D aplicados en contextos académicos (IEEE Std 12207, ISO/IEC 29110), donde la rigidez del cronograma es sustituida por la **priorización explícita de objetivos**: se garantiza primero el alcance mínimo viable (MVP) y, en función del tiempo residual, se abordan los módulos de mayor complejidad o acabado opcionales.

**Jerarquía de prioridades del proyecto:**

| Prioridad | Módulo | Estado |
|---|---|---|
| **P0 — MVP obligatorio** | Núcleo hexagonal, validador de seguridad, API REST, FSM, Dashboard HITL | Completado |
| **P1 — Diferenciador académico** | Servidor MCP (SDK oficial), agente ReAct, multiproveedor LLM, QA avanzado | Completado |
| **P2 — Excelencia y acabado** | `OllamaLLMClient`, persistencia (SQLite), catálogo extendido (7 herr.), evidencias empíricas (MCP Inspector), exp. cognitivos multi-modelo | Completado |
| **P3 — Trabajo futuro** | `RealK8sAdapter` (integración clúster físico), RBAC, CI/CD cloud, multi-clúster | Roadmap |
<p align="center"><i><b>Tabla 2:</b> Módulos de desarrollo y jerarquía de prioridades.</i></p>

Únicamente los módulos **P0 y P1 son necesarios para la evaluación académica**. Los módulos P2 se han abordado con éxito en la recta final de consolidación, logrando un nivel de excelencia técnica que fortalece la robustez del proyecto. Los módulos P3 quedan explícitamente documentados como líneas de trabajo futuro (Sección 10.3).

### 4.1.3. Identificación de Interesados (*Stakeholders*)

En el marco metodológico de la ingeniería del software y la gestión ágil de proyectos (ISO/IEC 29110), la correcta identificación de los interesados (*stakeholders*) permite acotar las expectativas, responsabilidades operativas y criterios formales de aceptación del sistema. En el proyecto intervienen cinco perfiles clave:

- **Investigador / Desarrollador (Jesús Solís Ortega):** Responsable de la ejecución técnica integral del TFM, abarcando el análisis de requisitos, modelado arquitectónico C4, implementación del núcleo hexagonal y servidores MCP, diseño de la interfaz HITL, ejecución de la suite de pruebas avanzadas y redacción documental de la memoria.
- **Tutor Académico (Manuel Resinas Arias de Reyna):** Director del Trabajo de Fin de Máster. Responsable de la supervisión metodológica continua, orientación investigadora, validación conceptual de las decisiones de diseño y control de calidad de los borradores técnicos.
- **Tribunal Evaluador (Comité Calificador EIP):** Órgano colegiado responsable de la evaluación académica formal y calificación del trabajo en el acto de defensa pública, conforme a las rúbricas institucionales de la Universidad de Sevilla.
- **Servicio de Informática y Comunicaciones (SIC):** Actor departamental de referencia en el caso de estudio. Representa el rol de operador de sistemas y administrador del clúster corporativo, fijando las restricciones de seguridad (*SecurityContext*), políticas de cuotas y asumiendo la autoridad final en la aprobación de despliegues.
- **Investigadores y Docentes Universitarios (Usuarios Finales):** Perfiles académicos demandantes de infraestructura computacional (APIs en Python, CMS institucionales, webs departamentales) que interactúan con el sistema en lenguaje natural sin requerir competencias en administración de Kubernetes.

### 4.1.4. Plan de Comunicaciones y Seguimiento

Para garantizar el cumplimiento de los objetivos dentro de los márgenes de flexibilidad establecidos, se articuló un plan de seguimiento continuo estructurado en tres mecanismos operativos y soportado institucionalmente a través de **Microsoft Teams** y el **correo electrónico institucional**:

1. **Sesiones de tutorización y revisión de hitos:** Reuniones periódicas de seguimiento y dirección telemáticas mediante videoconferencia en Microsoft Teams, orientadas a la validación de los entregables principales de cada fase: formalización del problema y marco DSR (Sprint 1), arquitectura del servidor MCP y desacoplamiento LLM (Sprints 3 y 4), y auditoría de la estrategia de QA y resultados empíricos (Sprint 5 y Fase 7).
2. **Canal de comunicación continua:** Empleo preferente del correo electrónico institucional de la Universidad de Sevilla y la plataforma Microsoft Teams para el intercambio de mensajes, notificación de avances, consulta de dudas metodológicas puntuales y resolución ágil de bloqueos técnicos.
3. **Revisión iterativa y escalonada de la memoria:** Entrega por bloques temáticos cerrados compartidos a través de dichos canales institucionales (fundamentación teórica, arquitectura e implementación, evaluación experimental y conclusiones), facilitando una retroalimentación progresiva e integrada antes del depósito formal.

---

## 4.2. Estructura de Sprints y Estimación de Esfuerzo

### 4.2.1. Diagrama de Planificación

La planificación se estructura en **5 sprints temáticos** más una fase transversal de redacción y una fase de consolidación de excelencia (representadas en los cronogramas de Gantt de la **Figura 3** y la **Figura 4**), con un esfuerzo total **estimado** de **~300 horas** (±15% de margen de contingencia estándar). Las fechas son referencias aproximadas sujetas al principio de flexibilidad enunciado en la sección anterior. El esfuerzo real registrado al cierre del proyecto fue de **~340 horas** (+13%); el desglose de desviaciones por fase se documenta en la §4.3.

```mermaid
gantt
  title Plan de Proyecto — Sprints de Desarrollo (Fase Core y Agéntica)
  dateFormat YYYY-MM-DD
  axisFormat %b

  section P0 · Sprint 1<br>- Núcleo Hexagonal
  Modelado de Entidades (DeploymentIntent)    :s1a, 2026-03-02, 5d
  SecurityContextValidator (Algoritmo 1)     :s1b, after s1a, 5d
  Ports y Contratos (DeployPort)         :s1c, after s1b, 4d
  Tests Unitarios y Property-Based (Hypothesis) :s1d, after s1c, 7d

  section P0 · Sprint 2<br>- Backend HITL y FSM
  API REST FastAPI (endpoints MCP + HITL)    :s2a, 2026-03-23, 6d
  FSM y transiciones de estado          :s2b, after s2a, 4d
  Dashboard HTML (polling asíncrono)       :s2c, after s2b, 5d
  Tests de integración (use_cases)        :s2d, after s2c, 6d

  section P1 · Sprint 3<br>- Golden Paths y FakeK8s
  FakeK8sAdapter (YAML Deployment+Service+Ingress):s3a, 2026-04-13, 7d
  Herramientas MCP (Golden Paths)        :s3b, after s3a, 5d
  Pipeline CI local (scripts/run_tests.sh)        :s3c, after s3b, 3d
  Linting Ruff + Type-checking Mypy       :s3d, after s3c, 3d

  section P1 · Sprint 4<br>- Agente ReAct y MCP SDK
  Integración SDK MCP oficial          :s4a, 2026-05-04, 6d
  LLMClient ABC + OllamaLLMClient        :s4b, after s4a, 5d
  AgentOrchestrator (bucle ReAct)        :s4c, after s4b, 5d
  Chat Streamlit + System Prompt SIC       :s4d, after s4c, 5d
```
<p align="center"><i><b>Figura 3:</b> Diagrama de Gantt (Parte 1). Planificación orientativa de los Sprints 1 a 4 (núcleo y agente).</i></p>

```mermaid
gantt
  title Plan de Proyecto — QA Avanzado y Consolidación Técnica
  dateFormat YYYY-MM-DD
  axisFormat %b

  section P1 · Sprint 5<br>- QA Avanzado
  Mutation Testing (mutmut)           :s5a, 2026-05-25, 7d
  Pruebas Metamórficas (MR)           :s5b, after s5a, 5d
  Pruebas de carga (Locust)           :s5c, after s5b, 4d
  E2E Playwright (Dashboard HITL)        :s5d, after s5c, 3d

  section P2 · Fase 6<br>- Redacción y Cierre
  Redacción de Capítulos 1-5           :s6a, 2026-06-15, 21d
  Redacción de Capítulos 6-9           :s6b, after s6a, 14d
  Revisión tutor + correcciones iterativas    :s6c, after s6b, 28d
  Acabado P2 (costes, evidencias, anexos)    :s6d, after s6c, 14d

  section P2 · Fase 7<br>- Excelencia Técnica
  Persistencia ACID (SQLite) e Inyección de Dep. :s7a, after s6d, 7d
  Ampliación MCP a 7 herramientas operativas   :s7b, after s7a, 5d
  QA 360 y Experimentos Multi-Modelo (Coder)   :s7c, after s7b, 6d
```
<p align="center"><i><b>Figura 4:</b> Diagrama de Gantt (Parte 2). Planificación orientativa del QA avanzado y las fases de cierre/consolidación.</i></p>

#### 4.2.1.1. Interpretación Temporal de los Cronogramas y Ruta Crítica

Los diagramas de Gantt de las Figuras 3 y 4 representan la distribución temporal del proyecto a lo largo de un horizonte de seis meses (marzo a agosto de 2026), articulando la ruta crítica del desarrollo y la asignación de prioridades:

1. **Horizonte de Construcción del MVP (Figura 3 · Sprints 1 a 4):** Abarca la ventana temporal de marzo a mayo de 2026. Esta primera etapa impone una secuenciación estrictamente lineal en su ruta crítica: los Sprints 1 y 2 (calificados como prioridad P0) concentran el esfuerzo inicial sobre el núcleo hexagonal y el backend determinista. La finalización de estas bases condiciona el inicio del Sprint 3 (adaptadores y plantillas YAML) y del Sprint 4 (orquestación agéntica y MCP), garantizando que la integración de la IA se apoye sobre un perímetro determinista ya operativo. Para una descripción pormenorizada de los objetivos funcionales de cada uno de estos sprints, véase la Sección 3.2.
2. **Horizonte de Verificación, Documentación y Consolidación (Figura 4 · Sprint 5, Fases 6 y 7):** Abarca la ventana temporal de finales de mayo a agosto de 2026. A diferencia del bloque anterior, la planificación evoluciona hacia una dinámica concurrente: el Sprint 5 (QA avanzado) somete el MVP a pruebas de mutación y metamórficas antes de congelar la base de código. Sobre este incremento estable, la Fase 6 (redacción y cierre) distribuye la elaboración de la memoria en entregas escalonadas que se intercalan con los ciclos de revisión tutorial (Sección 4.1.2), culminando en la Fase 7 con la consolidación técnica final (persistencia transaccional SQLite y benchmark comparativo).

Esta distribución en el calendario fundamenta la asignación de la carga horaria neta estimada que se desglosa en la Tabla 3.

### 4.2.2. Estimación de Esfuerzo por Sprint

La siguiente tabla refleja la estimación inicial de esfuerzo neto, asumiendo un ritmo de trabajo parcial y la incorporación de asistencia mediante herramientas de IA generativa, cuyo efecto es la aceleración del ciclo de implementación sin merma de la calidad del análisis.

| Sprint | Fase | Estimación (h) | Rango (±15%) | Prioridad |
|---|---|---|---|---|
| Sprint 1 | Núcleo Hexagonal | 50h | 43–58h | P0 |
| Sprint 2 | Backend HITL y FSM | 45h | 38–52h | P0 |
| Sprint 3 | Golden Paths y FakeK8s | 40h | 34–46h | P1 |
| Sprint 4 | Agente ReAct y MCP SDK | 55h | 47–63h | P1 |
| Sprint 5 | QA Avanzado | 45h | 38–52h | P1 |
| Fase 6 | Redacción y Cierre | 55h | 47–63h | P2 |
| Fase 7 | Excelencia Técnica | 10h | 8–12h | P2 |
| **Total estimado** | | **~300h** | **~255–345h** | |
<p align="center"><i><b>Tabla 3:</b> Estimación de esfuerzo neto por Sprint.</i></p>

> **Nota sobre el uso de asistentes de IA:** La asistencia mediante un agente de IA de codificación (Google Gemini Advanced, utilizado para aceleración de *scaffolding*, generación de código *boilerplate*, revisión de lógica y apoyo en la redacción técnica) permitió comprimir el tiempo de implementación en fases que de otro modo habrían requerido un esfuerzo sustancialmente mayor. Esto es coherente con la línea de investigación del propio proyecto, que postula la utilidad de los agentes LLM como asistentes en flujos de trabajo técnicos complejos.
>
> La revisión y ampliación posterior a la entrega (evaluación final de 24 modelos, pruebas metamórficas en producción, mejoras de la interfaz conversacional, integración continua y revisión de la memoria) se realizó con la asistencia de Claude Code (Anthropic, modelo Claude Opus 5.5) en el mismo papel instrumental: ejecución de las evaluaciones, apoyo en el código y en la redacción, y verificación de la coherencia entre cifras, tablas y referencias. Las decisiones de diseño, los criterios de evaluación y las conclusiones siguen siendo del autor.

---

## 4.3. Esfuerzo de Desarrollo y Desviaciones

Frente a la estimación inicial de ~300 horas, el cierre empírico del proyecto arrojó un esfuerzo total de **~340 horas**, lo que representa una desviación del **+13%**. Esta inversión adicional se encuadra holgadamente dentro del margen de contingencia previsto (±15%) y se asumió de manera deliberada en la recta final para elevar el MVP a un estándar de excelencia ingenieril (implementación de persistencia ACID en SQLite, ampliación de 4 a 7 herramientas MCP, análisis detallado de mutantes y la validación de la hipótesis de "Rescate Cognitivo" mediante experimentos multi-modelo).

La adopción de asistentes de Inteligencia Artificial (Google Gemini Advanced) demostró actuar como un multiplicador de productividad esencial. Permitió absorber esta densidad arquitectónica dentro de un cronograma manejable para un único ingeniero, validando de forma recursiva la hipótesis de investigación del TFM sobre la utilidad de los agentes LLM en ciclos de vida de software.

La siguiente tabla resume las desviaciones por fase:

| Fase | Estimación (h) | Real (h) | Desviación | Causa Principal |
|---|---|---|---|---|
| Sprint 1 · Núcleo Hexagonal | 50 | ~55 | +10% | Ampliación del validador de seguridad |
| Sprint 2 · Backend HITL y FSM | 45 | ~45 | 0% | Desarrollo ajustado a la previsión |
| Sprint 3 · Golden Paths y FakeK8s | 40 | ~46 | +15% | Integración dual SDK MCP |
| Sprint 4 · Agente ReAct y MCP SDK | 55 | ~62 | +13% | Agente ReAct + Ollama nativo |
| Sprint 5 · QA Avanzado | 45 | ~50 | +11% | Análisis detallado de mutantes |
| Fase 6 · Redacción y Cierre | 55 | ~64 | +16% | Densidad técnica y extensión final (~150 págs frente a ~100 estimadas) |
| Fase 7 · Excelencia Técnica | 10 | ~18 | +80% | QA final, Base de Datos y Evaluación Empírica (Coder/Cloud) |
| **Total** | **~300** | **~340** | **~+13%** | |
<p align="center"><i><b>Tabla 4:</b> Resumen de desviaciones de tiempo por fase.</i></p>

> **Nota aclaratoria sobre la desviación temporal:** Una desviación del **+13%** respecto a la estimación de referencia se sitúa cómodamente dentro del margen de contingencia previsto (±15%). Esta inversión de horas extra (~40h) se asumió de manera consciente y deliberada para garantizar un acabado de excelencia académica e ingenieril en la recta final (Fase 7), demostrando que el proyecto puede escalar a estándares corporativos manteniendo la planificación original bajo control. El desglose pormenorizado por sprint con las retrospectivas detalladas, incluyendo los hitos completados y las lecciones aprendidas, se documenta en el **Anexo B**.

---

## 4.4. Control de Cambios: Evolución y Trazabilidad desde la Propuesta Inicial

En cumplimiento de las buenas prácticas de ingeniería de software y las directrices de la rúbrica de evaluación académica (apartado de *Control de cambios*), a continuación se documentan formalmente las decisiones de diseño que adaptaron y maduraron el alcance del sistema respecto a la propuesta de proyecto registrada inicialmente.

**Línea base registrada inicialmente:**
* *Título de la propuesta:* «Diseño e implementación de una Plataforma Interna de Despliegue (IDP) en OpenShift controlada por Agentes IA mediante el protocolo MCP».
* *Descripción inicial:* Desarrollo de un middleware de *Platform Engineering* para la gestión automatizada del ciclo de vida de aplicaciones sobre entornos OpenShift/OKD, estructurado bajo arquitectura hexagonal para exponer capacidades de infraestructura (IaC con OpenTofu [10]) a Agentes de Inteligencia Artificial gobernados por el estándar *Model Context Protocol* (MCP), con el fin de reducir la carga cognitiva de los desarrolladores mediante una interfaz conversacional estandarizada.

A lo largo de las iteraciones de desarrollo (Sprints 1 al 5), el análisis continuado del estado del arte y los hallazgos empíricos aconsejaron tres refinamientos de ingeniería determinantes:

1. **Target de Infraestructura (OpenShift/OKD ↔ Kubernetes Nativo):**
   * *Decisión:* Red Hat OpenShift y su versión comunitaria OKD se fundamentan sobre el motor de orquestación de Kubernetes. En lugar de acoplar el middleware a APIs propietarias de OpenShift (como `DeploymentConfig` o `Route`), se decidió estandarizar la generación sobre primitivas declarativas universales de Kubernetes (`Deployment`, `Service`, `Ingress`, `SecurityContext`).
   * *Justificación y beneficio:* Esta decisión asegura la compatibilidad directa y nativa sobre clústeres OpenShift / OKD (que ejecutan dichos manifiestos sin fricción ni transformación adicional) al tiempo que previene el *vendor lock-in*, permitiendo que la IDP funcione sobre cualquier distribución *Cloud Native* (K3s, EKS, GKE o bare-metal).
2. **Refinamiento de la Provisión (De OpenTofu a *Golden Paths* Declarativos Nativos):**
   * *Decisión:* La propuesta preliminar contemplaba que el agente IA generase scripts en OpenTofu [10] (IaC en sintaxis HCL). Sin embargo, la revisión de la literatura científica contemporánea sobre generación de código con LLMs (Anjum, IEEE Software [11]; Tarasova et al., IEEE Cloud Summit [12]) evidenció que forzar a un modelo de lenguaje a sintetizar código HCL estocástico introduce severos riesgos de alucinación, vulnerabilidades de red y derivas de estado acumulativas.
   * *Justificación y beneficio:* Siguiendo las directrices consolidadas de *Platform Engineering* (Spotify, Gartner [7, 8]), se optó por un enfoque arquitectónico superior: la definición determinista de **Golden Paths**. La IA no redacta código de infraestructura desde cero; únicamente infiere y negocia los parámetros de dominio en lenguaje natural, delegando la síntesis de los manifiestos en plantillas pre-validadas y fuertemente tipadas en el núcleo hexagonal, garantizando predictibilidad y cumplimiento estricto de políticas de seguridad.
3. **Mecanismo de Gobernanza: Incorporación del Patrón Human-In-The-Loop (HITL) y FSM:**
   * *Decisión:* Se incorporó una máquina de estados finita inmutable (FSM) y un panel de operaciones asíncrono para el técnico del SIC.
   * *Justificación y beneficio:* Para dar respuesta al imperativo de seguridad institucional del Servicio de Informática y neutralizar el riesgo de ataques por inyección de instrucciones (*Prompt Injection*) [28], ninguna acción propuesta por la IA puede impactar en el clúster sin la autorización previa y explícita de un operador humano.

En la **Tabla 5** se sintetiza la trazabilidad formal y el control de cambios entre la propuesta inicial y el sistema finalmente implementado:

| Dimensión del Proyecto | Propuesta Inicial Registrada | Realidad Final Implementada | Justificación y Beneficio Obtenido |
|---|---|---|---|
| **Paradigma Central** | Plataforma Interna de Desarrollo (IDP) | Plataforma Interna de Desarrollo (IDP) | **Mantenido al 100%.** Autoservicio para reducir carga cognitiva. |
| **Arquitectura Base** | Arquitectura Hexagonal (*Ports & Adapters*) | Arquitectura Hexagonal (*Ports & Adapters*) | **Mantenido al 100%.** Aislamiento estricto de lógica de negocio frente a dependencias externas. |
| **Protocolo de IA** | *Model Context Protocol* (MCP) | *Model Context Protocol* (MCP) | **Mantenido al 100%.** SDK oficial MCP con transportes stdio y Streamable HTTP. |
| **Target de Cómputo** | OpenShift / OKD | Kubernetes Core / OpenShift / OKD | Estandarización sobre la API universal de K8s, garantizando interoperabilidad en OpenShift y evitando *vendor lock-in*. |
| **Mecanismo de Provisión** | IaC con OpenTofu [10] / Terraform | *Golden Paths* declarativos nativos (YAML) | Eliminación de riesgos de alucinación de código HCL [11, 12]; síntesis determinista. |
| **Gobernanza Operativa** | Ejecución directa por el agente | Supervisión *Human-In-The-Loop* (FSM) | Garantía de seguridad institucional ante alucinaciones y *Prompt Injection*. |
<p align="center"><i><b>Tabla 5:</b> Matriz de control de cambios y trazabilidad frente a la propuesta inicial.</i></p>

---

## 4.5. Análisis Económico del Desarrollo

El proyecto fue desarrollado utilizando recursos de código abierto e infraestructura personal, por lo que el coste material directo fue marginal. No obstante, para evaluar la viabilidad económica de la solución, se ha calculado el **coste de oportunidad equivalente**: la inversión que requeriría el proyecto si se externalizara en el mercado tecnológico español a tarifas de 2026.

### 4.5.1. Costes de Recursos Humanos

| Perfil | Tarifa/hora | Horas | Coste de oportunidad |
|---|---|---|---|
| **Alumno Investigador** (Ingeniero Junior — equivalente mercado) | 22 €/h | ~340h | ~7.480 € |
| **Tutor Académico** (Perfil Senior / Supervisor I+D) | 75 €/h | ~45h *(sesiones periódicas + revisión documental + feedback)* | ~3.375 € |
| **Subtotal Recursos Humanos** | | **~385h** | **~10.855 €** |
<p align="center"><i><b>Tabla 6:</b> Costes de Recursos Humanos (CAPEX equivalente).</i></p>

> **Nota metodológica:** Los valores representan el coste de oportunidad equivalente de mercado: la inversión económica que representaría este proyecto si se ejecutase bajo contrato profesional. El alumno no percibe remuneración; el tutor es compensado institucionalmente al margen de este cálculo.

### 4.5.2. Costes de Infraestructura y Herramientas

| Recurso | Proveedor | Coste imputable | Cálculo / Observación |
|---|---|---|---|
| **Portátil de desarrollo** | Hardware personal | **~126 €** | Portátil ~1.200 € · vida útil 4 años · fracción de uso TFM (6 meses / 48 meses) ≈ 150 € · factor dedicación parcial ~84% ≈ **126 €** |
| Sistema operativo y utilidades | Linux (Ubuntu) | 0 € | Open source |
| Python 3.12 + ecosistema | Open source | 0 € | — |
| FastAPI, Pydantic, Hypothesis, Pytest | Open source | 0 € | — |
| SDK MCP oficial (`mcp==2.2.0`) | Anthropic (MIT License) | 0 € | Open source |
| Ollama (servidor LLM local) | Open source | 0 € | Modelos gratuitos |
| **Asistente IA (Google Gemini Advanced)** | Google | **~120 €** | 20 €/mes × 6 meses. Utilizado para asistencia en codificación, scaffolding, revisión de lógica y apoyo en redacción técnica |
| OpenAI API (validación puntual) | OpenAI | ~15 € | Créditos de prueba |
| **Subtotal Infraestructura y Herramientas** | | **~261 €** | |
<p align="center"><i><b>Tabla 7:</b> Costes de Infraestructura y Herramientas (Fase de Desarrollo).</i></p>

### 4.5.3. Costes Totales de Desarrollo

| Categoría | Coste |
|---|---|
| Recursos Humanos (coste de oportunidad) | ~10.855 € |
| Infraestructura y herramientas | ~261 € |
| **Coste Total del Proyecto** | **~11.116 €** |
| **Coste por hora efectiva** | **~28,9 €/h** |
<p align="center"><i><b>Tabla 8:</b> Subtotal y costes totales de la fase de desarrollo.</i></p>

---

## 4.6. Coste de Adopción Corporativa y ROI

Esta sección responde a la pregunta estratégica: **¿Cuánto costaría adaptar e implantar el *Agentic Deployer* en un entorno institucional real**, como un Servicio de Informática universitario o un departamento de IT corporativo?

> **Nota metodológica sobre fuentes y referencias de costes:** Todos los importes económicos detallados en esta sección representan estimaciones de mercado a **fecha de redacción de esta memoria** y se han derivado de las siguientes fuentes públicas (consultadas durante el desarrollo del proyecto):
> - **Tarifas de API:** Páginas oficiales de *pricing* para desarrolladores ([OpenAI API Pricing](https://openai.com/api/pricing/), [Anthropic Console Pricing](https://www.anthropic.com/pricing), [Google AI Studio](https://ai.google.dev/pricing)).
> - **Hardware (Ollama Local):** Basado en el MSRP oficial de [NVIDIA para la serie RTX 4000](https://www.nvidia.com/es-es/geforce/graphics-cards/40-series/) y precios medios en distribuidores B2B.
> - **Infraestructura Cloud/VPS:** Estimaciones promediadas de catálogos públicos de proveedores IaaS ([AWS EC2](https://aws.amazon.com/es/ec2/pricing/), [Google Cloud Compute](https://cloud.google.com/compute/pricing), [Hetzner Cloud](https://www.hetzner.com/cloud/)).
> - **Coste Eléctrico:** Calculado asumiendo una tarifa media institucional/industrial de ~0,15 €/kWh en España, tomando como referencia los informes del [Mercado Eléctrico de Eurostat](https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Electricity_price_statistics) y Red Eléctrica de España.
> - **Salarios (Coste-Hora Técnico):** Estimados entre 40 €/h y 60 €/h (coste empresa total), en consonancia con la [Guía Salarial Hays España](https://guiasalarial.hays.es/) y el [Estudio de Remuneración de Michael Page](https://www.michaelpage.es/) para roles de *Platform Engineer* y *DevOps*.
>
> Debido a la volatilidad del sector tecnológico, estos valores constituyen una referencia base estructurada para el cálculo prospectivo de viabilidad y ROI, susceptible a fluctuaciones temporales.

### 4.6.1. Perfiles de Organización Adoptante

| Perfil | Descripción | Complejidad |
|---|---|---|
| **A — Universidad/Empresa Pequeña** | <5.000 usuarios, equipo IT de 1–3 personas, infraestructura local básica | Baja |
| **B — Universidad/Empresa Mediana** | 5.000–30.000 usuarios, departamento IT estructurado, K8s on-premise/híbrido | Media |
| **C — Gran Universidad/Empresa** | >30.000 usuarios, multi-clúster, equipo IT dedicado, auditoría RGPD estricta | Alta |
<p align="center"><i><b>Tabla 9:</b> Perfiles de Organización Adoptante (Casos A, B y C).</i></p>

### 4.6.2. Costes de Implantación (CAPEX — Inversión Inicial)

| Componente | Perfil A | Perfil B | Perfil C |
|---|---|---|---|
| **Adaptación del código** *(personalizar `SYSTEM_PROMPT`, herramientas MCP y políticas de seguridad al catálogo corporativo)* | 20h × 40 €/h = **800 €** | 60h × 50 €/h = **3.000 €** | 160h × 60 €/h = **9.600 €** |
| **Implementación `RealK8sAdapter`** *(integración con clúster físico vía `kubernetes-client`)* | 20h × 40 €/h = **800 €** | 40h × 50 €/h = **2.000 €** | 80h × 60 €/h = **4.800 €** |
| **Configuración y despliegue** *(CI/CD, variables de entorno, SSL, LDAP/SAML)* | 10h × 40 €/h = **400 €** | 30h × 50 €/h = **1.500 €** | 60h × 60 €/h = **3.600 €** |
| **Formación de administradores (HITL)** | 4h × 1 pers = **160 €** | 8h × 2 pers = **800 €** | 12h × 4 pers = **2.880 €** |
| **CAPEX Total** | **2.160 €** | **7.300 €** | **20.880 €** |
<p align="center"><i><b>Tabla 10:</b> Costes de Implantación (CAPEX - Inversión Inicial).</i></p>

### 4.6.3. Costes Operativos Anuales (OPEX)

#### Infraestructura de Servidor

| Componente | Perfil A | Perfil B | Perfil C |
|---|---|---|---|
| Servidor aplicación (FastAPI + MCP) | VPS 4 vCPU / 8 GB ≈ **600 €/año** | Servidor on-premise amortizado ≈ **300 €/año** | 3 réplicas en nube ≈ **3.600 €/año** |
| Almacenamiento (BD + logs YAML) | 50 GB SSD ≈ **60 €/año** | 200 GB ≈ **200 €/año** | 1 TB + backups ≈ **800 €/año** |
<p align="center"><i><b>Tabla 11:</b> Costes Operativos Anuales de Infraestructura (OPEX).</i></p>

#### Motor LLM — La Variable Determinante del OPEX

**Opción 1 — Ollama local (modelos open-source, recomendado para instituciones públicas)**

La adopción de modelos locales evita los gastos recurrentes (OPEX) a cambio de una inversión inicial (CAPEX) en hardware. A partir de los resultados empíricos (Capítulo 9), se proponen tres niveles de adopción corporativa según el equilibrio deseado entre coste y resiliencia cognitiva:

| Nivel (Caso de Uso) | Modelo Recomendado | VRAM | Inversión hardware (GPU, pago único) | Coste API | Privacidad |
|---|---|---|---|---|---|
| **Básico** (MVP / Pruebas) | `granite-4.0-h-tiny` (Q4_K_M) | 6–8 GB | ~400 € (ej. RTX 4060) | **0 €/año** | Total (Zero Data Retention) |
| **Intermedio** (Equilibrado) | `qwen2.5-coder:14b` / `mistral-nemo:12b` | 16 GB | ~500 € (ej. RTX 4060 Ti 16GB) | **0 €/año** | Total |
| **Enterprise** (Óptimo Corporativo) | `Qwen3-Coder-30B-A3B-Instruct` (MoE) | 24-48 GB | ~1.800 € - 5.000 € (ej. RTX 3090/4090 o dual) | **0 €/año** | Total |
<p align="center"><i><b>Tabla 12:</b> Costes Operativos Anuales de Motor LLM (Local vs Cloud) según niveles de adopción.</i></p>

> **Nota técnica sobre escalabilidad:** En el diseño inicial del proyecto, se preveía que la adopción institucional requeriría modelos de 14B o arquitecturas de 30B para solventar las vulnerabilidades lógicas detectadas en modelos generalistas de 7B. No obstante, la evaluación funcional del Capítulo 9 muestra que es técnicamente viable operar el sistema en un nivel de entrada: **IBM Granite 4.0 H-Tiny** (Nivel Básico; 4,2 GB cuantizado, licencia Apache 2.0) resolvió 24 de 24 conversaciones con 1,4–1,6 s de mediana en una GPU portátil de 6 GB, y `qwen2.5:7b` resolvió 23 de 24. Esto permite reducir significativamente el gasto de capital (CAPEX) necesario para la puesta en marcha. Los modelos de los niveles Intermedio y Enterprise son una recomendación de dimensionado, no se evaluaron en este trabajo. En consecuencia, el escalado hacia infraestructuras de Nivel Intermedio o Enterprise se plantea como un requisito reservado principalmente para instituciones (Perfil C) que deban soportar picos de alta concurrencia o flujos de orquestación de complejidad superior.

**Opción 2 — API en la nube**

Si la organización opta por delegar la inferencia cognitiva en proveedores externos (asumiendo que sus políticas de gobernanza admiten la transferencia de telemetría a terceros), el adaptador agnóstico `OpenAILLMClient` permite conectar de forma transparente con APIs comerciales en la nube. La siguiente tabla modela el impacto económico operativo anual según las tarifas vigentes por millón de tokens:

| Proveedor | Modelo | Precio entrada | Precio salida | Estimación anual* |
|---|---|---|---|---|
| OpenAI | GPT-4o-mini | 0,15 \$/MTok | 0,60 \$/MTok | **~160–650 €/año** |
| OpenAI | GPT-4o | 2,50 \$/MTok | 10,00 \$/MTok | **~2.700–11.000 €/año** |
| Anthropic | Claude Haiku | 0,25 \$/MTok | 1,25 \$/MTok | **~290–1.150 €/año** |
| Google | Gemini Flash | 0,075 \$/MTok | 0,30 \$/MTok | **~80–330 €/año** |
<p align="center"><i><b>Tabla 13:</b> Estimación de Costes de Motor LLM (API en la Nube).</i></p>

> *Para 50–200 solicitudes diarias. El volumen asume **~50.000 tokens promedio por solicitud** (90% contexto de entrada, 10% salida). Esta cifra se deriva de la acumulación progresiva de contexto característica de los agentes autónomos (patrón ReAct). Un despliegue estándar requiere múltiples iteraciones (planificar, aplicar, verificar, corregir errores); en cada iteración, el LLM debe procesar de nuevo todo el historial previo. Dado que las herramientas de Kubernetes devuelven salidas extensas (ej. volcados de manifiestos con `kubectl -o yaml` o trazas de *logs*, que pueden superar los 3.000 tokens por llamada), el consumo de tokens de entrada crece de forma acumulativa en cada paso del bucle hasta resolver la petición.

#### OPEX Total Anual por Perfil

| Componente | Perfil A | Perfil B | Perfil C |
|---|---|---|---|
| Servidor aplicación | 600 €/año | 300 €/año | 3.600 €/año |
| Almacenamiento | 60 €/año | 200 €/año | 800 €/año |
| Consumo Eléctrico GPU (Local)* | ~20 €/año | ~40 €/año | ~100 €/año |
| LLM Ollama local (hardware, única vez) | +400 € (Nivel Básico, Año 0) | +500 € (Nivel Intermedio, Año 0) | +2.000 € (Nivel Enterprise, Año 0) |
| LLM API nube (alternativa GPT-4o)** | ~2.700 €/año | ~5.500 €/año | ~11.000 €/año |
| Mantenimiento y actualizaciones | 10h × 40 €/h = **400 €/año** | 20h × 50 €/h = **1.000 €/año** | 40h × 60 €/h = **2.400 €/año** |
| **OPEX Total (con Ollama)** | **~1.080 €/año** | **~1.540 €/año** | **~6.900 €/año** |
| **OPEX Total (con API nube)** | **~3.760 €/año** | **~7.000 €/año** | **~17.800 €/año** |
<p align="center"><i><b>Tabla 14:</b> OPEX Total Anual consolidado por Perfil de Adopción.</i></p>

> *El coste eléctrico es prácticamente residual debido a que el sistema procesa una media de 50-200 solicitudes diarias. La GPU permanece en estado de reposo (Idle, consumiendo ~15-30W) el 99% del tiempo, activando picos de consumo máximo únicamente durante los escasos segundos que dura la inferencia.

> **Para entornos institucionales productivos, la alternativa en la nube requiere modelos cognitivamente resilientes (nivel GPT-4o), asumiendo volúmenes escalados según el perfil (50, 100 y 200 solicitudes diarias respectivamente).

### 4.6.4. Análisis de Retorno de Inversión (ROI)

El valor generado se cuantifica a partir de la reducción de tiempo operativo documentada en el Capítulo 9 (Sección 9.5, Tabla 35).

**Cálculo del ahorro anual — Perfil B (Universidad mediana, 500 solicitudes/año)**

| Proceso automatizado | Tiempo efectivo ahorrado/solicitud | Solicitudes/año | Coste hora técnico N3 | Ahorro anual |
|---|---|---|---|---|
| Negociación de requisitos (Triage) | ~25 min (trabajo activo) | 500 | 50 €/h | **~10.417 €** |
| Traducción manual a YAML | ~15 min | 500 | 50 €/h | **~6.250 €** |
| Validación de políticas | ~5 min | 500 | 50 €/h | **~2.083 €** |
| **Ahorro total anual** | | | | **~18.750 €** |
<p align="center"><i><b>Tabla 15:</b> Cálculo del ahorro anual operativo (Escenario de Perfil B).</i></p>

> **Nota sobre el cálculo de tiempos:** El valor de 1.440 minutos (~24 horas) para la «Negociación de requisitos» es una estimación conservadora basada en el SLA (*Service Level Agreement*) típico de un Service Desk universitario, donde el intercambio asíncrono de tickets o correos electrónicos (solicitud → falta de datos → respuesta del investigador → nueva validación) consume al menos un día hábil (24h de tiempo de reloj) hasta alcanzar un estado de intención completa. **Es importante subrayar que el cálculo del ahorro (~25 min) se refiere al tiempo de trabajo activo del técnico** — el tiempo que este dedica efectivamente a analizar, reformular y clarificar los requisitos con el investigador — y no al tiempo total transcurrido (*elapsed time*) del proceso ITSM (los 1.440 min). Estos 25 minutos se obtienen de restar el tiempo de atención interactiva con el sistema (~5 min de diálogo conversacional con el agente IA documentados en la Tabla 35 del Capítulo 9) al trabajo activo equivalente en el flujo ITSM clásico (~30 min de dedicación directa del técnico). El ROI recoge, por tanto, la eficiencia en el esfuerzo humano directo, no la reducción del SLA total, que depende además de los tiempos de respuesta del investigador y las ventanas de atención del equipo.

**ROI a 3 años — Perfil B con Ollama (Nivel Básico, Granite 4.0 H-Tiny)**

| Concepto | Año 0 | Año 1 | Año 2 | Año 3 |
|---|---|---|---|---|
| Inversión CAPEX | -7.300 € | — | — | — |
| Hardware LLM (Ollama GPU, única vez) | -400 € | — | — | — |
| OPEX anual | — | -1.540 € | -1.540 € | -1.540 € |
| Ahorro operativo | — | +18.750 € | +18.750 € | +18.750 € |
| **Flujo neto** | **-7.700 €** | **+17.210 €** | **+17.210 €** | **+17.210 €** |
| **Acumulado** | -7.700 € | +9.510 € | +26.720 € | +43.930 € |
<p align="center"><i><b>Tabla 16:</b> Retorno de Inversión (ROI) a 3 años (Perfil B con Ollama).</i></p>

> **Período de retorno (Payback Period): ~5,4 meses** tras la implantación.
> **ROI a 3 años: ~475%** (calculado sobre la inversión inicial consolidada de 9.240 € correspondiente a CAPEX más OPEX del primer año; o un **~357%** sobre el desembolso total acumulado de 12.320 € a lo largo de los tres ejercicios).

#### Análisis de Sensibilidad del ROI

La variable más sensible del modelo de ROI es la línea base de tiempo activo del técnico en el proceso ITSM de negociación de requisitos. La tabla de referencia (Tabla 16) asume ~30 min de trabajo activo por solicitud como escenario central. En la **Tabla 17** se detallan los escenarios analizados para contrastar el comportamiento del ROI ante variaciones de esta hipótesis:

| Escenario | Tiempo activo base (negociación) | Ahorro/solicitud | Ahorro anual total | ROI a 3 años |
|---|---|---|---|---|
| **Optimista** (SLA ya eficiente, proceso bien documentado) | ~10 min | ~5 min | **~10.417 €** | **~205%** |
| **Intermedio** (proceso estándar del sector) | ~20 min | ~15 min | **~14.583 €** | **~340%** |
| **Central** (línea base de referencia del TFM) | ~30 min | ~25 min | **~18.750 €** | **~475%** |
<p align="center"><i><b>Tabla 17:</b> Análisis de sensibilidad del Retorno de Inversión (ROI) ante variaciones en la línea base de tiempo del técnico.</i></p>

> Los escenarios optimista e intermedio asumen que el CAPEX (7.700 €) y el OPEX anual (1.540 €) son idénticos al escenario central. El ahorro de traducción YAML y validación de políticas se mantiene constante en todos los escenarios (~8.333 €/año), ya que no depende de la negociación inicial sino de la automatización técnica.

**Interpretación:** Incluso en el escenario más conservador de partida (un proceso ITSM previo de tan solo 10 minutos de trabajo activo), el sistema mantiene un ROI del **205% a 3 años** con un período de retorno estimado en ~10 meses, preservando la rentabilidad de la inversión. Este análisis confirma la solidez del argumento económico frente a distintas hipótesis de partida sobre la eficiencia de los procesos manuales preexistentes.



---

## 4.7. Conclusiones del Análisis de Viabilidad

1. **La flexibilidad de la planificación es una característica del diseño, no una deficiencia.** La naturaleza parcial y asincrónica del desarrollo impide la aplicación de cronogramas rígidos; la priorización explícita (P0→P3) garantiza que el núcleo de valor académico se complete antes que cualquier módulo de acabado opcional.

2. **La asistencia de IA generativa es un multiplicador de productividad consistente con el objeto de estudio.** El uso de un agente de codificación (Google Gemini Advanced, ~120 € de coste imputable) permitió abordar un alcance técnico ambicioso —arquitectura hexagonal, SDK MCP oficial, QA multicapa, agente ReAct— dentro de un esfuerzo total contenido (~340h), que de otro modo habría requerido un equipo de al menos 2 personas.

3. **La inferencia local es económicamente superior para instituciones públicas.** La combinación Ollama + servidor on-premise reduce el OPEX a ~1.540 €/año, eliminando el coste recurrente y asimétrico de las APIs en la nube. Además, garantiza la total privacidad del dato (Zero Data Retention), lo que la convierte en la opción imperativa para organismos sujetos al ENS y RGPD.

4. **El ROI superior al 470% (o ~355% sobre la inversión acumulada a 3 años) justifica la adopción institucional.** El umbral de rentabilidad se alcanza en unos 5,4 meses para un volumen mínimo de 500 solicitudes de infraestructura anuales.

5. **La arquitectura hexagonal protege la inversión tecnológica a largo plazo.** La sustitución de cualquier adaptador —`FakeK8sAdapter` → `RealK8sAdapter`, Ollama → GPT-4o, etc.— no requiere modificar la lógica de negocio. El coste de evolución tecnológica está estructuralmente minimizado por el Principio de Inversión de Dependencias (DIP).
