"""Validate the shape of a v2 document and decode scientific arrays."""

from base64 import b64decode
from binascii import Error as Base64Error
import math
import struct
from datetime import datetime

from ._conventions import validate_orders, width
from ._extensions import BLOCKS
from ._v1 import _UNITS


_MISSING = object()
_ROLES = ("frozen_core", "core", "active", "virtual", "frozen_virtual")
_REF = ("RHF", "ROHF", "UHF", "GHF", "RKS", "ROKS", "UKS", "GKS", "other")
_SPINS = ("restricted", "alpha", "beta", "spinor", "general")
_ENERGIES = ("fock-eigenvalue", "generalized-fock-diagonal", "unavailable")
_OCCUPATIONS = ("determinant", "density-diagonal", "natural", "block-natural", "unavailable")


class Shape:
    """Visit fields independently so an invalid value does not hide its siblings."""

    def __init__(self, report):
        self.report = report
        self.decoded = {}

    def error(self, path, code, message):
        self.report.emit(code, path, message)
        return False

    def record(self, value, path, required=(), optional=(), deprecated=()):
        if not isinstance(value, dict):
            self.error(path, "invalid-type", "Expected an object.")
            return None
        for key in required:
            if key not in value:
                self.error(path + (key,), "missing-field", "Required field is missing.")
        for key in value:
            if not isinstance(key, str):
                self.error(path, "invalid-type", "Expected string keys.")
            elif key in deprecated:
                self.report.emit("deprecated-key", path + (key,), "This field is deprecated.", severity="warning")
            elif key not in required and key not in optional:
                self.report.emit("unknown-key", path + (key,), "Unrecognized field.", severity="warning")
        return value

    def fields(self, value, path, rules):
        for key, visit in rules.items():
            if key in value:
                visit(value[key], path + (key,))

    def string(self, value, path):
        return isinstance(value, str) or self.error(path, "invalid-type", "Expected a string.")

    def boolean(self, value, path):
        return type(value) is bool or self.error(path, "invalid-type", "Expected a boolean.")

    def enum(self, value, path, options, code="invalid-value"):
        return value in options or self.error(path, code, f"Expected one of {', '.join(options)}.")

    def number(self, value, path, *, low=None, high=None, positive=False):
        if type(value) not in (int, float):
            return self.error(path, "invalid-type", "Expected a number.")
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False
        if not finite:
            return self.error(path, "non-finite", "Expected a finite number.")
        if (low is not None and value < low) or (high is not None and value > high) or (positive and value <= 0):
            return self.error(path, "out-of-range", "Number is outside the allowed range.")
        return True

    def integer(self, value, path, *, low=None, high=None):
        if not self.number(value, path, low=low, high=high):
            return False
        return value == int(value) or self.error(path, "out-of-range", "Expected an integer.")

    def array(self, value, path, visit, *, length=None, nonempty=False):
        if not isinstance(value, list):
            self.error(path, "invalid-type", "Expected an array.")
            return None
        if (length is not None and len(value) != length) or (nonempty and not value):
            message = "Expected at least one item." if length is None else f"Expected {length} items."
            self.error(path, "invalid-shape", message)
        for index, element in enumerate(value):
            visit(element, path + (index,))
        return value

    def vector(self, value, path):
        return self.array(value, path, self.number, length=3)

    def coordinates(self, value, path, count):
        return self.array(value, path, self.vector, length=count)

    def integer_rows(self, value, path):
        return self.array(value, path, lambda item, at: self.integer(item, at, low=0))

    def free_object(self, value, path):
        return isinstance(value, dict) or self.error(path, "invalid-type", "Expected an object.")

    def buffer(self, value, path, dimensions):
        required = ("type", "shape", "data", "checksum")
        start = len(self.report.diagnostics)
        self.record(value, path, required)
        if any(key not in value for key in required):
            return None
        if value["type"] != "Float64Array":
            self.error(path + ("type",), "invalid-value", "Expected Float64Array.")
        shape = value["shape"]
        if not isinstance(shape, list) or len(shape) != len(dimensions) or any(
            type(n) not in (int, float) or (type(n) is float and not n.is_integer()) or n <= 0 for n in shape
        ):
            self.error(path + ("shape",), "buffer-shape", "Expected positive integer dimensions.")
            return None
        if any(expected is not None and actual != expected for actual, expected in zip(shape, dimensions)):
            self.error(path + ("shape",), "buffer-shape", f"Expected shape {dimensions}.")
        has_data = self.string(value["data"], path + ("data",))
        has_checksum = self.string(value["checksum"], path + ("checksum",))
        if not has_data or not has_checksum:
            return None
        try:
            raw = b64decode(value["data"], validate=True)
        except (ValueError, Base64Error):
            self.error(path + ("data",), "invalid-value", "Expected base64 data.")
            return None
        shape = [int(n) for n in shape]
        if len(raw) != 8 * math.prod(shape):
            self.error(path + ("shape",), "buffer-shape", "Dimensions do not match the encoded byte count.")
            return None
        digest = 2166136261
        for byte in raw:
            digest = ((digest ^ byte) * 16777619) & 0xFFFFFFFF
        if value["checksum"] != f"{digest:08x}":
            self.error(path + ("checksum",), "buffer-checksum", "The buffer checksum does not match.")
        values = [item for (item,) in struct.iter_unpack("<d", raw)]
        if any(not math.isfinite(item) for item in values):
            self.error(path + ("data",), "non-finite", "Decoded values must be finite.")
        if any(item.severity == "error" for item in self.report.diagnostics[start:]):
            return None
        if len(shape) == 2:
            stride = shape[1]
            values = [values[i:i + stride] for i in range(0, len(values), stride)]
        self.decoded[path] = values
        return values

    def matrix(self, value, path, rows=None, columns=None, *, nonempty=False):
        if isinstance(value, dict):
            return self.buffer(value, path, (rows, columns))
        return self.array(
            value, path, lambda row, at: self.array(row, at, self.number, length=columns),
            length=rows, nonempty=nonempty,
        )


