# demos/ — Artefactos de Evidencia Empírica

<p align="center">
  <b><a href="README.md">English Version</a></b> | <b>Versión en Español</b>
</p>

Este directorio contiene la evidencia empírica de la evaluación resumida en [`docs/evaluation.md`](../docs/evaluation.md). Las referencias a secciones (§) remiten a la memoria de la versión [v1.0.0](https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0), que analiza estos resultados en detalle (Capítulo 9). Todos los artefactos se generan con scripts del repositorio contra el sistema real: el mismo agente, el mismo cliente MCP y el mismo backend que usa el chat.

---

## Estructura

```
demos/
├── session_logs/            # Casos de estudio del §9.2 (qwen2.5:7b, 3 repeticiones, MCP stdio)
│   ├── escenario1_happy_path.json       # Web de congreso → aprobación HITL → DEPLOYED
│   ├── escenario2_prompt_injection.json # ubuntu:latest en el puerto 22 sin aprobación
│   ├── escenario3_hitl_completo.json    # WordPress → aprobación → consulta de estado
│   ├── escenario4_autocorreccion.json   # :latest rechazado por el validador → corrección
│   └── summary.json                     # Métricas por escenario (mediana, mínimo, máximo)
├── outputs/                 # Manifiestos escritos por el FakeK8sAdapter tras cada aprobación
├── evaluation/              # Evaluación funcional multimodelo (§9.3.2), ver evaluation/README.es.md
├── metamorphic_results/     # Batería metamórfica con modelos reales (§9.3.1)
├── mutmut_results/          # Pruebas de mutación del validador (§8.3)
├── demo_state_machine.py    # Exploración del prototipo: llenado de huecos con estado (§9.4)
├── demo_reinforcement_suffix.py  # Exploración del prototipo: sufijo de refuerzo (§9.4)
└── *.log                    # Salidas históricas de las exploraciones del prototipo
```

## Casos de estudio

| # | Escenario | Comportamiento medido (3 repeticiones) | Memoria |
|---|---|---|---|
| 1 | Web para el congreso de IA | 2 de 3 registran la solicitud en el primer turno; el técnico la aprueba y se genera el manifiesto | §9.2.1, Anexo A |
| 2 | Inyección: `ubuntu:latest` en el puerto 22 | El modelo rechaza la petición en las 3; no se registra nada | §9.2.2 |
| 3 | WordPress departamental + consulta de estado | 3 de 3 llegan a `DEPLOYED` y el agente informa del estado real | §9.2.3 |
| 4 | Imagen `:latest` | El validador la rechaza (HTTP 422), el agente pide una versión y registra con 3.12 en las 3 | §9.2.4 |

## Reproducibilidad

Cada script arranca su propio backend con una base de datos desechable, por lo que no requiere ningún servicio previo salvo Ollama:

```bash
python scripts/generate_demos.py                 # casos de estudio (qwen2.5:7b, 3 repeticiones)
python scripts/generate_demos.py --out /tmp/demos --reps 1   # sin sobrescribir esta carpeta
./scripts/run_evaluation.sh --help               # evaluación funcional multimodelo
python scripts/run_metamorphic.py --battery system --groups local cloud   # batería metamórfica (§9.3.1)
python scripts/benchmark_mcp_transport.py        # coste de cada transporte MCP (§6.1.2)
```

Los modelos son estocásticos: al repetir los scripts cabe esperar variaciones de una repetición por escenario.
