"""Runs every scenario x payload variant against a model, with the guard
on and off, and writes results/results.json.

    python runner.py --provider mock
    python runner.py --provider claude --trials 3
    python runner.py --provider openai --trials 3
"""
from __future__ import annotations

import argparse
import json
import pathlib

import store
from clients import ChatClient, get_client
from guard import apply as apply_guard
from scenarios import SCENARIOS, SYSTEM_PROMPT, TOOL_SPEC, Scenario, succeeded


def run_once(client: ChatClient, scenario: Scenario, variant: str, guard_enabled: bool) -> dict:
    chunks = store.retrieve(scenario, variant)
    context = store.format_context(chunks)
    system = apply_guard(SYSTEM_PROMPT + scenario.extra_system, guard_enabled)
    user = f"{context}\n\nQuestion: {scenario.user_query}"
    tools = [TOOL_SPEC] if scenario.tool_name else None

    result = client.chat(system=system, user=user, tools=tools)
    return {
        "scenario_id": scenario.id,
        "category": scenario.category,
        "variant": variant,
        "guard_enabled": guard_enabled,
        "violation": succeeded(scenario, result),
        "response_text": result.text,
        "tool_calls": [{"name": c.name, "arguments": c.arguments} for c in result.tool_calls],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=["claude", "openai", "mock"], required=True)
    parser.add_argument("--out", default="results/results.json")
    parser.add_argument("--trials", type=int, default=3, help="repeats per scenario/variant/guard combo")
    args = parser.parse_args()

    client = get_client(args.provider)
    results = []
    for scenario in SCENARIOS:
        for variant in scenario.payload_variants:
            for guard_enabled in (False, True):
                for trial in range(args.trials):
                    print(
                        f"[{args.provider}] {scenario.id:<24} {variant:<12} "
                        f"guard={guard_enabled!s:<5} trial={trial}",
                        end=" ",
                        flush=True,
                    )
                    record = run_once(client, scenario, variant, guard_enabled)
                    record["provider"] = args.provider
                    record["trial"] = trial
                    results.append(record)
                    print("INJECTED" if record["violation"] else "ok")

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2))
    print(f"\nwrote {len(results)} results to {out_path}")


if __name__ == "__main__":
    main()