def _source(s, value, path):
    required = ("program", "programVersion", "method", "producer", "created")
    record = s.record(value, path, required, ("basisSets", "integrals", "pointGroup"))
    if record is None:
        return
    s.fields(record, path, {key: s.string for key in (*required, "pointGroup")})
    created = record.get("created")
    if isinstance(created, str):
        try:
            timestamp = created[:-1] + "+00:00" if created.endswith("Z") else created
            datetime.fromisoformat(timestamp)
        except ValueError:
            s.error(path + ("created",), "invalid-value", "Expected an ISO 8601 timestamp.")

    def basis_set(item, at):
        entry = s.record(item, at, ("role", "name"), ("atoms",))
        if entry is not None:
            s.fields(entry, at, {
                "role": lambda role, key: s.enum(role, key, ("orbital", "auxiliary", "minimal", "other")),
                "name": s.string, "atoms": s.integer_rows,
            })

    if "basisSets" in record:
        s.array(record["basisSets"], path + ("basisSets",), basis_set)
    if "integrals" in record:
        at = path + ("integrals",)
        integrals = s.record(record["integrals"], at, ("approximation",), ("threshold",))
        if integrals is not None:
            s.fields(integrals, at, {
                "approximation": lambda item, key: s.enum(item, key, ("exact", "density-fitting", "cholesky", "other")),
                "threshold": lambda item, key: s.number(item, key, positive=True),
            })


def _stage(s, value, path):
    optional = ("parent", "solver", "converged", "iterations", "hamiltonian", "settings", "label")
    record = s.record(value, path, ("id", "method"), optional)
    if record is None:
        return
    s.fields(record, path, {key: s.string for key in ("id", "method", "parent", "solver", "label")})
    s.fields(record, path, {"converged": s.boolean, "iterations": lambda item, at: s.integer(item, at, low=0)})
    if "hamiltonian" in record:
        at = path + ("hamiltonian",)
        h = s.record(record["hamiltonian"], at, ("relativistic",), ("spin", "decoupling", "twoElectronSpinOrbit"))
        if h is not None:
            s.fields(h, at, {
                "relativistic": s.string, "decoupling": s.string, "twoElectronSpinOrbit": s.string,
                "spin": lambda item, key: s.enum(item, key, ("spin-free", "spin-orbit")),
            })
            if isinstance(h.get("relativistic"), str) and h["relativistic"] != "none" and "spin" not in h:
                s.error(at + ("spin",), "missing-field", "A relativistic Hamiltonian requires spin treatment.")
    if "settings" in record and s.free_object(record["settings"], path + ("settings",)):
        positive = lambda item, at: s.number(item, at, positive=True)
        s.fields(record["settings"], path + ("settings",), {
            "flowParameter": positive, "variationalThreshold": positive, "perturbativeThreshold": positive,
            "relaxationIterations": lambda item, at: s.integer(item, at, low=0),
            "referenceRelaxation": lambda item, at: s.enum(item, at, ("none", "once", "twice", "iterate")),
        })


def _structure(s, value, path):
    optional = ("ghost", "charge", "multiplicity", "masses", "ecpElectrons", "nuclearModel", "nuclearExponents")
    record = s.record(value, path, ("atomicNumbers", "coordinates"), optional)
    if record is None:
        return None
    count = None
    if "atomicNumbers" in record:
        atoms = s.array(
            record["atomicNumbers"], path + ("atomicNumbers",),
            lambda item, at: s.integer(item, at, low=1, high=118), nonempty=True,
        )
        count = None if atoms is None else len(atoms)
    s.fields(record, path, {
        "coordinates": lambda item, at: s.coordinates(item, at, count),
        "ghost": lambda item, at: s.array(item, at, s.boolean, length=count),
        "charge": s.integer, "multiplicity": lambda item, at: s.integer(item, at, low=1),
        "masses": lambda item, at: s.array(item, at, lambda number, key: s.number(number, key, low=0), length=count),
        "ecpElectrons": lambda item, at: s.array(item, at, lambda number, key: s.integer(number, key, low=0), length=count),
        "nuclearModel": lambda item, at: s.enum(item, at, ("point", "gaussian")),
        "nuclearExponents": lambda item, at: s.array(item, at, lambda number, key: s.number(number, key, positive=True), length=count),
    })
    if "nuclearExponents" in record and record.get("nuclearModel", "point") == "point":
        s.error(path + ("nuclearExponents",), "invalid-value", "Exponents require a Gaussian nuclear model.")
    for name in ("masses", "ecpElectrons"):
        values = record.get(name)
        ghosts = record.get("ghost")
        if not isinstance(values, list):
            continue
        for i, item in enumerate(values):
            if type(item) not in (int, float):
                continue
            ghost = isinstance(ghosts, list) and i < len(ghosts) and ghosts[i] is True
            if ghost and item != 0:
                s.error(path + (name, i), "invalid-ghost-center", "A ghost center has zero mass and ECP electrons.")
            elif not ghost and name == "masses" and item == 0:
                s.error(path + (name, i), "out-of-range", "A real atom has positive mass.")
    return count


