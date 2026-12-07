"""Map executed Forte2 calculations to Results v2."""

from collections import Counter
from datetime import datetime, timezone
from itertools import zip_longest
from operator import index

from . import __version__
from . import forte2 as adapter
from ._forte2_analysis import add_analysis
from ._forte2_certificate import add_gradient_probe, ao_overlap_record, certificate, real_scalar, verify_producer
from .results import _UNITS, validate


_DSRG_LABELS = {
    "fixed": "fixed reference",
    "relaxed": "relaxed",
    "final-cycle": "fixed reference, final cycle",
}

_FINAL_ORBITALS = {
    "original": ("other", "density-diagonal"),
    "semicanonical": ("semicanonical", "density-diagonal"),
    "natural": ("natural", "block-natural"),
}


def _relaxation_settings(method):
    mode = method.relax_reference
    if isinstance(mode, str):
        mode = mode.lower()
    elif mode is True or mode > 2:
        mode = "iterate"
    else:
        mode = ("none", "once", "twice")[mode]
    # History has one entry per completed Hbar diagonalization. The allocated
    # relax_energies array also contains unused rows and the initial fixed value.
    return {
        "flowParameter": float(method.flow_param), "referenceRelaxation": mode,
        "relaxationIterations": len(method.relax_eigvals_history),
    }


def _stages(leaf):
    from forte2.base_classes.rebuild import list_method_chain
    from forte2.dsrg import DSRG_MRPT2

    records, ids, counts = [], {}, Counter()
    for method in list_method_chain(leaf):
        name = type(method).__name__
        base = name.lower()
        counts[base] += 1
        stage_id = base if counts[base] == 1 else f"{base}-{counts[base]}"
        record = {"id": stage_id, "method": name}
        if records:
            record["parent"] = records[-1]["id"]
        if hasattr(method, "converged"):
            record["converged"] = bool(method.converged)
        params = method.system.x2c
        if params.x2c_type is not None:
            hamiltonian = {"relativistic": "X2C", "spin": {"sf": "spin-free", "so": "spin-orbit"}[params.x2c_type],
                           "decoupling": params.x2c_model}
            if params.snso_type is not None:
                hamiltonian["twoElectronSpinOrbit"] = params.snso_type
            record["hamiltonian"] = hamiltonian
        if isinstance(method, DSRG_MRPT2):
            record["settings"] = _relaxation_settings(method)
        elif hasattr(method, "ci_solver"):
            record["solver"] = type(method.ci_solver).__name__
        records.append(record)
        ids[id(method)] = stage_id
    return records, ids


def _source(method):
    from forte2 import __version__ as forte_version

    system = method.system
    bases = []
    for role, basis in (("orbital", system.basis), ("auxiliary", system.auxiliary_basis),
                        ("minimal", system.minao_basis)):
        if basis is not None and basis.name:
            bases.append({"role": role, "name": basis.name})
    if system.cholesky_tei:
        integrals = {"approximation": "cholesky", "threshold": float(system.cholesky_tol)}
    else:
        integrals = {"approximation": "density-fitting" if system.auxiliary_basis is not None else "exact"}
    return {
        "program": "Forte2", "programVersion": forte_version, "method": type(method).__name__,
        "producer": f"vibemol-widget {__version__}", "created": datetime.now(timezone.utc).isoformat(),
        "basisSets": bases, "integrals": integrals, "pointGroup": system.point_group,
    }


def _total(record_id, stage, value, *, label=None, components=None):
    record = {"id": record_id, "stage": stage, "kind": "total", "value": real_scalar(value)}
    if label is not None:
        record["label"] = label
    if components is not None:
        record["components"] = components
    return record


def _state(root, label, records, display):
    return {
        "index": root, "label": label, "energy": next(row["value"] for row in records if row["id"] == display),
        "energies": records, "displayEnergy": display,
    }


def _roots(requested, count):
    rows = list(range(count)) if requested is None else [index(root) for root in requested]
    if not rows or len(set(rows)) != len(rows) or any(not 0 <= value < count for value in rows):
        raise ValueError(f"Expected distinct roots in the range 0–{count - 1}.")
    return rows


