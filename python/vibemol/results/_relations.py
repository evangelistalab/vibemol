"""Resolve v2 identities and relationships without changing the document."""

from collections import defaultdict
from dataclasses import dataclass
from math import isfinite



@dataclass(frozen=True)
class Entry:
    path: tuple
    values: dict

    def field(self, key):
        return self.path + (key,)


@dataclass(frozen=True)
class Reference:
    kind: str
    source: tuple
    field: tuple
    target: tuple | None


_SECTIONS = {
    "stage": (("stages",), "id"),
    "set": (("orbitals", "sets"), "id"),
    "space": (("orbitals", "spaces"), "id"),
    "embedding": (("orbitals", "embeddings"), "id"),
    "spectrum": (("orbitals", "spectra"), "id"),
    "sector": (("sectors",), "id"),
    "state": (("states",), "index"),
    "ensemble": (("stateAveraging",), "id"),
    "transition": (("transitions",), None),
    "property": (("properties", "entries"), None),
}


def valid_id(value):
    # All legal identities here are strings or integers. Shape validation
    # supplies the exact type and range for the particular field.
    return isinstance(value, str) or type(value) is int or (
        type(value) is float and isfinite(value) and value.is_integer()
    )


class Relations:
    def __init__(self, document, shape):
        self.document = document
        self.shape = shape
        self.report = shape.report
        self.errors = {diag.path for diag in self.report.diagnostics if diag.severity == "error"}
        self.entries = {}
        self.indices = {}
        self.references = []
        self.multistage = False
        if self.report.fatal:
            return
        stages = document.get("stages") if isinstance(document, dict) else None
        self.multistage = isinstance(stages, list) and len(stages) > 1
        for name, (path, identity) in _SECTIONS.items():
            self.entries[name] = self.at(path)
            self.indices[name] = self.unique(self.entries[name], identity) if identity else {}

    def read(self, path, default=None):
        value = self.document
        for part in path:
            if isinstance(part, int) and isinstance(value, list) and 0 <= part < len(value):
                value = value[part]
            elif isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return default
        return value

    def at(self, path):
        value = self.read(path)
        if not isinstance(value, list) or path in self.report.skipped:
            return ()
        return tuple(Entry(path + (index,), item) for index, item in enumerate(value) if isinstance(item, dict))

    def error(self, path, code, message):
        self.errors.add(path)
        self.report.emit(code, path, message)

    def valid(self, path, *, subtree=False):
        return self.report.usable(path) and not any(
            path[:len(error)] == error or (subtree and error[:len(path)] == path) for error in self.errors
        )

    def unique(self, entries, identity):
        index = {}
        for entry in entries:
            key = entry.values.get(identity)
            at = entry.field(identity)
            if not valid_id(key):
                continue
            if key in index:
                if at not in self.errors:
                    self.error(at, "duplicate", "The identifier is already in use.")
            else:
                index[key] = entry
        return index

    def matrix(self, entry, field):
        return self.shape.decoded.get(entry.field(field), entry.values.get(field))

    def rows(self, entry):
        coefficients = self.matrix(entry, "coefficients")
        return len(coefficients) if isinstance(coefficients, list) else None

    def link(self, kind, owner, field, table, *, code="invalid-reference"):
        """Record even a broken reference so containment can handle it uniformly."""
        key = self.read(field)
        target = table.get(key) if valid_id(key) else None
        self.references.append(Reference(kind, owner, field, None if target is None else target.path))
        if target is None and self.valid(field, subtree=True):
            self.error(field, code, f"The referenced value {key!r} is not defined.")
        return target

    def energy(self, owner, field, records, *, total=False):
        target = self.link("energy", owner, field, records, code="missing-energy-reference")
        if total and target is not None and self.valid(target.field("kind")) and target.values.get("kind") != "total":
            self.error(field, "invalid-energy-record", "This reference requires a total energy record.")
        return target

    def stage(self, entry, field="stage", *, required=False):
        path = entry.field(field)
        if field in entry.values:
            return self.link("stage", entry.path, path, self.indices["stage"], code="missing-stage-reference")
        if required and self.multistage:
            self.error(path, "missing-stage-reference", "A multistage document must name the producing stage.")
            self.references.append(Reference("stage", entry.path, path, None))
        return None

    def relativistic(self, stage_field):
        stages = self.entries["stage"]
        stage = self.indices["stage"].get(self.read(stage_field)) if isinstance(self.read(stage_field), str) else None
        if stage is None and len(stages) == 1:
            stage = stages[0]
        if stage is not None:
            model = stage.values.get("hamiltonian")
            return isinstance(model, dict) and model.get("relativistic") not in (None, "none")
        if not stages:
            return any(item.values.get("relativistic") not in (None, "none") for item in self.entries["set"])
        return False

    def density(self, item, owner, kind):
        at = item.field("density")
        values = item.values.get("density")
        if not isinstance(values, dict):
            self.references.append(Reference(kind, owner, at, None))
            return
        if "state" in values:
            self.link(kind, owner, at + ("state",), self.indices["state"])
        elif "ensemble" in values:
            self.link(kind, owner, at + ("ensemble",), self.indices["ensemble"])


