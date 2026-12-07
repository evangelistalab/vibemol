from functools import cache
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "e2e"))

from helpers import run_http_server


@pytest.fixture(scope="session")
def app_url():
    with run_http_server(ROOT) as url:
        yield url


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(headless=True, args=["--use-angle=swiftshader"])
        try:
            yield instance
        finally:
            instance.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1440, "height": 1080})
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.fixture(scope="module")
def reference():
    path = pathlib.Path(__file__).parent / "data" / "cyclopropene_sa2cas43_properties.json"
    return json.loads(path.read_text())


class RecordingViewer:
    def __init__(self):
        self.calls = []
        self.futures = []

    def _record(self, method, *args, **kwargs):
        future = object()
        self.calls.append((method, args, kwargs))
        self.futures.append(future)
        return future

    def load_results(self, *args, **kwargs):
        return self._record("load_results", *args, **kwargs)

    def set_vibration(self, *args, **kwargs):
        return self._record("set_vibration", *args, **kwargs)

    def show_orbitals(self, *args, **kwargs):
        return self._record("show_orbitals", *args, **kwargs)

    def set_atom_vectors(self, *args, **kwargs):
        return self._record("set_atom_vectors", *args, **kwargs)

    def set_arrow(self, *args, **kwargs):
        return self._record("set_arrow", *args, **kwargs)



@pytest.fixture
def recording_viewer():
    return RecordingViewer()


CYCLOPROPENE_XYZ = """
H   0.912650   0.000000   1.457504
H  -0.912650   0.000000   1.457504
H   0.000000  -1.585659  -1.038624
H   0.000000   1.585659  -1.038624
C   0.000000   0.000000   0.859492
C   0.000000  -0.651229  -0.499559
C   0.000000   0.651229  -0.499559
"""


@pytest.fixture(scope="session")
def forte2_package():
    return pytest.importorskip("forte2")


def require_forte2_api(obj, *names):
    for name in names:
        if not hasattr(obj, name):
            owner = getattr(obj, "__name__", type(obj).__name__)
            pytest.skip(f"Forte2 without {owner}.{name}")


@pytest.fixture(scope="module")
def molden_writer(forte2_package):
    orbitals = getattr(forte2_package, "orbitals", None)
    if not hasattr(orbitals, "molden_string"):
        pytest.skip("Forte2 without molden_string (needs #227)")
    return orbitals.molden_string


@pytest.fixture(scope="session")
def cyclopropene_rhf(forte2_package):
    require_forte2_api(forte2_package, "System", "RHF")
    system = forte2_package.System(
        xyz=CYCLOPROPENE_XYZ,
        basis_set="cc-pvdz",
        auxiliary_basis_set="def2-universal-jkfit",
    )
    return forte2_package.RHF(charge=0, e_tol=1e-10, d_tol=1e-8)(system).run()


@pytest.fixture(scope="session")
def cyclopropene(forte2_package, cyclopropene_rhf):
    require_forte2_api(forte2_package, "AVAS", "CISolver", "MCOptimizer", "State")
    rhf = cyclopropene_rhf
    avas = forte2_package.AVAS(
        subspace=["C(2p)"],
        subspace_pi_planes=[["C1-3"]],
        selection_method="total",
        num_active=3,
    )(rhf)
    ci = forte2_package.CISolver(
        forte2_package.State(nel=rhf.nel, multiplicity=1, ms=0.0),
        nroots=2,
        weights=[0.5, 0.5],
    )
    optimizer = forte2_package.MCOptimizer
    transition_options = (
        {"do_transition_dipole": True} if hasattr(optimizer, "do_transition_dipole") else {}
    )
    mc = optimizer(
        ci, e_tol=1e-10, g_tol=1e-7, final_orbitals="original", **transition_options
    )(avas).run()
    return mc, rhf


@pytest.fixture
def mc_gradient(cyclopropene):
    mc, _ = cyclopropene
    require_forte2_api(mc, "gradient")


