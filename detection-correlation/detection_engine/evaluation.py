"""Binary evaluation of externally labelled Detection/Correlation decisions.

The caller supplies one independent evaluation unit per case. This module
does not label evidence, query a database, read logs, or infer attack success.
Cases with unavailable/unverified labels must be excluded by the reviewer.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

_FIELDS = frozenset({"case_id", "actual_positive", "predicted_positive"})


def valid_case_id(value: object) -> bool:
    """Reject ambiguous boundary whitespace and NUL; keep opaque IDs exact."""
    return (isinstance(value, str) and bool(value)
            and value == value.strip() and "\x00" not in value)


def evaluate_binary_cases(cases: Sequence[Mapping[str, Any]]) -> dict[str, int | float | None]:
    """Summarize an explicitly labelled set of binary outcomes.

    `actual_positive` is the independent Ground Truth label, not the
    detector output. `predicted_positive` indicates a reported decision.
    Undefined rates are None, never silently inflated to perfect scores.
    The output contains no case identifiers or raw evidence.
    """
    if not isinstance(cases, (list, tuple)) or not cases:
        raise ValueError("evaluation requires a non-empty sequence of cases")

    seen: set[str] = set()
    tp = fp = tn = fn = 0
    for case in cases:
        if not isinstance(case, Mapping) or set(case) != _FIELDS:
            raise ValueError("invalid evaluation case fields")
        case_id = case["case_id"]
        if not valid_case_id(case_id) or case_id in seen:
            raise ValueError("missing or duplicate evaluation case ID")
        seen.add(case_id)
        actual = case["actual_positive"]
        predicted = case["predicted_positive"]
        if type(actual) is not bool or type(predicted) is not bool:
            raise ValueError("evaluation labels must be boolean")

        if actual and predicted:
            tp += 1
        elif not actual and predicted:
            fp += 1
        elif actual and not predicted:
            fn += 1
        else:
            tn += 1

    return metrics_from_counts(tp, fp, tn, fn)


def metrics_from_counts(tp: int, fp: int, tn: int, fn: int) -> dict:
    """Compute identical binary metrics from nonempty validated counts."""
    counts = (tp, fp, tn, fn)
    if any(type(value) is not int or value < 0 for value in counts) or not sum(counts):
        raise ValueError("invalid confusion matrix")

    def rate(numerator: int, denominator: int) -> float | None:
        return numerator / denominator if denominator else None

    precision = rate(tp, tp + fp)
    recall = rate(tp, tp + fn)
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else (0.0 if precision is not None and recall is not None else None)
    )
    return {
        "case_count": sum(counts),
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "false_positive_rate": rate(fp, fp + tn),
        "false_negative_rate": rate(fn, fn + tp),
    }
