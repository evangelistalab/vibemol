"""Scientific cross-checks for Results documents."""

from collections import defaultdict
import math

from ._certificate import AOCertificate
from ._containment import contain_references, invariant_failure
from ._relations import Entry, _property_schema, valid_id
from ._report import unverified_reason

_OCCUPIED = ("frozen_core", "core")
_CORRELATION_PROPERTIES = {"correlation.total", "correlation.orbital", "correlation.pair"}


class Invariants:
    def __init__(self, relations, version):
        self.rels = relations
        self.report = relations.report
        self.document = relations.document
        self.version = version
        self.failures = []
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
            self.failures.append((name, path, message, owner))

    def unverified_if(self, name, path, *, applies=True, has_input=True, capable=True):
        reason = unverified_reason(applies=applies, has_input=has_input, capable=capable)
        if reason is not None:
            self.report.invariant(name, path, "unverified", reason=reason)
        return reason is not None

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

    def _missing_sector(self, state):
        return state is not None and "sector" in state.values and self.state_sector(state) is None

    def expected_electrons(self, state, ensemble):
        """Return the expected total, spin difference and whether a total applies (§13.2)."""
        molecular = None
        if self.ready(("structure", "charge")):
            molecular = math.fsum(self.charge) - self.structure["charge"]
        if ensemble is not None:
            complete = ensemble.field("complete")
            if self.ready(complete) and ensemble.values["complete"] is False:
                return None, None, False
            members = self.density_members(ensemble)
            if members is None or not self.rels.valid(complete):
                return None, None, True
            sectors = [(self.state_sector(member), weight) for member, weight in members]
            has_sector = any(sector is not None for sector, _ in sectors)
            has_sectorless_member = any("sector" not in member.values for member, _ in members)
            if has_sector and has_sectorless_member:
                return None, None, False
            if any(self._missing_sector(member) for member, _ in members):
                return None, None, True
            if sectors and all(sector is not None for sector, _ in sectors):
                if not all(self.ready(sector.field("electrons")) for sector, _ in sectors):
                    return None, None, True
                return math.fsum(sector.values["electrons"] * weight for sector, weight in sectors), None, True
            return molecular, None, True
        sector = self.state_sector(state)
        if self._missing_sector(state):
            return None, None, True
        if sector is not None:
            total = self.rels.read(sector.field("electrons")) if self.ready(sector.field("electrons")) else None
            spin = self.rels.read(sector.field("twiceMs")) if self.ready(sector.field("twiceMs")) else None
            return total, spin, True
        spin = state.values["twiceMs"] if state is not None and self.ready(state.field("twiceMs")) else None
        return molecular, spin, True

    def nucleus(self):
        name = "nuclear-repulsion"
        path = ("checks", "nuclearRepulsion")
        interaction_path = ("checks", "nuclearRepulsionInteraction")
        model_path = ("structure", "nuclearModel")
        interaction = self.rels.read(interaction_path, self.rels.read(model_path, "point"))
        interaction_usable = self.rels.valid(interaction_path)
        exponents_path = ("structure", "nuclearExponents")
        gaussian = interaction_usable and interaction == "gaussian"
        applies = not (gaussian and self.rels.read(exponents_path) is None)
        has_input = interaction_usable and self.ready(path) and (not gaussian or self.ready(exponents_path))
        if self.unverified_if(name, path, applies=applies, has_input=has_input):
            return
        exponents = self.rels.read(exponents_path)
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
        stored = self.rels.read(path)
        tolerance = 1e-8 * max(1, abs(stored))
        self.check(name, path, abs(stored - calculated) <= tolerance,
                   f"Stored {stored:.17g}, recomputed {calculated:.17g}, tolerance {tolerance:.17g}.")

    def _coverage(self, orbital):
        return [item for item in self.rels.entries["space"]
                if item.values.get("set") == orbital.values.get("id") and self.report.usable(item.path)]

    def _space_stage_matches(self, orbital, space, state):
        """Return None when a dropped annotation prevents a comparison."""
        sector = self.state_sector(state)
        if sector is None:
            return None if self._missing_sector(state) else False
        value = sector.values["space"]
        matches = space.values["id"] in value.values() if isinstance(value, dict) else value == space.values["id"]
        if not matches or not self.rels.multistage:
            return matches
        if not self.ready(sector.field("stage"), orbital.field("stage")):
            return None
        return sector.values["stage"] == orbital.values["stage"]

    def _omitted_count(self, orbital, state, ensemble, *, density_ready):
        """Return the reconstruction offset and whether reconstruction applies."""
        if not self.rels.valid(orbital.field("partial")):
            return None, True
        if orbital.values.get("partial") is not True:
            return 0, True
        spaces = self._coverage(orbital)
        if len(spaces) > 1:
            return None, False
        if not spaces:
            return None, True
        space = spaces[0]
        omitted_field = space.field("omitted")
        omitted = self.rels.read(omitted_field) if self.ready(omitted_field) else None
        if omitted is not None and "active" in omitted:
            return None, False
        if not self.rels.valid(orbital.field("occupationDefinition")):
            return None, True
        if orbital.values.get("occupationDefinition") != "determinant":
            if not density_ready:
                return None, True
            if ensemble is not None:
                members = self.density_members(ensemble)
                if members is None or not self.rels.valid(ensemble.field("complete")):
                    return None, True
                states = [member for member, _ in members]
            else:
                states = [state] if state is not None else []
            matches = [self._space_stage_matches(orbital, space, item) for item in states]
            if not matches or False in matches:
                return None, False
            if None in matches:
                return None, True
        if omitted is None:
            return None, True
        return self.capacity(orbital) * sum(omitted.get(role, 0) for role in _OCCUPIED), True

    @staticmethod
    def capacity(orbital):
        return 2 if orbital.values.get("spin") == "restricted" else 1

    def electron_counts(self):
        for orbital in self.rels.entries["set"]:
            if not self.report.usable(orbital.path) or orbital.values.get("occupationDefinition") == "unavailable":
                continue
            at = orbital.field("occupations")
            certificate = ("checks", "electronCounts", orbital.values.get("id"))
            count_ready = self.ready(at, certificate)
            stored = self.rels.read(certificate)
            if not self.unverified_if("electron-count-sum", at, has_input=count_ready):
                visible = math.fsum(orbital.values["occupations"])
                self.check("electron-count-sum", at, abs(stored - visible) <= 1e-6,
                           f"Stored {stored:.17g}, occupation sum {visible:.17g}.")
            spin = orbital.values.get("spin")
            if self.version == 1 or spin == "beta":
                # Legacy certificates have no inputs. Paired totals are checked on alpha.
                self.unverified_if("electron-count-total", at, has_input=count_ready)
                continue
            density_path = orbital.field("density")
            density_ready = self.rels.valid(density_path, subtree=True) and all(
                self.report.usable(reference.field) for reference in self.rels.references
                if reference.kind == "set-density" and reference.source == orbital.path
            )
            state, ensemble = self.density(self.rels.read(density_path) if density_ready else None)
            total, spin_difference, total_applies = self.expected_electrons(state, ensemble)
            omitted, omitted_applies = self._omitted_count(orbital, state, ensemble, density_ready=density_ready)
            applies = total_applies and omitted_applies
            has_input = count_ready and density_ready and total is not None and omitted is not None
            partner_count = 0
            if spin == "alpha":
                partner_field = orbital.field("partner")
                partner = self.indexed("set", orbital.values.get("partner")) if self.ready(partner_field) else None
                if partner is None:
                    applies = applies and "partner" in orbital.values
                    has_input = False
                else:
                    partner_omitted, partner_applies = self._omitted_count(
                        partner, state, ensemble, density_ready=density_ready,
                    )
                    count_path = ("checks", "electronCounts", partner.values["id"])
                    applies = applies and partner_applies
                    partner_ready = self.ready(partner.field("occupations"), count_path) and partner_omitted is not None
                    has_input = has_input and partner_ready
                    if partner_ready:
                        partner_count = self.rels.read(count_path) + partner_omitted
            if self.unverified_if("electron-count-total", at, applies=applies, has_input=has_input):
                continue
            actual = stored + omitted
            difference_ok = spin_difference is None or spin != "alpha" or abs(actual - partner_count - spin_difference) <= 1e-6
            actual += partner_count
            self.check("electron-count-total", at, abs(total - actual) <= 1e-6 and difference_ok,
                       f"Expected {total:.17g}, reconstructed {actual:.17g}, spin difference agrees: {difference_ok}.")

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
                self.unverified_if("gradient-probe", at, has_input=False)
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
                    self.unverified_if("display-energy", at, has_input=False)
                else:
                    stored, expected = item.values["energy"], value.values["value"]
                    self.check("display-energy", at, stored == expected,
                               f"Display energy {stored:.17g}, named record {expected:.17g}.")
            for total in records.values():
                if "components" not in total.values:
                    continue
                at = total.field("value")
                if not self.ready(total.field("components"), at):
                    self.unverified_if("energy-components", at, has_input=False)
                    continue
                ids = total.values["components"]
                if not all(key in records and self.ready(records[key].field("value")) for key in ids):
                    self.unverified_if("energy-components", at, has_input=False)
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
            gauge_valid = self.rels.valid(item.field("gauge"))
            applies = not (gauge_valid and item.values.get("gauge") in ("velocity", "mixed"))
            if self.unverified_if("oscillator-strength", at, applies=applies, has_input=gauge_valid):
                continue
            left, right = (self.indexed("state", item.values.get(key)) for key in ("from", "to"))
            if left is None or right is None or not self.ready(at, item.field("dipole")) or (
                "dipoleImag" in item.values and not self.ready(item.field("dipoleImag"))
            ):
                self.unverified_if("oscillator-strength", at, has_input=False)
                continue
            gap = self._transition_gap(item, left, right)
            if gap is None:
                self.unverified_if("oscillator-strength", at, has_input=False)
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
        flattened = modes.reshape(len(modes), -1)
        if np.max(np.abs(flattened)) > 2.0**250:
            norms = np.hypot.reduce(flattened, axis=1)
        else:
            norms = np.linalg.norm(flattened, axis=1)
        delta = float(np.max(np.abs(norms - 1)))
        self.check("mode-norm", at, delta <= 1e-9, f"Largest Euclidean norm deviation {delta:.17g}, limit 1e-9.")
        if not real.all():
            ghost_max = float(np.max(np.abs(modes[:, ~real]), initial=0))
            self.check("ghost-modes", at, ghost_max <= 1e-12, f"Largest ghost component {ghost_max:.17g}, limit 1e-12.")
        projected_usable = self.rels.valid(("vibrations", "rigidMotionsProjected"))
        rigid_applies = real.all() or not projected_usable or item.get("rigidMotionsProjected") is True
        if not self.ready(("structure", "masses")):
            self.unverified_if("mode-orthogonality", at, has_input=False)
            self.unverified_if("mode-rigid-motion", at, applies=rigid_applies, has_input=False)
            return
        masses = np.asarray(self.structure["masses"], dtype=float)[real]
        weighted = mass_weighted_modes(modes[:, real].reshape(len(modes), -1), np.repeat(np.sqrt(masses), 3))
        lengths = np.linalg.norm(weighted, axis=1)
        if len(masses) == 0 or np.any(lengths == 0):
            self.unverified_if("mode-orthogonality", at, applies=False)
            self.unverified_if("mode-rigid-motion", at, applies=False)
            return
        normalized = weighted / lengths[:, None]
        deviations = np.triu(np.abs(normalized @ normalized.T), 1)
        largest = float(deviations.max(initial=0))
        self.check("mode-orthogonality", at, largest <= 1e-6,
                   f"Largest mass-weighted overlap {largest:.17g}, limit 1e-6.")
        if self.unverified_if("mode-rigid-motion", at, applies=rigid_applies,
                              has_input=real.all() or projected_usable):
            return
        try:
            rigid = rigid_motion_basis(np.asarray(self.positions, dtype=float)[real], masses)
            contamination = float(np.linalg.norm(normalized @ rigid, axis=1).max(initial=0))
        except np.linalg.LinAlgError:
            contamination = math.nan
        self.check("mode-rigid-motion", at, math.isfinite(contamination) and contamination <= 1e-6,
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
            self.unverified_if("sector-bookkeeping", at, has_input=False)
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
            if self._missing_sector(item):
                self.unverified_if("state-spin", item.field("twiceMs"), has_input=False)
                continue
            spin = item.values["twiceMs"]
            multiplicity = item.values.get("multiplicity")
            n = math.fsum(self.charge) - self.structure["charge"] if "charge" in self.structure else None
            valid = (n is None or spin % 2 == n % 2) and (
                not self.ready(item.field("multiplicity")) or abs(spin) <= multiplicity - 1
            )
            at = item.field("twiceMs")
            if valid and n is None:
                self.unverified_if("state-spin", at, has_input=False)
            else:
                self.check("state-spin", at, valid,
                           f"Structure electrons {n}, twiceMs {spin}, multiplicity {multiplicity}.")

    def ensembles(self):
        for item in self.rels.entries["ensemble"]:
            at = item.field("members")
            if not self.ready(at):
                self.unverified_if("ensemble-weights", at, has_input=False)
                continue
            members = self.rels.at(at)
            if any(not self.ready(member.field("weight"), member.field("state")) for member in members):
                self.unverified_if("ensemble-weights", at, has_input=False)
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

    def _spectrum_total(self, state, ensemble, space):
        if state is not None:
            return self._active_total(state), "sector" in state.values
        if ensemble is None:
            return None, True
        complete = ensemble.field("complete")
        if self.ready(complete) and ensemble.values["complete"] is False:
            return None, False
        members = self.density_members(ensemble)
        if members is None or not self.rels.valid(complete):
            return None, True
        terms = []
        for state, weight in members:
            sector = self.state_sector(state)
            if "sector" not in state.values or (sector is not None and sector.values.get("space") != space):
                return None, False
            terms.append((self._active_total(state, space), weight))
        if any(total is None for total, _ in terms):
            return None, True
        return math.fsum(total * weight for total, weight in terms), True

    def spectra(self):
        for item in self.rels.entries["spectrum"]:
            at = item.field("occupations")
            space = self.indexed("space", item.values.get("space"))
            if not self.ready(at, item.field("density")) or space is None:
                self.unverified_if("spectrum", at, has_input=False)
                continue
            orbital = self.indexed("set", space.values.get("set"))
            if orbital is None:
                self.unverified_if("spectrum", at, has_input=False)
                continue
            cap = self.capacity(orbital)
            values = item.values["occupations"]
            valid = all(-1e-6 <= n <= cap + 1e-6 for n in values) and all(
                a + 1e-6 >= b for a, b in zip(values, values[1:])
            )
            state, ensemble = self.density(item.values["density"])
            total, applies = self._spectrum_total(state, ensemble, space.values.get("id"))
            summed = math.fsum(values)
            if not valid or (total is not None and abs(summed - total) > 1e-6):
                self.check("spectrum", at, False, f"Occupations {values!r}, capacity {cap}, sum {summed:.17g}, expected {total}.",
                           owner=item.path)
            elif not self.unverified_if("spectrum", at, applies=applies, has_input=total is not None):
                self.check("spectrum", at, True)

    def configurations(self):
        for state in self.rels.entries["state"]:
            at = state.field("configurations")
            if not self.ready(at):
                continue
            if self._missing_sector(state):
                self.unverified_if("configurations", at, has_input=False)
                continue
            config = state.values["configurations"]
            entries = self.rels.at(at + ("entries",))
            counts, spins = set(), set()
            for entry in entries:
                values = entry.values["occupation"]
                counts.add(values.count("2") * 2 + sum(values.count(symbol) for symbol in "ab1"))
                spins.add(values.count("a") - values.count("b"))
            sector = self.state_sector(state)
            spin_owner = state if sector is None else sector
            orbital = self.indexed("set", config["set"])
            compare_spin = spins and orbital is not None and orbital.values.get("spin") not in ("spinor", "general")
            if compare_spin and not self.rels.valid(spin_owner.field("twiceMs")):
                self.unverified_if("configurations", at, has_input=False)
                continue
            spin = spin_owner.values.get("twiceMs")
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
            count_ok = len(counts) <= 1 and (expected is None or not counts or counts == {expected})
            spin_ok = not compare_spin or spin is None or spins == {spin}
            valid = count_ok and spin_ok and abs(weights - stored) <= 1e-8 and stored <= 1 + 1e-8
            self.check("configurations", at, valid,
                       f"Counts {sorted(counts)!r}, expected {expected}, twiceMs {sorted(spins)!r}, expected {spin}, "
                       f"weight sum {weights:.17g}, represented weight {stored:.17g}.", owner=at)

    def properties(self):
        groups = defaultdict(list)
        for item in self.rels.entries["property"]:
            field = item.values
            name = field.get("property")
            if not isinstance(name, str) or _property_schema(self.rels, name) is None:
                continue
            at = item.field("values")
            if not self.ready(at):
                continue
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
                if not self.ready(reference) or not all(
                    self.rels.valid(item.field(key)) for key in ("state", "ensemble")
                ):
                    self.unverified_if("charge-sum", at, has_input=False)
                    continue
                expected, _, applies = self.expected_electrons(state, ensemble)
                if not self.unverified_if("charge-sum", at, applies=applies, has_input=expected is not None):
                    actual, total = math.fsum(values), math.fsum(self.charge) - expected
                    self.check("charge-sum", at, abs(actual - total) <= 1e-6,
                               f"Atomic charge sum {actual:.17g}, expected {total:.17g}.")
            if name in _CORRELATION_PROPERTIES and field.get("measure") == "cumulant-norm-v1":
                group_fields = ("state", "stage", "set", "rows")
                if not all(self.rels.valid(item.field(key), subtree=True) for key in group_fields):
                    self.unverified_if("correlation-bound", at, has_input=False)
                    continue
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
                    self.unverified_if("correlation-bound", at, has_input=False)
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
                self.unverified_if("role-occupations", at, has_input=False)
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
                self.unverified_if("embedding-coverage", at, has_input=False)
                continue
            real = {index for index, real in enumerate(self.real) if real}
            covered = {atom for fragment in self.rels.at(at) for atom in fragment.values["atoms"]}
            missing = sorted(real.difference(covered))
            self.check("embedding-coverage", at, not missing, f"Real centers outside all fragments: {missing!r}.")

    def _apply_failures(self):
        for name, path, message, owner in self.failures:
            invariant_failure(self.rels, name, path, message, owner=owner, version=self.version)
        self.failures.clear()

    def run(self):
        self.spaces()
        for item in self.rels.entries["sector"]:
            self.sector(item)
        # The sector checks share the same inputs. Their rejections take
        # effect before checks on values that refer to those sectors.
        self._apply_failures()
        contain_references(self.rels)

        self.nucleus()
        self.electron_counts()
        AOCertificate(self).run()
        self.gradients()
        self.energies()
        self.transitions()
        self.modes()
        self.state_spins()
        self.ensembles()
        self.spectra()
        self.configurations()
        self.properties()
        self.occupation_roles()
        self.embeddings()
        # Keep same-field checks independent, including those on AO data
        # and vibration modes. Display containment follows their outcomes.
        self._apply_failures()

def mass_weighted_modes(modes, weights):
    """Return rows proportional to the mass-weighted modes without overflow."""
    import numpy as np

    magnitudes = np.max(np.abs(modes), axis=1, initial=0)
    limits = (np.min(weights, initial=1), np.max(weights, initial=1),
              np.min(magnitudes, where=magnitudes != 0, initial=1), np.max(magnitudes, initial=1))
    if min(limits) >= 2.0**-250 and max(limits) <= 2.0**250:
        return modes * weights
    mode_mantissa, mode_exponent = np.frexp(modes)
    weight_mantissa, weight_exponent = np.frexp(weights)
    mantissa = mode_mantissa * weight_mantissa
    exponent = mode_exponent + weight_exponent
    # Normalize each row by the exponent of its largest weighted component.
    # Ignore zero components and leave an all-zero mode available for the
    # caller's precondition check.
    row_scale = np.max(exponent, axis=1, where=mantissa != 0, initial=-2048, keepdims=True)
    shifted = np.where(mantissa != 0, exponent - row_scale, 0)
    return np.ldexp(mantissa, shifted)


def rigid_motion_basis(positions, masses):
    """Orthonormal mass-weighted translations and rotations about the COM."""
    import numpy as np

    position_scale = 1.0
    weights = np.sqrt(masses)[:, None]
    largest_position = float(np.max(np.abs(positions), initial=0))
    largest_mass = float(np.max(masses, initial=0))
    # Leave room for the products, sums and squares in the decomposition.
    # Scale all six columns by the same factor to preserve the SVD rank cut.
    if max(largest_position, largest_mass) > 2**250:
        position_scale = max(1.0, largest_position)
        positions = positions / position_scale
        masses = masses / largest_mass
        weights = weights / math.sqrt(largest_mass)
    center = np.average(positions, axis=0, weights=masses)
    centered = positions - center
    axes = np.eye(3)
    translations = [(weights * axis / position_scale).ravel() for axis in axes]
    rotations = [(weights * np.cross(axis, centered)).ravel() for axis in axes]
    vectors, singular, _ = np.linalg.svd(np.column_stack(translations + rotations), full_matrices=False)
    if not np.all(np.isfinite(singular)) or not np.all(np.isfinite(vectors)):
        raise np.linalg.LinAlgError("The rigid-motion decomposition is not finite.")
    return vectors[:, singular > 1e-8 * singular[0]]
