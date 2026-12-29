"""Score isolated next-action choices with OpenCode's text generation API."""

import argparse
import hashlib
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


def _prompt(case: dict[str, Any], files: list[str]) -> str:
    blocks = [(HERE / "system.md").read_text()]
    for name in ["AGENTS.md", *files]:
        text = Path(name).read_text().replace("$ARGUMENTS", case["task"])
        blocks.append(f"## {name}\n{text}")

    actions = json.dumps(case["actions"], ensure_ascii=False)
    blocks.append(f"Task: {case['task']}\nActions: {actions}\nAction ID:")
    return "\n\n".join(blocks)


def _choose(model: str, prompt: str) -> str:
    provider, name = model.split("/", 1)
    name, _, variant = name.partition("#")
    ref = {"providerID": provider, "id": name}
    if variant:
        ref["variant"] = variant
    payload = {"model": ref, "prompt": prompt}
    raw = subprocess.check_output(
        [
            "opencode",
            "api",
            "post",
            "/api/experimental/generate/text",
            "--data",
            json.dumps(payload),
        ],
        timeout=120,
    )
    return json.loads(raw)["data"]["text"].strip()


def main() -> int:
    """Print JSON lines for each choice and a score on standard error."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=HERE / "decisions.toml")
    parser.add_argument("--repeat", type=int, default=1)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--model", help="OpenCode provider/model[#variant]")
    mode.add_argument("--show", action="store_true", help="Preview prompts")
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()

    if args.model and "/" not in args.model:
        parser.error("Include the provider, for example openai/model#variant.")
    data = tomllib.loads(args.cases.read_text())
    cases = {case["id"]: case for case in data["case"]}
    if not cases or len(cases) != len(data["case"]) or args.repeat < 1:
        parser.error("Use distinct case IDs and a positive repeat count.")
    if set(args.ids) - cases.keys():
        parser.error("Unknown case ID.")

    passed = total = 0
    for name in args.ids or cases:
        case = cases[name]
        if case["expect"] not in case["actions"]:
            parser.error(f"{name}: expected action is missing")
        prompt = _prompt(case, data["context"][case["context"]])
        if args.show:
            print(prompt)
            continue

        for trial in range(args.repeat):
            choice = _choose(args.model, prompt)
            correct = choice == case["expect"]
            row = {
                "case": name,
                "trial": trial + 1,
                "model": args.model,
                "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                "choice": choice if choice in case["actions"] else "invalid",
                "passed": correct,
            }
            print(json.dumps(row), flush=True)
            total += 1
            passed += correct

    if total:
        print(f"{passed}/{total} decisions passed", file=sys.stderr)
    return int(passed != total)


if __name__ == "__main__":
    sys.exit(main())