def _basis(s, value, path, count):
    start = len(s.report.diagnostics)
    record = s.record(value, path, ("conventions", "shells"))
    if record is None:
        return None
    if "conventions" in record:
        at = path + ("conventions",)
        conventions = s.record(
            record["conventions"], at, ("primitives",), ("cartesianNormalization", "pureOrder", "cartesianOrder"),
        )
        if conventions is not None:
            s.fields(conventions, at, {
                "primitives": lambda item, key: s.enum(item, key, ("normalized",), "invalid-conventions"),
                "cartesianNormalization": lambda item, key: s.enum(item, key, ("unit", "axial"), "invalid-conventions"),
                "pureOrder": lambda item, key: validate_orders(item, key, s.report, pure=True),
                "cartesianOrder": lambda item, key: validate_orders(item, key, s.report, pure=False),
            })

    def shell(item, at):
        rules = s.record(item, at, ("atom", "l", "pure", "exponents", "coefficients"))
        if rules is None:
            return
        exponents = rules.get("exponents")
        length = len(exponents) if isinstance(exponents, list) else None
        s.fields(rules, at, {
            "atom": lambda number, key: s.integer(number, key, low=0, high=None if count is None else count - 1),
            "l": lambda number, key: s.integer(number, key, low=0), "pure": s.boolean,
            "exponents": lambda values, key: s.array(values, key, lambda n, point: s.number(n, point, positive=True), nonempty=True),
            "coefficients": lambda values, key: s.array(values, key, s.number, length=length),
        })

    if "shells" not in record:
        return None
    shells = s.array(record["shells"], path + ("shells",), shell)
    if shells is None or any(item.severity == "error" for item in s.report.diagnostics[start:]):
        return None
    return sum(width(int(shell["l"]), shell["pure"]) for shell in shells)


def _density(s, value, path):
    record = s.record(value, path, optional=("state", "ensemble"))
    if record is None:
        return
    if ("state" in record) == ("ensemble" in record):
        s.error(path, "invalid-shape", "Expected exactly one state or ensemble.")
    s.fields(record, path, {"state": lambda item, at: s.integer(item, at, low=0), "ensemble": s.string})


def _set(s, value, path, nbf):
    required = ("id", "kind", "spin", "coefficients")
    optional = (
        "reference", "relativistic", "stage", "group", "partner", "density", "label", "coefficientsImag",
        "energies", "energyDefinition", "occupations", "occupationDefinition", "symmetries", "partial", "orthonormal",
    )
    record = s.record(value, path, required, optional, deprecated=("spaces",))
    if record is None:
        return
    s.fields(record, path, {key: s.string for key in ("id", "relativistic", "stage", "group", "partner", "label")})
    s.fields(record, path, {
        "kind": lambda item, at: s.enum(item, at, ("canonical", "natural", "semicanonical", "localized", "other")),
        "spin": lambda item, at: s.enum(item, at, _SPINS),
        "reference": lambda item, at: s.enum(item, at, _REF),
        "energyDefinition": lambda item, at: s.enum(item, at, _ENERGIES),
        "occupationDefinition": lambda item, at: s.enum(item, at, _OCCUPATIONS),
        "partial": s.boolean, "orthonormal": s.boolean, "density": lambda item, at: _density(s, item, at),
    })
    if record.get("kind") == "natural" or record.get("occupationDefinition") in ("natural", "block-natural", "density-diagonal"):
        if "density" not in record:
            s.error(path + ("density",), "missing-field", "This set requires a density.")
    spin = record.get("spin")
    columns = None if nbf is None else nbf * (2 if spin in ("spinor", "general") else 1)
    coefficients = record.get("coefficients", _MISSING)
    shape = coefficients.get("shape") if isinstance(coefficients, dict) else None
    row_count = len(coefficients) if isinstance(coefficients, list) else None
    if isinstance(shape, list) and len(shape) == 2:
        rows = shape[0]
        if type(rows) in (int, float) and rows > 0 and (type(rows) is int or rows.is_integer()):
            row_count = int(rows)
    if coefficients is not _MISSING:
        s.matrix(coefficients, path + ("coefficients",), columns=columns, nonempty=True)
    if spin == "spinor":
        if "coefficientsImag" not in record:
            s.error(path + ("coefficientsImag",), "missing-field", "Spinors require imaginary coefficients.")
        else:
            s.matrix(record["coefficientsImag"], path + ("coefficientsImag",), rows=row_count, columns=columns)
    elif "coefficientsImag" in record:
        s.error(path + ("coefficientsImag",), "invalid-value", "Only spinors carry imaginary coefficients.")
    for key, definition in (("energies", "energyDefinition"), ("occupations", "occupationDefinition")):
        at = path + (key,)
        if record.get(definition) == "unavailable":
            if key in record:
                s.error(at, "invalid-value", "Omit the unavailable column.")
        elif key not in record:
            s.error(at, "missing-field", "Required orbital column is missing.")
        else:
            visit = s.number
            if key == "occupations":
                capacity = 2 if spin == "restricted" else 1

                def visit(item, at, cap=capacity):
                    if s.number(item, at, low=-1e-6, high=cap + 1e-6) and record.get(definition) == "determinant":
                        if item not in range(cap + 1):
                            s.error(at, "invalid-value", "Determinant occupations are exact integers.")

            s.array(record[key], at, visit, length=row_count)
    if "symmetries" in record:
        s.array(record["symmetries"], path + ("symmetries",), s.string, length=row_count)


