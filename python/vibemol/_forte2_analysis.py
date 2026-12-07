"""Optional results v2 analysis from Forte2's published values."""

from math import fsum


_BLOCKS = {"spectra", "configurations", "charges", "quadrupole", "correlation"}
_MEASURE = "cumulant-norm-v1"


def _spectra(doc, driver, stage):
    solver = getattr(driver, "ci_solver", None)
    if solver is None:
        raise ValueError("Occupation spectra require a Forte2 active-space solver.")
    space, = doc["orbitals"]["spaces"]
    rows = []
    for state in doc["states"]:
        index = state["index"]
        rows.append({
            "id": f"spectrum-state-{index}", "density": {"state": index},
            "space": space["id"], "stage": stage, "occupations": solver.nat_occs[:, index].tolist(),
        })
    if solver.nat_occs_avg is not None:
        ensemble, = doc["stateAveraging"]
        rows.append({
            "id": "spectrum-ensemble", "density": {"ensemble": ensemble["id"]},
            "space": space["id"], "stage": stage, "occupations": solver.nat_occs_avg.tolist(),
        })
    doc["orbitals"]["spectra"] = rows
    doc.setdefault("blockRevisions", {})["orbitals.spectra"] = 1


def _active_rows(doc, driver):
    orbital = doc["orbitals"]["sets"][0]
    indices = driver.mo_space.active_indices
    if orbital.get("partial"):
        mapping = {index: row for row, index in enumerate(sorted(indices))}
        return [mapping[index] for index in indices]
    return list(indices)


def _configurations(doc, driver):
    solver = getattr(driver, "ci_solver", None)
    if solver is None:
        raise ValueError("Leading configurations require a Forte2 active-space solver.")
    orbital = doc["orbitals"]["sets"][0]
    rows = _active_rows(doc, driver)
    entries_by_root = solver.get_top_determinants(n=5)
    for state in doc["states"]:
        entries = []
        for determinant, coefficient in entries_by_root[state["index"]]:
            occupation = determinant.str(len(rows))[1:-1]
            if solver.two_component:
                occupation = occupation.replace("a", "1")
            entry = {"occupation": occupation, "weight": float(abs(coefficient)**2),
                     "coefficient": float(coefficient.real)}
            if solver.two_component:
                entry["coefficientImag"] = float(coefficient.imag)
            entries.append(entry)
        state["configurations"] = {
            "set": orbital["id"], "rows": rows, "basis": "determinant", "entries": entries,
            "representedWeight": fsum(entry["weight"] for entry in entries), "truncation": "top 5 by weight",
        }
    doc.setdefault("blockRevisions", {})["states.configurations"] = 1


def _density_ao(driver, root):
    import numpy as np
    from forte2.scf import RHF

    solver = getattr(driver, "ci_solver", None)
    if solver is None:
        if driver.two_component:
            aa, ab, ba, bb = driver.D
            return np.block([[aa, ab], [ba, bb]]).conj()
        if isinstance(driver, RHF):
            return 2 * driver.D[0]
        return sum(driver.D)
    c, = driver.mos.C
    active, core = c[:, driver.mo_space.active_indices], c[:, driver.mo_space.docc_indices]
    spin_type = "so" if solver.two_component else "sf"
    capacity = 1 if solver.two_component else 2
    density = driver.make_rdm(root, order=1, spin_type=spin_type)
    return active.conj() @ density @ active.T + capacity * (core.conj() @ core.T)


def _state_properties(doc, driver, reference, stage, options):
    from forte2.props import get_1e_property, mulliken_population
    from forte2.props.props import iao_partial_charge
    from forte2.orbitals.iao import IAO
    from forte2.scf import RHF

    system = driver.system
    iao = None
    if "charges" in options:
        if not isinstance(reference, RHF):
            raise ValueError("The Forte2 IAO charge analysis requires a closed-shell RHF reference.")
        iao = IAO(system, reference.mos.C[0][:, :reference.ndocc])
    entries = doc.setdefault("properties", {}).setdefault("entries", [])
    for state in doc["states"]:
        root = state["index"]
        density = _density_ao(driver, root)
        owner = {"state": root, "stage": stage}
        if iao is not None:
            _, mulliken = mulliken_population(system, density)
            _, iao_charges = iao_partial_charge(system, iao.make_sf_1rdm(density))
            entries.extend((
                {"property": "charges.mulliken", **owner, "values": mulliken.real.tolist()},
                {"property": "charges.iao", **owner, "values": iao_charges.real.tolist()},
            ))
        if "quadrupole" in options:
            quadrupole = get_1e_property(system, density, "quadrupole", unit="au")
            entry = {"property": "quadrupole.traceless", **owner, "values": quadrupole.real.tolist()}
            if system.x2c.x2c_type is not None:
                entry["pictureChange"] = False
            entries.append(entry)
    doc.setdefault("blockRevisions", {})["properties.entries"] = 1


