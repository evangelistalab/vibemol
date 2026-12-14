"""Record deterministic hostile-input recipes and kit-derived browser digests.

Run with python -m tools.fixtures.make_results_v2_mutations.
"""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from struct import pack

from vibemol.results import check

from .make_results_v2_browser_reports import CORPUS, PROFILES, _patch, read_json


RECIPES_PATH = CORPUS / "mutations.json"
REPORTS_PATH = CORPUS / "reports" / "mutations-browser.json"
RECIPES_PER_BASE = 100
HOSTILE_VALUES = (None, True, 0, -1, 0.5, 1e308, "", "x", [], [None], {}, [[1, 2], [3]])
ARRAY_OPERATIONS = ("empty", "first-only", "duplicate-first", "reverse")
BUFFER_KEYS = {"type", "shape", "data", "checksum"}

# These ten recipes pin both implementations of apply, including all operations.
DOCUMENT_CONTROLS = (
    ("documents/analysis.vibemol.json", "", "replace", -1),
    ("documents/analysis.vibemol.json", "/checks/aoOverlap/lower", "empty"),
    ("documents/analysis.vibemol.json", "/properties/definitions/x-pair/shape", "first-only"),
    ("documents/analysis.vibemol.json", "/sectors", "duplicate-first"),
    ("documents/core.vibemol.json", "/vibrations/frequencies", "reverse"),
    ("documents/forte2-water-analysis.vibemol.json", "/properties/entries/0/stage", "delete"),
    ("documents/forte2-water-hessian.vibemol.json", "/structure/coordinates/0/2", "replace", 1e308),
    ("documents/analysis.vibemol.json", "/structure/coordinates/0/1", "replace", [[1, 2], [3]]),
    ("documents/forte2-high-l.vibemol.json", "/version", "replace", [[1, 2], [3]]),
    ("documents/core.vibemol.json", "", "replace", [None]),
)


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(value):
    return sha256(compact(value).encode("utf-8")).hexdigest()


def recipe(base, pointer, op, *replacement):
    fields = dict(id=compact([base, pointer, op, *replacement]), base=base, pointer=pointer, op=op)
    if replacement:
        fields["value"] = replacement[0]
    return fields


def enumerate_recipes(base, node, pointer="", *, member=False, descend=True):
    if member:
        yield recipe(base, pointer, "delete")
    for value in HOSTILE_VALUES:
        yield recipe(base, pointer, "replace", value)
    if isinstance(node, list):
        for op in ARRAY_OPERATIONS:
            yield recipe(base, pointer, op)
        if descend:
            indices = range(len(node)) if len(node) <= 3 else (0, len(node) - 1)
            for index in indices:
                yield from enumerate_recipes(base, node[index], f"{pointer}/{index}")
    if isinstance(node, dict) and descend:
        buffer = BUFFER_KEYS <= node.keys()
        for key, value in node.items():
            token = key.replace("~", "~0").replace("/", "~1")
            yield from enumerate_recipes(base, value, f"{pointer}/{token}",
                                         member=True, descend=not (buffer and key == "data"))


def bases():
    return {f"documents/{path.name}": read_json(path) for path in sorted((CORPUS / "documents").glob("*.json"))}


def select_recipes(documents):
    recipes = []
    for base, document in documents.items():
        candidates = sorted(enumerate_recipes(base, document),
                            key=lambda item: sha256(item["id"].encode("utf-8")).digest())
        recipes.extend(candidates[:RECIPES_PER_BASE])
    if len({item["id"] for item in recipes}) != len(recipes):
        raise ValueError("Duplicate recipe id.")
    return recipes


def apply(document, mutation):
    document = deepcopy(document)
    op, pointer = mutation["op"], mutation["pointer"]
    if op in ("delete", "replace"):
        patch = dict(op="remove" if op == "delete" else op, path=pointer)
        if op == "replace":
            patch["value"] = deepcopy(mutation["value"])
        return _patch(document, [patch])
    array = document
    if pointer:
        for field in pointer[1:].split("/"):
            token = field.replace("~1", "/").replace("~0", "~")
            array = array[int(token) if isinstance(array, list) else token]
    if not isinstance(array, list):
        raise ValueError(f"Expected an array at {pointer!r}.")
    if op == "empty":
        array.clear()
    elif op == "first-only":
        del array[1:]
    elif op == "duplicate-first":
        if array:
            array.insert(0, deepcopy(array[0]))
    elif op == "reverse":
        array.reverse()
    else:
        raise ValueError(f"Unknown array operation {op!r}.")
    return document


def text_order(text):
    return text.encode("utf-16-be")


def sorted_rows(rows):
    return sorted(rows, key=lambda row: text_order(compact(row)))


def report_digest(report):
    # Use the corpus comparator: preserve diagnostic order and compare the
    # three other collections without depending on their order or messages.
    return digest({
        "conforms": report["conforms"],
        "mode": report["mode"],
        "capabilities": report["capabilities"],
        "diagnostics": [[row["severity"], row["code"], row["path"]] for row in report["diagnostics"]],
        "checks": sorted_rows([row.get(key) for key in ("check", "path", "status", "reason", "code")]
                              for row in report["checks"]),
        **{field: sorted_rows([row["path"], row["code"]] for row in report[field])
           for field in ("rejected", "skipped")},
    })


def document_digest(document):
    def canonical(node):
        if type(node) in (int, float):
            # A numeric token denotes the same float even when Python and JS
            # choose different JSON text spellings, such as 1.0 and 1.
            return ["number", pack(">d", node).hex()]
        if isinstance(node, dict):
            return ["object", [[key, canonical(node[key])] for key in sorted(node, key=text_order)]]
        if isinstance(node, list):
            return ["array", [canonical(value) for value in node]]
        return node

    return digest(canonical(document))


def record(documents, recipes):
    controls = {compact(fields) for fields in DOCUMENT_CONTROLS}
    document_digests = {}
    reports = {}
    for mutation in recipes:
        identity = mutation["id"]
        document = apply(documents[mutation["base"]], mutation)
        if identity in controls:
            document_digests[identity] = document_digest(document)
        reports[identity] = {profile: report_digest(check(document, capabilities=capabilities))
                             for profile, capabilities in PROFILES.items()}
    if document_digests.keys() != controls:
        raise ValueError("A fixed document control is absent from the recipe selection.")
    return {"documents": document_digests, "reports": reports}


def serialized(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare the committed recipes and digests.")
    options = parser.parse_args()
    documents = bases()
    recipes = select_recipes(documents)
    fixtures = {RECIPES_PATH: serialized(recipes), REPORTS_PATH: serialized(record(documents, recipes))}
    for path, expected in fixtures.items():
        if options.check:
            if path.read_text(encoding="utf-8") != expected:
                parser.exit(1, f"{path.relative_to(CORPUS)} differs from the generated data.\n")
        else:
            path.write_text(expected, encoding="utf-8")
    print(f"{len(recipes)} recipes across {len(documents)} base documents, {len(PROFILES)} browser profiles.")


if __name__ == "__main__":
    main()
