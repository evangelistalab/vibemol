"""Generate the Results v2 numerical base documents with PySCF."""

from datetime import date
from itertools import combinations
import json
from pathlib import Path
import shutil

import numpy as np
import pyscf
from pyscf import fci, gto, lib, mcscf, scf
from pyscf.data import elements, nist

from make_results_v2_overlap_references import MOLDEN_D_ORDER, axial_transform, lower_triangle, shell_records


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "tests" / "fixtures" / "results" / "v2" / "documents"
EXAMPLE = ROOT / "docs" / "formats" / "vibemol-results-v2-example.vibemol.json"
GENERATOR = "tools/fixtures/make_results_v2_corpus.py"
SEED = 84729
WATER = [
    ("O", (0.027, -0.015, 0.074)),
    ("H", (1.608, 1.112, -0.032)),
    ("H", (-1.441, 1.191, 0.386)),
]
UNITS = {
    "length": "bohr", "energy": "hartree", "gradient": "hartree/bohr",
    "dipole": "e*bohr", "frequency": "cm^-1", "mass": "amu",
}


def molecule(atoms, basis, *, cart=False):
    return gto.M(atom=atoms, unit="Bohr", basis=basis, cart=cart, symmetry=False, verbose=0)


def rhf(mol):
    result = scf.RHF(mol).run(conv_tol=1e-12)
    if not result.converged:
        raise RuntimeError("RHF did not converge.")
    return result


def document(mol, title, method, basis_name, *, atomic_numbers=None):
    if atomic_numbers is None:
        atomic_numbers = mol.atom_charges().tolist()
    return {
        "schema": "vibemol.results", "version": 2, "title": title,
        "source": {
            "program": "PySCF", "programVersion": pyscf.__version__, "method": method,
            "producer": f"{GENERATOR} (probe seed {SEED})", "created": date.today().isoformat() + "T00:00:00Z",
            "basisSets": [{"role": "orbital", "name": basis_name}], "pointGroup": "C1",
        },
        "units": UNITS,
        "structure": {"atomicNumbers": atomic_numbers, "coordinates": mol.atom_coords().tolist(),
                      "charge": mol.charge},
        "basis": {
            "conventions": {"primitives": "normalized", "pureOrder": {"1": ["c1", "s1", "c0"]}},
            "shells": list(shell_records(mol)),
        },
    }


def orbital_set(name, coeff, *, energies=None, occupations=None, spin="restricted", kind="canonical", **fields):
    result = {"id": name, "kind": kind, "spin": spin, "coefficients": coeff.real.tolist(), **fields}
    if np.iscomplexobj(coeff):
        result["coefficientsImag"] = coeff.imag.tolist()
    if energies is None:
        result["energyDefinition"] = "unavailable"
    else:
        result["energies"] = energies.tolist()
    if occupations is None:
        result["occupationDefinition"] = "unavailable"
    else:
        result["occupations"] = occupations.tolist()
    return result


def scf_set(mf, coeff=None, **fields):
    return orbital_set(
        "scf", mf.mo_coeff.T if coeff is None else coeff,
        energies=mf.mo_energy, occupations=mf.mo_occ, reference="RHF",
        energyDefinition="fock-eigenvalue", occupationDefinition="determinant", **fields,
    )


def probe_points(mol):
    positions = mol.atom_coords()
    # Include the centers and fixed-seed near-center offsets. Unit vectors
    # guarantee coverage of every shell center in the required distance range.
    rng = np.random.default_rng(SEED)
    offsets = rng.normal(size=(mol.natm, 4, 3))
    offsets /= np.linalg.norm(offsets, axis=2, keepdims=True)
    near = positions[:, None, :] + 0.9 * offsets
    return np.concatenate([positions, near.reshape(-1, 3)])


