"""Scientific cross-checks that do not require atomic-orbital evaluation."""

from collections import defaultdict
import math

from ._containment import invariant_failure
from ._relations import Entry, valid_id

_OCCUPIED = ("frozen_core", "core")


class Invariants:
    def __init__(self, relations, version):
        self.rels = relations
        self.report = relations.report
        self.document = relations.document
        self.version = version
        self.structure = self.document["structure"]
        numbers = self.structure["atomicNumbers"]
        self.real = tuple(not ghost for ghost in self.structure.get("ghost", [False] * len(numbers)))
        self.positions = self.structure["coordinates"]
        core_electrons = self.structure.get("ecpElectrons", [0] * len(numbers))
        self.charge = tuple(
            float(number) - core if real else 0.0 for number, core, real in zip(numbers, core_electrons, self.real)
        )

    def ready(self, *paths):
        return all(self.rels.read(path) is not None and self.rels.valid(path, subtree=True) for path in paths)

    def check(self, name, path, condition, message="", *, owner=None):
        if condition:
            self.report.invariant(name, path, "verified")
        else:
            invariant_failure(self.rels, name, path, message, owner=owner, version=self.version)

    def unverified(self, name, path, reason):
        self.report.invariant(name, path, "unverified", reason=reason)

    def indexed(self, namespace, identity):
        return self.rels.indices[namespace].get(identity) if valid_id(identity) else None

    def density(self, reference):
        if not isinstance(reference, dict):
            return None, None
        return self.indexed("state", reference.get("state")), self.indexed("ensemble", reference.get("ensemble"))

    def state_sector(self, state):
        if state is None or not self.ready(state.field("sector")):
            return None
        sector = self.indexed("sector", state.values["sector"])
        return sector if sector is not None and self.report.usable(sector.path) else None

    def density_members(self, ensemble):
        if ensemble is None or ensemble.values.get("complete") is False or not self.ready(ensemble.field("members")):
            return None
        members = []
        for member in self.rels.at(ensemble.field("members")):
            state = self.indexed("state", member.values.get("state"))
            if state is None or not self.report.usable(state.path) or not self.ready(member.field("weight")):
                return None
            members.append((state, member.values["weight"]))
        return members

    def expected_electrons(self, state, ensemble):
        """Return the total and spin difference, when uniquely defined (§13.2)."""
        molecular = None
        if "charge" in self.structure:
            molecular = math.fsum(self.charge) - self.structure["charge"]
        if ensemble is not None:
            members = self.density_members(ensemble)
            if members is None:
                return None, None
            sectors = [(self.state_sector(member), weight) for member, weight in members]
            if sectors and all(sector is not None and self.ready(sector.field("electrons")) for sector, _ in sectors):
                return math.fsum(sector.values["electrons"] * weight for sector, weight in sectors), None
            if any(sector is not None for sector, _ in sectors):
                return None, None
            return molecular, None
        sector = self.state_sector(state)
        if sector is not None and self.ready(sector.field("electrons")):
            return sector.values["electrons"], sector.values.get("twiceMs")
        return molecular, None if state is None else state.values.get("twiceMs")

    def nucleus(self):
        name = "nuclear-repulsion"
        path = ("checks", "nuclearRepulsion")
        record = self.document.get("checks")
        if not isinstance(record, dict) or not self.ready(path):
            self.unverified(name, path, "missing-input")
            return
        interaction = record.get("nuclearRepulsionInteraction", self.structure.get("nuclearModel", "point"))
        exponents = self.structure.get("nuclearExponents")
        if interaction == "gaussian" and exponents is None:
            self.unverified(name, path, "precondition")
            return
        terms = []
        centers = [index for index, real in enumerate(self.real) if real]
        for j, b in enumerate(centers):
            for a in centers[:j]:
                product = self.charge[a] * self.charge[b]
                if product == 0:
                    continue
                distance = math.dist(self.positions[a], self.positions[b])
                if interaction == "gaussian":
                    za, zb = exponents[a], exponents[b]
                    scale = math.sqrt(min(za, zb) / (1 + min(za, zb) / max(za, zb)))
                    factor = math.erf(scale * distance) / distance if distance else 2 * scale / math.sqrt(math.pi)
                else:
                    factor = 1 / distance if distance else math.inf
                terms.append(product * factor)
        calculated = math.fsum(terms)
        stored = record["nuclearRepulsion"]
        tolerance = 1e-8 * max(1, abs(stored))
        self.check(name, path, abs(stored - calculated) <= tolerance,
                   f"Stored {stored:.17g}, recomputed {calculated:.17g}, tolerance {tolerance:.17g}.")

    def _coverage(self, orbital):
        return [item for item in self.rels.entries["space"]
                if item.values.get("set") == orbital.values.get("id") and self.report.usable(item.path)]

    def _space_stage_matches(self, orbital, space, state):
        sector = self.state_sector(state)
        if sector is None:
            return False
        value = sector.values.get("space")
        matches = space.values["id"] in value.values() if isinstance(value, dict) else value == space.values["id"]
        return matches and (not self.rels.multistage or sector.values.get("stage") == orbital.values.get("stage"))

    def _omitted_count(self, orbital, state, ensemble):
        if orbital.values.get("partial") is not True:
            return 0
        spaces = self._coverage(orbital)
        if len(spaces) != 1:
            return None
        space = spaces[0]
        omitted = space.values.get("omitted")
        if not isinstance(omitted, dict) or not self.ready(space.field("omitted")) or "active" in omitted:
            return None
        if orbital.values.get("occupationDefinition") != "determinant":
            members = self.density_members(ensemble) if ensemble is not None else None
            states = [item for item, _ in members] if members is not None else [state] if state is not None else []
            if not states or not all(self._space_stage_matches(orbital, space, item) for item in states):
                return None
        return self.capacity(orbital) * sum(omitted.get(role, 0) for role in _OCCUPIED)

    @staticmethod
    def capacity(orbital):
        return 2 if orbital.values.get("spin") == "restricted" else 1

    def electron_counts(self):
        for orbital in self.rels.entries["set"]:
            if not self.report.usable(orbital.path) or orbital.values.get("occupationDefinition") == "unavailable":
                continue
            at = orbital.field("occupations")
            certificate = ("checks", "electronCounts", orbital.values.get("id"))
            if not self.ready(at, certificate):
                self.unverified("electron-count-sum", at, "missing-input")
                self.unverified("electron-count-total", at, "missing-input")
                continue
            visible = math.fsum(orbital.values["occupations"])
            stored = self.rels.read(certificate)
            self.check("electron-count-sum", at, abs(stored - visible) <= 1e-6,
                       f"Stored {stored:.17g}, occupation sum {visible:.17g}.")
            density = orbital.values.get("density")
            if density is not None and (
                not self.ready(orbital.field("density"))
                or any(not self.report.usable(reference.field) for reference in self.rels.references
                       if reference.kind == "set-density" and reference.source == orbital.path)
            ):
                self.unverified("electron-count-total", at, "missing-input")
                continue
            state, ensemble = self.density(density)
            total, spin_difference = self.expected_electrons(state, ensemble)
            omitted = self._omitted_count(orbital, state, ensemble)
            spin = orbital.values.get("spin")
            if spin == "beta":
                continue  # The paired total is checked on the alpha set.
            if total is None or omitted is None:
                self.unverified("electron-count-total", at, "precondition")
                continue
            actual = stored + omitted
            difference_ok = True
            if spin == "alpha":
                partner = self.indexed("set", orbital.values.get("partner"))
                if partner is None or not self.ready(orbital.field("partner")):
                    self.unverified("electron-count-total", at, "precondition")
                    continue
                count_path = ("checks", "electronCounts", partner.values["id"])
                if not self.ready(partner.field("occupations"), count_path):
                    self.unverified("electron-count-total", at, "missing-input")
                    continue
                partner_omitted = self._omitted_count(partner, state, ensemble)
                if partner_omitted is None:
                    self.unverified("electron-count-total", at, "precondition")
                    continue
                beta = self.rels.read(count_path) + partner_omitted
                if spin_difference is not None:
                    difference_ok = abs(actual - beta - spin_difference) <= 1e-6
                actual += beta
            self.check("electron-count-total", at, abs(total - actual) <= 1e-6 and difference_ok,
                       f"Expected {total:.17g}, reconstructed {actual:.17g}, spin difference agrees: {difference_ok}.")

    def certificates_requiring_ao(self):
        overlap = ("checks", "aoOverlap")
        self.unverified("ao-overlap", overlap, "capability" if self.ready(overlap) else "missing-input")
        coverage = self.rels.read(("checks", "probes", "orbitals"), [])
        names = {row.get("set") for row in coverage if isinstance(row, dict) and isinstance(row.get("set"), str)}             if isinstance(coverage, list) else set()
        limits = [int(value.split(":")[1]) for value in self.report.capabilities
                  if value.startswith("ao-evaluation:") and value.split(":")[1].isdigit()]
        shells = self.rels.at(("basis", "shells"))
        if limits and self.report.usable(("basis",)):
            limit = max(limits)
            for shell in shells:
                if self.ready(shell.field("l")) and shell.values["l"] > limit:
                    self.report.emit(
                        "unsupported-angular-momentum", shell.field("l"),
                        f"Angular momentum {shell.values['l']} exceeds the supported limit {limit}.", severity="warning",
                    )
        for orbital in self.rels.entries["set"]:
            if not self.report.usable(orbital.path):
                continue
            path = orbital.field("coefficients")
            if orbital.values.get("spin") in ("spinor", "general") and "two-component-evaluation" not in self.report.capabilities:
                self.report.emit("two-component-not-rendered", orbital.field("spin"),
                                 "This reader does not render two-component orbitals.", severity="warning")
            self.unverified("probes", path, "capability" if orbital.values.get("id") in names else "missing-input")
            reason = "precondition" if orbital.values.get("orthonormal") is False else "capability"
            self.unverified("orthonormality", path, reason)

    def gradients(self):
        certificate = ("checks", "gradientProbe")
        probe = self.rels.read(certificate)
        for state in self.rels.entries["state"]:
            at = state.field("gradient")
            if "gradient" not in state.values:
                continue
            if self.ready(at):
                import numpy as np

                gradient = np.asarray(state.values["gradient"], dtype=float)
                positions = np.asarray(self.positions, dtype=float)
                centered = positions - positions.mean(axis=0)
                translation = np.linalg.norm(gradient.sum(axis=0))
                torque = np.linalg.norm(np.cross(centered, gradient).sum(axis=0))
                self.check("gradient-invariance", at, translation <= 1e-6 and torque <= 1e-6,
                           f"Translation residual {translation:.17g}, torque residual {torque:.17g}, limit 1e-6.")
            if not isinstance(probe, dict) or probe.get("state") != state.values.get("index")                     or not self.ready(certificate, at) or (
                        "energies" in state.values and not self.ready(state.field("gradientOf"))
                    ):
                self.unverified("gradient-probe", at, "missing-input")
                continue
            energy_plus, energy_minus = probe["energies"]
            derivative = (energy_plus - energy_minus) / (2 * probe["step"])
            projected = math.fsum(a * b for a, b in zip(gradient.flat, probe["direction"]))
            tolerance = 1e-5 + 1e-3 * abs(projected)
            self.check("gradient-probe", at, abs(derivative - projected) <= tolerance,
                       f"Finite-difference derivative {derivative:.17g}, gradient projection {projected:.17g}, tolerance {tolerance:.17g}.")

    def energies(self):
        for item in (*self.rels.entries["state"], *self.rels.entries["ensemble"]):
            records = {entry.values["id"]: entry for entry in self.rels.at(item.field("energies"))
                       if self.ready(entry.field("id"))}
            display = item.values.get("displayEnergy")
            if isinstance(display, str) and "energy" in item.values:
                value = records.get(display)
                at = item.field("energy")
                if value is None or not self.ready(item.field("displayEnergy"), at, value.field("value")):
                    self.unverified("display-energy", at, "missing-input")
                else:
                    stored, expected = item.values["energy"], value.values["value"]
                    self.check("display-energy", at, stored == expected,
                               f"Display energy {stored:.17g}, named record {expected:.17g}.")
            for total in records.values():
                if "components" not in total.values:
                    continue
                at = total.field("value")
                if not self.ready(total.field("components"), at):
                    self.unverified("energy-components", at, "missing-input")
                    continue
                ids = total.values["components"]
                if not all(key in records and self.ready(records[key].field("value")) for key in ids):
                    self.unverified("energy-components", at, "missing-input")
                    continue
                values = [records[key].values["value"] for key in ids]
                recomputed, stored = math.fsum(values), total.values["value"]
                tolerance = 1e-10 + 4 * (len(values) + 1) * 2**-52 * (abs(stored) + math.fsum(map(abs, values)))
                self.check("energy-components", at, abs(stored - recomputed) <= tolerance,
                           f"Stored total {stored:.17g}, component sum {recomputed:.17g}, tolerance {tolerance:.17g}.")

    def _transition_gap(self, item, left, right):
        if "gap" not in item.values:
            if "energies" in left.values or "energies" in right.values:
                return None
            if self.ready(left.field("energy"), right.field("energy")):
                return abs(right.values["energy"] - left.values["energy"])
            return None
        gap = item.values["gap"]
        if not isinstance(gap, dict) or not self.ready(item.field("gap")):
            return None
        if "value" in gap:
            return gap["value"]
        energies = []
        for key, state in (("from", left), ("to", right)):
            record = next((entry for entry in self.rels.at(state.field("energies"))
                           if entry.values.get("id") == gap.get(key)), None)
            if record is None or not self.ready(record.field("value")):
                return None
            energies.append(record.values["value"])
        return abs(energies[1] - energies[0])

    def transitions(self):
        for item in self.rels.entries["transition"]:
            if not self.report.usable(item.path):
                continue
            at = item.field("oscillatorStrength")
            if item.values.get("gauge", "length") in ("velocity", "mixed"):
                self.unverified("oscillator-strength", at, "precondition")
                continue
            left, right = (self.indexed("state", item.values.get(key)) for key in ("from", "to"))
            if left is None or right is None or not self.ready(at, item.field("dipole")) or (
                "dipoleImag" in item.values and not self.ready(item.field("dipoleImag"))
            ):
                self.unverified("oscillator-strength", at, "missing-input")
                continue
            gap = self._transition_gap(item, left, right)
            if gap is None:
                self.unverified("oscillator-strength", at, "missing-input")
                continue
            magnitude = math.fsum(x * x for x in (*item.values["dipole"], *item.values.get("dipoleImag", ())))
            computed, stored = (2 / 3) * gap * magnitude, item.values["oscillatorStrength"]
            scale = max(abs(stored), abs(computed))
            tolerance = 1e-6 * scale if scale >= 1e-8 else 1e-14
            self.check("oscillator-strength", at, math.isfinite(computed) and abs(stored - computed) <= tolerance,
                       f"Stored strength {stored:.17g}, recomputed {computed:.17g}, tolerance {tolerance:.17g}.")

    def modes(self):
        item = self.document.get("vibrations")
        at = ("vibrations", "modes")
        if not isinstance(item, dict) or "modes" not in item:
            return
        modes = self.rels.shape.decoded.get(at, item["modes"])
        if not self.ready(at):
            return
        if len(modes) == 0:
            return
        import numpy as np

        real = np.asarray(self.real, dtype=bool)
        modes = np.asarray(modes, dtype=float).reshape(len(modes), len(real), 3)
        norms = np.linalg.norm(modes.reshape(len(modes), -1), axis=1)
        delta = float(np.max(np.abs(norms - 1)))
        self.check("mode-norm", at, delta <= 1e-9, f"Largest Euclidean norm deviation {delta:.17g}, limit 1e-9.")
        if not real.all():
            ghost_max = float(np.max(np.abs(modes[:, ~real]), initial=0))
            self.check("ghost-modes", at, ghost_max <= 1e-12, f"Largest ghost component {ghost_max:.17g}, limit 1e-12.")
        if not self.ready(("structure", "masses")):
            self.unverified("mode-orthogonality", at, "missing-input")
            self.unverified("mode-rigid-motion", at, "missing-input")
            return
        masses = np.asarray(self.structure["masses"], dtype=float)[real]
        weighted = (modes[:, real] * np.sqrt(masses)[None, :, None]).reshape(len(modes), -1)
        lengths = np.linalg.norm(weighted, axis=1)
        if len(masses) == 0 or np.any(lengths == 0):
            self.unverified("mode-orthogonality", at, "precondition")
            self.unverified("mode-rigid-motion", at, "precondition")
            return
        normalized = weighted / lengths[:, None]
        deviations = np.triu(np.abs(normalized @ normalized.T), 1)
        largest = float(deviations.max(initial=0))
        self.check("mode-orthogonality", at, largest <= 1e-6,
                   f"Largest mass-weighted overlap {largest:.17g}, limit 1e-6.")
        if not real.all() and item.get("rigidMotionsProjected") is not True:
            self.unverified("mode-rigid-motion", at, "precondition")
            return
        rigid = rigid_motion_basis(np.asarray(self.positions, dtype=float)[real], masses)
        contamination = float(np.linalg.norm(normalized @ rigid, axis=1).max(initial=0))
        self.check("mode-rigid-motion", at, contamination <= 1e-6,
                   f"Largest projection norm {contamination:.17g}, limit 1e-6.")

    def _channel(self, space):
        orbital = self.indexed("set", space.values.get("set"))
        if orbital is None or not self.report.usable(orbital.path):
            return None
        capacity = self.capacity(orbital)
        active = {}
        core = 0
        for subspace in self.rels.at(space.field("subspaces")):
            if not self.ready(subspace.field("orbitals")) or not self.ready(subspace.field("role"), subspace.field("id")):
                return None
            length = len(subspace.values["orbitals"])
            if subspace.values["role"] in _OCCUPIED:
                core += length
            elif subspace.values["role"] == "active":
                active[subspace.values["id"]] = length
        omitted = space.values.get("omitted", {})
        if not isinstance(omitted, dict) or ("omitted" in space.values and not self.ready(space.field("omitted"))):
            return None
        core += sum(omitted.get(role, 0) for role in _OCCUPIED)
        return orbital, capacity, core * capacity, active

    def _sector_data(self, sector):
        space = sector.values.get("space")
        ids = (space.get("alpha"), space.get("beta")) if isinstance(space, dict) else (space,)
        channels = []
        for outside in ids:
            item = self.indexed("space", outside)
            if item is None or not self.report.usable(item.path):
                return None
            channel = self._channel(item)
            if channel is None:
                return None
            channels.append(channel)
        if not self.ready(sector.field("electrons")):
            return None
        electrons, spin = sector.values["electrons"], sector.values.get("twiceMs")
        if len(channels) == 2 and not self.ready(sector.field("twiceMs")):
            return None
        totals = (electrons,) if len(channels) == 1 else ((electrons + spin) / 2, (electrons - spin) / 2)
        active_electrons = [total - channel[2] for total, channel in zip(totals, channels)]
        return channels, active_electrons

    def spaces(self):
        for space in self.rels.entries["space"]:
            at = space.field("type")
            value = space.values.get("type")
            if not self.ready(at, space.field("subspaces")) or value not in ("CAS", "RAS"):
                continue
            count = sum(row.values.get("role") == "active" for row in self.rels.at(space.field("subspaces")))
            limits = False
            if value == "CAS":
                for sector in self.rels.entries["sector"]:
                    identifier = sector.values.get("space")
                    ids = identifier.values() if isinstance(identifier, dict) else (identifier,)
                    if space.values.get("id") in ids and "limits" in sector.values:
                        limits = True
            self.check("space-type", at, count == (1 if value == "CAS" else 3) and not limits,
                       f"{value} partition has {count} active subspaces and sector limits present: {limits}.")

    def sector(self, item):
        if not self.report.usable(item.path):
            return
        at = item.field("electrons")
        data = self._sector_data(item)
        if data is None:
            self.unverified("sector-bookkeeping", at, "missing-input")
            return
        channels, electrons = data
        capacities = [capacity * sum(active.values()) for _, capacity, _, active in channels]
        spins = item.values.get("twiceMs")
        multiplicity = item.values.get("multiplicity")
        has_spin, has_multiplicity = isinstance(spins, (float, int)), isinstance(multiplicity, (float, int))
        n = item.values["electrons"]
        spin_ok = not has_spin or spins % 2 == n % 2
        if has_multiplicity:
            spin_ok &= (multiplicity - 1) % 2 == n % 2 and (not has_spin or abs(spins) <= multiplicity - 1)
        paired = len(channels) == 2
        if not paired and has_spin and channels[0][1] == 2:
            active_count = sum(channels[0][3].values())
            spin_ok &= all(value == int(value) and 0 <= value <= active_count
                           for value in ((electrons[0] + spins) / 2, (electrons[0] - spins) / 2))
        if has_spin or has_multiplicity:
            spin_path = item.field("twiceMs" if has_spin else "multiplicity")
            self.check("sector-spin", spin_path, spin_ok,
                       f"Sector electrons {n}, twiceMs {spins}, multiplicity {multiplicity}.", owner=item.path)
        if paired and not spin_ok:
            self.unverified("sector-bookkeeping", at, "precondition")
            return
        self.check("sector-bookkeeping", at, all(0 <= n <= cap for n, cap in zip(electrons, capacities)),
                   f"Active electrons {electrons!r}, active capacities {capacities!r}.", owner=item.path)
        if "limits" in item.values and self.ready(item.field("limits")):
            self._limits(item, channels, electrons)

    def _limits(self, item, channels, electrons):
        active = channels[0][3]
        capacities = {key: sum(cap * orbitals[key] for _, cap, _, orbitals in channels) for key in active}
        raw = self.rels.at(item.field("limits"))
        limits = {entry.values["subspace"]: entry.values for entry in raw}
        previous_min, previous_max = 0, 0
        explicit_min, explicit_max = 0, 0
        active_count = sum(electrons)
        possible = True
        for identifier, capacity in capacities.items():
            limit = limits.get(identifier, {})
            low, high = limit.get("minElectrons", 0), limit.get("maxElectrons", capacity)
            possible &= 0 <= low <= high <= capacity
            minimum = limit.get("cumulativeMinElectrons", previous_min)
            maximum = limit.get("cumulativeMaxElectrons", previous_max + high)
            possible &= minimum >= explicit_min and maximum >= explicit_max and minimum <= maximum
            if "cumulativeMinElectrons" in limit:
                explicit_min = minimum
            if "cumulativeMaxElectrons" in limit:
                explicit_max = maximum
            previous_min = max(previous_min + low, minimum)
            previous_max = min(previous_max + high, maximum)
            possible &= previous_min <= previous_max
        possible &= previous_min <= active_count <= previous_max
        self.check("sector-limits", item.field("limits"), possible,
                   f"Limits must admit {active_count} active electrons; feasible final range [{previous_min}, {previous_max}].")

    def state_spins(self):
        for item in self.rels.entries["state"]:
            if "twiceMs" not in item.values or not self.ready(item.field("twiceMs")) or self.state_sector(item) is not None:
                continue
            spin = item.values["twiceMs"]
            multiplicity = item.values.get("multiplicity")
            n = math.fsum(self.charge) - self.structure["charge"] if "charge" in self.structure else None
            valid = (n is None or spin % 2 == n % 2) and (
                not self.ready(item.field("multiplicity")) or abs(spin) <= multiplicity - 1
            )
            at = item.field("twiceMs")
            if n is None and not self.ready(item.field("multiplicity")):
                self.unverified("state-spin", at, "precondition")
            else:
                self.check("state-spin", at, valid,
                           f"Structure electrons {n}, twiceMs {spin}, multiplicity {multiplicity}.")

    def ensembles(self):
        for item in self.rels.entries["ensemble"]:
            at = item.field("members")
            if not self.ready(at):
                self.unverified("ensemble-weights", at, "missing-input")
                continue
            members = self.rels.at(at)
            if any(not self.ready(member.field("weight"), member.field("state")) for member in members):
                self.unverified("ensemble-weights", at, "missing-input")
                continue
            weights = [member.values["weight"] for member in members]
            total = math.fsum(weights)
            complete = item.values.get("complete", True)
            approximates_total = abs(total - 1) <= 1e-10 if complete else total <= 1 + 1e-10
            self.check("ensemble-weights", at, all(weight >= -1e-10 for weight in weights) and approximates_total,
                       f"Ensemble weight sum {total:.17g}, complete: {complete}, weights {weights!r}.")

    def _active_total(self, state, space=None):
        sector = self.state_sector(state)
        if sector is None or (space is not None and sector.values.get("space") != space):
            return None
        data = self._sector_data(sector)
        return None if data is None else sum(data[1])

    def spectra(self):
        for item in self.rels.entries["spectrum"]:
            at = item.field("occupations")
            space = self.indexed("space", item.values.get("space"))
            if not self.ready(at, item.field("density")) or space is None:
                self.unverified("spectrum", at, "missing-input")
                continue
            orbital = self.indexed("set", space.values.get("set"))
            if orbital is None:
                self.unverified("spectrum", at, "missing-input")
                continue
            cap = self.capacity(orbital)
            values = item.values["occupations"]
            valid = all(-1e-6 <= n <= cap + 1e-6 for n in values) and all(
                a + 1e-6 >= b for a, b in zip(values, values[1:])
            )
            state, ensemble = self.density(item.values["density"])
            total = self._active_total(state)
            members = self.density_members(ensemble)
            if members is not None:
                terms = [(self._active_total(member, space.values.get("id")), w) for member, w in members]
                if all(active is not None for active, _ in terms):
                    total = math.fsum(active * w for active, w in terms)
            summed = math.fsum(values)
            if not valid or (total is not None and abs(summed - total) > 1e-6):
                self.check("spectrum", at, False, f"Occupations {values!r}, capacity {cap}, sum {summed:.17g}, expected {total}.",
                           owner=item.path)
            elif total is None:
                self.unverified("spectrum", at, "precondition")
            else:
                self.check("spectrum", at, True)

    def configurations(self):
        for state in self.rels.entries["state"]:
            at = state.field("configurations")
            if not self.ready(at):
                continue
            config = state.values["configurations"]
            entries = self.rels.at(at + ("entries",))
            counts, spins = set(), set()
            for entry in entries:
                values = entry.values["occupation"]
                counts.add(values.count("2") * 2 + sum(values.count(symbol) for symbol in "ab1"))
                spins.add(values.count("a") - values.count("b"))
            sector = self.state_sector(state)
            spin = state.values.get("twiceMs") if sector is None else sector.values.get("twiceMs")
            space = None if sector is None else sector.values.get("space")
            if isinstance(space, dict):
                space = space.get("alpha")
            partition = self.indexed("space", space)
            expected = None
            if partition is not None and partition.values.get("set") == config["set"]:
                active = {
                    row for group in self.rels.at(partition.field("subspaces"))
                    if group.values.get("role") == "active" for row in group.values["orbitals"]
                }
                if active == set(config["rows"]):
                    expected = self._active_total(state)
            weights = math.fsum(entry.values["weight"] for entry in entries)
            stored = config["representedWeight"]
            orbital = self.indexed("set", config["set"])
            count_ok = len(counts) <= 1 and (expected is None or not counts or counts == {expected})
            spin_ok = spin is None or orbital is None or orbital.values.get("spin") in ("spinor", "general")                 or not spins or spins == {spin}
            valid = count_ok and spin_ok and abs(weights - stored) <= 1e-8 and stored <= 1 + 1e-8
            self.check("configurations", at, valid,
                       f"Counts {sorted(counts)!r}, expected {expected}, twiceMs {sorted(spins)!r}, expected {spin}, "
                       f"weight sum {weights:.17g}, represented weight {stored:.17g}.", owner=at)

    def properties(self):
        groups = defaultdict(list)
        for item in self.rels.entries["property"]:
            at = item.field("values")
            if not self.ready(at):
                continue
            field = item.values
            name = field.get("property")
            values = self.rels.shape.decoded.get(at, field["values"])
            if name in ("quadrupole.traceless", "correlation.pair"):
                import numpy as np

                array = np.asarray(values, dtype=float)
                symmetry = float(np.max(np.abs(array - array.T), initial=0))
                is_tensor = name == "quadrupole.traceless"
                other = abs(float(np.trace(array))) if is_tensor else float(np.max(np.abs(np.diag(array)), initial=0))
                limit = 1e-8 if is_tensor else 1e-10
                self.check("quadrupole" if is_tensor else "correlation-pair", at, max(symmetry, other) <= limit,
                           f"Symmetry residual {symmetry:.17g}, {'trace' if is_tensor else 'diagonal'} "
                           f"residual {other:.17g}, limit {limit:.17g}.", owner=item.path)
            if name in ("charges.mulliken", "charges.iao"):
                state = self.indexed("state", field.get("state"))
                ensemble = self.indexed("ensemble", field.get("ensemble"))
                reference = item.field("state") if "state" in field else item.field("ensemble")
                expected, _ = self.expected_electrons(state, ensemble)
                if not self.ready(reference) or expected is None:
                    self.unverified("charge-sum", at, "precondition" if self.ready(reference) else "missing-input")
                else:
                    actual, total = math.fsum(values), math.fsum(self.charge) - expected
                    self.check("charge-sum", at, abs(actual - total) <= 1e-6,
                               f"Atomic charge sum {actual:.17g}, expected {total:.17g}.")
            if isinstance(name, str) and name.startswith("correlation.") and field.get("measure") == "cumulant-norm-v1":
                key = (field.get("state"), field.get("stage"), field.get("set"), frozenset(field.get("rows", ())), field["measure"])
                groups[key].append((item, name, values))
        for entries in groups.values():
            import numpy as np

            negative = False
            total, parts = None, []
            for item, name, values in entries:
                array = np.asarray(values, dtype=float)
                negative |= bool(np.any(array < -1e-8))
                if name == "correlation.total":
                    total = values
                elif name == "correlation.orbital":
                    parts.extend(array)
                else:
                    parts.extend(array[np.triu_indices(len(array), 1)])
            subtotal = math.fsum(parts)
            for item, _, _ in entries:
                at = item.field("values")
                if negative or (total is not None and subtotal > total + 1e-8):
                    self.check("correlation-bound", at, False,
                               f"Negative value: {negative}, sum of one- and two-orbital terms {subtotal:.17g}, total {total}.")
                elif total is None:
                    self.unverified("correlation-bound", at, "precondition")
                else:
                    self.check("correlation-bound", at, True)

    def occupation_roles(self):
        for space in self.rels.entries["space"]:
            orbital = self.indexed("set", space.values.get("set"))
            if orbital is None or not self.report.usable(space.path):
                continue
            at = orbital.field("occupations")
            kind = orbital.values.get("kind")
            definition = orbital.values.get("occupationDefinition")
            if definition not in ("determinant", "natural", "block-natural") and not (
                definition is None and kind in ("canonical", "natural")
            ):
                continue
            if not self.ready(at, space.field("subspaces")):
                self.unverified("role-occupations", at, "missing-input")
                continue
            occupations = orbital.values["occupations"]
            violations = []
            for group in self.rels.at(space.field("subspaces")):
                role = group.values["role"]
                if role == "active":
                    continue
                expected = self.capacity(orbital) if role in _OCCUPIED else 0
                violations.extend(row for row in group.values["orbitals"] if abs(occupations[int(row)] - expected) > 1e-6)
            self.check("role-occupations", at, not violations,
                       f"Partition {space.values['id']!r} has unexpected occupations at rows {violations!r}.")

    def embeddings(self):
        for item in self.rels.entries["embedding"]:
            at = item.field("fragments")
            if not self.ready(at):
                self.unverified("embedding-coverage", at, "missing-input")
                continue
            real = {index for index, real in enumerate(self.real) if real}
            covered = {atom for fragment in self.rels.at(at) for atom in fragment.values["atoms"]}
            missing = sorted(real.difference(covered))
            self.check("embedding-coverage", at, not missing, f"Real centers outside all fragments: {missing!r}.")

    def run(self):
        self.nucleus()
        self.electron_counts()
        self.certificates_requiring_ao()
        self.gradients()
        self.energies()
        self.transitions()
        self.modes()
        self.spaces()
        for item in self.rels.entries["sector"]:
            self.sector(item)
        self.state_spins()
        self.ensembles()
        self.spectra()
        self.configurations()
        self.properties()
        self.occupation_roles()
        self.embeddings()

def rigid_motion_basis(positions, masses):
    """Orthonormal mass-weighted translations and rotations about the COM."""
    import numpy as np

    center = np.average(positions, axis=0, weights=masses)
    centered = positions - center
    weights = np.sqrt(masses)[:, None]
    axes = np.eye(3)
    translations = [(weights * axis).ravel() for axis in axes]
    rotations = [(weights * np.cross(axis, centered)).ravel() for axis in axes]
    vectors, singular, _ = np.linalg.svd(np.column_stack(translations + rotations), full_matrices=False)
    return vectors[:, singular > 1e-8 * singular[0]]