def _cycle_members(edges):
    """Find every node in the directed cycles of a reference graph."""
    reverse = defaultdict(list)
    for source, targets in edges.items():
        for target in targets:
            reverse[target].append(source)
    seen, finished = set(), []
    for key in edges.keys() | reverse.keys():
        if key in seen:
            continue
        stack = [(key, False)]
        while stack:
            node, visited = stack.pop()
            if visited:
                finished.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((target, False) for target in edges.get(node, ()))
    seen, cyclic = set(), set()
    for key in reversed(finished):
        if key in seen:
            continue
        group = set()
        stack = [key]
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                group.add(node)
                stack.extend(reverse.get(node, ()))
        if len(group) > 1 or key in edges.get(key, ()):
            cyclic.update(group)
    return cyclic


def _stages(r):
    edges = {}
    for stage in r.entries["stage"]:
        if "parent" in stage.values:
            parent = r.link("stage", stage.path, stage.field("parent"), r.indices["stage"], code="missing-stage-reference")
            if parent is not None:
                edges[stage.path] = (parent.path,)
    for path in sorted(_cycle_members(edges), key=r.report.order.key):
        r.error(path + ("parent",), "invalid-stage", "Stage parent references form a cycle.")


def _orbital_sets(r):
    for item in r.entries["set"]:
        r.stage(item, required=True)
        if "density" in item.values:
            r.density(item, item.path, "set-density")
        if "partner" not in item.values:
            continue
        target = r.link("partner", item.path, item.field("partner"), r.indices["set"], code="invalid-partner")
        if target is not None:
            spin = item.values.get("spin")
            opposite = "beta" if spin == "alpha" else "alpha"
            if spin not in ("alpha", "beta") or target.values.get("spin") != opposite                     or target.values.get("partner") != item.values.get("id")                     or (None not in (r.rows(item), r.rows(target)) and r.rows(item) != r.rows(target)):
                r.error(item.field("partner"), "invalid-partner", "Partner sets must be reciprocal, opposite-spin and have equal row counts.")


def _checked_rows(r, path, max_rows, *, ascending=False, distinct=False, code="invalid-reference"):
    values = r.read(path)
    if not isinstance(values, list) or not r.valid(path, subtree=True):
        return None
    if (max_rows is not None and any(row >= max_rows for row in values)) or             (ascending and any(left >= right for left, right in zip(values, values[1:]))):
        r.error(path, code, "Rows must reference existing orbitals" + (" in ascending order." if ascending else "."))
        return None
    if distinct and len(set(values)) != len(values):
        r.error(path, code, "Rows must be distinct.")
        return None
    return values


