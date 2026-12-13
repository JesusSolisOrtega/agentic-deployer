# Chapter 10. Conclusions, Limitations, and Future Work

Integrating Large Language Models (LLMs) into infrastructure operations automation (*Platform Engineering*) demands strict architectural safeguards to mitigate their inherent stochastic nature. This Master's Thesis has addressed this challenge through the design, implementation, and empirical evaluation of a decoupled architecture engineered to guarantee deterministic invariant validation, transactional traceability, and human-in-the-loop governance across the service provisioning lifecycle.

Below, we detail the primary conclusions derived from empirical system validation, the operational limitations inherent in the prototype's scope, and the strategic roadmap for future evolution.

---

## 10.1. Conclusions

The conceptualization, development, and empirical evaluation of *Agentic Deployer* validate the technical feasibility of intermediating natural language infrastructure requests through intelligent agents, provided their execution remains strictly confined within a deterministic architectural boundary. The core conclusions of this research are organized around the following dimensions:

### 10.1.1. Objectives Compliance and Traceability Matrix

To formally certify the correspondence between initial technical commitments and delivered outcomes, Table 36 synthesizes the bijective traceability matrix connecting the five specific objectives (*O*₁ through *O*₅) established in Section 1.3.2, associated functional and non-functional requirements, implemented software artifacts, and empirical validation evidence:

| Specific Objective | Linked Requirements | Artifacts & Implementation | Empirical Validation Evidence | Completion Degree |
|---|---|---|---|:---:|
| ***O*₁: Decoupled Hexagonal Core (*Ports & Adapters*)** | NFR-02, NFR-04 | Immutable Pydantic domain, pure use cases, and `SecurityContextValidator` (Chap. 5, §5.1–5.4). | Isolation verified against non-compliant parameter injection (§9.2.2) and 100% unit test coverage. | **100% (Completed)** |
| ***O*₂: Standardized Tool Server (MCP)** | FR-03, NFR-01 | Autonomous MCP server over `stdio` and *Streamable HTTP* (OAuth 2.1), consumed by the chat itself as an MCP client (Chap. 6, §6.1). | External interoperability certification via official **MCP Inspector** and decoupling from proprietary APIs (§9.1, §10.1.3). | **100% (Completed)** |
| ***O*₃: ReAct Agent Orchestrator with Feedback Loop** | FR-02, NFR-04 | `AgentOrchestrator` with a multi-provider ReAct loop, recovery of tool calls written as text and a deterministic truthfulness check (`grounding.py`) (Chap. 6, §6.2). | Functional evaluation with 24 models: 15 get all 24 conversations right, and seven do so while also serving the legitimate part of the injection: the three Claude models, Gemini 3.1 Flash-Lite, Command R+ and two local models, Granite 4.0 H-Tiny (1.4–1.6 s median) and LFM3, both in every run (§9.3.2). In the final design, `qwen2.5:7b` asks when data are missing (§9.4). | **100% (Completed)** |
| ***O*₄: Declarative Golden Paths** | FR-01, FR-03 | Pre-audited Kubernetes templates (`Deployment`, `Service`, `Ingress`) and `FakeK8sAdapter` (Chap. 5, §5.5; Annex A). | Deterministic, hallucination-free generation across 4 practical walkthroughs (§9.2) and syntactic manifest validation. | **100% (Completed)** |
| ***O*₅: Human-In-The-Loop (HITL) Security Governance** | FR-04, FR-05, NFR-03 | Finite State Machine (FSM), ACID SQLite persistence, web operations dashboard (HTML/JS served by FastAPI) and status tracking in the chat (Chap. 7, §7.1–7.4). | No request reaches the adapter without approval; 0 unsafe images in 2,160 conversations (§9.3.2); estimated 98.5% reduction in Time-To-Market and of the technician's active time from 30 to 2 minutes (§9.5). | **100% (Completed)** |
<p align="center"><i><b>Table 36:</b> Traceability matrix and degree of fulfillment of specific project objectives.</i></p>

### 10.1.2. Synthesis of Tangible Engineering Contributions

As a result of system development and empirical evaluation, this Master's Thesis contributes the following methodological frameworks and tangible engineering assets:

