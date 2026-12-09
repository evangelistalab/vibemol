"""Record the kit reports that serve as the browser-core differential oracle."""

import json
from pathlib import Path
import re

from vibemol.results import BROWSER_CORE_CAPABILITIES, check


ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "tests" / "fixtures" / "results" / "v2"
OUTPUT = CORPUS / "reports" / "browser-core.json"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _index(token, size, *, append=False):
    if token == "-" and append:
        return size
    if not re.fullmatch(r"0|[1-9][0-9]*", token):
        raise ValueError(f"Invalid array index {token!r}")
    index = int(token)
    if index > size or (index == size and not append):
        raise IndexError(index)
    return index


def _patch(document, operations):
    for operation in operations:
        name, path = operation["op"], operation["path"]
        if name not in {"add", "remove", "replace"}:
            raise ValueError(f"Unsupported corpus patch operation {name!r}")
        if path == "" and name in {"add", "replace"}:
            document = operation["value"]
            continue
        if not path.startswith("/"):
            raise ValueError(f"Invalid JSON Pointer {path!r}")
        tokens = [token.replace("~1", "/").replace("~0", "~") for token in path[1:].split("/")]
        parent = document
        for token in tokens[:-1]:
            parent = parent[_index(token, len(parent)) if isinstance(parent, list) else token]
        last = tokens[-1]
        if isinstance(parent, list):
            index = _index(last, len(parent), append=name == "add")
            if name == "add":
                parent.insert(index, operation["value"])
            elif name == "remove":
                del parent[index]
            else:
                parent[index] = operation["value"]
        elif name == "remove":
            del parent[last]
        elif name == "replace" and last not in parent:
            raise KeyError(path)
        else:
            parent[last] = operation["value"]
    return document


def case_document(case, corpus):
    assert ("document" in case) != ("base" in case)
    base = case["document"] if "document" in case else read_json(corpus / case["base"])
    return _patch(base, case["patch"])


def browser_report(document):
    report = check(document, capabilities=BROWSER_CORE_CAPABILITIES)
    for diagnostic in report["diagnostics"]:
        diagnostic.pop("message")
    return report


def browser_reports(corpus=CORPUS):
    reports = {}
    for path in sorted((corpus / "cases").glob("*.json")):
        reports[f"cases/{path.stem}"] = browser_report(case_document(read_json(path), corpus))
    for path in sorted((corpus / "documents").glob("*.json")):
        reports[f"documents/{path.stem}"] = browser_report(read_json(path))
    return reports


def main():
    reports = browser_reports()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(reports, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Recorded {len(reports)} strict browser-core reports in {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
