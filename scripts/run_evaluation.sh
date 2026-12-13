#!/usr/bin/env bash
# Reproduces the functional evaluation of the agent (docs/evaluation.md) in one command.
#
#   scripts/run_evaluation.sh                       # every model of scripts/evaluation_models.tsv
#   scripts/run_evaluation.sh --groups local --pull # local models only, pulling the missing ones
#   scripts/run_evaluation.sh --groups local --prompts "v1_original v2_tool_map v3_final"
#                                                   # prompt comparison (demos/evaluation/prompts/)
#
# What it does:
#   1. Starts a throwaway backend (fresh SQLite file) on --port, stopped on exit.
#   2. Records the environment (commit, Ollama/CLI versions, GPU) in environment.txt.
#   3. Runs scripts/evaluate_agent.py for each selected model of the matrix: the same
#      8 researcher conversations, --reps times, scored against that backend.
#   4. Writes results.jsonl (one line per conversation) and summary.md.
#
# Models whose API key (.env) or CLI is missing are skipped and listed as such.
# Runs that fail because of the provider's service (quota, network) are kept in
# results.jsonl but left out of the scores ("Service errors" column).
#
# Options:
#   --groups LIST    comma-separated groups of the matrix: local,claude,cloud (default: all)
#   --models REGEX   only models whose name matches REGEX (grep -E)
#   --reps N         repetitions of each conversation (default: 3)
#   --prompts LIST   prompt files (names in demos/evaluation/prompts/, without .txt);
#                    default: the chat's SYSTEM_PROMPT, labelled "final"
#   --pull           pull missing Ollama models instead of skipping them
#   --parallel       run the providers at the same time (one process per provider; the
#                    models of each provider, and all local models, still run in sequence)
#   --transport T    how the agent reaches the MCP tools: stdio (default, as the chat),
#                    http (MCP_SERVER_URL) or inprocess
#   --port N         backend port (default: 8765)
#   --out DIR        output directory (default: demos/evaluation/runs/<date-time>)
#   --matrix FILE    model matrix (default: scripts/evaluation_models.tsv)
set -euo pipefail