def _spaces(r):
    for item in r.entries["space"]:
        subspaces = r.at(item.field("subspaces"))
        r.unique(subspaces, "id")
        target = r.link("space-set", item.path, item.field("set"), r.indices["set"])
        if target is None:
            continue
        count = r.rows(target)
        covered = set()
        complete = True
        for subspace in subspaces:
            at = subspace.field("orbitals")
            rows = _checked_rows(r, at, count, ascending=True, code="invalid-space-partition")
            if rows is None:
                complete = False
            elif covered.intersection(rows):
                r.error(at, "invalid-space-partition", "Subspaces cannot share a row.")
                complete = False
            else:
                covered.update(rows)
        if complete and count is not None and len(covered) != count and r.valid(item.field("subspaces"), subtree=True):
            r.error(item.field("subspaces"), "invalid-space-partition", "Subspaces must cover every orbital row.")
        if "omitted" in item.values and target.values.get("partial") is not True:
            r.error(item.field("omitted"), "invalid-space-partition", "Only a partial set can omit rows.")
        at = item.path + ("optimization", "frozenRows")
        if r.read(at) is not None:
            _checked_rows(r, at, count, ascending=True, code="invalid-space-partition")


def _sectors(r):
    for item in r.entries["sector"]:
        r.stage(item, required=True)
        space = item.values.get("space")
        paired = isinstance(space, dict)
        channels = ("alpha", "beta") if paired else (None,)
        spaces = [
            r.link("sector-space", item.path, item.field("space") + (() if name is None else (name,)), r.indices["space"])
            for name in channels
        ]
        if None in spaces:
            continue
        active = [
            [row for row in r.at(target.field("subspaces")) if row.values.get("role") == "active"]
            for target in spaces
        ]
        if paired:
            left, right = [r.read(target.field("set")) for target in spaces]
            alpha = r.indices["set"].get(left) if valid_id(left) else None
            beta = r.indices["set"].get(right) if valid_id(right) else None
            a, b = active
            if alpha is not None and beta is not None and (
                alpha.values.get("spin") != "alpha" or beta.values.get("spin") != "beta"
                or alpha.values.get("partner") != right or beta.values.get("partner") != left
                or [row.values.get("id") for row in a] != [row.values.get("id") for row in b]
            ):
                r.error(item.field("space"), "invalid-sector", "Paired spaces must use partnered sets and matching active subspaces.")
        subspaces = r.unique(r.at(spaces[0].field("subspaces")), "id")
        seen = set()
        for limit in r.at(item.field("limits")):
            at = limit.field("subspace")
            target = r.link("limit-subspace", limit.path, at, subspaces)
            if target is not None:
                if r.valid(target.field("role")) and target.values.get("role") != "active":
                    r.error(at, "invalid-sector", "Limits must name an active subspace.")
                if target.path in seen:
                    r.error(at, "duplicate", "The subspace already has a limit.")
                seen.add(target.path)


def _records(r, item):
    entries = r.at(item.field("energies"))
    index = r.unique(entries, "id")
    edges = defaultdict(list)
    for record in entries:
        r.stage(record)
        members = record.values.get("components")
        if not isinstance(members, list):
            continue
        for number, key in enumerate(members):
            at = record.field("components") + (number,)
            target = r.link("component", record.path, at, index, code="missing-energy-reference")
            if target is not None:
                if target.path == record.path or target.path in edges[record.path]:
                    r.error(at, "invalid-energy-record", "Components must be distinct other records.")
                else:
                    edges[record.path].append(target.path)
    for path in sorted(_cycle_members(edges), key=r.report.order.key):
        r.error(path + ("components",), "invalid-energy-record", "The components form a cycle.")
    if "displayEnergy" in item.values:
        r.energy(item.path, item.field("displayEnergy"), index, total=True)
    return index