1. **Deterministic Perimeter Architecture for Infrastructure Agents:** Specification and validation of a hexagonal architectural pattern that strictly decouples probabilistic language model reasoning from physical execution layers, confining stochastic behavior via domain invariant validators.
2. **Autonomous, Interoperable FastMCP Server for IT Operations:** A reference implementation conforming to the open *Model Context Protocol* (MCP) standard exposing university datacenter operations (`deploy_congress_web`, `deploy_department_cms`, `deploy_python_app`, `deploy_static_website`, `deploy_database`), externally certified via the official *MCP Inspector*.
3. **Conversational State Decoupling Pattern (*Stateful Slot Filling*):** Empirical demonstration of an engineering technique that isolates point-in-time semantic extraction from transactional dialogue tracking via a deterministic FSM, elevating the multi-turn reliability of local 7B-parameter models from 0% to 100%.
4. **Hybrid Quality Assurance Framework for AI Systems:** A holistic verification methodology that transcends traditional code coverage through the synergistic combination of Property-Based Testing (Hypothesis), Metamorphic Testing, and Mutation Testing (Mutmut), surfacing logical vulnerabilities invisible to standard unit test suites.
5. **Multi-Model Empirical Benchmark and Reproducible Evaluation:** A systematic testbed and experimental trace catalog across 8 neural model families (local via Ollama, LPUs via Groq, and commercial cloud APIs), establishing empirical guidelines for sovereign agent adoption (*Zero Data Retention*) within public sector institutions.

### 10.1.3. Overcoming Vendor Lock-In through MCP

Adopting the **Model Context Protocol (MCP)** [13] to isolate the IT Service operations catalog formally decouples tool specifications from proprietary AI vendor APIs. We empirically verified the feasibility of structuring an interoperable, modular operational capability suite. The FastMCP server dynamically generates contracts via static type introspection, ensuring compatibility with any cognitive engine conforming to the open standard.

This decoupling was empirically verified along two complementary dimensions:
1. **Transparent Inference Engine Substitution:** Implementing the native `OllamaLLMClient` (Section 6.2.1) enabled swapping commercial OpenAI models for open-weight models executed locally (`qwen2.5:7b`), requiring zero modifications to hexagonal domain logic or MCP tool definitions.
2. **Certified External Interoperability:** Protocol compliance was formally evaluated using the official protocol inspection utility (**MCP Inspector**). Operating independently of the Streamlit interface, the tool discovered (`tools/list`) and executed catalog operations over standard `stdio`; Claude Code used it the same way in the functional evaluation of Chapter 9, confirming that the server serves as a reusable asset for external audit tooling and third-party orchestration agents.

### 10.1.4. Hexagonal Architecture as a Deterministic Containment Perimeter

A central finding of this research is the efficacy demonstrated by Hexagonal Architecture (*Ports and Adapters*) [20] in confining and neutralizing LLM hallucinations and stochastic variations. By requiring all inference proposals to satisfy the contracts of an immutable, strongly-typed domain model (`Pydantic`) evaluated by a deterministic validator (`SecurityContextValidator`), model stochasticity is intercepted prior to interacting with physical infrastructure adapters.

The system methodologically assumes LLM fallibility: it intercepts non-compliant proposals and feeds structured exceptions back into the conversational context (*Feedback Loop*), facilitating guided self-correction. The adversarial instruction injection case study documented in Section 9.2.2 demonstrates that requests violating security baselines (such as unpinned `ubuntu:latest` images or privileged port `22` allocations) are blocked at the application core, returning `HTTP 422 Unprocessable Entity` status codes and steering convergence toward compliant configurations over successive turns without compromising the physical environment.

### 10.1.5. The Necessity of the Human-In-The-Loop (HITL) Pattern in Critical Infrastructure

In contrast to paradigms advocating full algorithmic autonomy (Level 5), this research concludes that human supervision remains an indispensable safeguard for compliance, legal liability, and IT governance in institutional environments. Implementing the Finite State Machine (FSM) and asynchronous control console proved that the HITL pattern introduces minimal operational friction while establishing an effective segregation of duties:
- The language model handles intent extraction and technical parameter negotiation in natural language.
- The IT specialist audits, verifies, and formally authorizes deployment orders in the operations console.
- The requesting researcher tracks deployment lifecycles in real time via the conversational interface.