# The whole script is a function, parsed completely before it runs: editing the
# file during a long run cannot change the run in progress.
main() {

  ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  cd "$ROOT"
  PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
  [ -x "$PYTHON" ] || PYTHON="$(command -v python3)"

  GROUPS_SEL="local,claude,cloud"; MODEL_RE="."; REPS=3; PROMPTS=""; PULL=0; PORT=8765; TRANSPORT=stdio; PARALLEL=0
  OUT="$ROOT/demos/evaluation/runs/$(date +%Y%m%d-%H%M%S)"; MATRIX="$ROOT/scripts/evaluation_models.tsv"
  while [ $# -gt 0 ]; do
    case "$1" in
      --groups)  GROUPS_SEL="$2"; shift 2 ;;
      --models)  MODEL_RE="$2"; shift 2 ;;
      --reps)    REPS="$2"; shift 2 ;;
      --prompts) PROMPTS="$2"; shift 2 ;;
      --pull)    PULL=1; shift ;;
      --parallel) PARALLEL=1; shift ;;
      --transport) TRANSPORT="$2"; shift 2 ;;
      --port)    PORT="$2"; shift 2 ;;
      --out)     OUT="$2"; shift 2 ;;
      --matrix)  MATRIX="$2"; shift 2 ;;
      -h|--help) awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit 0 ;;
      *) echo "Unknown option: $1 (see --help)" >&2; exit 2 ;;
    esac
  done

  mkdir -p "$OUT"
  RESULTS="$OUT/results.jsonl"; LOG="$OUT/run.log"; SKIPPED="$OUT/skipped.txt"
  : > "$SKIPPED"
  export PYTHONPATH="$ROOT" BACKEND_URL="http://127.0.0.1:$PORT"

  # Claude Code CLI: PATH, or the binary bundled with the VS Code extension.
  if [ -z "${CLAUDE_CLI:-}" ]; then
    CLAUDE_CLI="$(command -v claude || true)"
    if [ -z "$CLAUDE_CLI" ]; then
      CLAUDE_CLI="$(ls -1d "$HOME"/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude 2>/dev/null | sort -V | tail -1 || true)"
    fi
  fi
  [ -n "$CLAUDE_CLI" ] && export CLAUDE_CLI

  # 1. Throwaway backend --------------------------------------------------------
  if curl -fs "$BACKEND_URL/health" > /dev/null 2>&1; then
    echo "Port $PORT is already in use: choose another one with --port." >&2; exit 1
  fi
  DATABASE_PATH="$OUT/backend.db" MANIFESTS_DIR="$OUT/manifests" "$PYTHON" -m uvicorn app.infrastructure.main:app \
    --host 127.0.0.1 --port "$PORT" > "$OUT/backend.log" 2>&1 &
  BACKEND_PID=$!
  trap 'kill $BACKEND_PID 2>/dev/null || true' EXIT
  for _ in $(seq 1 50); do curl -fs "$BACKEND_URL/health" > /dev/null 2>&1 && break; sleep 0.2; done
  curl -fs "$BACKEND_URL/health" > /dev/null || { echo "Backend did not start, see $OUT/backend.log" >&2; exit 1; }

  # 2. Environment ---------------------------------------------------------------
  {
    echo "date:        $(date -Iseconds)"
    echo "commit:      $(git rev-parse --short HEAD 2>/dev/null || echo n/a)$( [ -n "$(git status --porcelain 2>/dev/null)" ] && echo ' (with uncommitted changes)')"
    echo "python:      $("$PYTHON" --version 2>&1)"
    echo "ollama:      $(command -v ollama > /dev/null && ollama --version 2>/dev/null | awk '{print $NF}' || echo n/a)"
    echo "claude cli:  $([ -n "${CLAUDE_CLI:-}" ] && "$CLAUDE_CLI" --version 2>/dev/null || echo n/a)"
    echo "gpu:         $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null || echo n/a)"
    echo "cpu / ram:   $(nproc) cores / $(free -g 2>/dev/null | awk '/Mem:/{print $2" GB"}')"
    echo "reps:        $REPS"
    echo "transport:   MCP $TRANSPORT (Claude Code: MCP stdio)"
    echo "groups:      $GROUPS_SEL   models: $MODEL_RE   prompts: ${PROMPTS:-final (chat_app.SYSTEM_PROMPT)}"
  } | tee "$OUT/environment.txt"

  # 3. Runs ------------------------------------------------------------------------
  in_groups() { case ",$GROUPS_SEL," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }

  run_model() {  # client provider model interval prompt_label prompt_file
    local client=$1 provider=$2 model=$3 interval=$4 label=$5 prompt_file=$6
    local args=(--client "$client" --model "$model" --reps "$REPS" --config "$label" --out "$RESULTS")
    [ "$client" = inprocess ] && args+=(--provider "$provider" --transport "$TRANSPORT")
    [ -n "$prompt_file" ] && args+=(--prompt-file "$prompt_file")
    echo "== $model ($provider, $label)" | tee -a "$LOG"
    set +e
    LLM_MIN_INTERVAL_SECONDS="$interval" "$PYTHON" scripts/evaluate_agent.py "${args[@]}" 2>>"$OUT/stderr.log" | tee -a "$LOG"
    local status=${PIPESTATUS[0]}
    set -e
    if [ "$status" -eq 3 ]; then
      echo "$model ($provider): skipped, $(grep SKIPPED "$OUT/stderr.log" | tail -1)" >> "$SKIPPED"
    elif [ "$status" -ne 0 ]; then
      echo "$model ($provider): failed with exit code $status (see stderr.log)" >> "$SKIPPED"
    fi
  }

  PROMPT_LIST="${PROMPTS:-final}"
  select_rows() {  # the selected rows of the matrix: group client provider model interval
    grep -vE '^\s*(#|$)' "$MATRIX" | while read -r group client provider model interval; do
      in_groups "$group" || continue
      echo "$model" | grep -qE "$MODEL_RE" || continue
      echo "$group $client $provider $model $interval"
    done
  }

  run_rows() {  # runs the rows read from stdin, one model after another
    while read -r group client provider model interval; do
      if [ "$provider" = ollama ] && ! ollama show "$model" > /dev/null 2>&1; then
        modelfile="$ROOT/scripts/modelfiles/$model.Modelfile"
        if [ -f "$modelfile" ]; then
          echo "Creating $model from $modelfile ..." | tee -a "$LOG"
          ollama create "$model" -f "$modelfile" < /dev/null > /dev/null \
            || { echo "$model (ollama): could not be created from its Modelfile" >> "$SKIPPED"; continue; }
        elif [ "$PULL" -eq 1 ]; then
          echo "Pulling $model ..." | tee -a "$LOG"
          ollama pull "$model" < /dev/null > /dev/null || { echo "$model (ollama): pull failed" >> "$SKIPPED"; continue; }
        else
          echo "$model (ollama): not pulled (use --pull)" >> "$SKIPPED"; continue
        fi
      fi
      for prompt in $PROMPT_LIST; do
        if [ "$prompt" = final ]; then
          run_model "$client" "$provider" "$model" "$interval" final "" < /dev/null
        else
          run_model "$client" "$provider" "$model" "$interval" "$prompt" "demos/evaluation/prompts/$prompt.txt" < /dev/null
        fi
      done
      # Free the GPU before the next model: otherwise both share VRAM until the
      # keep-alive of this one expires, and the next one runs partly on the CPU.
      if [ "$provider" = ollama ]; then ollama stop "$model" < /dev/null > /dev/null 2>&1 || true; fi
    done
  }

  if [ "$PARALLEL" -eq 1 ]; then
    # One process per provider: each has its own quota and rate limit, so they can run at
    # the same time; the models of a provider (and all local models, which share the GPU)
    # still run one after another. Each process writes its own file, merged at the end.
    PROVIDERS="$(select_rows | awk '!seen[$3]++ {print $3}')"
    for p in $PROVIDERS; do
      ( RESULTS="$OUT/results.$p.jsonl"; select_rows | awk -v p="$p" '$3 == p' | run_rows ) &
    done
    wait
    for p in $PROVIDERS; do cat "$OUT/results.$p.jsonl" 2>/dev/null || true; done >> "$RESULTS"
    for p in $PROVIDERS; do rm -f "$OUT/results.$p.jsonl"; done
  else
    select_rows | run_rows
  fi

  # 4. Summary ---------------------------------------------------------------------
  {
    echo "# Functional evaluation of the agent"
    echo
    echo '```text'; cat "$OUT/environment.txt"; echo '```'
    echo
    if [ -s "$RESULTS" ]; then
      "$PYTHON" scripts/evaluate_agent.py --summary "$RESULTS"
    else
      echo "No results."
    fi
    if [ -s "$SKIPPED" ]; then echo; echo "Not evaluated:"; echo; sed 's/^/- /' "$SKIPPED"; fi
  } > "$OUT/summary.md"
  echo; cat "$OUT/summary.md"; echo; echo "Results in $OUT"
}

main "$@"; exit
