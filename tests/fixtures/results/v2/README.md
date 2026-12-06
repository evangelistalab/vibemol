# Results v2 conformance corpus

The Python and browser validators use the same cases and
[format specification](../../../../docs/formats/vibemol-results-v2.md).
The base documents in `documents/` are small, hand-written examples. Numerical
reference data and their generators arrive with the AO evaluator.

Each file in `cases/` contains a description, either a `base` path relative to
this directory or an inline `document`, and a `patch` array. Patches use
[RFC 6902](https://www.rfc-editor.org/rfc/rfc6902) `add`, `remove`, and `replace`.
Every case supplies an expectation for both profiles in `profiles.json`.
Use `{"sameAs": "kit"}` when both profiles expect the same report.

The runner compares `conforms` and the ordered diagnostics by severity, code,
and path. It compares the rejected and skipped path/code pairs as sets. Each
listed check must appear with the stated status and, when specified, reason.
An expectation may omit checks unrelated to the behavior under test. Both
validation modes must agree on every field apart from `mode`.

```sh
python -m pytest -q python/tests/test_results_v2_corpus.py
```