def _scf_sets(method, stage):
    from forte2.scf import GHF, ROHF, UHF

    if isinstance(method, UHF):
        occupations = ([1] * method.aocc + [0] * method.auocc, [1] * method.bocc + [0] * method.buocc)
        spins = ("alpha", "beta")
    elif isinstance(method, GHF):
        occupations = ([1] * method.nocc + [0] * method.nuocc,)
        spins = ("spinor",)
    else:
        occupations = ([2] * method.ndocc + [1] * getattr(method, "nsocc", 0) + [0] * method.nuocc,)
        spins = ("restricted",)
    sets = []
    for spin, c, eps, occ, symmetry in zip(
        spins, method.mos.C, method.eps, occupations, method.mos.irrep_labels, strict=True,
    ):
        record = {
            "id": spin, "kind": "canonical", "spin": spin, "stage": stage, "reference": type(method).__name__,
            "coefficients": c.T.real.tolist(), "energies": eps.tolist(), "occupations": occ, "symmetries": list(symmetry),
            "occupationDefinition": "determinant", "energyDefinition": "fock-eigenvalue",
        }
        if spin in ("alpha", "beta"):
            record.update(group="unrestricted", partner="beta" if spin == "alpha" else "alpha")
        elif spin == "spinor":
            record["coefficientsImag"] = c.T.imag.tolist()
        if isinstance(method, ROHF):
            record["label"] = "ROHF effective Fock eigenvalues"
        sets.append(record)
    return sets


def _partition(space, retained, *, limits, optimizer):
    roles = [
        ("frozen_core", "frozen_core", space.frozen_core_indices),
        ("core", "core", space.core_indices),
        *((f"gas{i}", "active", rows) for i, rows in enumerate(space.active_orbitals, start=1)),
        ("virtual", "virtual", space.virtual_indices),
        ("frozen_virtual", "frozen_virtual", space.frozen_virtual_indices),
    ]
    remap = {row: i for i, row in enumerate(retained)}
    record = {"id": "active-space", "set": "active-space", "type": "CAS" if space.ngas == 1 and not limits else "GAS",
              "subspaces": []}
    omitted = {}
    for name, role, rows in roles:
        visible = sorted(remap[row] for row in rows if row in remap)
        if visible:
            record["subspaces"].append({"id": name, "role": role, "orbitals": visible})
        if len(visible) != len(rows):
            omitted[role] = len(rows) - len(visible)
    if omitted:
        record["omitted"] = omitted
    if optimizer is not None:
        settings = {}
        if optimizer.active_frozen_orbitals:
            settings["frozenRows"] = sorted(remap[row] for row in optimizer.active_frozen_orbitals)
        if optimizer.freeze_inter_gas_rots:
            settings["interActiveRotations"] = False
        if settings:
            record["optimization"] = settings
    return record


def _active_set(driver, perturbation, reference, stage, orbital_rows):
    import numpy as np
    from forte2.mcopt import MCOptimizer

    provider = perturbation if perturbation is not None else driver
    space = provider.mo_space
    c, = provider.mos.C
    density = driver.make_average_rdm(1)
    two_component = driver.ci_solver.two_component
    occupations = np.zeros(c.shape[1], dtype=float)
    occupations[space.docc_indices] = 1 if two_component else 2
    occupations[space.active_indices] = np.diag(density).real
    fock = provider.system.fock_builder.build_generalized_fock(
        C_core=c[:, space.docc_indices], C_act=c[:, space.active_indices],
        g1=density, hcore=provider.system.ints_hcore(),
    )
    energies = np.einsum("mi,mn,ni->i", c.conj(), fock, c).real
    retained = sorted(space.active_indices) if orbital_rows == "active" else list(range(c.shape[1]))
    kind, definition = _FINAL_ORBITALS[driver.final_orbitals]
    if perturbation is not None and _relaxation_settings(perturbation)["relaxationIterations"]:
        kind, definition = "other", "density-diagonal"
    record = {
        "id": "active-space", "kind": kind, "spin": "spinor" if two_component else "restricted", "stage": stage,
        "reference": type(reference).__name__, "label": "Generalized Fock diagonal",
        "coefficients": c[:, retained].T.real.tolist(), "energies": energies[retained].tolist(),
        "occupations": occupations[retained].tolist(),
        "symmetries": [provider.mos.irrep_labels[0][row] for row in retained],
        "density": {"ensemble": "state-average"},
        "occupationDefinition": definition, "energyDefinition": "generalized-fock-diagonal",
    }
    if two_component:
        record["coefficientsImag"] = c[:, retained].T.imag.tolist()
    if len(retained) < c.shape[1]:
        record["partial"] = True
    limits = any(item.gas_min or item.gas_max for item in driver.ci_solver.sa_info.states)
    partition = _partition(space, retained, limits=limits, optimizer=driver if isinstance(driver, MCOptimizer) else None)
    return record, partition