def _correlation_entries(analysis, owner):
    return [
        {"property": "correlation.total", **owner, "values": float(analysis.total_correlation)},
        {"property": "correlation.orbital", **owner, "values": analysis.M1.tolist()},
        {"property": "correlation.pair", **owner, "values": analysis.M2.tolist()},
    ]


def _pair_from_rotated_cumulant(cumulant, rotation):
    import numpy as np

    aa, ab, bb = (
        np.abs(np.einsum("pqrs,pi,qj,rk,sl->ijkl", block, rotation, rotation, rotation, rotation, optimize=True))**2
        for block in cumulant
    )
    spin_sum = (aa + bb + ab + ab.swapaxes(0, 1) + ab.swapaxes(2, 3)
                + ab.swapaxes(0, 1).swapaxes(2, 3)) / 4
    pair = (4 * np.einsum("iiij->ij", spin_sum) + 2 * np.einsum("iijj->ij", spin_sum)
            + 4 * np.einsum("ijij->ij", spin_sum) + 4 * np.einsum("ijjj->ij", spin_sum))
    np.fill_diagonal(pair, 0)
    return pair


def _verify_orientation(original, rotated, rows, overlap, cumulant, exported_pair):
    import numpy as np

    old = np.asarray(original["coefficients"])[rows].T
    new = np.asarray(rotated["coefficients"])[rows].T
    rotation = old.T @ overlap @ new
    span_error = np.max(np.abs(rotation.T @ rotation - np.eye(len(rows))))
    if not span_error <= 1e-10:
        raise ValueError(f"Correlation orientation for {rotated['id']}: orthogonality residual {span_error:.17g}.")
    difference = np.abs(_pair_from_rotated_cumulant(cumulant, rotation) - exported_pair)
    index = np.unravel_index(np.argmax(difference), difference.shape)
    if not difference[index] <= 1e-8:
        raise ValueError(f"Correlation orientation for {rotated['id']}: M2{index} residual {difference[index]:.17g}.")


def _correlation(doc, driver, stage, overlap):
    import numpy as np
    from forte2.props.mutual_correlation import MutualCorrelationAnalysis

    original = doc["orbitals"]["sets"][0]
    solver = getattr(driver, "ci_solver", None)
    if solver is None or original["spin"] != "restricted":
        raise ValueError("Mutual correlation requires a Forte2 active-space solver with restricted orbitals.")
    if overlap is None:
        raise ValueError("Mutual correlation requires the AO-overlap certificate.")
    size = len(original["coefficients"][0])
    row, column = np.tril_indices(size)
    metric = np.empty((size, size))
    metric[row, column] = metric[column, row] = overlap["lower"]
    rows = _active_rows(doc, driver)
    properties = doc.setdefault("properties", {}).setdefault("entries", [])
    for state in doc["states"]:
        index = state["index"]
        sector, root = solver.sa_info.absolute_root_map[index]
        analysis = MutualCorrelationAnalysis(driver, root=root, sub_solver_index=sector)
        owner = {"state": index, "stage": stage, "set": original["id"], "rows": rows, "measure": _MEASURE}
        original_entries = _correlation_entries(analysis, owner)
        cumulant = tuple(block.copy() for block in (analysis.λaa, analysis.λab, analysis.λbb))
        rotation = analysis.optimize_orbitals(seed=1023)
        coefficients = np.asarray(original["coefficients"])
        coefficients[rows] = rotation.T @ coefficients[rows]
        rotated = {
            "id": f"max-correlated-{index}", "kind": "other", "spin": "restricted", "stage": stage,
            "label": f"Correlation-optimized orbitals for {state['label']}", "coefficients": coefficients.tolist(),
            "occupationDefinition": "unavailable", "energyDefinition": "unavailable",
        }
        if original.get("partial"):
            rotated["partial"] = True
        rotated_entries = _correlation_entries(analysis, {**owner, "set": rotated["id"]})
        _verify_orientation(original, rotated, rows, metric, cumulant, rotated_entries[-1]["values"])
        doc["orbitals"]["sets"].append(rotated)
        properties.extend((*original_entries, *rotated_entries))
    doc.setdefault("blockRevisions", {})["properties.entries"] = 1


def add_analysis(doc, driver, reference, stage, options, overlap):
    names = set(options)
    unknown = names - _BLOCKS
    if unknown:
        raise ValueError(f"Unknown Forte2 analysis options: {', '.join(sorted(unknown))}.")
    if "spectra" in names:
        _spectra(doc, driver, stage)
    if "configurations" in names:
        _configurations(doc, driver)
    if names & {"charges", "quadrupole"}:
        _state_properties(doc, driver, reference, stage, names)
    if "correlation" in names:
        _correlation(doc, driver, stage, overlap)