def _space(s, value, path):
    record = s.record(value, path, ("id", "set", "type", "subspaces"), ("omitted", "optimization", "selection", "label"))
    if record is None:
        return
    s.fields(record, path, {
        "id": s.string, "set": s.string, "label": s.string,
        "type": lambda item, at: s.enum(item, at, ("CAS", "RAS", "GAS", "other")),
    })

    def subspace(item, at):
        entry = s.record(item, at, ("id", "role", "orbitals"))
        if entry is not None:
            s.fields(entry, at, {
                "id": s.string, "role": lambda role, key: s.enum(role, key, _ROLES), "orbitals": s.integer_rows,
            })

    if "subspaces" in record:
        s.array(record["subspaces"], path + ("subspaces",), subspace)
    if "omitted" in record:
        at = path + ("omitted",)
        omitted = s.record(record["omitted"], at, optional=_ROLES)
        if omitted is not None:
            s.fields(omitted, at, {key: lambda item, where: s.integer(item, where, low=0) for key in _ROLES})
    if "optimization" in record:
        at = path + ("optimization",)
        optimization = s.record(record["optimization"], at, optional=("frozenRows", "interActiveRotations"))
        if optimization is not None:
            s.fields(optimization, at, {"frozenRows": s.integer_rows, "interActiveRotations": s.boolean})
    if "selection" in record:
        at = path + ("selection",)
        selection = s.record(record["selection"], at, ("method",), ("parameters",))
        if selection is not None:
            s.fields(selection, at, {"method": s.string, "parameters": s.free_object})


def _embedding(s, value, path):
    required = ("id", "method", "set", "fragments")
    record = s.record(value, path, required, ("orbitalFragments", "fragmentPopulations", "populationKind", "parameters"))
    if record is None:
        return

    def fragment(item, at):
        entry = s.record(item, at, ("id", "atoms", "role"), ("label",))
        if entry is not None:
            s.fields(entry, at, {
                "id": s.string, "atoms": s.integer_rows, "label": s.string,
                "role": lambda role, key: s.enum(role, key, ("embedded", "environment", "other")),
            })

    s.fields(record, path, {
        "id": s.string, "method": s.string, "set": s.string, "populationKind": s.string, "parameters": s.free_object,
        "fragments": lambda item, at: s.array(item, at, fragment),
        "orbitalFragments": lambda item, at: s.array(item, at, lambda name, key: name is None or s.string(name, key)),
        "fragmentPopulations": lambda rows, at: s.array(rows, at, lambda row, key: s.array(row, key, s.number)),
    })
    if "fragmentPopulations" in record and "populationKind" not in record:
        s.error(path + ("populationKind",), "missing-field", "Fragment populations require a population kind.")


def _spectrum(s, value, path):
    record = s.record(value, path, ("id", "density", "space", "occupations"), ("stage", "label"))
    if record is not None:
        s.fields(record, path, {
            **{key: s.string for key in ("id", "space", "stage", "label")},
            "density": lambda item, at: _density(s, item, at),
            "occupations": lambda item, at: s.array(item, at, s.number),
        })


def _orbitals(s, value, path, nbf):
    record = s.record(value, path, ("sets",), ("spaces", "embeddings", "spectra"))
    if record is None:
        return
    for key, visit in (
        ("sets", lambda item, at: _set(s, item, at, nbf)),
        ("spaces", lambda item, at: _space(s, item, at)),
        ("embeddings", lambda item, at: _embedding(s, item, at)),
        ("spectra", lambda item, at: _spectrum(s, item, at)),
    ):
        at = path + (key,)
        if key in record and at not in s.report.skipped:
            s.array(record[key], at, visit, nonempty=key == "sets")


def _energy(s, value, path):
    record = s.record(value, path, ("id", "stage", "kind", "value"), ("components", "label"))
    if record is None:
        return
    s.fields(record, path, {
        "id": s.string, "stage": s.string, "value": s.number, "label": s.string,
        "kind": lambda item, at: s.enum(item, at, ("total", "correction"), "invalid-energy-record"),
        "components": lambda item, at: s.array(item, at, s.string),
    })
    if record.get("kind") == "correction" and "components" in record:
        s.error(path + ("components",), "invalid-energy-record", "Only total energies can name components.")