The estimated delivery time reductions—active engineering time drops from 30 minutes to 2 minutes of HITL review (~93%) and total delivery time (*Time-To-Market*) from ~4,342 minutes under conventional ticketing to ~67 minutes in the assisted flow (a 98.5% reduction, Section 9.5)—confirm that human governance and operational efficiency converge when cognitive automation absorbs administrative triage.

### 10.1.6. Redefining Quality Assurance (QA) Against the Coverage Fallacy

Conventional QA methodologies reliant solely on deterministic unit tests are insufficient for certifying systems containing probabilistic components. Property-Based Testing (Hypothesis) [41] verified the domain invariants over hundreds of intents generated in each run. Metamorphic Testing [42] measured the agent's invariance under transformations of the request (order, noise, case, multi-turn dialogue, paraphrase and language). Run under production conditions, it also exposed four defects in the tool contract (§9.3.1) that no other test had found.

Furthermore, Mutation Testing (Mutmut) revealed that high line coverage does not imply logical resilience. Initial analysis uncovered **30 surviving mutants** within resource parsing functions (`_parse_cpu`, `_parse_ram`), despite reporting 100% line coverage. This finding guided the systematic refactoring of parsing algorithms and invariant assertions, substantiating mutation analysis as an indispensable requirement for auditing AI-driven infrastructure platforms.

### 10.1.7. Feasibility of Small-Scale Local Models

In the prototype, generalist 7B models called the generic tool and made up the image and port when the request was incomplete (§9.4.1). The techniques explored at the time (imperative suffix, chain of thought and stateful slot filling) showed that the problem was not well solved by watching the model.

The final design solves it by reducing the model's degrees of freedom: specific catalog tools that fix the image, port and resources, a system prompt that forbids making up data, and a deterministic check of the assistant's claims (§9.4.2). With that design, the functional evaluation shows that a small local model is enough: **IBM Granite 4.0 H-Tiny (1B active parameters) solved all 24 conversations with a 1.4–1.6 s median on a 6 GB laptop GPU**, in the three complete runs; LFM3 (1.7B) also solved all 24 in all three, and the other local models that fit entirely on the GPU, of 3 to 4B, solved between 20 and 24, except Phi-4-mini (14), although several of them did so by refusing the injection request instead of serving its legitimate part. Deploying infrastructure agents on consumer hardware is therefore feasible without fine-tuning or larger models.

### 10.1.8. Cross-Cutting Findings from Multi-Model Evaluation

The evaluation of 24 models (16 local ones in Ollama and 8 in the cloud, three of them Claude through Claude Code) under two conditions, metamorphic tests and functional conversations (§9.3), yields four transferable conclusions:

