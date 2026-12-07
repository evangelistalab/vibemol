"""Write and check a Results v2 certificate using Forte2's own AO basis."""

from math import fsum
from sys import float_info


_PROBE_SEED = 84729


def real_scalar(value):
    if value.imag != 0:
        raise ValueError(f"Expected a real Forte2 energy or strength, got {value!r}.")
    return float(value.real)


def _probe_points(positions):
    import numpy as np

    rng = np.random.default_rng(_PROBE_SEED)
    count = max(24 - len(positions), len(positions))
    centers = np.arange(count) % len(positions)
    offsets = rng.normal(scale=0.9, size=(count, 3))
    # Give every center an off-center probe in the coverage interval.
    lengths = np.linalg.norm(offsets, axis=1)
    offsets *= (np.clip(lengths, 0.2, 3) / lengths)[:, None]
    return np.concatenate([positions, positions[centers] + offsets])


def _probed_rows(occupations, coefficients, angular_momenta):
    import numpy as np

    occupied = np.flatnonzero(occupations > 1e-6)
    virtual = np.flatnonzero(occupations <= 1e-6)
    rows = set(occupied[-8:]) | set(virtual[:4])
    for l in np.unique(angular_momenta):
        weights = (abs(coefficients[:, angular_momenta == l]) ** 2).sum(axis=1)
        rows.add(np.argmax(weights))
    return sorted(map(int, rows))


def _basis_probes(doc, system):
    import numpy as np
    from forte2.lib.ints import basis_at_points

    points = _probe_points(system.atomic_positions)
    ao_values = basis_at_points(system.basis, points.tolist())
    angular_momenta = np.repeat(
        [shell["l"] for shell in doc["basis"]["shells"]],
        [2 * shell["l"] + 1 for shell in doc["basis"]["shells"]],
    )
    entries, values = [], []
    for orbital in doc["orbitals"]["sets"]:
        coefficients = _coefficients(orbital)
        two_component = orbital["spin"] in ("spinor", "general")
        momenta = np.tile(angular_momenta, 2) if two_component else angular_momenta
        rows = _probed_rows(np.asarray(orbital.get("occupations", ())), coefficients, momenta)
        entries.extend({"set": orbital["id"], "index": row} for row in rows)
        if two_component:
            alpha, beta = np.split(coefficients[rows], 2, axis=1)
            alpha, beta = alpha @ ao_values.T, beta @ ao_values.T
            components = (alpha.real, alpha.imag, beta.real, beta.imag) if orbital["spin"] == "spinor" else (alpha, beta)
            values.extend(np.stack(components, axis=-1).tolist())
        else:
            values.extend((coefficients[rows] @ ao_values.T).tolist())
    return {"points": points.tolist(), "orbitals": entries, "values": values}


def certificate(doc, system, *, probes, ao_overlap):
    result = {
        "nuclearRepulsion": float(system.nuclear_repulsion),
        "electronCounts": {orbital["id"]: fsum(orbital["occupations"])
                           for orbital in doc["orbitals"]["sets"] if "occupations" in orbital},
    }
    if system.use_gaussian_charges:
        result["nuclearRepulsionInteraction"] = "gaussian"
    if probes:
        result["probes"] = _basis_probes(doc, system)
    if ao_overlap is not None:
        result["aoOverlap"] = ao_overlap
    return result


def ao_overlap_record(metric):
    import numpy as np

    return {"lower": metric[np.tril_indices(len(metric))].tolist()}


def add_gradient_probe(doc, method, energy_id):
    import numpy as np
    from forte2.base_classes.rebuild import rebuild_method_chain

    states = [state for state in doc["states"] if state.get("gradientOf") == energy_id]
    for state in states:
        gradient = np.asarray(state["gradient"])
        norm = np.linalg.norm(gradient)
        if norm >= 1e-4:
            break
    else:
        return
    direction = gradient / norm
    step = 1e-3
    energies = []
    for sign in (1, -1):
        coordinates = method.system.atomic_positions + sign * step * direction
        displaced = method.system.with_geometry(coordinates, unit="bohr")
        rebuilt = rebuild_method_chain(method, displaced).run()
        if not rebuilt.converged:
            raise ValueError("The displaced Forte2 calculation for the gradient probe did not converge.")
        value = rebuilt.E_ci[state["index"]] if energy_id == "reference" else rebuilt.E
        if energy_id == "variational":
            value = rebuilt.ci_solver.evar_flat[state["index"]]
        energies.append(real_scalar(value))
    doc["checks"]["gradientProbe"] = {
        "state": state["index"], "direction": direction.ravel().tolist(), "step": step, "energies": energies,
    }


