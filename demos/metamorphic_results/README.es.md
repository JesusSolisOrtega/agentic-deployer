# Resultados de la batería metamórfica

[English version](README.md)

Ejecuciones de `scripts/run_metamorphic.py`, resumidas en [`docs/evaluation.md`](../../docs/evaluation.md)
(las referencias a secciones remiten a la memoria de la versión [v1.0.0](https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0), §8.4.3 y §9.3.1). Cada carpeta contiene
un fichero JUnit por modelo y `summary.md`; en la batería en condiciones de producción, cada
relación fallida registra la llamada (o el texto de la respuesta) de las dos peticiones.

| Carpeta | Batería | Qué mide |
|---|---|---|
| `2026-12-13-raw` | `raw` | El modelo aislado: herramienta genérica, sin *prompt* de sistema, solo llamadas nativas |
| `2026-12-13-raw-text-recovery-*` | `raw --text-recovery` | Lo mismo, aceptando llamadas escritas como texto JSON (la recuperación del orquestador) |
| `2026-12-13-system-local`, `2026-12-13-system-cloud` | `system` | Condiciones de producción, versión final del catálogo: *prompt* del chat, catálogo MCP, recuperación, 3 repeticiones |
| `2026-12-13-system-before-name-fix` | `system` | Primera ejecución (modelos en la nube), antes de normalizar los nombres |
| `2026-12-13-system-before-contract-fix` | `system` | Ejecución parcial (3 modelos locales) antes de hacer obligatorio el proyecto y de añadir la indicación sobre el tráfico |
| `report_real_llm.txt` | `raw` | Salida de consola de la fase de prototipo con `qwen2.5:7b` |

Las dos ejecuciones `before-*` se conservan como evidencia de los defectos que la batería
encontró en el contrato de las herramientas (§6.1.1): palabras genéricas que se conservaban u
omitían en los nombres, nombres genéricos de bases de datos y niveles de tráfico inventados.
Gemini 3.5 Flash y Mistral Small no están en la batería en condiciones de producción: el nivel
gratuito del primero admite 20 peticiones diarias y la API del segundo respondió
`402 Payment Required`.