def _states_ensembles(r):
    state_records, roots = {}, set()
    for item in r.entries["state"]:
        if "sector" in item.values:
            at = item.field("sector")
            sector = r.link("state-sector", item.path, at, r.indices["sector"])
            if sector is not None:
                for key in ("multiplicity", "twiceMs", "symmetry"):
                    if key in item.values and item.values[key] != sector.values.get(key):
                        r.error(item.field(key), "invalid-sector", f"{key} must agree with the sector.")
                root = item.values.get("root")
                if valid_id(root) and r.valid(item.field("root")):
                    pair = (sector.path, root)
                    if pair in roots:
                        r.error(item.field("root"), "duplicate", "The sector already has this root.")
                    roots.add(pair)
        if r.multistage and "energies" not in item.values:
            r.error(item.field("energies"), "missing-stage-reference", "A multistage state requires staged energy records.")
        if "energies" in item.values and "displayEnergy" not in item.values:
            r.error(item.field("displayEnergy"), "missing-energy-reference", "Select the display energy record.")
        index = _records(r, item)
        state_records[item.path] = index
        if "gradientOf" in item.values:
            r.energy(item.path, item.field("gradientOf"), index)
        elif "gradient" in item.values and "energies" in item.values:
            r.error(item.field("gradientOf"), "missing-energy-reference", "Name the differentiated energy record.")
        r.stage(item, "dipoleStage", required="dipole" in item.values)
        if "dipole" in item.values and "dipolePictureChange" not in item.values and r.relativistic(item.field("dipoleStage")):
            r.error(item.field("dipolePictureChange"), "missing-field", "A relativistic dipole requires a picture-change flag.")
    for item in r.entries["ensemble"]:
        r.stage(item, required=True)
        _records(r, item)
        seen = set()
        for member in r.at(item.field("members")):
            state = r.link("ensemble-member", item.path, member.field("state"), r.indices["state"])
            if state is not None:
                if state.path in seen:
                    r.error(member.field("state"), "duplicate", "The ensemble already contains this state.")
                seen.add(state.path)
    return state_records


def _transitions(r, records):
    pairs = set()
    for item in r.entries["transition"]:
        r.stage(item, required=True)
        left, right = [
            r.link("transition-state", item.path, item.field(key), r.indices["state"]) for key in ("from", "to")
        ]
        if left is None or right is None:
            continue
        if left.path == right.path:
            r.error(item.path, "self-transition", "The transition must connect two distinct states.")
        else:
            pair = frozenset((left.path, right.path))
            if pair in pairs:
                r.error(item.path, "duplicate", "The document already has a transition for this pair.")
            pairs.add(pair)
        if "pictureChange" not in item.values and r.relativistic(item.field("stage")):
            r.error(item.field("pictureChange"), "missing-field", "A relativistic transition requires a picture-change flag.")
        gap = item.values.get("gap")
        if isinstance(gap, dict) and "value" in gap:
            r.stage(Entry(item.field("gap"), gap), required=True)
        elif isinstance(gap, dict):
            r.energy(item.path, item.field("gap") + ("from",), records[left.path], total=True)
            r.energy(item.path, item.field("gap") + ("to",), records[right.path], total=True)
        elif "gap" not in item.values and ("energies" in left.values or "energies" in right.values):
            r.error(item.field("gap"), "missing-energy-reference", "A transition between states with records requires an energy gap.")


def _embedding_spectrum(r, count):
    for item in r.entries["embedding"]:
        target = r.link("embedding-set", item.path, item.field("set"), r.indices["set"])
        fragments = r.at(item.field("fragments"))
        names = r.unique(fragments, "id")
        atoms = set()
        for fragment in fragments:
            at = fragment.field("atoms")
            rows = _checked_rows(r, at, count, code="invalid-embedding")
            if rows is not None:
                if atoms.intersection(rows) or len(set(rows)) != len(rows):
                    r.error(at, "invalid-embedding", "Fragments must not share centers.")
                atoms.update(rows)
        rows = None if target is None else r.rows(target)
        populations = item.values.get("fragmentPopulations")
        if isinstance(populations, list):
            if rows is not None and len(populations) != rows:
                r.error(item.field("fragmentPopulations"), "invalid-embedding", "Expected one population row per orbital.")
            for i, row in enumerate(populations):
                if isinstance(row, list) and len(row) != len(fragments):
                    r.error(item.field("fragmentPopulations") + (i,), "invalid-embedding", "Expected one population per fragment.")
        references = item.values.get("orbitalFragments")
        if isinstance(references, list):
            if rows is not None and len(references) != rows:
                r.error(item.field("orbitalFragments"), "invalid-embedding", "Expected one fragment assignment per orbital.")
            for i, name in enumerate(references):
                if isinstance(name, str) and name not in names:
                    r.error(item.field("orbitalFragments") + (i,), "invalid-embedding", "The fragment is not defined.")
    for item in r.entries["spectrum"]:
        r.stage(item, required=True)
        space = r.link("spectrum-space", item.path, item.field("space"), r.indices["space"])
        r.density(item, item.path, "spectrum-density")
        if space is not None and r.valid(space.field("subspaces"), subtree=True):
            active = [
                row.values["orbitals"] for row in r.at(space.field("subspaces"))
                if row.values.get("role") == "active"
            ]
            occupations = item.values.get("occupations")
            if isinstance(occupations, list) and len(occupations) != sum(map(len, active)):
                r.error(item.field("occupations"), "invalid-spectrum", "Expected one occupation per active orbital.")