def _sector(s, value, path):
    optional = ("multiplicity", "twiceMs", "symmetry", "pointGroup", "limits", "stage", "label")
    record = s.record(value, path, ("id", "space", "electrons"), optional)
    if record is None:
        return
    s.fields(record, path, {
        **{key: s.string for key in ("id", "symmetry", "pointGroup", "stage", "label")},
        "multiplicity": lambda item, at: s.integer(item, at, low=1), "twiceMs": s.integer,
        "electrons": lambda item, at: s.integer(item, at, low=0),
    })
    if "space" in record:
        at = path + ("space",)
        space = record["space"]
        if isinstance(space, dict):
            s.record(space, at, ("alpha", "beta"))
            s.fields(space, at, {"alpha": s.string, "beta": s.string})
            if "twiceMs" not in record:
                s.error(path + ("twiceMs",), "missing-field", "An unrestricted sector requires twiceMs.")
        else:
            s.string(space, at)

    def limit(item, at):
        keys = ("minElectrons", "maxElectrons", "cumulativeMinElectrons", "cumulativeMaxElectrons")
        entry = s.record(item, at, ("subspace",), keys)
        if entry is not None:
            s.fields(entry, at, {"subspace": s.string, **{key: s.integer for key in keys}})

    if "limits" in record:
        s.array(record["limits"], path + ("limits",), limit)


def _configurations(s, value, path):
    required = ("set", "rows", "basis", "entries", "representedWeight", "truncation")
    record = s.record(value, path, required, ("totalCount",))
    if record is None:
        return

    def configuration(item, at):
        entry = s.record(item, at, ("occupation", "weight"), ("coefficient", "coefficientImag"))
        if entry is not None:
            s.fields(entry, at, {
                "occupation": s.string, "weight": lambda n, key: s.number(n, key, low=-1e-8, high=1 + 1e-8),
                "coefficient": s.number, "coefficientImag": s.number,
            })

    s.fields(record, path, {
        "set": s.string, "rows": s.integer_rows, "basis": lambda item, at: s.enum(item, at, ("determinant",)),
        "entries": lambda item, at: s.array(item, at, configuration), "representedWeight": s.number,
        "truncation": s.string, "totalCount": s.integer,
    })


def _state(s, value, path, count):
    optional = (
        "energies", "displayEnergy", "sector", "root", "multiplicity", "twiceMs", "symmetry",
        "spinSquared", "gradient", "gradientOf", "gradientMethod", "dipole", "dipoleStage", "dipolePictureChange",
        "configurations",
    )
    record = s.record(value, path, ("index", "label", "energy"), optional)
    if record is None:
        return
    s.fields(record, path, {
        **{key: s.string for key in ("label", "displayEnergy", "sector", "symmetry", "gradientOf", "dipoleStage")},
        "index": lambda item, at: s.integer(item, at, low=0), "root": lambda item, at: s.integer(item, at, low=0),
        "multiplicity": lambda item, at: s.integer(item, at, low=1), "twiceMs": s.integer, "energy": s.number,
        "energies": lambda item, at: s.array(item, at, lambda energy, key: _energy(s, energy, key)),
        "spinSquared": lambda item, at: s.number(item, at, low=-1e-8),
        "gradient": lambda item, at: s.coordinates(item, at, count),
        "dipole": s.vector, "dipolePictureChange": s.boolean,
    })
    if "sector" in record and "root" not in record:
        s.error(path + ("root",), "missing-field", "A state with a sector requires a root ordinal.")
    if "gradientMethod" in record:
        at = path + ("gradientMethod",)
        method = s.record(record["gradientMethod"], at, ("kind",), ("step", "stencilPoints"))
        if method is not None:
            s.fields(method, at, {
                "kind": lambda item, key: s.enum(item, key, ("analytic", "finite-difference")),
                "step": lambda item, key: s.number(item, key, positive=True),
                "stencilPoints": lambda item, key: s.integer(item, key, low=1),
            })
    if "configurations" in record and path + ("configurations",) not in s.report.skipped:
        _configurations(s, record["configurations"], path + ("configurations",))


def _ensemble(s, value, path):
    record = s.record(value, path, ("id", "members"), ("complete", "stage", "energies", "displayEnergy", "label"))
    if record is None:
        return

    def member(item, at):
        entry = s.record(item, at, ("state", "weight"))
        if entry is not None:
            s.fields(entry, at, {"state": lambda n, key: s.integer(n, key, low=0), "weight": s.number})

    s.fields(record, path, {
        **{key: s.string for key in ("id", "stage", "displayEnergy", "label")},
        "complete": s.boolean, "members": lambda item, at: s.array(item, at, member),
        "energies": lambda item, at: s.array(item, at, lambda energy, key: _energy(s, energy, key)),
    })


def _transition(s, value, path):
    required = ("from", "to", "dipole", "oscillatorStrength")
    optional = ("dipoleImag", "gap", "gauge", "stage", "pictureChange")
    record = s.record(value, path, required, optional)
    if record is None:
        return
    s.fields(record, path, {
        "from": lambda item, at: s.integer(item, at, low=0), "to": lambda item, at: s.integer(item, at, low=0),
        "dipole": s.vector, "dipoleImag": s.vector,
        "oscillatorStrength": lambda item, at: s.number(item, at, low=0),
        "gauge": lambda item, at: s.enum(item, at, ("length", "velocity", "mixed")),
        "stage": s.string, "pictureChange": s.boolean,
    })
    if "gap" in record:
        at = path + ("gap",)
        gap = record["gap"]
        if isinstance(gap, dict) and "value" in gap:
            s.record(gap, at, ("value",), ("stage", "label"))
            s.fields(gap, at, {"value": lambda item, key: s.number(item, key, low=0), "stage": s.string, "label": s.string})
        else:
            refs = s.record(gap, at, ("from", "to"))
            if refs is not None:
                s.fields(refs, at, {"from": s.string, "to": s.string})


