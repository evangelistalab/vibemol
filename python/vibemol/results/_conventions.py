"""Angular-momentum labels and signed shell orders (specification §6)."""

import re


def width(l, pure):
    return 2 * l + 1 if pure else (l + 1) * (l + 2) // 2


def pure_labels(l):
    return [f"s{m}" for m in range(l, 0, -1)] + [f"c{m}" for m in range(l + 1)]


def cartesian_labels(l):
    return [
        "x" * a + "y" * b + "z" * (l - a - b) or "1"
        for a in range(l, -1, -1)
        for b in range(l - a, -1, -1)
    ]


def validate_orders(orders, path, report, *, pure):
    """Report invalid maps without expanding a shell of an untrusted size."""
    if not isinstance(orders, dict):
        report.emit("invalid-type", path, "Expected an object.")
        return
    for key, labels in orders.items():
        at = path + (key,)
        if not isinstance(key, str) or re.fullmatch(r"0|[1-9][0-9]*", key) is None:
            report.emit("invalid-conventions", at, "Expected an angular momentum key.")
            continue
        if not isinstance(labels, list) or len(key) > len(str(len(labels))):
            report.emit("invalid-conventions", at, "Label list does not match the angular momentum.")
            continue
        l = int(key)
        if len(labels) != width(l, pure):
            report.emit("invalid-conventions", at, f"Expected {width(l, pure)} signed labels.")
            continue
        canonical = pure_labels(l) if pure else cartesian_labels(l)
        if any(not isinstance(label, str) for label in labels) or {label.removeprefix("-") for label in labels} != set(canonical):
            report.emit("invalid-conventions", at, "Expected a signed permutation of the canonical labels.")