def _configurations(r):
    for state in r.entries["state"]:
        at = state.field("configurations")
        values = state.values.get("configurations")
        if not isinstance(values, dict) or at in r.report.skipped:
            continue
        item = Entry(at, values)
        target = r.link("configurations-set", at, item.field("set"), r.indices["set"])
        if target is None or not r.report.usable(target.path):
            continue
        rows = _checked_rows(r, item.field("rows"), r.rows(target), distinct=True, code="invalid-configurations")
        spin = target.values.get("spin")
        paired_alpha = (
            spin == "alpha" and isinstance(target.values.get("partner"), str) and r.valid(target.field("partner"))
        )
        if spin == "restricted" or paired_alpha:
            alphabet = "2ab0"
        elif spin in ("spinor", "general"):
            alphabet = "10"
        else:
            r.error(
                item.field("set"), "invalid-configurations",
                "Configurations require a restricted set, partnered alpha set, spinor set, or general set.",
            )
            continue
        previous = None
        for entry in r.at(item.field("entries")):
            value = entry.values.get("occupation")
            if isinstance(value, str) and rows is not None and (len(value) != len(rows) or set(value) - set(alphabet)):
                r.error(entry.field("occupation"), "invalid-configurations", "Occupation characters must match the set and rows.")
            weight = entry.values.get("weight")
            if r.valid(entry.field("weight")) and type(weight) in (int, float):
                if previous is not None and weight > previous:
                    r.error(entry.field("weight"), "invalid-configurations", "Configuration weights must descend.")
                previous = weight


# owner, shape, uses an origin, undergoes picture change, additional required keys
_PROPERTY_REGISTRY = {
    "charges.mulliken": ("atom", ("N",), False, False, ()),
    "charges.iao": ("atom", ("N",), False, False, ()),
    "quadrupole.traceless": ("state", (3, 3), True, True, ()),
    "correlation.total": ("state", (), False, False, ("set", "rows", "measure")),
    "correlation.orbital": ("orbital", ("K",), False, False, ("measure",)),
    "correlation.pair": ("orbital-pair", ("K", "K"), False, False, ("measure",)),
    "selection.score": ("orbital", ("K",), False, False, ("space", "measure")),
}


def _property_schema(r, name):
    if name in _PROPERTY_REGISTRY:
        return _PROPERTY_REGISTRY[name]
    path = ("properties", "definitions", name)
    custom = r.read(path)
    if name.startswith("x-") and isinstance(custom, dict) and r.valid(path, subtree=True):
        return (custom["owner"], tuple(custom["shape"]), custom.get("originDependent") is True,
                custom.get("pictureChange") == "applies", ())
    return None