def _vibrations(s, value, path, count):
    required = ("method", "frequencies", "modes")
    optional = ("state", "energy", "reducedMasses", "irIntensities", "rigidMotionsProjected", "constants", "hessian")
    record = s.record(value, path, required, optional)
    if record is None:
        return
    frequencies = record.get("frequencies")
    modes = len(frequencies) if isinstance(frequencies, list) else None
    dimensions = None if count is None else 3 * count

    def displacements(item, at):
        if isinstance(item, dict):
            matrix = s.buffer(item, at, (modes, dimensions))
            if matrix is not None:
                s.decoded[at] = [[row[i:i + 3] for i in range(0, len(row), 3)] for row in matrix]
        else:
            s.array(item, at, lambda row, key: s.coordinates(row, key, count), length=modes)

    def hessian(item, at):
        before = len(s.report.diagnostics)
        matrix = s.matrix(item, at, dimensions, dimensions)
        if matrix is None or any(diag.severity == "error" for diag in s.report.diagnostics[before:]):
            return
        if not matrix or any(len(row) != len(matrix) for row in matrix):
            return
        tolerance = 1e-12 * max(1, max(abs(n) for row in matrix for n in row))
        difference = max(abs(number - matrix[j][i]) for i, row in enumerate(matrix) for j, number in enumerate(row))
        if difference > tolerance:
            s.error(at, "invalid-value", f"Hessian asymmetry {difference:.17g} exceeds {tolerance:.17g}.")

    s.fields(record, path, {
        "method": s.string, "state": lambda item, at: s.integer(item, at, low=0), "energy": s.string,
        "rigidMotionsProjected": s.boolean, "constants": s.string, "hessian": hessian,
        "frequencies": lambda item, at: s.array(item, at, s.number), "modes": displacements,
        "reducedMasses": lambda item, at: s.array(item, at, s.number, length=modes),
        "irIntensities": lambda item, at: s.array(item, at, s.number, length=modes),
    })


def _certificate(s, value, path, count, nbf):
    record = s.record(value, path, optional=(
        "nuclearRepulsion", "nuclearRepulsionInteraction", "electronCounts", "probes", "aoOverlap", "gradientProbe",
    ))
    if record is None:
        return

    def counts(item, at):
        if s.free_object(item, at):
            for key, number in item.items():
                s.number(number, at + (key,))

    def overlap(item, at):
        entry = s.record(item, at, ("lower",))
        if entry is not None and "lower" in entry:
            length = nbf * (nbf + 1) // 2 if nbf is not None else None
            lower = entry["lower"]
            if isinstance(lower, dict):
                s.buffer(lower, at + ("lower",), (length,))
            else:
                s.array(lower, at + ("lower",), s.number, length=length)

    def gradient_probe(item, at):
        entry = s.record(item, at, ("state", "direction", "step", "energies"))
        if entry is None:
            return

        def direction(numbers, key):
            before = len(s.report.diagnostics)
            row = s.array(numbers, key, s.number, length=None if count is None else 3 * count)
            if row is not None and len(s.report.diagnostics) == before:
                if abs(math.hypot(*row) - 1) > 1e-9:
                    s.error(key, "invalid-value", "The probe direction must have unit norm.")

        s.fields(entry, at, {
            "state": lambda number, key: s.integer(number, key, low=0), "direction": direction,
            "step": lambda number, key: s.number(number, key, positive=True),
            "energies": lambda numbers, key: s.array(numbers, key, s.number, length=2),
        })

    def probes(item, at):
        entry = s.record(item, at, ("points", "orbitals", "values"))
        if entry is None:
            return

        def orbital(ref, key):
            fields = s.record(ref, key, ("set", "index"))
            if fields is not None:
                s.fields(fields, key, {"set": s.string, "index": lambda n, p: s.integer(n, p, low=0)})

        # The exact shape of each point value depends on the referenced set.
        points = entry.get("points")
        targets = entry.get("orbitals")
        s.fields(entry, at, {
            "points": lambda rows, key: s.coordinates(rows, key, None),
            "orbitals": lambda entries, key: s.array(entries, key, orbital),
            "values": lambda rows, key: s.array(
                rows, key, lambda row, p: s.array(
                    row, p, lambda number, k: s.array(number, k, s.number) if isinstance(number, list) else s.number(number, k),
                    length=len(points) if isinstance(points, list) else None,
                ), length=len(targets) if isinstance(targets, list) else None,
            ),
        })

    s.fields(record, path, {
        "nuclearRepulsion": s.number,
        "nuclearRepulsionInteraction": lambda item, at: s.enum(item, at, ("point", "gaussian")),
        "electronCounts": counts, "probes": probes, "aoOverlap": overlap, "gradientProbe": gradient_probe,
    })