def _sectors(info, stage, *, two_component):
    sectors = []
    for i, state in enumerate(info.states):
        record = {
            "id": f"sector-{i + 1}", "space": "active-space", "stage": stage, "electrons": state.nel,
        }
        if not two_component:
            record.update(multiplicity=state.multiplicity, twiceMs=state.twice_ms)
        if state.symmetry_label is not None:
            record["symmetry"] = state.symmetry_label
        limits = []
        for j, (minimum, maximum) in enumerate(zip_longest(state.gas_min, state.gas_max), start=1):
            row = {"subspace": f"gas{j}"}
            if minimum is not None:
                row["minElectrons"] = minimum
            if maximum is not None:
                row["maxElectrons"] = maximum
            limits.append(row)
        if limits:
            record["limits"] = limits
        sectors.append(record)
    return sectors


def _selected_records(solver, root, stage):
    variational = _total("variational", stage, solver.evar_flat[root])
    corrections = [
        {"id": name, "stage": stage, "kind": "correction", "value": real_scalar(value)}
        for name, value in (("pt2-variational", solver.ept2_var_flat[root]), ("pt2-perturbative", solver.ept2_pt_flat[root]))
    ]
    return [variational, *corrections, _total(
        "corrected", stage, solver.etot_flat[root], components=[item["id"] for item in [variational, *corrections]],
    )]


def _dsrg_ensemble_records(method, stage):
    iterations = _relaxation_settings(method)["relaxationIterations"]
    values = [("fixed", method.relax_energies[0, 0])]
    if iterations:
        values.append(("relaxed", method.E_relaxed_ref.real))
    if iterations > 1:
        values.append(("final-cycle", method.E_dsrg.real))
    return [_total(name, stage, value, label=_DSRG_LABELS[name]) for name, value in values]


def _correlated_records(driver, stage, roots, perturbation, perturbation_stage):
    from forte2 import SelectedCISolver
    from forte2.base_classes.active_space_solver import RelActiveSpaceSolver

    solver = driver.ci_solver
    info = solver.sa_info
    selected = isinstance(solver, SelectedCISolver)
    two_component = isinstance(solver, RelActiveSpaceSolver)
    ids = _roots(roots, len(info.absolute_root_map))
    sectors = _sectors(info, stage, two_component=two_component)
    if two_component:
        labels = [f"Root {root}" for root in range(len(info.absolute_root_map))]
    else:
        labels = adapter._result_state_labels([info.states[k].multiplicity for k, _ in info.absolute_root_map])
    spin_squared = [value for worker in solver.sub_solvers for value in worker.spin2_var] if selected and not two_component else None
    relaxed = perturbation is not None and _relaxation_settings(perturbation)["relaxationIterations"] > 0
    states = []
    for root in ids:
        k, local = info.absolute_root_map[root]
        records = _selected_records(solver, root, stage) if selected else [_total("reference", stage, driver.E_ci[root])]
        if relaxed:
            records.append(_total("relaxed", perturbation_stage, perturbation.relax_eigvals[root],
                                  label=_DSRG_LABELS["relaxed"]))
        state = _state(root, labels[root], records, records[-1]["id"])
        state.update(root=local, sector=sectors[k]["id"])
        if spin_squared is not None:
            state["spinSquared"] = float(spin_squared[root])
        states.append(state)
    energies = [_total("reference", stage, driver.E_avg, label="averaged reference")]
    average_stage = stage
    display = "reference"
    if perturbation is not None:
        energies.extend(_dsrg_ensemble_records(perturbation, perturbation_stage))
        average_stage = perturbation_stage
        display = "relaxed" if relaxed else "fixed"
    ensemble = {
        "id": "state-average", "stage": average_stage, "complete": len(ids) == len(info.absolute_root_map),
        "members": [{"state": root, "weight": float(info.weights_flat[root])} for root in ids],
        "energies": energies, "displayEnergy": display,
    }
    return states, sectors, ensemble, "variational" if selected else "reference"


