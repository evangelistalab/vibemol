"""Generate the Results v2 Forte2 fixtures with the published 2026.12.3 build.

Run as python -m tools.fixtures.make_results_v2_forte2 from the repository root.
"""

from itertools import pairwise
import json
from pathlib import Path

from vibemol import forte2 as adapter


OUTPUT = Path("tests/fixtures/results/v2/documents")
FORTE2_RELEASE = "2026.12.3"
FORTE2_COMMIT = "69ed51cef0ec4a3c4dac3bc70500d681bb25beb3"
AUXILIARY = "def2-universal-jkfit"

WATER_HESSIAN = "O 0 0 0.1173\nH 0 0.7572 -0.4692\nH 0 -0.7572 -0.4692"
WATER_DSRG = """O  0.000000000000  0.000000000000 -0.068516219320
H  0.000000000000 -0.790689573744  0.543701060715
H  0.000000000000  0.790689573744  0.543701060715"""
METHANE = """C  0.052417904862  0.008091170764  0.039717608738
H  1.170469902710  0.450548753521  1.737652542463
H  1.167683656136  0.451231405150 -1.659924552573
H -1.690971530149  1.143552334703  0.040997211401
H -0.436869468885 -2.014192012525  0.039431679323"""


def hydrogen_fluoride_reference(*, gaussian=False, skip_picture_change=False, snso_type=None):
    from forte2 import GHF, System, X2CParams

    # Forte2 tests/ci/test_rel_ci.py::test_rel_ci_hf_transition_dipole_ghf.
    system = System(
        xyz="H 0 0 0\nF 0 0 2", basis_set="cc-pvdz", auxiliary_basis_set="cc-pVTZ-JKFIT",
        unit="bohr", use_gaussian_charges=gaussian,
        x2c=X2CParams(x2c_type="so", x2c_model="1e", snso_type=snso_type, skip_picture_change=skip_picture_change),
    )
    return GHF(charge=0, e_tol=1e-12, d_tol=1e-10)(system).run()


def hydrogen_fluoride_ci(reference):
    from forte2 import CI, RelCISolver
    from forte2.base_classes import DavidsonLiuParams

    solver = RelCISolver(
        nel=10, nroots=5, core_orbitals=2, active_orbitals=12, do_test_rdms=True,
        davidson_liu_params=DavidsonLiuParams(r_tol=1e-9),
    )
    return CI(solver, do_transition_dipole=True)(reference).run()


def cyclopropene():
    from forte2 import AVAS, CISolver, MCOptimizer, RHF, State, System
    from tools.fixtures.make_cyclopropene_sa2cas43 import XYZ

    system = System(xyz=XYZ, basis_set="cc-pvdz", auxiliary_basis_set=AUXILIARY)
    rhf = RHF(charge=0, e_tol=1e-10, d_tol=1e-8)(system)
    avas = AVAS(
        subspace=["C(2p)"], subspace_pi_planes=[["C1-3"]], selection_method="total", num_active=3,
    )(rhf)
    ci = CISolver(State(nel=rhf.nel, multiplicity=1, ms=0), nroots=2, weights=[0.5, 0.5])
    return MCOptimizer(ci, e_tol=1e-10, g_tol=1e-7, final_orbitals="original", do_transition_dipole=True)(avas).run()


def methane(*, freeze_inter_gas_rots=False):
    from forte2 import CISolver, MCOptimizer, RHF, State, System

    system = System(xyz=METHANE, unit="bohr", basis_set="cc-pVDZ", auxiliary_basis_set=AUXILIARY)
    rhf = RHF(charge=0, e_tol=1e-12, d_tol=1e-12)(system)
    core_hole = State(nel=10, multiplicity=1, ms=0, gas_min=[1], gas_max=[1])
    ground = State(nel=10, multiplicity=1, ms=0, gas_min=[2], gas_max=[2])
    solver = CISolver(
        [core_hole, ground], nroots=[1, 1], weights=[[1.0], [0.0]],
        active_orbitals=[[0], list(range(1, 9))],
    )
    return MCOptimizer(
        solver, active_frozen_orbitals=[0], freeze_inter_gas_rots=freeze_inter_gas_rots, maxiter=500,
    )(rhf).run()


def selected_ci():
    from forte2 import CI, RHF, SelectedCISolver, State, System
    from forte2.base_classes.params import SelectedCIParams

    geometry = "\n".join(f"H 0 0 {i}" for i in range(4))
    system = System(xyz=geometry, basis_set="cc-pVDZ", auxiliary_basis_set="cc-pVTZ-JKFIT")
    rhf = RHF(charge=0, e_tol=1e-12)(system)
    solver = SelectedCISolver(
        State(nel=4, multiplicity=1, ms=0), nroots=2, active_orbitals=8,
        sci_params=SelectedCIParams(selection_algorithm="hbci", var_threshold=0.02, pt2_threshold=0,
                                    guess_occ_window=2, guess_vir_window=2, do_spin_penalty=True),
    )
    return CI(solver, do_transition_dipole=True)(rhf).run()