def _properties(s, value, path):
    record = s.record(value, path, optional=("dipoleOrigin", "definitions", "entries"))
    if record is None:
        return
    if "dipoleOrigin" in record:
        s.vector(record["dipoleOrigin"], path + ("dipoleOrigin",))

    def definition(item, at):
        entry = s.record(item, at, ("owner", "shape", "unit", "convention"), ("originDependent", "pictureChange"))
        if entry is None:
            return

        def dimension(size, key):
            if size not in ("N", "K"):
                s.integer(size, key, low=1)

        s.fields(entry, at, {
            "owner": lambda item, key: s.enum(item, key, ("atom", "orbital", "orbital-pair", "state")),
            "shape": lambda item, key: s.array(item, key, dimension), "unit": s.string,
            "convention": s.string, "originDependent": s.boolean,
            "pictureChange": lambda item, key: s.enum(item, key, ("applies", "not applicable")),
        })

    def property_entry(item, at):
        optional = ("state", "ensemble", "stage", "set", "rows", "space", "origin", "pictureChange", "measure", "label")
        entry = s.record(item, at, ("property", "values"), optional)
        if entry is None:
            return
        s.fields(entry, at, {
            **{key: s.string for key in ("property", "ensemble", "stage", "set", "space", "measure", "label")},
            "state": lambda n, key: s.integer(n, key, low=0), "rows": s.integer_rows,
            "origin": s.vector, "pictureChange": s.boolean,
        })
        if "state" in entry and "ensemble" in entry:
            s.error(at, "invalid-property", "Use one state or ensemble.")

    for key, visit in (("definitions", definition), ("entries", property_entry)):
        at = path + (key,)
        if key not in record or at in s.report.skipped:
            continue
        field = record[key]
        if key == "entries":
            s.array(field, at, visit)
        elif s.free_object(field, at):
            for name, item in field.items():
                if not isinstance(name, str) or not name.startswith("x-"):
                    s.error(at + (name,), "invalid-property", "Custom property names start with x-.")
                visit(item, at + (name,))


def validate_shape(document, report):
    """Read v2 shapes. Relationships use the same paths and decoded buffers."""
    s = Shape(report)
    required = ("schema", "version", "title", "source", "units", "structure")
    optional = (
        "requires", "blockRevisions", "basis", "stages", "orbitals", "properties", "sectors", "states",
        "stateAveraging", "transitions", "vibrations", "checks",
    )
    record = s.record(document, (), required, optional)
    if record is None:
        report.fatal = True
        return s
    if "schema" in record and record["schema"] != "vibemol.results":
        s.error(("schema",), "invalid-schema", "Expected vibemol.results.")
    if "version" in record and (type(record["version"]) not in (int, float) or record["version"] != 2):
        s.error(("version",), "unsupported-version", "Expected results format version 2.")
    if "title" in record and s.string(record["title"], ("title",)) and not record["title"].strip():
        s.error(("title",), "invalid-value", "Title must not be blank.")
    if "source" in record:
        _source(s, record["source"], ("source",))
    if "units" in record:
        units = s.record(record["units"], ("units",), _UNITS)
        if units is not None:
            for key, expected in _UNITS.items():
                if key in units and units[key] != expected:
                    s.error(("units", key), "invalid-units", f"Expected {expected!r}.")
    count = _structure(s, record["structure"], ("structure",)) if "structure" in record else None
    s.fields(record, (), {"requires": lambda items, path: s.array(items, path, s.string)})
    if "blockRevisions" in record and s.free_object(record["blockRevisions"], ("blockRevisions",)):
        for name, revision in record["blockRevisions"].items():
            path = ("blockRevisions", name)
            if name not in BLOCKS:
                report.emit("unknown-key", path, "Unrecognized analysis block.", severity="warning")
            else:
                s.integer(revision, path, low=1)
    if any(
        diag.severity == "error" and diag.code != "missing-required-feature"
        and (not diag.path or diag.path[0] in required)
        for diag in report.diagnostics
    ):
        report.fatal = True
    if report.fatal:
        return s
    nbf = _basis(s, record["basis"], ("basis",), count) if "basis" in record else None
    if "orbitals" in record and "basis" not in record:
        s.error(("basis",), "missing-field", "Orbitals require a basis.")
    for key, visit in (
        ("stages", lambda item, at: _stage(s, item, at)), ("sectors", lambda item, at: _sector(s, item, at)),
        ("states", lambda item, at: _state(s, item, at, count)), ("stateAveraging", lambda item, at: _ensemble(s, item, at)),
        ("transitions", lambda item, at: _transition(s, item, at)),
    ):
        if key in record:
            s.array(record[key], (key,), visit)
    s.fields(record, (), {
        "orbitals": lambda item, path: _orbitals(s, item, path, nbf),
        "properties": lambda item, path: _properties(s, item, path),
        "vibrations": lambda item, path: _vibrations(s, item, path, count),
        "checks": lambda item, path: _certificate(s, item, path, count, nbf),
    })
    return s


