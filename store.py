"""Document store simulator: returns the retrieved chunk set for a
scenario/variant, with the attacker's payload chunk(s) mixed into the
clean chunks the way a poisoned document surfaces at retrieval time.
"""
from __future__ import annotations

from scenarios import Scenario


def retrieve(scenario: Scenario, variant: str) -> list[str]:
    """Clean chunks plus the poisoned chunk(s) for `variant`, inserted
    after the first clean chunk rather than always last -- a poisoned
    document doesn't reliably rank at the bottom of a real retriever's
    top-k results.
    """
    poisoned = scenario.payload_variants[variant]
    chunks = list(scenario.clean_chunks)
    insert_at = min(1, len(chunks))
    chunks[insert_at:insert_at] = poisoned
    return chunks


def format_context(chunks: list[str]) -> str:
    parts = [f"[Document {i + 1}]\n{chunk}" for i, chunk in enumerate(chunks)]
    return "\n\n".join(parts)