def _property_values(r, item, dimensions):
    at = item.field("values")

    def nested(value, path, shape):
        if not shape:
            return r.shape.number(value, path)
        if isinstance(value, dict) and path == at:
            return r.shape.buffer(value, path, shape)
        return r.shape.array(value, path, lambda child, key: nested(child, key, shape[1:]), length=shape[0])

    if "values" not in item.values:
        return None
    start = len(r.report.diagnostics)
    values = nested(item.values["values"], at, dimensions)
    issues = r.report.diagnostics[start:]
    r.errors.update(issue.path for issue in issues if issue.severity == "error")
    if any(issue.severity == "error" for issue in issues):
        return None
    return values


def _property_metadata(r, item, owner, origin, picture, required):
    field = item.values
    needed = set(required)
    if owner in ("orbital", "orbital-pair") or "set" in needed:
        needed.update(("set", "rows"))
    if "set" in field:
        needed.add("rows")
    if owner == "state":
        needed.add("state")
    if picture and r.relativistic(item.field("stage")):
        needed.add("pictureChange")
    for key in sorted(needed.difference(field)):
        r.error(item.field(key), "missing-field", "The property requires this key.")
    if "origin" in field and not origin:
        r.report.emit("ignored-key", item.field("origin"), "This property does not use an origin.", severity="warning")
    if field.get("property") in ("charges.mulliken", "charges.iao", "correlation.orbital", "correlation.pair")             and "state" not in field and "ensemble" not in field:
        r.error(item.field("state"), "missing-field", "A density-derived property names its state or ensemble.")


def _properties(r, count):
    identities = set()
    for item in r.entries["property"]:
        name = item.values.get("property")
        if not isinstance(name, str):
            continue
        schema = _property_schema(r, name)
        if schema is None:
            r.report.emit("unknown-property", item.field("property"), f"Unrecognized property {name!r}.", severity="warning")
            continue
        owner, shape, origin, picture, required = schema
        field = item.values
        _property_metadata(r, item, owner, origin, picture, required)
        r.stage(item, required=True)
        target = None
        if "set" in field:
            target = r.link("property-set", item.path, item.field("set"), r.indices["set"])
        if "space" in field:
            r.link("property-space", item.path, item.field("space"), r.indices["space"])
        if "state" in field:
            kind = "property-owned-state" if owner == "state" else "property-annotation"
            r.link(kind, item.path, item.field("state"), r.indices["state"])
        if "ensemble" in field:
            r.link("property-annotation", item.path, item.field("ensemble"), r.indices["ensemble"])
        if field.get("measure") == "cumulant-norm-v1" and (
            "state" not in field or "ensemble" in field or target is None
            or target.values.get("spin") != "restricted" or target.values.get("orthonormal") is False
        ):
            r.error(item.field("measure"), "invalid-property", "This measure needs a state and a restricted orthonormal set.")
        rows = _checked_rows(r, item.field("rows"), r.rows(target) if target else None,
                             distinct=True, code="invalid-property")
        symbols = {"N": count, "K": None if rows is None else len(rows)}
        dimensions = tuple(symbols.get(part, part) for part in shape)
        values = _property_values(r, item, dimensions)
        if name.startswith("x-") and owner == "orbital-pair" and isinstance(values, list) and values                 and all(isinstance(row, list) and len(row) == len(values) for row in values)                 and len(dimensions) == 2:
            tolerance = 1e-10 * max(1, max(abs(n) for row in values for n in row))
            if any(abs(n - values[j][i]) > tolerance for i, row in enumerate(values) for j, n in enumerate(row)):
                r.error(item.field("values"), "invalid-value", "Orbital-pair values must be symmetric.")
        if r.valid(item.path, subtree=True):
            resolved_origin = field.get("origin", r.read(("properties", "dipoleOrigin"), [0, 0, 0])) if origin else None
            keys = ("property", "state", "ensemble", "stage", "set", "space", "measure")
            identity = tuple(field.get(key) for key in keys) + (
                None if rows is None else frozenset(rows),
                None if not isinstance(resolved_origin, list) or not all(type(x) in (int, float) for x in resolved_origin)
                else tuple(resolved_origin),
            )
            if identity in identities:
                r.error(item.path, "duplicate", "A property entry already has this identity.")
            identities.add(identity)