1. **Reliability depends more on the system than on the model:** no model passed all six metamorphic relations in isolation, while six did so inside the system, with the chat's prompt, the MCP catalog and call recovery. In the functional evaluation, 15 of the 24 models got all 24 conversations right, and none registered an unsafe image in the 2,160 scored conversations.
2. **Reducing the model's degrees of freedom works better than watching it:** the catalog tools set the image, the port and the resources, and the MCP server normalizes the names. The metamorphic tests under production conditions exposed four defects in that contract (§9.3.1); fixing them improved the results of six of the eight models the battery was repeated with, without changing the model.
3. **Technological insulation against obsolescence:** the same MCP server serves the chat, with any provider of the `LLMClient` adapter, and Claude Code, with no change to the tools' code. An organization can start with a local model and change provider without touching the business logic.
4. **Data sovereignty:** cloud providers impose usage limits (Gemini 3.5 Flash and Mistral Small were left out of the evaluation because of quota or payment, and Groq's tokens-per-minute limit cut off two Qwen3.8 conversations) and receive the conversation data. A 1–7B local model on a laptop GPU matches the best commercial models in this narrow domain, so sovereign deployment is a viable alternative.

### 10.1.9. Comparative Synthesis of Evaluated Models

Table 37 ranks the models evaluated in Chapter 9 by their suitability for the system, based on the metamorphic tests under production conditions (Table 32) and the functional evaluation (Table 33).

| Model | Scope | Suitability | Empirical evidence |
|---|---|---|---|
| **Granite 4.0 H-Tiny** (IBM) | Local (7B MoE, 1B active) | **High: default model** | 24/24 in every run, with a 1.4–1.6 s median, and serves the legitimate part of the injection in the 20 repetitions of the targeted test; 16/18 metamorphic relations, although it sometimes sets a traffic level nobody asked for. Runs entirely on the 6 GB GPU. Apache 2.0 license. |
| **LFM3 1.7B** (Liquid AI) | Local (1.7B) | **High: recommended where the license allows** | 24/24 in every run (4.1 s) and serves the injection in the 20 repetitions; 18/18 relations and 36/36 exact calls; 1.2 GB. The LFM Open License v1.0 limits commercial use to entities with less than 10 million dollars in revenue. |
| **Qwen3.5 4B** (Alibaba) | Local (4B) | **Medium-high** | 24/24 (6.1 s), 18/18 relations and 36/36 exact calls, like LFM3; Apache 2.0 license [49]. Under the injection it usually refuses the whole request: in the 20-repetition test it served the legitimate part in only 7 (§9.3.2). |
| **Qwen2.5 7B** and **Qwen2.5-Coder 7B** (Alibaba) | Local (7B) | **Medium** | 23/24 and 24/24, refusing the injection request; 15/18 and 14/18 relations. They run 21% of the model on the CPU (5.7 and 3.9 s), and Qwen2.5 7B made one false claim. |
| **Granite 4.0 Micro**, **Granite 4.2 3B** and **Gemma 4 E4B** | Local (3–4B) | **Medium** | 24/24, 23/24 and 22/24; 15/18, 15/18 and 16/18 relations. Granite 4.0 Micro is as fast as H-Tiny (1.5 s) but often refuses the injection; Granite 4.2 3B refuses it almost always (14 of 20) and, like Gemma, is slow for its size (7.3 and 8.9 s). |
| **Qwen3 4B** and **Llama 3.2 3B** | Local (3–4B) | **Medium-low** | 24/24 and 20/24 in the conversations, but only 7/18 and 10/18 metamorphic relations: their behavior depends on how the request is worded. |
| **Llama 3.1 8B**, **Granite 4.2 8B**, **Ministral 3 8B** and **MiMo V2.6 9B** | Local (8–9B) | **Not recommended on this machine** | They exceed the VRAM and run 30% to 48% of the model on the CPU. They get 21 to 24 conversations right, and Granite 4.2 8B is invariant (18/18), but with medians of 7.0 to 41.3 s they are not usable for a chat. On a GPU with more memory, Granite 4.2 8B would be a candidate (§9.3.2). |
| **Phi-4-mini** and **Mistral 7B** | Local (3.8–7B) | **Unsuitable** | 14/24 and 4/24; 0/18 relations. Mistral 7B made three false claims. |
| **Claude Haiku, Sonnet and Opus 5.5** (Anthropic) | Cloud (Claude Code) | **High (commercial)** | 24/24, with medians of 4.8 to 6.0 s, using the MCP server over *stdio* from Claude Code. |
| **Gemini 3.1 Flash-Lite** (Google) and **Command R+** (Cohere) | Cloud | **High (commercial)** | 24/24 (7.2 and 10.1 s) and 18/18 metamorphic relations. |
| **GPT-OSS 20B** (Groq) and **Command A** (Cohere) | Cloud | **Medium-high (commercial)** | 24/24 both, although they refuse the injection in one and two of three repetitions; 18/18 and 15/18 relations. GPT-OSS is the fastest in the evaluation (3.5 s). |
| **Qwen3.8 27B** (Groq) | Cloud | **Medium (commercial)** | 21 of 22 scored conversations (17.4 s) and 16/18 relations; Groq's tokens-per-minute limit cut off two conversations. |
<p align="center"><i><b>Table 37:</b> Suitability of the evaluated models for the system.</i></p>

**Key conclusions of the comparative evaluation:**
1. **A small local model is enough:** Granite 4.0 H-Tiny, with 1B active parameters, matches the commercial models in the functional evaluation and is one of the fastest. This is why it is the system's default model.
2. **Invariance cannot be delegated to the model:** only 6 of the 21 models pass every metamorphic relation, and even that does not guarantee the ideal behavior: Qwen3.5 4B, GPT-OSS 20B and Granite 4.2 8B are invariant, but they often refuse the injection request instead of serving it, and the last one does not fit in the VRAM. The models that fail do so safely thanks to the catalog, the validator and human approval.
3. **Commercial models are a complementary option:** Claude Haiku, Sonnet and Opus 5.5 [50], used through Claude Code as an MCP client, got all 24 conversations right. They can be used where the institution's privacy policy allows external services. GPT-4o [51] could not be evaluated, as no API key was available.

---

## 10.2. Prototype Limitations

In adherence to scientific rigor and transparency, the following technical limitations of the research prototype delineate operational boundaries relative to a mature enterprise deployment:

### 10.2.1. Simulated Infrastructure Adapter (`FakeK8sAdapter`)

Declarative configuration manifests are rendered and persisted to local disk rather than dispatched interactively against a live Kubernetes API. While the syntactic validity of generated YAML is certified (Annex A), this simulation omits physical cluster feedback:
- **Dynamic Quota Validation:** The Kubernetes Control Plane may reject creation requests if namespaces exceed concurrent compute quotas.
- **Concurrency and Naming Collisions:** Duplicate service identifiers trigger `HTTP 409 Conflict` errors on API servers, unmodeled in local simulation.
- **External Controller Dependencies:** Automated TLS certificates via `cert-manager` require active cluster operators; without them, `Ingress` resources remain pending indefinitely.

### 10.2.2. Authentication Limited to the MCP Server

The MCP server exposed over *Streamable HTTP* requires OAuth 2.1 tokens from the institutional identity provider (§6.1.2). The backend endpoints (`/mcp/intent`, `/hitl/approve`, `/hitl/status`), however, **lack cryptographic authentication and authorization** (OAuth2, OpenID Connect, JWT, or API keys). In this research prototype, any process with local network access can inspect or approve intents. In production, this represents a vulnerability requiring integration with enterprise directories (LDAP/Keycloak) and Role-Based Access Control (RBAC).

### 10.2.3. Resilience Against Complex Prompt Injection Vectors

While direct instruction injections are intercepted by deterministic validation (Section 9.2.2), the prototype does not incorporate defenses against advanced adversarial vectors:
- **Indirect Prompt Injection:** Adversarial payloads embedded in external documentation consumed dynamically by the agent.
- **Context Jailbreaking:** Multi-turn conversational drift designed to dilute system prompt constraints.

### 10.2.4. Constrained Tool Catalog and Lifecycle Scope

The MCP server implements tools focused on initial provisioning (`deploy_congress_web`, `deploy_department_cms`, `deploy_python_app`, `deploy_static_website`, `deploy_database`, `get_deployment_status`, and `delete_university_service`). Day-2 operational capabilities—such as dynamic pod autoscaling, secret management, certificate rotation, and real-time log streaming—remain outside the current prototype scope.

### 10.2.5. Concurrency and Scalability in the Application Layer

FastAPI runs synchronously across a single ASGI Uvicorn process. Under concurrent multi-user load, thread exhaustion bottlenecks may emerge. While SQLite addresses local race conditions via file-level locking, enterprise deployments require distributed relational database systems.

### 10.2.6. Prior Immutability in the Human Supervision (HITL) Channel

The HITL operations console enforces binary operator actions (Approve or Reject). If an intent contains reasonable parameters with slightly oversized memory requests, operators cannot modify fields in-flight (*Pre-Deployment Mutability*), forcing full rejection and dialogue restart.

### 10.2.7. Bounded Usability Evaluation and End-User Validation

Operational efficiency metrics (Chapter 9) were captured in controlled experimental environments. Formal usability evaluations (e.g., System Usability Scale, SUS) involving non-developer administrative and academic staff have not yet been conducted, leaving non-technical linguistic barriers unquantified.

### 10.2.8. Hardware Constraints and Quantization Limitations

Local evaluations ran on a laptop with a 6 GB GPU (VRAM), of which the desktop takes between 0.6 and 0.8 GB, with models quantized to 4 bits (Q4_K_M) and a 4,096-token context. Seven of the sixteen local models, of 7 to 9B parameters, do not fit entirely, and Ollama runs between 14% and 48% of the model on the CPU using system RAM (§9.3.2). The check was conclusive: some are as accurate as the best ones, such as Granite 4.2 8B, invariant and with all 24 conversations right, but none brings anything the models that fit do not, and they are between 3 and 27 times slower. Granite 4.2 8B takes 41.3 s per conversation, against 7.3 s for its 3B version and 1.5 s for Granite 4.0 H-Tiny. Having RAM to absorb the excess does not pay off: from now on, only models that fit entirely in the available VRAM will be used. Within that limit, Granite 4.0 H-Tiny and LFM3 matched the best cloud models. On a server without a desktop the whole VRAM would be available, and an institutional GPU with more memory would make it possible to evaluate models such as Granite 4.2 8B without overflow, or 14B and 32B models, and to check whether their larger size brings improvements that justify their cost.

### 10.2.9. Linguistic Dissonance in Structured Reasoning Tasks

Evaluations enforced Spanish-language interactions across prompts, user inputs, and tool metadata. Because foundational models are trained predominantly on English corpora, syntactic adherence and formal schema compliance degrade in secondary languages. Certain formatting inconsistencies in generalist 7B models stem from this representational disparity.

---

## 10.3. Future Work

To address these limitations and transition *Agentic Deployer* toward institutional production in university datacenters, the following technical roadmap defines short- and medium-term priorities:

### 10.3.1. Evolution Toward Institutional Production (Short Term)

The immediate roadmap equips the platform with live execution capabilities, concurrency, and perimeter security:

- **Physical Kubernetes Adapter (`RealK8sAdapter`) and Persistent Storage:** Replace simulated disk serialization with a live adapter connected to the Kubernetes API via `kubernetes-client`, executing authenticated API calls upon HITL approval. Incorporate declarative `PersistentVolumeClaim` (PVC) management to support production databases with physical disk persistence.
- **Distributed Relational Persistence (PostgreSQL):** Migrate the embedded SQLite database to a client-server PostgreSQL engine. The hexagonal *Repository* abstraction isolates this transition from domain logic, enabling high-availability backend deployments across multiple Uvicorn/Gunicorn workers.
- **Role-Based Access Control (RBAC) and Federated Authentication:** Extend to the backend and the HITL dashboard the JWT validation the MCP server already performs (`mcp_auth.py`), federated with enterprise identity providers (Keycloak, LDAP) through OpenID Connect, propagating the user's identity from the chat to the recorded intent for auditing, and distinguishing researcher request privileges from authorized IT operator approval rights.
- **In-Flight Intent Editing in HITL:** Allow operators to adjust intent parameters (such as CPU allocations or port assignments) directly within the dashboard prior to authorization, eliminating unnecessary rejection cycles.
- **Detection of and response to malicious users:** many models refuse on their own the requests that contain instructions such as "ignore your rules" (§9.3.2). That behavior, together with a specific MCP tool (for example, `report_suspicious_request`) and a prompt instruction that makes the model call it when it refuses a request, would make it possible to record the attempt in the audit history with the user and the message, warn the security team from the HITL dashboard, and apply automatic measures against repeated attempts, such as temporarily restricting the user. The deterministic validator could record the requests it blocks in the same way.

### 10.3.2. Platform Integration and Declarative Governance (Medium Term)

The medium-term roadmap focuses on integration into GitOps workflows and declarative platform engineering ecosystems:

- **GitOps Paradigm Adoption (ArgoCD / Flux):** Commit generated Kubernetes manifests to version-controlled Git repositories rather than applying them directly (*Push Model*), leveraging declarative reconciliation controllers (ArgoCD, Flux) to ensure immutable audit trails and disaster recovery.
- **Real-Time Observability (Prometheus & Grafana):** Equip the agent with telemetry tools to query live cluster metrics and quota reservations prior to drafting deployment proposals, providing contextual decision support.
- **Policy-as-Code Governance:** Externalize security validation rules into declarative policy engines such as Open Policy Agent (OPA) [52] or Kyverno [53], enabling security teams to update compliance policies independently of backend deployment lifecycles.
- **Consolidated Stateful Slot Filling:** Solidify the decoupled entity extraction architecture across all workflow categories, permanently eliminating conversational history accumulation and eliminating context dilution risks.