def probe_rows(orbital, coeff, shells):
    selected = set()
    nbf = coeff.shape[-1] // (2 if orbital["spin"] in ("spinor", "general") else 1)
    power = (np.abs(coeff.reshape(len(coeff), -1, nbf))**2).sum(axis=1)
    if "occupations" in orbital:
        occupations = np.asarray(orbital["occupations"])
        selected.update(np.flatnonzero(occupations > 1e-6)[-8:])
        selected.update(np.flatnonzero(occupations <= 1e-6)[:4])
    angular = np.concatenate([
        np.repeat(shell["l"], 2 * shell["l"] + 1 if shell["pure"] else (shell["l"] + 1) * (shell["l"] + 2) // 2)
        for shell in shells
    ])
    for l in sorted(set(angular)):
        selected.add(np.argmax(power[:, angular == l].sum(axis=1)))
    return sorted(map(int, selected))


def certificate(doc, mol, coefficients, *, transform=None):
    points = probe_points(mol)
    ao = mol.eval_gto("GTOval_cart" if mol.cart else "GTOval_sph", points)
    overlap = mol.intor("int1e_ovlp")
    if transform is not None:
        ao = ao @ transform
        overlap = transform.T @ overlap @ transform
    probes = {"points": points.tolist(), "orbitals": [], "values": []}
    counts = {}
    for orbital, coeff in zip(doc["orbitals"]["sets"], coefficients):
        name = orbital["id"]
        if "occupations" in orbital:
            counts[name] = float(sum(orbital["occupations"]))
        for i in probe_rows(orbital, coeff, doc["basis"]["shells"]):
            row = coeff[i].reshape(-1, ao.shape[1])
            amplitude = ao @ row.T
            if orbital["spin"] == "spinor":
                values = np.column_stack([amplitude[:, 0].real, amplitude[:, 0].imag,
                                          amplitude[:, 1].real, amplitude[:, 1].imag])
            else:
                values = amplitude[:, 0] if amplitude.shape[1] == 1 else amplitude
            probes["orbitals"].append({"set": name, "index": i})
            probes["values"].append(values.tolist())
    doc["checks"] = {"nuclearRepulsion": mol.energy_nuc(), "electronCounts": counts,
                     "aoOverlap": {"lower": lower_triangle(overlap)}, "probes": probes}


def cas_singlets(mol, previous=None):
    mf = rhf(mol)
    mc = mcscf.CASSCF(mf, 4, 4)
    mc.fcisolver = fci.direct_spin0.FCI(mol)
    mc.fcisolver.conv_tol = 1e-13
    mc.state_average_([1 / 3] * 3)
    mc.conv_tol, mc.conv_tol_grad, mc.max_cycle_macro = 1e-12, 1e-7, 150
    guess = None
    if previous is not None:
        guess = mcscf.addons.project_init_guess(mc, previous.mo_coeff, prev_mol=previous.mol)
    mc.kernel(mo_coeff=guess)
    if not mc.converged:
        raise RuntimeError("SA3-CASSCF did not converge.")
    return mf, mc


def total(stage, value):
    return {"id": stage, "stage": stage, "kind": "total", "value": float(value)}


def cas_states(mc):
    gradients = mc.nuc_grad_method()
    gradients.conv_tol, gradients.max_cycle = 1e-8, 100
    states = []
    for root, energy in enumerate(mc.e_states):
        gradient = gradients.kernel(state=root)
        spin_squared, multiplicity = fci.spin_op.spin_square(mc.ci[root], mc.ncas, mc.nelecas)
        if not gradients.converged or abs(multiplicity - 1) > 1e-10:
            raise RuntimeError(f"Root {root} did not give a converged singlet gradient.")
        states.append({
            "index": root, "label": f"S{root}", "energy": float(energy), "sector": "singlet", "root": root,
            "energies": [total("mc", energy)], "displayEnergy": "mc",
            "spinSquared": float(spin_squared), "gradient": gradient.tolist(), "gradientOf": "mc",
            "gradientMethod": {"kind": "analytic"},
        })
    return states


def cas_transitions(mc):
    active = mc.mo_coeff[:, mc.ncore:mc.ncore + mc.ncas]
    active_dipole = -np.einsum("up,xuv,vq->xpq", active, mc.mol.intor("int1e_r", comp=3), active)
    results = []
    for bra, ket in combinations(range(len(mc.ci)), 2):
        density = fci.direct_spin1.trans_rdm1(mc.ci[bra], mc.ci[ket], mc.ncas, mc.nelecas)
        moment = np.einsum("xpq,qp->x", active_dipole, density)
        gap = abs(mc.e_states[ket] - mc.e_states[bra])
        results.append({"from": bra, "to": ket, "dipole": moment.tolist(),
                        "oscillatorStrength": float(2 / 3 * gap * (moment @ moment)),
                        "gauge": "length", "stage": "mc", "gap": {"from": "mc", "to": "mc"}})
    return results


def water_sa3():
    mol = molecule(WATER, "6-31g")
    mf, mc = cas_singlets(mol)
    doc = document(mol, "Water SA3-CASSCF(4,4)", "SA-CASSCF", "6-31G")
    natural, _, occupations = mcscf.addons.cas_natorb(mc)
    doc["stages"] = [
        {"id": "scf", "method": "RHF", "converged": True},
        {"id": "mc", "method": "SA-CASSCF", "parent": "scf", "solver": "CI", "converged": True},
    ]
    core_rows = list(range(mc.ncore))
    active_end = mc.ncore + mc.ncas
    doc["orbitals"] = {
        "sets": [
            scf_set(mf, stage="scf"),
            orbital_set("sa3", natural.T, kind="natural", occupations=occupations,
                        occupationDefinition="natural", stage="mc", density={"ensemble": "sa3"}, reference="RHF"),
        ],
        "spaces": [
            {"id": "cas44", "set": "sa3", "type": "CAS", "subspaces": [
                {"id": "core", "role": "core", "orbitals": core_rows},
                {"id": "active", "role": "active", "orbitals": list(range(mc.ncore, active_end))},
                {"id": "virtual", "role": "virtual", "orbitals": list(range(active_end, mol.nao_nr()))},
            ]},
        ],
    }
    doc["sectors"] = [{"id": "singlet", "space": "cas44", "electrons": mol.nelectron,
                       "multiplicity": 1, "twiceMs": 0, "stage": "mc"}]
    doc["states"] = cas_states(mc)
    doc["stateAveraging"] = [{
        "id": "sa3", "stage": "mc", "members": [{"state": i, "weight": 1 / 3} for i in range(3)],
        "energies": [total("mc", mc.e_tot)], "displayEnergy": "mc",
    }]
    doc["transitions"] = cas_transitions(mc)
    certificate(doc, mol, [mf.mo_coeff.T, natural.T])

    gradient = np.asarray(doc["states"][1]["gradient"])
    direction = gradient / np.linalg.norm(gradient)
    step = 0.001
    energies = []
    for sign in (1, -1):
        atoms = [(symbol, np.asarray(coord) + sign * step * delta)
                 for (symbol, coord), delta in zip(WATER, direction)]
        _, shifted = cas_singlets(molecule(atoms, "6-31g"), previous=mc)
        energies.append(float(shifted.e_states[1]))
    doc["checks"]["gradientProbe"] = {"state": 1, "direction": direction.ravel().tolist(),
                                     "step": step, "energies": energies}
    return doc


def spinor_rotated():
    mol = molecule(WATER, "sto-3g")
    mf = rhf(mol)
    doc = document(mol, "Water RHF spinors after a fixed SU(2) rotation", "RHF", "STO-3G")
    theta, phi, phase = 0.31, 0.47, 0.29
    cosine, sine = np.cos(theta), np.sin(theta) * np.exp(1j * phi)
    rotation = np.exp(1j * phase) * np.array([[cosine, -sine.conjugate()], [sine, cosine]])
    # One spinor for each column of the spin rotation, per spatial orbital.
    coeff = np.einsum("ab,ij->ibaj", rotation, mf.mo_coeff.T).reshape(-1, 2 * mol.nao_nr())
    spinor = orbital_set("rotated", coeff, spin="spinor", kind="other", reference="RHF",
                         energies=np.repeat(mf.mo_energy, 2), occupations=np.repeat(mf.mo_occ / 2, 2),
                         energyDefinition="fock-eigenvalue", occupationDefinition="determinant")
    doc["orbitals"] = {"sets": [spinor]}
    certificate(doc, mol, [coeff])
    return doc


def harmonic_fixed_ghosts(mf, masses):
    hessian = mf.Hessian().kernel().transpose(0, 2, 1, 3).reshape(3 * len(masses), -1)
    hessian = (hessian + hessian.T) / 2
    real_coordinates = np.repeat(masses > 0, 3)
    inv_root_mass = np.repeat(1 / np.sqrt(masses[masses > 0]), 3)
    block = hessian[np.ix_(real_coordinates, real_coordinates)] * np.outer(inv_root_mass, inv_root_mass)
    eigenvalues, vectors = np.linalg.eigh(block)
    modes = np.zeros((len(eigenvalues), hessian.shape[0]))
    modes[:, real_coordinates] = vectors.T * inv_root_mass
    modes /= np.linalg.norm(modes, axis=1, keepdims=True)
    conversion = np.sqrt(nist.HARTREE2J / (nist.ATOMIC_MASS * nist.BOHR_SI**2))
    conversion /= 2 * np.pi * nist.LIGHT_SPEED_SI * 100
    return {
        "method": "Analytic RHF Cartesian Hessian (fixed ghost centers)", "state": 0,
        "frequencies": (np.sign(eigenvalues) * np.sqrt(np.abs(eigenvalues)) * conversion).tolist(),
        "modes": modes.reshape(-1, len(masses), 3).tolist(), "hessian": hessian.tolist(),
        "constants": "PySCF pyscf.data.nist",
    }


def ghost_counterpoise():
    ghost_geometry = [(f"ghost-{element}", np.asarray(position) + [4.8, 0.4, 0.3]) for element, position in WATER]
    mol = molecule([*WATER, *ghost_geometry], "sto-3g")
    mf = rhf(mol)
    doc = document(mol, "Water monomer in a water dimer basis", "RHF", "STO-3G",
                   atomic_numbers=[elements.charge(symbol) for symbol, _ in WATER] * 2)
    doc["requires"] = ["ghost-centers"]
    doc["blockRevisions"] = {"properties.entries": 1}
    masses = np.asarray([15.99491461957, 1.00782503223, 1.00782503223, 0, 0, 0])
    doc["structure"].update(ghost=[False] * 3 + [True] * 3, masses=masses.tolist())
    doc["orbitals"] = {"sets": [scf_set(mf)]}
    doc["states"] = [{"index": 0, "label": "S0", "energy": mf.e_tot, "multiplicity": 1,
                      "gradient": mf.nuc_grad_method().kernel().tolist(),
                      "gradientMethod": {"kind": "analytic"}, "dipole": mf.dip_moment(unit="AU", verbose=0).tolist()}]
    _, charges = scf.hf.mulliken_pop(mol, mf.make_rdm1(), verbose=0)
    doc["properties"] = {"entries": [{"property": "charges.mulliken", "state": 0, "values": charges.tolist()}]}
    doc["vibrations"] = harmonic_fixed_ghosts(mf, masses)
    certificate(doc, mol, [mf.mo_coeff.T])
    return doc


def high_l():
    mol = molecule([("He", (0.1, 0.2, -0.1))], {"He": [[5, [0.85, 1.0]], [7, [0.6, 1.0]]]}, cart=True)
    doc = document(mol, "Helium high-l mixed-shell test", "Löwdin orthonormalization", "Custom h/k shells")
    doc["basis"]["shells"][1]["pure"] = True
    native = mol.intor("int1e_ovlp")
    cart_count = 21  # (5 + 1)(5 + 2) / 2
    transform = np.zeros((len(native), cart_count + 15))
    transform[:cart_count, :cart_count] = np.diag(1 / np.sqrt(native.diagonal()[:cart_count]))
    transform[cart_count:, cart_count:] = gto.cart2sph(7)
    overlap = transform.T @ native @ transform
    values, vectors = np.linalg.eigh(overlap)
    coeff = (vectors / np.sqrt(values)) @ vectors.T
    doc["orbitals"] = {"sets": [orbital_set("lowdin", coeff, kind="other")]}
    certificate(doc, mol, [coeff], transform=transform)
    return doc


def water_cartesian_axial():
    mol = molecule(WATER, "6-31g**", cart=True)
    mf = rhf(mol)
    doc = document(mol, "Water RHF with axial Cartesian normalization", "RHF", "6-31G**")
    doc["basis"]["conventions"] = {
        "primitives": "normalized", "cartesianNormalization": "axial",
        "cartesianOrder": {"2": list(MOLDEN_D_ORDER)},
    }
    transform = axial_transform(doc["basis"]["shells"], mol.intor("int1e_ovlp"))
    coeff = np.linalg.solve(transform, mf.mo_coeff).T
    doc["orbitals"] = {"sets": [scf_set(mf, coeff)]}
    doc["states"] = [{"index": 0, "label": "S0", "energy": mf.e_tot, "multiplicity": 1}]
    certificate(doc, mol, [coeff], transform=transform)
    return doc


def main():
    lib.num_threads(1)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(EXAMPLE, OUTPUT / "water-scf-example.vibemol.json")
    generators = {
        "water-sa3-casscf": water_sa3, "spinor-rotated": spinor_rotated,
        "ghost-counterpoise": ghost_counterpoise, "high-l": high_l,
        "water-cartesian-axial": water_cartesian_axial,
    }
    for name, generate in generators.items():
        path = OUTPUT / f"{name}.vibemol.json"
        doc = generate()
        path.write_text(json.dumps(doc, indent=1, allow_nan=False) + "\n", encoding="utf-8")
        print(f"{name}: {len(doc['checks']['probes']['orbitals'])} orbitals, "
              f"{len(doc['checks']['probes']['points'])} points", flush=True)


if __name__ == "__main__":
    main()
