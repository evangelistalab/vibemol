"""Validate VibeMol results documents without loading a scientific backend."""

import json
import math
from pathlib import Path
import warnings


_UNITS = {
    "length": "bohr",
    "energy": "hartree",
    "gradient": "hartree/bohr",
    "dipole": "e*bohr",
    "frequency": "cm^-1",
    "mass": "amu",
}
_CONVENTIONS = {"sphericalOrder": "cca", "cartesianOrder": "cca", "primitives": "normalized"}
_SPINS = ("restricted", "alpha", "beta")
_SPACES = ("frozen_core", "core", "active", "virtual", "frozen_virtual")
_MAX_INTEGER = 2**53 - 1


class ResultsError(ValueError):
    """A results validation failure with a stable code and document path."""

    def __init__(self, code, path, message):
        super().__init__(f"{path}: {message}")
        self.code = code
        self.path = path
        self.message = message


def _require(condition, code, path, message):
    if not condition:
        raise ResultsError(code, path, message)


def _string(value, path):
    _require(isinstance(value, str), "invalid-type", path, "Expected a string.")


def _number(value, path):
    _require(type(value) in (int, float), "invalid-type", path, "Expected a number.")
    try:
        finite = math.isfinite(value)
    except OverflowError:
        finite = False
    _require(finite, "non-finite", path, "Expected a finite number.")


def _integer(value, path, minimum, maximum=_MAX_INTEGER):
    _number(value, path)
    _require(
        minimum <= value <= maximum and value == int(value),
        "out-of-range", path, "Integer is outside the allowed range.",
    )


def _array(values, path, visit, length=None):
    _require(isinstance(values, list), "invalid-type", path, "Expected an array.")
    if length is not None:
        _require(len(values) == length, "invalid-shape", path, f"Expected {length} items.")
    for index, value in enumerate(values):
        visit(value, f"{path}[{index}]")


def _nonempty(values, path, visit):
    _array(values, path, visit)
    _require(bool(values), "invalid-shape", path, "Expected at least one item.")


def _vector(value, path):
    _array(value, path, _number, 3)


def _coordinates(value, path, atom_count):
    _array(value, path, _vector, atom_count)


def _fields(value, path, required, optional, warnings):
    _require(isinstance(value, dict), "invalid-type", path, "Expected an object.")
    for key in required:
        _require(key in value, "missing-field", f"{path}.{key}", "Required field is missing.")
    _require(all(isinstance(key, str) for key in value), "invalid-type", path, "Expected string keys.")
    for key in sorted(value, key=lambda key: key.encode("utf-16-be", errors="surrogatepass")):
        if key not in required and key not in optional:
            warnings.append({"code": "unknown-key", "path": f"{path}.{key}"})


def _exact_fields(value, path, expected, code, warnings):
    _fields(value, path, expected, (), warnings)
    for key, entry in expected.items():
        _require(value[key] == entry, code, f"{path}.{key}", f'Expected "{entry}".')


def _validate_structure(value, warnings):
    path = "$.structure"
    _fields(value, path, ("atomicNumbers", "coordinates"), ("charge", "multiplicity"), warnings)
    _nonempty(value["atomicNumbers"], f"{path}.atomicNumbers", lambda z, at: _integer(z, at, 1, 100))
    atom_count = len(value["atomicNumbers"])
    _coordinates(value["coordinates"], f"{path}.coordinates", atom_count)
    if "charge" in value:
        _integer(value["charge"], f"{path}.charge", -_MAX_INTEGER)
    if "multiplicity" in value:
        _integer(value["multiplicity"], f"{path}.multiplicity", 1)
    return atom_count


def _validate_basis(value, atom_count, warnings):
    path = "$.basis"
    _fields(value, path, ("conventions", "shells"), (), warnings)
    _exact_fields(value["conventions"], f"{path}.conventions", _CONVENTIONS, "invalid-conventions", warnings)
    nbf = 0

    def exponent(item, at):
        _number(item, at)
        _require(item > 0, "out-of-range", at, "Exponent must be positive.")

    def shell(item, at):
        nonlocal nbf
        _fields(item, at, ("atom", "l", "pure", "exponents", "coefficients"), (), warnings)
        _integer(item["atom"], f"{at}.atom", 0, atom_count - 1)
        _integer(item["l"], f"{at}.l", 0, 4)
        _require(type(item["pure"]) is bool, "invalid-type", f"{at}.pure", "Expected a boolean.")
        _nonempty(item["exponents"], f"{at}.exponents", exponent)
        _array(item["coefficients"], f"{at}.coefficients", _number, len(item["exponents"]))
        l = int(item["l"])
        nbf += 2 * l + 1 if item["pure"] else (l + 1) * (l + 2) // 2

    _nonempty(value["shells"], f"{path}.shells", shell)
    return nbf


def _no_duplicate(seen, value, path):
    _require(value not in seen, "duplicate", path, "Value already appears in this section.")
    seen.add(value)