@pytest.fixture
def rhf_gradient(cyclopropene_rhf):
    require_forte2_api(cyclopropene_rhf, "gradient")


@pytest.fixture
def mc_transition_properties(cyclopropene):
    mc, _ = cyclopropene
    require_forte2_api(mc, "do_transition_dipole", "ci_solver")
    require_forte2_api(mc.ci_solver, "transition_dipoles", "oscillator_strengths")


@pytest.fixture(scope="session")
def light_ci(forte2_package):
    require_forte2_api(forte2_package, "CI", "CISolver", "RHF", "State", "System")

    @cache
    def run(charge, do_transition_dipole):
        xyz = (
            "H 0 0 0\nH 0 0 0.74"
            if charge == 0
            else "H 0 0 0\nH 0 0 0.85\nH 0.7361216 0 0.425"
        )
        system = forte2_package.System(
            xyz=xyz, basis_set="sto-3g", auxiliary_basis_set="def2-universal-jkfit"
        )
        rhf = forte2_package.RHF(charge=charge)(system)
        ci = forte2_package.CISolver(
            forte2_package.State(nel=rhf.nel, multiplicity=1, ms=0.0),
            active_orbitals=list(range(system.nbf)),
        )
        if do_transition_dipole and not hasattr(forte2_package.CI, "do_transition_dipole"):
            pytest.skip("Forte2 without CI.do_transition_dipole")
        options = {"do_transition_dipole": True} if do_transition_dipole else {}
        driver = forte2_package.CI(ci, **options)(rhf).run()
        if do_transition_dipole:
            require_forte2_api(driver, "ci_solver")
            require_forte2_api(driver.ci_solver, "transition_dipoles")
            require_forte2_api(rhf, "charge")
        return driver

    return run


@pytest.fixture(scope="session")
def water_hessian_calculation(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import AUXILIARY, WATER_HESSIAN
    from vibemol.forte2 import hessian

    system = forte2_package.System(
        xyz=WATER_HESSIAN, basis_set="cc-pvdz", auxiliary_basis_set=AUXILIARY,
    )

    def run(displaced):
        return forte2_package.RHF(charge=0, e_tol=1e-12, d_tol=1e-10)(displaced).run()

    reference = run(system)
    calls = 0

    def build(displaced):
        nonlocal calls
        calls += 1
        return run(displaced)

    matrix, asymmetry = hessian(build, system)
    return reference, matrix, asymmetry, calls


@pytest.fixture(scope="session")
def small_forte2_scf(forte2_package):
    @cache
    def run(name):
        geometry = "H 0 0 0\nH 0 0 0.78" if name == "RHF" else "H 0 0 0"
        system = forte2_package.System(
            xyz=geometry, basis_set="sto-3g", auxiliary_basis_set="def2-universal-jkfit",
        )
        params = {} if name == "RHF" else {"ms": 0.5}
        return getattr(forte2_package, name)(charge=0, **params)(system).run()

    return run


@pytest.fixture(scope="session")
def methane_core_hole(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import methane

    return methane(freeze_inter_gas_rots=True)


@pytest.fixture(scope="session")
def selected_ci_h4(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import selected_ci

    return selected_ci()


@pytest.fixture(scope="session")
def water_dsrg_calculation(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import water_dsrg

    # Relaxation mutates its reference solver, so each setting owns its chain.
    return cache(water_dsrg)


@pytest.fixture(scope="session")
def hydrogen_high_l(forte2_package):
    from tools.fixtures.make_results_v2_forte2 import high_l

    return high_l()


@pytest.fixture
def record_forte2_array(monkeypatch):
    """Keep a copy of arrays received from the producer during the tested call."""
    def record(owner, name, *, key=None):
        original = getattr(owner, name)
        recorded = {}

        def capture(*args, **kwargs):
            value = original(*args, **kwargs)
            call_key = key(*args, **kwargs) if key is not None else None
            recorded[call_key] = value.copy()
            return value

        monkeypatch.setattr(owner, name, capture)
        return recorded

    return record
