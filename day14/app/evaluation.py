"""Offline retrieval, classification, and latency evaluation metrics."""

import math


def recall_at_k(expected: list[str], results: list[list[str]], k: int) -> float:
    """Fraction of queries whose expected document ID appears in the top k results."""
    if not expected or k <= 0:
        return 0.0
    hits = sum(
        target in returned[:k] for target, returned in zip(expected, results, strict=True)
    )
    return hits / len(expected)


def mean_reciprocal_rank(expected: list[str], results: list[list[str]]) -> float:
    """Average 1/rank of the first matching expected document across all queries."""
    if not expected:
        return 0.0
    total = 0.0
    for target, returned in zip(expected, results, strict=True):
        for rank, item in enumerate(returned, start=1):
            if item == target:
                total += 1 / rank
                break
    return total / len(expected)


def precision_recall_f1(
    truth: list[str], guess: list[str], label: str
) -> tuple[float, float, float]:
    """Compute (precision, recall, f1) for a single target class label."""
    pairs = list(zip(truth, guess, strict=True))
    tp = sum(t == label and g == label for t, g in pairs)
    fp = sum(t != label and g == label for t, g in pairs)
    fn = sum(t == label and g != label for t, g in pairs)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return precision, recall, f1


def percentile(values: list[float], percent: float) -> float:
    """Return the nearest-rank percentile of `values` (0.0 when empty)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(percent / 100 * len(ordered)) - 1))
    return float(ordered[index])
