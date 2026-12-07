"""Analysis exports compared with values from the published Forte2 package."""

import pytest

from vibemol.forte2 import results
from vibemol.results import check


pytestmark = [pytest.mark.forte2, pytest.mark.usefixtures("forte2_package")]


@pytest.fixture(scope="session")
def h2_analysis_reference(forte2_package):
    system = forte2_package.System(
        xyz="H 0 0 0\nH 0 0 2.0", basis_set="cc-pVDZ", auxiliary_basis_set="cc-pVTZ-JKFIT",
    )
    return forte2_package.RHF(charge=0, e_tol=1e-12)(system).run()


@pytest.fixture(scope="session")
def h2_analysis(forte2_package, h2_analysis_reference):
    from functools import cache
    from forte2.base_classes import DavidsonLiuParams

    @cache
    def run(nroots):
        sector = forte2_package.State(system=h2_analysis_reference.system, multiplicity=1, ms=0.0)
        solver = forte2_package.CISolver(
            sector, nroots=nroots, active_orbitals=list(range(10)),
            davidson_liu_params=DavidsonLiuParams(e_tol=1e-10, r_tol=1e-5),
        )
        return forte2_package.CI(solver)(h2_analysis_reference).run()

    return run


def _export(method, **options):
    return results(method, version=2, gradients=False, dipoles=False, **options)


@pytest.mark.parametrize("nroots", [1, 2])
def test_spectra_use_only_the_published_occupations(h2_analysis, nroots):
    import numpy as np

    method = h2_analysis(nroots)
    solver = method.ci_solver
    plain = _export(method)
    assert "spectra" not in plain["orbitals"] and "blockRevisions" not in plain
    document = _export(method, analysis=("spectra",))
    assert document["blockRevisions"] == {"orbitals.spectra": 1}
    assert document["stateAveraging"] == plain["stateAveraging"]
    spectra = document["orbitals"]["spectra"]
    for index, spectrum in enumerate(spectra[:nroots]):
        assert spectrum["density"] == {"state": index}
        assert spectrum["space"] == document["orbitals"]["spaces"][0]["id"]
        assert spectrum["stage"] == "ci"
        np.testing.assert_array_equal(spectrum["occupations"], solver.nat_occs[:, index])
    if nroots == 1:
        assert solver.nat_occs_avg is None
        assert len(spectra) == 1
        assert document["stateAveraging"][0]["members"] == [{"state": 0, "weight": 1.0}]
    else:
        average, = spectra[nroots:]
        assert average["density"] == {"ensemble": document["stateAveraging"][0]["id"]}
        np.testing.assert_array_equal(average["occupations"], solver.nat_occs_avg)
    report = check(document)
    assert report["conforms"] and not report["diagnostics"], report