def _annotate_gradients(states, driver, finite_difference, energy_id, atom_count):
    if finite_difference is not None:
        selected = states if finite_difference.root is None else [
            state for state in states if state["index"] == finite_difference.root
        ]
        for state in selected:
            record = next(item for item in state["energies"] if item["id"] == energy_id)
            if real_scalar(finite_difference.E) != record["value"]:
                raise ValueError(f"The finite-difference energy does not match root {state['index']}'s record.")
            state.update(gradient=adapter._gradient_array(finite_difference.gradient(), atom_count).tolist(),
                         gradientOf=energy_id, gradientMethod={
                             "kind": "finite-difference", "step": finite_difference.step,
                             "stencilPoints": finite_difference.npoints,
                         })
        return
    for state in states:
        root = state["index"] if energy_id != "scf" else None
        state.update(gradient=(-adapter.forces(driver, root=root)).tolist(), gradientOf=energy_id,
                     gradientMethod={"kind": "analytic"})


def _dipoles(method, states, stage, energy_id):
    solver = adapter._transition_solver(method)
    roots = {state["index"] for state in states}
    params = method.system.x2c
    for state in states:
        # The expectation value of a Hermitian dipole operator is real.
        state.update(dipole=adapter.state_dipole(method, state["index"]).real.tolist(), dipoleStage=stage)
        if params.x2c_type is not None:
            state["dipolePictureChange"] = not params.skip_picture_change
    transitions = []
    for (i, j), vector in sorted(solver.transition_dipoles.items()):
        if i == j or i not in roots or j not in roots:
            continue
        row = {"from": i, "to": j, "stage": stage, "dipole": vector.real.tolist(),
               "gap": {"from": energy_id, "to": energy_id},
               "oscillatorStrength": real_scalar(solver.oscillator_strengths[i, j])}
        if solver.two_component:
            row["dipoleImag"] = vector.imag.tolist()
        if params.x2c_type is not None:
            row["pictureChange"] = not params.skip_picture_change
        transitions.append(row)
    return transitions


def _structure(model, reference):
    system = model.system
    record = {"atomicNumbers": adapter.atomic_numbers(model), "coordinates": system.atomic_positions.tolist(),
              "charge": int(reference.charge), "masses": system.atomic_masses.tolist()}
    if system.use_gaussian_charges:
        basis = system.gaussian_charge_basis
        shells = basis.serialize()["shells"]
        exponents = []
        for first, last in basis.center_first_and_last_shell:
            shell = shells[first]
            if last - first != 1 or shell["l"] != 0 or shell["nprim"] != 1:
                raise ValueError("A Forte2 Gaussian nucleus must have one uncontracted s shell.")
            exponents.append(shell["exponents"][0])
        record.update(nuclearModel="gaussian", nuclearExponents=exponents)
    return record


def _vibrations(document, section):
    section = dict(section)
    states = document["states"]
    root = section.get("state", states[0]["index"] if len(states) == 1 else None)
    state = next((row for row in states if row["index"] == root), None)
    if state is None:
        raise ValueError("Vibrations require the index of an exported state.")
    if "energy" not in section:
        totals = [row["id"] for row in state["energies"] if row["kind"] == "total"]
        if len(totals) != 1:
            raise ValueError("Vibrations must name the differentiated energy when a state has several totals.")
        section["energy"], = totals
    document["vibrations"] = section


