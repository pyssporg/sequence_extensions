"""Shared flow campaign graph definitions (IMP-045 and IMP-051)."""

from __future__ import annotations

from sequence_extensions.flow import gather, node
from sequence_extensions.futures import unpack


def fit(prepared: dict, epochs: int) -> dict:
    return {"case": prepared["case"], "epochs": epochs, "score": float(epochs)}


def score(trained: list[dict]) -> dict:
    return {
        "cases": [item["case"] for item in trained],
        "count": len(trained),
        "epochs": [item["epochs"] for item in trained],
        "passed": all(item["score"] >= 2 for item in trained),
    }


@node(auto_resolve=True)
def prepare(case: str) -> dict:
    return {"case": case}


@node(auto_resolve=True)
def expand(limit: int, epochs: int = 3):
    cases = [f"c{i}" for i in range(limit)]
    prepared = [prepare.submit(case) for case in cases]
    trained = [train.submit(item, epochs=epochs) for item in prepared]
    gathered = gather(trained)
    return unpack([evaluate.submit(gathered)])


@node
def train(prepared: dict, *, epochs: int = 3) -> dict:
    return fit(prepared, epochs)


@node
def evaluate(trained: list[dict]) -> dict:
    return score(trained)


@node
def campaign(limit: int, epochs: int = 3):
    return expand.submit(limit, epochs)


@node(auto_resolve=True)
def campaign_auto(limit: int, epochs: int = 3):
    return expand.submit(limit, epochs)