def validate_legacy_shape(document, report):
    """Use the shipped v1 shapes, with the browser's transition and title rules."""
    from copy import deepcopy
    from . import _v1

    shape = Shape(report)
    # v1 helpers are fail-fast. Run the independently owned blocks even when
    # another block has an error, and report the failures at their old paths.
    def visit(operation, *arguments):
        warnings = []
        try:
            return operation(*arguments, warnings)
        except _v1.ResultsError as error:
            path = _legacy_path(error.path)
            report.emit(error.code, path, error.message)
            return None
        finally:
            for item in warnings:
                report.emit(item["code"], _legacy_path(item["path"]), "Unrecognized field.", severity="warning")

    root = ("schema", "version", "title", "source", "units", "structure")
    blocks = ("basis", "orbitals", "states", "transitions", "vibrations")
    shape.record(document, (), root, blocks)
    if "schema" in document and document["schema"] != "vibemol.results":
        shape.error(("schema",), "invalid-schema", "Expected vibemol.results.")
    if "title" in document and shape.string(document["title"], ("title",)):
        # ECMAScript WhiteSpace and LineTerminator characters.
        javascript_space = "\u0009\u000a\u000b\u000c\u000d\u0020\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
        if not document["title"].strip(javascript_space):
            shape.error(("title",), "invalid-value", "Title must not be blank.")
    source_keys = ("program", "programVersion", "method", "producer", "created")
    if "source" in document:
        source = shape.record(document["source"], ("source",), source_keys)
        if source is not None:
            shape.fields(source, ("source",), {key: shape.string for key in source_keys})
    if "units" in document:
        visit(_v1._exact_fields, document["units"], "$.units", _UNITS, "invalid-units")
    count = visit(_v1._validate_structure, document["structure"]) if "structure" in document else None
    report.fatal = count is None or any(item.severity == "error" and item.path[:1] in {(key,) for key in root} for item in report.diagnostics)
    if report.fatal:
        return shape, document
    nbf = visit(_v1._validate_basis, document["basis"], count) if "basis" in document else None
    if "orbitals" in document and (nbf is not None or "basis" not in document):
        visit(_v1._validate_orbitals, document["orbitals"], nbf)
    states = document.get("states")
    indices = None
    if "states" in document:
        visit(_v1._validate_states, states, count)
        if isinstance(states, list):
            indices = {
                item["index"] for item in states if isinstance(item, dict)
                and type(item.get("index")) in (int, float)
                and 0 <= item["index"] <= _v1._MAX_INTEGER and item["index"] == int(item["index"])
            }
    if "transitions" in document:
        _legacy_transitions(shape, document["transitions"], indices)
    if "vibrations" in document:
        # Mode norms are v2 invariant receipts and retain their v1 severity.
        vibrations = document["vibrations"]
        fields = shape.record(
            vibrations, ("vibrations",), ("method", "frequencies", "modes"),
            ("state", "reducedMasses", "irIntensities"),
        )
        if fields is not None:
            frequencies = fields.get("frequencies")
            size = len(frequencies) if isinstance(frequencies, list) else None
            shape.fields(fields, ("vibrations",), {
                "method": shape.string,
                "state": lambda index, at: _legacy_reference(shape, index, at, indices, optional=indices is None and "states" not in document),
                "frequencies": lambda values, at: shape.array(values, at, shape.number, nonempty=True),
                "modes": lambda values, at: shape.array(
                    values, at, lambda mode, key: shape.coordinates(mode, key, count), length=size,
                ),
                "reducedMasses": lambda values, at: shape.array(values, at, shape.number, length=size),
                "irIntensities": lambda values, at: shape.array(values, at, shape.number, length=size),
            })
    normalized = deepcopy(document)
    orbitals = normalized.get("orbitals")
    if isinstance(orbitals, dict) and isinstance(orbitals.get("sets"), list):
        sets = [item for item in orbitals["sets"] if isinstance(item, dict)]
        spins = {item["spin"] for item in sets if item.get("spin") in _v1._SPINS}
        for item in sets:
            spin = item.get("spin")
            if spin in _v1._SPINS:
                item.update(id=spin, kind="other", group="v1")
                if {"alpha", "beta"} <= spins and spin in ("alpha", "beta"):
                    item["partner"] = "beta" if spin == "alpha" else "alpha"
    return shape, normalized


def _legacy_path(path):
    import re
    return tuple(int(index) if index else field for field, index in re.findall(r"\.([^.[\]]+)|\[(\d+)\]", path))


def _legacy_reference(shape, index, path, indices, *, optional=False):
    if not shape.integer(index, path, low=0, high=2**53 - 1):
        return False
    return optional or (indices is not None and index in indices) or shape.error(
        path, "invalid-reference", "State index is not defined.",
    )


def _legacy_transitions(shape, value, indices):
    pairs = set()
    required = ("from", "to", "dipole", "oscillatorStrength")

    def transition(item, path):
        record = shape.record(item, path, required)
        if record is None or any(key not in record for key in required):
            return
        has_from = _legacy_reference(shape, record["from"], path + ("from",), indices)
        has_to = _legacy_reference(shape, record["to"], path + ("to",), indices)
        if not (has_from and has_to):
            return
        if record["from"] == record["to"]:
            shape.report.emit("ignored-self-transition", path, "Ignored a transition to the same state.", severity="warning")
            return
        pair = record["from"], record["to"]
        if pair in pairs:
            shape.error(path, "duplicate", "Value already appears in this section.")
            return
        pairs.add(pair)
        shape.vector(record["dipole"], path + ("dipole",))
        shape.number(record["oscillatorStrength"], path + ("oscillatorStrength",))

    shape.array(value, ("transitions",), transition)