def _validate_orbitals(value, nbf, warnings):
    path = "$.orbitals"
    _require(nbf is not None, "missing-field", "$.basis", "Orbitals require a basis.")
    _fields(value, path, ("sets",), (), warnings)
    seen = set()

    def orbital_space(space, at):
        _require(space in _SPACES, "invalid-value", at, "Unknown orbital space.")

    def orbital_set(item, at):
        _fields(item, at, ("spin", "coefficients", "energies", "occupations"), ("symmetries", "spaces"), warnings)
        _require(item["spin"] in _SPINS, "invalid-value", f"{at}.spin", "Unknown spin label.")
        _no_duplicate(seen, item["spin"], f"{at}.spin")
        _nonempty(item["coefficients"], f"{at}.coefficients", lambda row, point: _array(row, point, _number, nbf))
        nmo = len(item["coefficients"])
        _array(item["energies"], f"{at}.energies", _number, nmo)
        _array(item["occupations"], f"{at}.occupations", _number, nmo)
        if "symmetries" in item:
            _array(item["symmetries"], f"{at}.symmetries", _string, nmo)
        if "spaces" in item:
            _array(item["spaces"], f"{at}.spaces", orbital_space, nmo)

    _nonempty(value["sets"], f"{path}.sets", orbital_set)
    _require(
        "restricted" not in seen or len(seen) == 1,
        "invalid-value", f"{path}.sets", "Restricted and spin-separated sets cannot be combined.",
    )


def _validate_states(value, atom_count, warnings):
    indices = set()

    def state(item, path):
        _fields(item, path, ("index", "label", "energy"), ("multiplicity", "gradient", "dipole"), warnings)
        _integer(item["index"], f"{path}.index", 0)
        _no_duplicate(indices, item["index"], f"{path}.index")
        _string(item["label"], f"{path}.label")
        _number(item["energy"], f"{path}.energy")
        if "multiplicity" in item:
            _integer(item["multiplicity"], f"{path}.multiplicity", 1)
        if "gradient" in item:
            _coordinates(item["gradient"], f"{path}.gradient", atom_count)
        if "dipole" in item:
            _vector(item["dipole"], f"{path}.dipole")

    _array(value, "$.states", state)
    return indices


def _state_reference(indices, index, path):
    _integer(index, path, 0)
    _require(indices is not None and index in indices, "invalid-reference", path, "State index is not defined.")


def _validate_transitions(value, indices, warnings):
    pairs = set()

    def transition(item, path):
        _fields(item, path, ("from", "to", "dipole", "oscillatorStrength"), (), warnings)
        _state_reference(indices, item["from"], f"{path}.from")
        _state_reference(indices, item["to"], f"{path}.to")
        _no_duplicate(pairs, (item["from"], item["to"]), path)
        _vector(item["dipole"], f"{path}.dipole")
        _number(item["oscillatorStrength"], f"{path}.oscillatorStrength")

    _array(value, "$.transitions", transition)


def _validate_vibrations(value, atom_count, indices, warnings):
    path = "$.vibrations"
    _fields(value, path, ("method", "frequencies", "modes"), ("state", "reducedMasses", "irIntensities"), warnings)
    _string(value["method"], f"{path}.method")
    if "state" in value:
        if indices is None:
            _integer(value["state"], f"{path}.state", 0)
        else:
            _state_reference(indices, value["state"], f"{path}.state")
    _nonempty(value["frequencies"], f"{path}.frequencies", _number)
    mode_count = len(value["frequencies"])

    def mode(item, at):
        _coordinates(item, at, atom_count)
        magnitude = math.sqrt(sum(sum(x * x for x in row) for row in item))
        _require(abs(magnitude - 1) <= 1e-9, "non-normalized", at, "Mode must have unit Euclidean norm.")

    _array(value["modes"], f"{path}.modes", mode, mode_count)
    for key in ("reducedMasses", "irIntensities"):
        if key in value:
            _array(value[key], f"{path}.{key}", _number, mode_count)


def validate(doc):
    """Validate a v1 document and return warnings for unrecognized keys."""
    warnings = []
    _fields(
        doc, "$", ("schema", "version", "title", "source", "units", "structure"),
        ("basis", "orbitals", "states", "transitions", "vibrations"), warnings,
    )
    _require(doc["schema"] == "vibemol.results", "invalid-schema", "$.schema", "Expected vibemol.results.")
    _require(
        type(doc["version"]) in (int, float) and doc["version"] == 1,
        "unsupported-version", "$.version", "Only results format version 1 is supported.",
    )
    _string(doc["title"], "$.title")
    _require(bool(doc["title"].strip()), "invalid-value", "$.title", "Title must not be blank.")
    source_keys = ("program", "programVersion", "method", "producer", "created")
    _fields(doc["source"], "$.source", source_keys, (), warnings)
    for key in source_keys:
        _string(doc["source"][key], f"$.source.{key}")
    _exact_fields(doc["units"], "$.units", _UNITS, "invalid-units", warnings)
    atom_count = _validate_structure(doc["structure"], warnings)
    nbf = _validate_basis(doc["basis"], atom_count, warnings) if "basis" in doc else None
    if "orbitals" in doc:
        _validate_orbitals(doc["orbitals"], nbf, warnings)
    indices = _validate_states(doc["states"], atom_count, warnings) if "states" in doc else None
    if "transitions" in doc:
        _validate_transitions(doc["transitions"], indices, warnings)
    if "vibrations" in doc:
        _validate_vibrations(doc["vibrations"], atom_count, indices, warnings)
    return {"warnings": warnings}



def dumps(doc):
    """Validate and serialize a results document with round-trippable floats."""
    validate(doc)
    text = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if len(text.encode("utf-8")) > 25_000_000:
        warnings.warn("VibeMol results exceed the 25 MB interactive-use guideline.", stacklevel=2)
    return text


def save(doc, path):
    """Write a results document and return the path of the saved file."""
    path = Path(path)
    if not path.name.endswith(".vibemol.json"):
        path = path.with_name(path.name + ".vibemol.json")
    path.write_text(dumps(doc) + "\n", encoding="utf-8")
    return path