def _coefficients(orbital):
    import numpy as np

    coefficients = np.asarray(orbital["coefficients"])
    if orbital["spin"] == "spinor":
        coefficients = coefficients + 1j * np.asarray(orbital["coefficientsImag"])
    return coefficients


def _check_orbitals(doc, metric, expected_electrons):
    import numpy as np

    count = 0
    capacities = {}
    for i, orbital in enumerate(doc["orbitals"]["sets"]):
        coefficients = _coefficients(orbital)
        if orbital["spin"] in ("spinor", "general"):
            alpha, beta = np.split(coefficients, 2, axis=1)
            gram = alpha.conj() @ metric @ alpha.T + beta.conj() @ metric @ beta.T
        else:
            gram = coefficients @ metric @ coefficients.T
        residual = abs(gram - np.eye(len(gram))).max()
        path = f"$.orbitals.sets[{i}]"
        if not residual <= 1e-8:
            raise ValueError(f"{path}.coefficients: maximum |C·S·Cᵀ − I| is {residual:.17g}.")
        capacity = 2 if orbital["spin"] == "restricted" else 1
        capacities[orbital["id"]] = capacity
        if "occupations" not in orbital:
            continue
        for row, value in enumerate(orbital["occupations"]):
            if not -1e-6 <= value <= capacity + 1e-6:
                raise ValueError(f"{path}.occupations[{row}]: {value:.17g} outside the [0, {capacity}] tolerance.")
        count += doc["checks"]["electronCounts"][orbital["id"]]
    for space in doc["orbitals"].get("spaces", ()):
        omitted = space.get("omitted", {})
        count += capacities[space["set"]] * (omitted.get("core", 0) + omitted.get("frozen_core", 0))
    if abs(count - expected_electrons) > 1e-6:
        raise ValueError(f"$.checks.electronCounts: reconstructed {count:.17g}; Forte2 expects {expected_electrons:.17g}.")


def _check_energy_sums(doc):
    for state_index, state in enumerate(doc["states"]):
        energies = {entry["id"]: entry["value"] for entry in state["energies"]}
        for i, record in enumerate(state["energies"]):
            constituents = record.get("components")
            if constituents is None:
                continue
            values = [energies[key] for key in constituents]
            value = record["value"]
            tolerance = 1e-10 + 4 * (len(values) + 1) * float_info.epsilon * (abs(value) + fsum(map(abs, values)))
            if abs(value - fsum(values)) > tolerance:
                raise ValueError(f"$.states[{state_index}].energies[{i}]: {value:.17g} does not sum {values!r}.")


def _check_transition_gaps(doc, driver):
    transitions = doc.get("transitions")
    if not transitions:
        return
    solver = driver.ci_solver
    energies = {state["index"]: {item["id"]: item["value"] for item in state["energies"]} for state in doc["states"]}
    for i, row in enumerate(transitions):
        pair = (row["from"], row["to"])
        gap = abs(energies[pair[1]][row["gap"]["to"]] - energies[pair[0]][row["gap"]["from"]])
        source_gap = real_scalar(solver.vertical_transition_energies[pair])
        components = (*row["dipole"], *row.get("dipoleImag", ()))
        source_strength = (2 / 3) * source_gap * fsum(value**2 for value in components)
        strength = row["oscillatorStrength"]
        tolerance = 1e-6 * max(source_strength, strength) if max(source_strength, strength) >= 1e-8 else 1e-14
        if abs(source_strength - strength) > tolerance or gap != source_gap:
            raise ValueError(f"$.transitions[{i}]: gap is {gap:.17g}; Forte2 used {source_gap:.17g}. "
                             f"Stored strength {strength:.17g}, expected {source_strength:.17g}.")


def verify_producer(doc, metric, expected_electrons, driver):
    _check_orbitals(doc, metric, expected_electrons)
    _check_energy_sums(doc)
    _check_transition_gaps(doc, driver)
    hessian = doc.get("vibrations", {}).get("hessian")
    if hessian is not None:
        import numpy as np

        matrix = np.asarray(hessian)
        if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
            raise ValueError("$.vibrations.hessian: expected a square Cartesian matrix.")
        residual = abs(matrix - matrix.T).max()
        limit = 1e-12 * max(1, abs(matrix).max())
        if not residual <= limit:
            raise ValueError(f"$.vibrations.hessian: maximum asymmetry {residual:.17g}, limit {limit:.17g}.")
