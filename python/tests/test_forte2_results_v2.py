"""Results v2 conformance on the published Forte2 package."""

import json

import pytest

from vibemol.forte2 import _basis_shells

pytestmark = [pytest.mark.forte2, pytest.mark.usefixtures("forte2_package")]


def test_v2_basis_refuses_cartesian_shells(forte2_package, tmp_path):
    system = forte2_package.System(
        xyz="O 0 0 0.1173\nH 0 0.7572 -0.4692\nH 0 -0.7572 -0.4692",
        basis_set="6-31G**",
        auxiliary_basis_set="def2-universal-jkfit",
    )
    filename = tmp_path / "water"
    system.save(str(filename))
    path = filename.with_suffix(".json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    d_shell, = [shell for shell in payload["basis_data"]["shells"] if shell["l"] == 2]
    d_shell["is_pure"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    cartesian = forte2_package.System.load(str(filename))

    assert (system.nbf, cartesian.nbf) == (24, 25)
    assert all(shell["pure"] for shell in _basis_shells(system, require_pure=True))
    assert any(not shell["pure"] for shell in _basis_shells(cartesian))
    with pytest.raises(
        NotImplementedError,
        match=r"Forte2 2026\.12\.3 cannot use Cartesian shells in an SCF or evaluate them at points, "
              r"so the results v2 document could not be certified\.",
    ):
        _basis_shells(cartesian, require_pure=True)