def water_dsrg(relaxation="twice"):
    from forte2 import CISolver, MCOptimizer, RHF, State, System
    from forte2.dsrg import DSRG_MRPT2

    system = System(xyz=WATER_DSRG, basis_set="cc-pVDZ", auxiliary_basis_set=AUXILIARY)
    rhf = RHF(charge=0, e_tol=1e-12)(system)
    solver = CISolver(State(nel=10, multiplicity=1, ms=0), core_orbitals=2, active_orbitals=6, nroots=2)
    mc = MCOptimizer(solver, e_tol=1e-12, g_tol=1e-8, do_transition_dipole=True)(rhf)
    return DSRG_MRPT2(flow_param=0.5, relax_reference=relaxation, frozen_core_orbitals=1)(mc).run()


def water_hessian():
    from forte2 import RHF, System

    system = System(xyz=WATER_HESSIAN, basis_set="cc-pVDZ", auxiliary_basis_set=AUXILIARY)

    def build(displaced):
        return RHF(charge=0, e_tol=1e-12, d_tol=1e-10)(displaced).run()

    reference = build(system)
    hessian, _ = adapter.hessian(build, system)
    vibrations = adapter.vibrations(system, hessian, state=0)
    vibrations["hessian"] = hessian.tolist()
    return reference, vibrations


def high_l():
    from forte2 import System, UHF

    # Use the original regression's primary basis in the nonrelativistic SCF.
    basis = Path("tests/fixtures/results/v2/references/forte2-high-l-basis.json")
    system = System(
        xyz="H 0 0 0", basis_set=str(basis), minao_basis_set=None,
        auxiliary_basis_set=AUXILIARY, integral_backend="libcint",
    )
    return UHF(charge=0, ms=0.5, e_tol=1e-12)(system).run()


def write(name, document):
    document["source"]["producer"] += f"; tools/fixtures/make_results_v2_forte2.py; Forte2 commit {FORTE2_COMMIT}"
    path = OUTPUT / f"forte2-{name}.vibemol.json"
    path.write_text(json.dumps(document, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    print(path, flush=True)


def write_relativistic():
    for gaussian, name in ((False, "hf-spinor-ci"), (True, "hf-spinor-ci-gaussian")):
        reference = hydrogen_fluoride_reference(gaussian=gaussian)
        document = adapter.results(hydrogen_fluoride_ci(reference), version=2, gradients=False,
                                   title="Hydrogen fluoride spin–orbit X2C spinor CI")
        write(name, document)


def hydrogen_analysis_reference():
    from forte2 import RHF, System

    system = System(xyz="H 0 0 0\nH 0 0 2.0", basis_set="cc-pVDZ", auxiliary_basis_set="cc-pVTZ-JKFIT")
    return RHF(charge=0, e_tol=1e-12)(system).run()


def hydrogen_analysis(reference, *, nroots=1):
    from forte2 import CI, CISolver, State
    from forte2.base_classes import DavidsonLiuParams

    # Forte2 tests/props/test_mutcorr.py::test_mutual_correlation_h2_orbopt.
    sector = State(system=reference.system, multiplicity=1, ms=0.0)
    solver = CISolver(
        sector, nroots=nroots, active_orbitals=list(range(10)),
        davidson_liu_params=DavidsonLiuParams(e_tol=1e-10, r_tol=1e-5),
    )
    return CI(solver)(reference).run()


def water_analysis():
    from forte2 import RHF, System

    system = System(xyz=WATER_HESSIAN, basis_set="cc-pvdz", auxiliary_basis_set=AUXILIARY)
    return RHF(charge=0, e_tol=1e-12)(system).run()


def write_analysis():
    h2 = adapter.results(hydrogen_analysis(hydrogen_analysis_reference()), version=2, gradients=False,
                         dipoles=False, analysis=("spectra", "configurations", "correlation"),
                         title="Hydrogen full CI and mutual correlation")
    write("h2-analysis", h2)
    water = adapter.results(water_analysis(), version=2, gradients=False, dipoles=False,
                            analysis=("charges", "quadrupole"), title="Water RHF charges and quadrupole")
    write("water-analysis", water)


def main():
    from forte2 import __version__ as version

    if version != FORTE2_RELEASE:
        raise RuntimeError(f"Use published Forte2 {FORTE2_RELEASE}. Found {version}.")
    molecule = cyclopropene()
    for name, rows in (("cyclopropene-sa2", "all"), ("cyclopropene-sa2-active", "active")):
        write(name, adapter.results(molecule, version=2, orbital_rows=rows, gradient_probe=rows == "all",
                                    title="Cyclopropene SA2-CASSCF(4,3)"))
    write("methane-core-hole", adapter.results(methane(), version=2, gradients=False, dipoles=False,
                                             title="Methane core-hole and ground-state GASSCF"))
    selected = selected_ci()
    corrections = selected.ci_solver.E_pt2
    if all(a == b for a, b in pairwise(corrections)):
        raise RuntimeError(f"The selected-CI fixture must have unequal perturbative corrections, got {corrections}.")
    write("selected-ci", adapter.results(selected, version=2, gradients=False, title="H4 two-root selected CI"))
    write("water-relaxed-dsrg", adapter.results(water_dsrg(), version=2, gradients=False,
                                              title="Water SA2-CASSCF followed by twice-relaxed DSRG-MRPT2"))
    reference, vibrations = water_hessian()
    write("water-hessian", adapter.results(reference, version=2, dipoles=False,
                                         vibrations=vibrations, gradient_probe=True, title="Water finite-difference Hessian"))
    write("high-l", adapter.results(high_l(), version=2, gradients=False, dipoles=False,
                                   title="Hydrogen with the Forte2 l=7 regression basis"))
    write_relativistic()
    write_analysis()


if __name__ == "__main__":
    main()
