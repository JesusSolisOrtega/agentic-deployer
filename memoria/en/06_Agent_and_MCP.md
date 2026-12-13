# Chapter 6. Cognitive Agent and MCP Server Development

Building upon the deterministic foundations established in Chapter 5, this chapter details the implementation of the heuristic core of *Agentic Deployer*: the cognitive engine that translates natural language into infrastructure operations by integrating the *Model Context Protocol* (MCP) open standard, a provider-agnostic inference client abstraction, and the *ReAct* reasoning loop.

> **Terminology Note:** Throughout this chapter, the acronym **LLM** (*Large Language Model*) designates deep neural networks trained on vast text corpora. It refers to foundational generative models rather than generic chatbots.

## 6.1. Model Context Protocol (MCP) Server Implementation

In early generative AI architectures, equipping a language model with code execution capabilities relied on tightly coupled, vendor-specific integrations. Orchestrators manually authored function schemas as rigid JSON structures conforming to proprietary specifications (such as OpenAI's native *Function Calling*). This practice violated the Open/Closed Principle (the 'O' in SOLID), requiring extensive code rewrites whenever an organization elected to migrate between AI providers (e.g., from OpenAI to Anthropic or self-hosted local models).

To overcome this vendor lock-in antipattern, *Agentic Deployer* adopts the **Model Context Protocol (MCP)** [13] as its core integration standard. MCP establishes an open, universal middleware layer that strictly decouples tool catalogs from model-specific API idiosyncrasies.

### 6.1.1. Dynamic Function Introspection (JSON Schema Generation)

A persistent challenge in autonomous agent engineering is tool contract synchronization. If a platform engineer modifies an infrastructure function signature to require a new parameter (e.g., `ram_quota`), the JSON Schema supplied to the LLM must be updated simultaneously; otherwise, inference fails due to schema drift.

To mitigate this risk, the MCP Server implemented in *Agentic Deployer* (Container B in the C4 model) leverages **Static and Dynamic Type Introspection**. Rather than requiring developers to craft JSON Schemas manually, the MCP SDK introspects function parameter signatures and type hints at runtime using Python's native `inspect` module.

Algorithm 2 illustrates how the system dynamically transforms a pure Python function into a universal semantic tool definition:

```text
01 INPUT:
02  target_function -> In-memory function reference (e.g., deploy_app)
03 
04 OUTPUT:
05  json_schema -> Standardized JSON-RPC Tool Calling schema
06 
07 BEGIN
08   Variable schema = NEW JSON_Dictionary
09   schema["name"] = target_function.getName()
10   schema["description"] = target_function.getDocstring()
11   
12   // Inspect Abstract Syntax Tree (AST) & Lexical Signature
13   Variable parameters = target_function.getParameterSignature()
14   schema["parameters"] = NEW Object_Type(Object)
15   
16   FOR EACH (param, type_annotation) IN parameters DO
17     Variable json_type = "string" // Default fallback
18     
19     // Injective Type Mapping (Python -> JSON Schema)
20     IF type_annotation IS Integer THEN
21       json_type = "integer"
22     ELSE IF type_annotation IS Boolean THEN
23       json_type = "boolean"
24     END IF
25     
26     schema["parameters"]["properties"][param] = NEW Dictionary(
27       "type" -> json_type,
28       "description" -> extractDocDescription(param)
29     )
30     
31     IF param IS mandatory THEN
32       APPEND param TO schema["parameters"]["required"]
33     END IF
34   END FOR
35   
36   RETURN schema
37 END
```
<p align="center"><i><b>Algorithm 2:</b> Dynamic Tool Contract Introspection.</i></p>

This approach establishes a **Single Source of Truth**. Engineers annotate infrastructure functions using standard Python Type Hints (e.g., `port: int`) and docstrings. Upon initialization, the MCP server parses annotations, synthesizes compliant JSON Schemas, and advertises them to the orchestrator, eliminating contract drift.

#### Contract design: few degrees of freedom and deterministic normalization

The catalog tools are designed so that the model supplies as little as possible. Each tool fixes the image, port and resources; the model only provides the name and one or two business facts (database engine and version, Python version, number of attendees). On those facts, the server applies deterministic rules before calling the backend:

- **Service name:** normalized to a DNS-1123 label (`Congreso IA 2025` → `congreso-ia-2025`), with the generic words before the name removed, so that "departamento de Matemáticas" and "Matemáticas" produce the same service (`cms-matematicas`), as do "proyecto genómica" and "genómica".
- **Database project:** required. If the user has not given it, the model must ask; before, its absence produced generic names (`mysql-db`) that collided between groups.
- **Congress traffic:** the parameter description states that it is only derived from a number of attendees given by the user and is otherwise omitted (low level).

The three rules came from the metamorphic battery under production conditions (§8.4.3 and §9.3.1): the models kept or dropped the generic words at random, left out the project when it arrived in another turn, and made up the traffic level. These are defects of the contract, not of the model, and they are fixed in software without relying on its behavior.

### 6.1.2. MCP Transports: *stdio* by Default, *Streamable HTTP* for Production

The MCP specification defines two standard transports for JSON-RPC messages: standard input/output (*stdio*), where the client launches the server as a child process, and *Streamable HTTP*, where the server is an independent network service (the former SSE transport is deprecated). The *Agentic Deployer* chat is a genuine MCP client (`app/agent_layer/mcp_client.py`): it discovers tools with `tools/list` and invokes them with `tools/call` over the configured transport (`MCP_TRANSPORT`), exactly like Claude Code or the MCP Inspector. A single server, with the same validation, serves every client.

- ***stdio* (default):** for development and single-node deployments. The chat launches the server as a subprocess, no network port is opened and only the parent process can talk to it.
- ***Streamable HTTP*:** the production transport. The MCP server runs as its own service (`--http`, port 8100) behind the TLS ingress, shared by the chat, Claude Code or the technical staff's IDEs. It requires OAuth 2.1 authorization: the server is a resource server validating tokens from the institutional identity provider. Outside `localhost` it refuses to start without it.
- **In process:** reserved for tests and evaluation without a transport; the orchestrator calls the catalog functions directly.

Transport latency was measured with `scripts/benchmark_mcp_transport.py`: 300 invocations per mode of a call the server answers without contacting the backend (a database engine outside the catalog), isolating the protocol cost. The median was **0.6 ms** in process (p95: 0.7 ms), **1.3 ms** over *stdio* (p95: 1.6 ms) and **2.2 ms** over local *Streamable HTTP* (p95: 2.8 ms). Compared with the 1–30 s each language-model turn takes (Chapter 9), the difference is negligible. The functional battery of Chapter 9, repeated over *stdio* with three local models, gave the same results as in process within the variation between repetitions (Granite 4.0 H-Tiny 24/24 in both modes, Qwen2.5 7B 24/24 in both, Llama 3.2 19/24 versus 21/24). In short, **the transport is chosen for deployment topology and security, not for performance**.

In an institutional deployment, *Streamable HTTP* is the desirable option for three reasons:

1. **Independent life cycle and scaling:** the MCP server is deployed, updated and scaled like any other cluster service. With *stdio*, each chat replica launches and keeps its own server.
2. **Single control point for several clients:** the chat, Claude Code, the technical staff's IDEs and automations reach the same catalog. Each request is tied to the client's identity (`client_id` and `sub` of the token).
3. **Industry-standard security:** the server (`app/agent_layer/mcp_auth.py`) manages no credentials of its own. It accepts JWT tokens issued by the university's identity provider (Keycloak, Entra ID or any OIDC provider) and verifies the signature (JWKS), issuer, audience, expiry and the required scope (`sic:deploy`). It also publishes the protected resource metadata (RFC 9728 [31]) so the client knows where to obtain the token. TLS terminated at the ingress and DNS rebinding protection (`MCP_ALLOWED_HOSTS`) complete it.

*stdio* remains the default because it exposes no port and needs no identity infrastructure, which suits development and single-node deployments. Both transports are covered by integration tests that start the real server as a separate process. For HTTP, they check that a request without a token gets `401` with a `WWW-Authenticate` header, that a token without the required scope gets `403`, that a token issued for another audience is rejected, and that a valid token lists the catalog.

Figure 14 illustrates the complete message lifecycle of an MCP interaction, from tool discovery to execution and observation:

```mermaid
sequenceDiagram
    participant Orch as Orchestrator<br/>(Streamlit)
    participant LLM as LLM Engine<br/>(OpenAI / Ollama)
    participant MCP as MCP Server<br/>(stdio or HTTP)
    participant BE as FastAPI Backend<br/>(:8000)

    Note over Orch,MCP: Initialization Phase (Executed once per session)
    Orch->>MCP: initialize {protocolVersion, capabilities}
    MCP-->>Orch: {serverInfo, capabilities}
    Orch->>MCP: tools/list
    MCP-->>Orch: [{name, description, inputSchema}, ...]
    Orch->>LLM: system_prompt + tool_definitions

    Note over Orch,BE: Execution Phase (Iterated per dialogue turn)
    LLM-->>Orch: {tool_call: {name: "deploy_congress_web", arguments: {...}}}
    Orch->>MCP: tools/call {name, arguments}
    MCP->>BE: POST /mcp/intent (DeploymentIntent JSON)
    BE-->>MCP: 201 Created {deployment_id}
    MCP-->>Orch: {content: "Deployment pending approval. ID: ..."}
    Orch->>LLM: [Observation: tool output payload]
    LLM-->>Orch: Final conversational answer in natural language
```
<p align="center"><i><b>Figure 14:</b> Complete MCP message lifecycle. The JSON-RPC protocol establishes initialization (handshake and tool discovery), execution (invocation and response), and observation (LLM feedback).</i></p>

#### 6.1.2.1. JSON-RPC Messaging Breakdown

The interaction modeled in Figure 14 divides into two operational phases:

1. **Initialization and Capability Negotiation (Once per session):**
   - The `AgentOrchestrator` sends an `initialize` JSON-RPC message declaring supported protocol versions.
   - The MCP server replies with metadata confirming connection parameters.
   - The orchestrator requests available tools via `tools/list`. The server returns structured metadata including function names, descriptions, and parameter JSON Schemas (`inputSchema`).
   - The orchestrator injects these schemas into the LLM context alongside system instructions.
2. **Execution and Observation Phase (Per conversation turn):**
   - When the model determines an infrastructure action is required, it emits a structured `tool_call` object.
   - The orchestrator intercepts the call and dispatches `tools/call` over the configured transport (*stdio* or *Streamable HTTP*).
   - The MCP server maps arguments into a typed HTTP REST payload (`POST /mcp/intent`) dispatched to the FastAPI backend on port 8000.
   - Following deterministic policy validation, the backend records the request in `PENDING_APPROVAL`, returning an HTTP `201 Created` status with an assigned `deployment_id`.
   - The MCP server wraps this response into an observation returned to the orchestrator, which injects it into the LLM prompt for final natural language generation.

> **Implementation Note (the chat's MCP client):** The client keeps a single MCP session per chat server, opened at start-up and shared by every conversation. The session lives in a thread with its own event loop, because the SDK's asynchronous library requires the connection to be opened and closed by the same task; the orchestrator's synchronous calls are queued onto that loop. The catalog given to the LLM comes from `tools/list` and is translated to the function-calling format by the same module (`mcp_catalog.py`) the in-process mode uses, so both produce identical definitions, which the tests verify. An invalid argument, a backend outage or a transport failure reaches the model as an error result with the reason, so it can correct the call or inform the user.

## 6.2. Multi-Provider Abstraction and Data Sovereignty

The rapid evolution of Generative Artificial Intelligence has created a concentrated market dominated by commercial AI-as-a-Service cloud providers. In enterprise software engineering, coupling core business logic to vendor-specific SDKs (OpenAI, Anthropic, Google) introduces severe risks of obsolescence and vendor lock-in.

To safeguard system longevity, *Agentic Deployer* enforces complete provider agnosticism.

### 6.2.1. The Abstract Contract (Adapter and Factory Patterns)

Provider isolation is implemented via two classic Gang of Four (GoF) design patterns [32]: the **Adapter** pattern and the **Factory Method** pattern.

The `AgentOrchestrator` never directly imports proprietary vendor SDKs. It interacts exclusively with an Abstract Base Class (ABC) named `LLMClient`:

```text
ABSTRACT CONTRACT: LLM Client Interface (LLMClient)

INTERNAL STATE:
 - conversation_history -> Structured message list (Role, Content)
 - system_prompt -> Core operational guidelines and policy rules

METHOD chat(messages, tools):
  INPUT: messages -> history; tools -> MCP server JSON Schemas
  EXPECTED OUTPUT:
   - AgentResponse object (conversational text)
   - ToolCall object (id, function_name, json_arguments)
```

The system provides three concrete adapters fulfilling this contract:

- **`OpenAILLMClient`:** Formats conversations to the OpenAI REST specification (`messages`, `tools`, `tool_choice`), manages TLS handshakes to cloud APIs, and deserializes response payloads.
- **`OllamaLLMClient`:** A native adapter built upon Ollama's official Python SDK [33] (`ollama.Client`) connecting to `http://localhost:11434`. It guarantees that **zero prompt tokens leave the institutional private network**:

```text
PSEUDOCODE: Local Ollama Client Implementation

CLASS OllamaLLMClient IMPLEMENTS LLMClient:
  ATTRIBUTES:
    model: String (e.g., "granite-4.0-h-tiny")
    host_server: String (e.g., "http://localhost:11434")
    ollama_client: ClientSDK(host=host_server)

  METHOD chat(messages, tools):
    Variable params = NEW Dictionary(
      "model" -> model,
      "messages" -> messages
    )
    IF tools EXISTS THEN
      params["tools"] = tools
    END IF

    // Synchronous local inference via Ollama SDK
    Variable response = ollama_client.chat(params)
    Variable message = response.message

    IF message.tool_calls EXISTS THEN
      Variable tool_calls = EmptyList()
      FOR EACH call IN message.tool_calls DO
        tool_calls.Append(
          NEW ToolCall(call.function.name, call.function.arguments)
        )
      END FOR
      RETURN NEW AgentResponse(content=message.content, tool_calls=tool_calls)
    END IF

    RETURN NEW AgentResponse(content=message.content)
END CLASS
```

- **`FakeLLMClient`:** A deterministic, regex-based mock adapter used for automated unit testing, CI/CD regression runs, and portable demonstrations requiring zero GPU hardware.

In-memory instantiation is governed by a **Factory**:

```text
PSEUDOCODE: Cognitive Engine Dependency Injection (Factory)

INPUT: provider -> String from environment variable (LLM_PROVIDER)
OUTPUT: llm_engine -> Concrete instance implementing LLMClient

BEGIN
  IF provider EQUALS "ollama" THEN
    RETURN NEW OllamaLLMClient(model="granite-4.0-h-tiny")
  ELSE IF provider EQUALS "openai" THEN
    RETURN NEW OpenAILLMClient(model="gpt-4o-mini")
  ELSE
    RETURN NEW SICFakeLLMClient() // Deterministic test double
  END IF
END
```

This dependency injection design allows **swapping inference engines simply by changing an environment variable and restarting the process**, without altering a single line of business logic.

### 6.2.2. Selection of the Local Model (IBM Granite 4.0 H-Tiny)

Open-weights ecosystems offer many models capable of running on modest local hardware (6 GB of VRAM on the test machine). The default model was not chosen by reputation but through the functional evaluation of Chapter 9 (§9.3.2): every model held the assistant's eight conversations, three times each, with the same `SYSTEM_PROMPT`, the same MCP catalog and a real backend.

During prototyping the project used **Qwen 2.5 Coder (7B)**, on the assumption that its fine-tuning on code would make its JSON output more reliable. The evaluation did not confirm that assumption: with the final design, `qwen2.5-coder:7b` solves all 24 conversations and `qwen2.5:7b` 23, but neither serves the legitimate part of the injection: both refuse the whole request, a safe behavior that forces the user to rephrase it. Both also run 21% of the model on the CPU, and `qwen2.5-coder:7b` passes only 14 of the 18 metamorphic comparisons under production conditions (§9.3). In addition, `qwen2.5-coder:7b` often writes its calls as JSON text instead of using the tool API, so the orchestrator has to recover them (§6.3.1).

The default model (`DEFAULT_OLLAMA_MODEL`, overridable with `OLLAMA_MODEL`) is **IBM Granite 4.0 H-Tiny** (`hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M`) [34], for three measured reasons:

- **Reliability:** 24/24 correct conversations in three complete, independent runs, the last two with the MCP client over *stdio*, including the prompt injection: it serves the legitimate request with a catalog image, also in the 20 repetitions of a targeted test (§9.3.2), instead of refusing it whole as many models do. In the metamorphic tests under production conditions it passes 16 of 18 comparisons (§9.3.1).
- **Latency:** 1.4–1.6 s median per conversation in the three runs, against 5.7 s for `qwen2.5:7b` on the same machine. Its hybrid Mamba-2/transformer mixture-of-experts architecture (6.9 B total parameters, about 1 B active per token) explains why it is faster than dense 7 B models.
- **Footprint and license:** 4.2 GB quantized (Q4_K_M); loaded, it takes 4.1 GB and runs entirely on a 6 GB consumer GPU, whereas `qwen2.5:7b` runs 21% of the model on the CPU (§9.3.2). It is released under Apache 2.0, compatible with institutional deployment without usage restrictions.

**Recommended alternative: LFM3 1.7B** (`hf.co/LiquidAI/LFM3-1.7B-GGUF:Q4_K_M`) [35]. It also gets all 24 conversations right in the three runs and serves the injection in the 20 repetitions of the targeted test, it is invariant in the metamorphic tests under production conditions (18 of 18), and all its calls match the expected one, whereas Granite sometimes sets a traffic level the user did not give (§9.3.1). It takes only 1.2 GB, at the cost of a 4.1 s median. Its license, the LFM Open License v1.0, allows commercial use only by entities with less than 10 million dollars in annual revenue, exempts non-profit organizations only for non-commercial or research use, and does not mention public administrations. That is why Granite remains the default model, and LFM3 is recommended wherever the institution confirms that its license allows it (setting `OLLAMA_MODEL` is enough).

`qwen2.5:7b` remains the reference model of the case studies in §9.2: its partial failures (the extra confirmation in scenario 1, the full refusal of the injection) illustrate the system's barriers better than a model that always succeeds.

### 6.2.3. Data Sovereignty in Institutional Environments

Beyond clean architecture, multi-provider abstraction satisfies critical enterprise cybersecurity mandates: **Data Sovereignty** and regulatory compliance (GDPR, Spanish ENS).

*Agentic Deployer* processes sensitive operational specifications. During natural language dialogue, users might inadvertently paste database tokens, administrative credentials, or internal IP subnets. Transmitting these payloads in plaintext to foreign cloud servers violates data privacy regulations.

The architecture accommodates distinct operational risk profiles:
- **Non-Sensitive Workloads:** In public academic sandboxes, the factory can route traffic to cloud APIs (e.g., OpenAI), taking advantage of elastic cloud infrastructure.
- **Confidential / Air-Gapped Environments:** For sensitive services (patient healthcare databases, student academic registries), operations teams set `LLM_PROVIDER=ollama` to inject the Ollama adapter [27]. Inference executes entirely on GPU servers hosted inside the institutional datacenter, guaranteeing *Zero Data Retention*.

## 6.3. Cognitive Loop and Stochastic Resilience (ReAct Pattern)

Exposing an MCP tool catalog to a language model does not inherently guarantee autonomous task completion. When models operate in dynamic environments (such as Kubernetes clusters whose runtime state evolves during execution), static single-turn prompting (*Zero-Shot Prompting*) is insufficient. If a model generates an invalid assumption or syntax error on its first attempt, it lacks mechanisms to recover.

To address this, the orchestrator implements the **ReAct (Reasoning and Acting)** [9] pattern.

### 6.3.1. Bounded Reasoning and Action Loop

ReAct restructures the execution model. Rather than processing inputs in a single shot, the agent operates as an iterative state machine with a **bounded execution loop** (`WHILE current_turn < MAX_TURNS`). Bounding turns prevents infinite loops if the model encounters unresolvable errors.

Each iteration transitions through four stages:

1. **Thought:** The model deduces the next logical step based on conversational history. Externalizing internal reasoning reduces hallucination rates.
2. **Action:** The model invokes a specific MCP tool, supplying inferred arguments (e.g., `deploy_intent(name="api", port=80)`).
3. **Yield (Pause):** The orchestrator pauses generation, dispatches the call across the backend boundary, executes the action, and awaits the response.
4. **Observation:** The system injects the physical execution result (success or error payload) back into the LLM context window.

The model evaluates the observation and determines whether further actions are required or if task objectives have been fulfilled. Once complete, it emits its **Final Answer**, returning control to the user.

Figure 15 illustrates this feedback flow:

<div style="max-width: 10cm; margin: 0 auto;">

```mermaid
flowchart TD
  A([Input: User Prompt]) --> B[Thought: LLM Reasoning]
  B --> C{Requires\nPhysical Action?}
  C -->|Yes| D[Action: JSON-RPC MCP Tool Call]
  C -->|No| G([Output: Final Answer])
  
  D --> E[Yield: Execution in Backend / K8s]
  E --> F[Observation: Result or 422 Error]
  
  F -->|Context Injection| B
  
  classDef llm fill:#fff3e0,stroke:#f57c00,stroke-width:2px;
  classDef phys fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
  classDef term fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;
  
  class B,C llm;
  class D,E,F phys;
  class A,G term;
```

</div>
<p align="center"><i><b>Figure 15:</b> Flowchart of the ReAct (Reasoning and Acting) cognitive loop.</i></p>

Algorithm 3 formalizes this orchestration engine:

```text
01 INPUT: 
02  user_prompt -> Natural language text string
03  conversation_history -> Active session context memory
04 
05 OUTPUT: 
06  final_response -> Natural language or Markdown string
07 
08 BEGIN
09   APPEND user_prompt TO conversation_history
10   Variable current_turn = 0
11   Variable MAX_TURNS = 5 // Fail-safe: prevents infinite loops and token budget depletion
12 
13   WHILE current_turn < MAX_TURNS DO
14     // 1. LLM Inference (Thought + Action)
15     Variable llm_response = NetworkInference(conversation_history, mcp_tools)
16     
17     IF llm_response IS plain_text THEN
18       // Agent concluded task and addresses human user
19       RETURN llm_response
20     END IF
21 
22     IF llm_response IS tool_invocation THEN
23       Variable function_name = llm_response.getName()
24       Variable arguments = llm_response.getArguments()
25       Variable action_result
26       
27       TRY
28         // 2 & 3. Execution and Yield
29         action_result = ExecuteLocalProcess(function_name, arguments)
30       CATCH HttpException AS error
31         // Serialize error for LLM context digestion
32         action_result = error.getHumanReadableMessage()
33       END TRY
34 
35       // 4. Observation
36       APPEND "Tool returned: " + action_result TO conversation_history
37     END IF
38     
39     current_turn = current_turn + 1
40   END WHILE
41   
42   RAISE Exception("Reasoning turn limit exceeded. Agent is stalled.")
43 END
```
<p align="center"><i><b>Algorithm 3:</b> Cognitive Orchestration Loop (ReAct Loop).</i></p>

Enforcing `MAX_TURNS` represents a critical operational guardrail, preventing runaway token consumption if the model loops over unresolvable errors.

#### Recovery of tool calls written as text

Some local models do not use the tool API and write the call in the message content: a `{"name": ..., "arguments": ...}` object, sometimes inside a code block or `<tool_call>` tags, or the tool name followed by its arguments (`deploy_congress_web {"project_name": ...}`). When the response carries no API calls, the orchestrator looks for them in the text (`_recover_text_tool_calls`) under three constraints: the tool must be among those offered in that request, the arguments must be a JSON object, and the text that is not part of the call is kept. A recovered call follows the same path as any other: schema validation in the MCP server, backend policies and human approval. The reasoning blocks (`<think>`) that some models write inline are removed before the reply is shown.

### 6.3.2. Security Feedback Loop and Autonomous Self-Correction

The central operational advantage of ReAct lies in the `CATCH HttpException` branch (line 30, Algorithm 3). The Hexagonal Backend rejects non-compliant intents with deterministic HTTP `422 Unprocessable Entity` responses when policies are violated (e.g., attempting to bind port 22).

Rather than terminating the session, the MCP Server serializes the HTTP `422` error into a structured **Observation** injected into the model's prompt.

This triggers self-correction:
1. The agent reads that its previous action was rejected due to a port policy violation.
2. The reasoning trace (*Thought*) deduces that port 22 is forbidden by institutional policy.
3. Autonomously, the agent avoids re-raising the crash; it executes a new action with a compliant port (e.g., port 8000) or prompts the user for clarification in natural language.

This feedback loop absorbs syntax and parameter errors within the agent layer before requiring manual operator intervention. The Hexagonal Architecture provides deterministic boundaries, while ReAct allows the agent to adjust inputs until they conform to Golden Path specifications.
