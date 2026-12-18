"""Build the synthetic Molden performance fixture from the Psi4 water calculation."""
from itertools import product
from math import sqrt
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
WATER = HERE / 'water_rhf_ccpvdz_psi4.molden'
OUTPUT = HERE / 'water_lattice_5x4x3.molden'
SITES = list(product(range(5), range(4), range(3)))
PITCH_BOHR = 3.1 / 0.529177210903


def generate():
    text = WATER.read_text()
    atoms, rest = text.split('[Atoms] (AU)\n')[1].split('[GTO]\n')
    gto, mos = rest.split('[5D7F]\n[9G]\n\n[MO]\n')
    blocks = gto.strip().split('\n\n')
    orbitals = re.split(r'(?m)^\s*Sym=', mos)[1:]
    assert len(blocks) == 3 and len(orbitals) == 24

    lines = ['[Molden Format]', '[Atoms] (AU)']
    basis = ['[GTO]']
    for site, offsets in enumerate(SITES):
        for local, (atom, block) in enumerate(zip(atoms.splitlines(), blocks, strict=True)):
            symbol, _, number, *xyz = atom.split()
            index = 3 * site + local + 1
            center = [float(c) + i * PITCH_BOHR for c, i in zip(xyz, offsets, strict=True)]
            lines.append(f'{symbol} {index} {number} ' + ' '.join(f'{c:.12f}' for c in center))
            basis.extend([f'{index} 0', *block.splitlines()[1:], ''])
    lines.extend([*basis, '[5D7F]', '[9G]', '[MO]'])
    # Mix the two highest occupied water MOs into an orthogonal pair so
    # both include the in-plane shells as well as the sparse axial p terms.
    weights = [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 1), (0, 0, 1, -1)]
    occupied = [orbital.strip().splitlines() for orbital in orbitals[1:5]]
    for mode, signs in enumerate(weights):
        norm2 = sum(c * c for c in signs)
        energy = sum(c * c * float(mo[1].split('=')[1]) for c, mo in zip(signs, occupied)) / norm2
        lines.extend([' Sym= A', f' Ene= {energy:.11e}', ' Spin= Alpha', ' Occup= 2.0'])
        for site, offsets in enumerate(SITES):
            sign = -1 if mode and offsets[mode - 1] % 2 else 1
            weight = sign / sqrt(len(SITES) * norm2)
            for i in range(24):
                value = sum(c * float(mo[4 + i].split()[1]) for c, mo in zip(signs, occupied))
                lines.append(f'{site * 24 + i + 1} {value * weight:.11e}')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    document = generate()
    assert len(document.encode()) < 400_000
    OUTPUT.write_text(document)
