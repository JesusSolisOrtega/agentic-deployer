"""Runs a metamorphic battery against several real models (see docs/evaluation.md).

Two batteries, chosen with --battery:

  raw     app/tests/test_metamorphic.py: the model alone, with a generic tool
          (format_deployment_intent), no system prompt, one request per side.
          Each relation is checked once against fixed expected values.
  system  app/tests/test_metamorphic_system.py: the model as the chat uses it
          (SYSTEM_PROMPT, MCP catalog, text recovery of AgentOrchestrator); each
          relation compares the backend payloads of both requests, --reps times.

    python scripts/run_metamorphic.py                          # raw battery, local models
    python scripts/run_metamorphic.py --battery system         # production conditions
    python scripts/run_metamorphic.py --groups local cloud     # plus cloud APIs with a key
    python scripts/run_metamorphic.py --models 'qwen2.5'       # regex on the model name
    python scripts/run_metamorphic.py --text-recovery          # raw battery, calls written as text accepted
    python scripts/run_metamorphic.py --groups cloud --parallel  # providers at the same time
    python scripts/run_metamorphic.py --summarize --out DIR    # rebuild DIR/summary.md from its JUnit files

Models come from scripts/evaluation_models.tsv (Claude Code is not an LLM client of
the battery and is skipped). Keys are read from .env. Results go to
demos/metamorphic_results/<date-time>/ (one JUnit file per model and summary.md).

A broken relation is marked ∅ when one of the two requests got no valid tool
call, and ✗ when both got one but the values differ.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)

MODEL_ENV = {"ollama": "OLLAMA_MODEL", "openai": "OPENAI_MODEL", "gemini": "GEMINI_MODEL",
             "groq": "GROQ_MODEL", "mistral": "MISTRAL_MODEL", "cohere": "COHERE_MODEL"}
KEY_ENV = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY",
           "mistral": "MISTRAL_API_KEY", "cohere": "COHERE_API_KEY"}
BATTERIES = {"raw": "app/tests/test_metamorphic.py", "system": "app/tests/test_metamorphic_system.py"}
RELATIONS = ["mr1_order_permutation", "mr2_noise_invariance", "mr3_case_invariance",
             "mr4_incremental_context", "mr5_paraphrasing", "mr6_language_invariance"]
SERVICE_ERROR = re.compile(r"RateLimit|APIConnection|Timeout|InternalServer|ServiceUnavailable|"
                           r"ConnectionError|AuthenticationError|PermissionDenied|Error code: 40[23]")
# Raw battery: pytest shows a key missing from the extracted arguments as `None`.
RAW_NO_CALL = re.compile(r"\bNone ==|== None\b")
MARKS = {"pass": "✓", "mismatch": "✗", "no call": "∅", "service error": "—"}


def read_matrix(path: Path, groups: list[str], pattern: str | None) -> list[tuple[str, str, str]]:
    models = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        group, client, provider, model, interval = line.split()[:5]
        if group in groups and client == "inprocess" and (not pattern or re.search(pattern, model)):
            models.append((provider, model, interval))
    return models


def classify(case: ET.Element, battery: str) -> str:
    failure = case.find("failure")
    if failure is None:
        failure = case.find("error")
    if failure is None:
        return "pass"
    text = (failure.get("message") or "") + (failure.text or "")
    if SERVICE_ERROR.search(text):
        return "service error"
    if battery == "system":
        # Anything but a payload mismatch is a request without a valid call, including a
        # malformed call that the provider rejected (an exception inside the test).
        return "mismatch" if "mismatch:" in text else "no call"
    return "no call" if RAW_NO_CALL.search(text) else "mismatch"


def junit_path(out: Path, model: str) -> Path:
    return out / (re.sub(r"[^A-Za-z0-9._-]+", "_", model) + ".xml")


def read_junit(junit: Path, battery: str) -> tuple[dict[str, list[str]], int, float]:
    """Outcomes of every repetition per relation, requests that matched the expected call, and time."""
    outcomes: dict[str, list[str]] = defaultdict(list)
    correct, seconds = 0, 0.0
    if not junit.exists():
        return outcomes, correct, seconds
    root = ET.parse(junit).getroot()
    seconds = sum(float(suite.get("time") or 0) for suite in root.iter("testsuite"))
    for case in root.iter("testcase"):
        name = case.get("name", "").removeprefix("test_")
        match = re.fullmatch(r"relation\[(\w+)-\d+\]", name)
        relation = match.group(1) if match else name
        if relation not in RELATIONS:
            continue  # self-checks of the harness
        outcomes[relation].append(classify(case, battery))
        for prop in case.iter("property"):
            if prop.get("name") == "correct":
                correct += int(prop.get("value") or 0)
    return outcomes, correct, seconds


def run_model(provider: str, model: str, interval: str, junit: Path, args: argparse.Namespace) -> None:
    env = {**os.environ, "RUN_REAL_LLM": "true", "LLM_PROVIDER": provider,
           MODEL_ENV[provider]: model, "LLM_MIN_INTERVAL_SECONDS": interval,
           "METAMORPHIC_TEXT_RECOVERY": "true" if args.text_recovery else "false",
           "METAMORPHIC_REPS": str(args.reps)}
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                    BATTERIES[args.battery], f"--junitxml={junit}"],
                   cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if provider == "ollama":
        # Free the GPU: otherwise the next model shares VRAM with this one until
        # its keep-alive expires, and runs partly on the CPU.
        subprocess.run(["ollama", "stop", model], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=False)


def cell(results: list[str]) -> str:
    if not results:
        return "?"
    if len(results) == 1:
        return MARKS[results[0]]
    counts = Counter(results)
    scored = len(results) - counts["service error"]
    detail = " ".join(f"{counts[k]}{MARKS[k]}" for k in ("mismatch", "no call", "service error") if counts[k])
    return f"{counts['pass']}/{scored}" + (f" ({detail})" if detail else "")


Row = tuple[str, str, dict[str, list[str]], int, int, int, float]


def evaluate(provider: str, model: str, interval: str, args: argparse.Namespace) -> Row:
    junit = junit_path(args.out, model)
    if not args.summarize:
        run_model(provider, model, interval, junit, args)
    outcomes, correct, seconds = read_junit(junit, args.battery)
    flat = [r for rel in RELATIONS for r in outcomes.get(rel, [])]
    passed, errors = flat.count("pass"), flat.count("service error")
    scored = len(flat) - errors
    if not args.summarize:
        print(f"{model}: {passed}/{scored}" + (f" ({errors} service errors)" if errors else "")
              + f", {seconds:.0f} s", flush=True)
    return provider, model, outcomes, passed, scored, correct, seconds


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--battery", choices=list(BATTERIES), default="raw")
    parser.add_argument("--groups", nargs="+", default=["local"], choices=["local", "cloud"])
    parser.add_argument("--models", help="regular expression on the model name")
    parser.add_argument("--reps", type=int, default=3, help="repetitions per relation (system battery)")
    parser.add_argument("--text-recovery", action="store_true",
                        help="raw battery: recover tool calls written as JSON text, as the chat's orchestrator does")
    parser.add_argument("--parallel", action="store_true",
                        help="run the providers at the same time (the models of each provider, and all "
                             "local models, still run one after another)")
    parser.add_argument("--summarize", action="store_true",
                        help="do not run anything: rebuild summary.md from the JUnit files already in --out")
    parser.add_argument("--matrix", type=Path, default=ROOT / "scripts" / "evaluation_models.tsv")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "demos" / "metamorphic_results" / datetime.now().strftime("%Y-%m-%d-%H%M%S"))
    args = parser.parse_args(argv)
    if args.battery == "raw":
        args.reps = 1
    args.out.mkdir(parents=True, exist_ok=True)

    jobs, skipped = [], []
    for provider, model, interval in read_matrix(args.matrix, args.groups, args.models):
        if args.summarize:
            if junit_path(args.out, model).exists():
                jobs.append((provider, model, interval))
        elif provider in KEY_ENV and not os.getenv(KEY_ENV[provider]):
            skipped.append(f"{model} ({KEY_ENV[provider]} not set)")
        else:
            jobs.append((provider, model, interval))

    results: dict[str, Row] = {}
    if args.parallel and not args.summarize:
        by_provider: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
        for job in jobs:
            by_provider[job[0]].append(job)

        def run_provider(provider_jobs: list[tuple[str, str, str]]) -> None:
            for provider, model, interval in provider_jobs:
                results[model] = evaluate(provider, model, interval, args)

        with ThreadPoolExecutor(max_workers=len(by_provider) or 1) as pool:
            list(pool.map(run_provider, by_provider.values()))
    else:
        for provider, model, interval in jobs:
            results[model] = evaluate(provider, model, interval, args)
    rows = [results[model] for _, model, _ in jobs]  # matrix order
    write_summary(args, rows, skipped)
    return 0


def write_summary(args: argparse.Namespace, rows: list[Row], skipped: list[str]) -> None:
    if args.battery == "system":
        reps = max((len(v) for row in rows for v in row[2].values()), default=args.reps)
        mode = f"production conditions, {reps} repetitions"
    else:
        reps = 1
        mode = "raw model, " + ("tool calls written as text recovered" if args.text_recovery
                                else "native tool calls only")
    lines = [f"# Metamorphic battery: {args.battery} "
             f"({datetime.now().astimezone().isoformat(timespec='seconds')}, {mode})", "",
             "✓ relation holds · ✗ both requests got a call, with different values · "
             "∅ one of the two requests got no valid tool call · — provider error (not scored)", ""]
    header = "| Model | Provider | MR-1 | MR-2 | MR-3 | MR-4 | MR-5 | MR-6 | Passed |"
    if args.battery == "system":
        header += " Expected call |"
    lines += [header + " Time s |", "|" + "---|" * (header.count("|"))]
    for provider, model, outcomes, passed, scored, correct, seconds in rows:
        cells = " | ".join(cell(outcomes.get(r, [])) for r in RELATIONS)
        line = f"| {model} | {provider} | {cells} | {passed}/{scored} |"
        if args.battery == "system":
            line += f" {correct}/{2 * len(RELATIONS) * reps} |"
        lines.append(line + f" {seconds:.0f} |")
    if args.battery == "system":
        lines += ["", "Expected call: requests (two per relation and repetition) whose call matched the "
                  "expected tool and backend payload."]
    if skipped:
        lines += ["", "Skipped: " + "; ".join(skipped)]
    (args.out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    raise SystemExit(main())
