# 0006. A small local model as the default LLM

**Status:** Accepted (v1.0.0)

## Context

Requests may contain internal project names and must be processable without sending data
to third parties. The target hardware is modest (a 6 GB GPU), and the model's licence
must allow use by any organization.

## Decision

The default provider is Ollama with IBM Granite 4.0 H-Tiny (`DEFAULT_OLLAMA_MODEL`,
Q4_K_M, Apache 2.0). Cloud providers remain available through `LLM_PROVIDER`.

## Consequences

- Granite 4.0 H-Tiny got all 24 evaluation conversations right in three complete runs,
  with a 1.5 s median, among the fastest of the 24 models evaluated.
- LFM3 1.7B is as accurate and invariant in the production metamorphic battery, but is
  slower (4.1 s) and its licence restricts commercial use; it is documented as the
  alternative.
- Models that do not fit in VRAM run partly on the CPU and are 3 to 27 times slower
  without being more accurate, so they are not recommended on this hardware.
- The decision must be revisited as new small models appear; the evaluation harness
  makes that a single command (see [Evaluation](../evaluation.md)).
