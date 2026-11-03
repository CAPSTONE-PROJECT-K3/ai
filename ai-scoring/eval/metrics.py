"""Metrik evaluasi: MAE, Cohen's Kappa (unweighted & quadratic weighted), agreement, persentil."""

from __future__ import annotations

import math
from collections.abc import Sequence


def mae(predicted: Sequence[float], reference: Sequence[float]) -> float | None:
    if not predicted:
        return None
    return round(sum(abs(p - r) for p, r in zip(predicted, reference, strict=True)) / len(predicted), 3)


def agreement(predicted: Sequence, reference: Sequence) -> float | None:
    if not predicted:
        return None
    return round(sum(p == r for p, r in zip(predicted, reference, strict=True)) / len(predicted), 4)


def cohen_kappa(predicted: Sequence, reference: Sequence, labels: Sequence, weights: str | None = None) -> float | None:
    """Cohen's Kappa. `weights="quadratic"` memberi QWK untuk label ordinal (urutan `labels` = urutan ordinal)."""
    n = len(predicted)
    if n == 0:
        return None
    index = {label: i for i, label in enumerate(labels)}
    k = len(labels)
    observed = [[0.0] * k for _ in range(k)]
    for p, r in zip(predicted, reference, strict=True):
        observed[index[r]][index[p]] += 1

    row = [sum(observed[i]) for i in range(k)]
    col = [sum(observed[i][j] for i in range(k)) for j in range(k)]

    def weight(i: int, j: int) -> float:
        if weights == "quadratic":
            return ((i - j) ** 2) / ((k - 1) ** 2) if k > 1 else 0.0
        return 0.0 if i == j else 1.0

    disagreement_observed = sum(weight(i, j) * observed[i][j] for i in range(k) for j in range(k)) / n
    disagreement_expected = sum(weight(i, j) * row[i] * col[j] for i in range(k) for j in range(k)) / (n * n)
    if disagreement_expected == 0:
        return 1.0 if disagreement_observed == 0 else 0.0
    return round(1 - disagreement_observed / disagreement_expected, 4)


def confusion(predicted: Sequence, reference: Sequence, labels: Sequence) -> dict[str, dict[str, int]]:
    """Baris = referensi, kolom = prediksi."""
    table = {str(r): {str(p): 0 for p in labels} for r in labels}
    for p, r in zip(predicted, reference, strict=True):
        table[str(r)][str(p)] += 1
    return table


def percentile(values: Sequence[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low, high = math.floor(position), math.ceil(position)
    if low == high:
        return round(ordered[low], 3)
    return round(ordered[low] + (ordered[high] - ordered[low]) * (position - low), 3)


def interpret_kappa(value: float | None) -> str:
    """Skala Landis & Koch (1977)."""
    if value is None:
        return "-"
    if value < 0:
        return "buruk"
    for limit, label in ((0.2, "sangat lemah"), (0.4, "lemah"), (0.6, "sedang"), (0.8, "substansial")):
        if value <= limit:
            return label
    return "hampir sempurna"