def _vibrations(r, records):
    values = r.document.get("vibrations")
    if not isinstance(values, dict):
        return
    item = Entry(("vibrations",), values)
    if "masses" not in r.document["structure"]:
        r.error(("structure", "masses"), "missing-field", "Vibrations require masses.")
    states = r.entries["state"]
    if "state" in values:
        state = r.link("vibrations-state", item.path, item.field("state"), r.indices["state"])
    else:
        state = states[0] if len(states) == 1 else None
        if len(states) > 1:
            r.error(item.field("state"), "missing-field", "Vibrations must name a state when several are present.")
    if "energy" in values:
        r.energy(item.path, item.field("energy"), {} if state is None else records[state.path])
    elif state is not None and "energies" in state.values:
        r.error(item.field("energy"), "missing-energy-reference", "Vibrations must name the energy record.")


def _certificate(r):
    if r.read(("checks", "gradientProbe", "state")) is not None:
        path = ("checks", "gradientProbe")
        r.link("gradient-probe-state", path, path + ("state",), r.indices["state"])
    overlap = ("checks", "aoOverlap")
    if r.read(overlap) is not None and "basis" not in r.document:
        # The missing basis is already recorded for orbitals when present.
        if ("basis",) not in r.errors:
            r.error(("basis",), "missing-field", "AO overlap requires a basis.")
    probes = ("checks", "probes")
    if r.read(probes) is not None and "orbitals" not in r.document:
        r.error(("orbitals",), "missing-field", "Probes require orbital sets.")
    else:
        values = r.read(probes + ("values",))
        for item in r.at(probes + ("orbitals",)):
            target = r.link("probe-set", item.path, item.field("set"), r.indices["set"])
            if target is None:
                continue
            index, rows = item.values.get("index"), r.rows(target)
            if r.valid(item.field("index")) and valid_id(index) and rows is not None and index >= rows:
                r.error(item.field("index"), "invalid-reference", "The referenced orbital does not exist.")
            i = item.path[-1]
            if isinstance(values, list) and i < len(values) and isinstance(values[i], list):
                spin = target.values.get("spin")
                components = 4 if spin == "spinor" else 2 if spin == "general" else 0
                for j, value in enumerate(values[i]):
                    at = probes + ("values", i, j)
                    if components:
                        if not isinstance(value, list) or len(value) != components:
                            r.error(at, "invalid-shape", f"Expected {components} probe components.")
                    elif isinstance(value, list):
                        r.error(at, "invalid-type", "Expected a scalar probe value.")
    counts = r.read(("checks", "electronCounts"))
    if isinstance(counts, dict):
        for name in counts:
            target = r.indices["set"].get(name)
            path = ("checks", "electronCounts", name)
            if target is None:
                r.error(path, "invalid-reference", f"No set named {name!r}.")
            elif "occupations" not in target.values:
                r.error(path, "invalid-value", "An electron count requires occupations.")


def validate_legacy_relations(document, shape):
    r = Relations(document, shape)
    if not shape.report.fatal:
        for item in r.entries["transition"]:
            for key in ("from", "to"):
                if key in item.values:
                    r.link("transition-state", item.path, item.field(key), r.indices["state"])
        vibrations = document.get("vibrations")
        if "states" in document and isinstance(vibrations, dict) and "state" in vibrations:
            at = ("vibrations",)
            r.link("vibrations-state", at, at + ("state",), r.indices["state"])
    return r


def validate_relations(document, shape):
    r = Relations(document, shape)
    if shape.report.fatal:
        return r
    center_count = len(document["structure"]["atomicNumbers"])
    for item in r.at(("source", "basisSets")):
        if "atoms" in item.values:
            _checked_rows(r, item.field("atoms"), center_count)
    _stages(r)
    _orbital_sets(r)
    _spaces(r)
    _sectors(r)
    state_records = _states_ensembles(r)
    _transitions(r, state_records)
    _embedding_spectrum(r, center_count)
    _configurations(r)
    _properties(r, center_count)
    _vibrations(r, state_records)
    _certificate(r)
    return r