def export_results(
    method, *, roots, gradients, dipoles, vibrations, title, orbital_rows, probes, ao_overlap,
    gradient_probe: bool, analysis,
):
    from forte2.base_classes import ActiveSpaceDriver
    from forte2.dsrg import DSRG_MRPT2
    from forte2.gradients import FDGradient
    from forte2.integrals import overlap
    from forte2.scf import GHF, RHF, ROHF, UHF

    if orbital_rows not in ("all", "active"):
        raise ValueError("orbital_rows must be 'all' or 'active'.")
    if gradient_probe and not gradients:
        raise ValueError("A gradient probe requires gradients=True.")
    finite_difference = method if isinstance(method, FDGradient) else None
    model = method.parent_method if finite_difference is not None else method
    perturbation = model if isinstance(model, DSRG_MRPT2) else None
    driver = model.parent_method if perturbation is not None else model
    if not isinstance(driver, (GHF, RHF, ROHF, UHF, ActiveSpaceDriver)):
        raise TypeError("Forte2 Results v2 requires an SCF or an active-space driver.")
    system = getattr(model, "system", None)
    shells = adapter._basis_shells(system, require_pure=True) if system is not None else None
    if not method.executed:
        raise ValueError(f"{type(method).__name__} has not run.")
    reference = adapter._scf_parent(driver)
    if not isinstance(reference, (GHF, RHF, ROHF, UHF)):
        raise NotImplementedError("Forte2 Results v2 requires an RHF, ROHF, UHF or GHF reference.")
    stages, ids = _stages(method)
    doc = {
        "schema": "vibemol.results", "version": 2, "title": title or type(method).__name__,
        "source": _source(method), "units": dict(_UNITS), "stages": stages,
        "structure": _structure(model, reference),
        "basis": {"conventions": {"primitives": "normalized"}, "shells": shells},
    }

    stage = ids[id(driver)]
    if isinstance(driver, (GHF, RHF, ROHF, UHF)):
        if orbital_rows == "active":
            raise ValueError("Active-only export requires a Forte2 active space.")
        _roots(roots, 1)
        state = _state(0, "SCF", [_total("scf", stage, driver.E)], "scf")
        state["spinSquared"] = float(driver.S2)
        if not driver.two_component:
            state["twiceMs"] = int(driver.na - driver.nb)
        states = [state]
        energy_id = "scf"
        doc["orbitals"] = {"sets": _scf_sets(driver, stage)}
        expected_electrons = reference.nel
    else:
        perturbation_stage = ids[id(perturbation)] if perturbation is not None else None
        states, sectors, ensemble, energy_id = _correlated_records(
            driver, stage, roots, perturbation, perturbation_stage,
        )
        orbital, partition = _active_set(driver, perturbation, reference, perturbation_stage or stage, orbital_rows)
        doc["orbitals"] = {"sets": [orbital], "spaces": [partition]}
        doc["sectors"] = sectors
        doc["stateAveraging"] = [ensemble]
        info = driver.ci_solver.sa_info
        expected_electrons = sum(info.weights_flat[j] * info.states[k].nel
                                 for j, (k, _) in enumerate(info.absolute_root_map))

    doc["states"] = states
    if gradients:
        if perturbation is not None and _relaxation_settings(perturbation)["relaxationIterations"]:
            raise NotImplementedError("Reference gradients are unavailable after Forte2 has relaxed the CI solver.")
        _annotate_gradients(states, driver, finite_difference, energy_id, len(system.atoms))
    if dipoles:
        doc["transitions"] = _dipoles(driver, states, stage, energy_id)
    if vibrations is not None:
        _vibrations(doc, vibrations)
    metric = overlap(system)
    stored_overlap = ao_overlap_record(metric) if ao_overlap else None
    if analysis:
        add_analysis(doc, driver, reference, stage, analysis, stored_overlap)
    doc["checks"] = certificate(doc, system, probes=probes, ao_overlap=stored_overlap)
    if gradient_probe:
        add_gradient_probe(doc, driver, energy_id)
    verify_producer(doc, metric, expected_electrons, driver)
    validate(doc)
    return doc
