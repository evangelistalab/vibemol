# Automatic isovalues

Turn on **Auto-iso** in the surface controls and enter the percentage that the surface should enclose. VibeMol finds the isovalue. Clear the field to return to the default.

| Grid | What is counted | Default |
| --- | --- | ---: |
| Orbital | The electron in the orbital: the squared values | 85% |
| Electron density | All electrons | 95% |
| Signed grid, such as a spin or difference density | The squared values | 85% |

With Auto-iso off, the same field shows the percentage that your isovalue encloses. For an **Orbitals** group, a dash means that the orbitals differ or that some have not been computed.

VibeMol reads the kind of grid from its values. An orbital's squared values add up to one electron. A density has no negative part.

## How a density is counted

Near a nucleus, a density is much sharper than the spacing of a cube file. Adding up the grid values there can be wrong by many electrons. Further out the density is smooth, and the grid is accurate. So VibeMol takes the total from the atoms and counts the electrons that lie outside the surface. For a density that holds only some of the electrons, such as that of one orbital, it takes the total from the grid.

## Limits

- The grid must cover the molecule. Electrons beyond its edge are not counted.
- A density for one spin can be read as the full density. A 95% surface may then hold only about 90%.
- With a pseudopotential, the core electrons are missing from the grid. A 95% surface holds about 94–95%.
- Below about 80%, a density surface lies close to the nuclei, where a cube grid is too coarse.
- The core orbitals of heavy atoms are also too sharp for a typical grid.
- A density whose squared values happen to add up to one is read as an orbital.
- The percentage has no meaning for other fields, such as an electrostatic potential or ELF. Set those by hand.

Sessions saved before VibeMol 0.14 keep their pictures. A density that used Auto-iso opens with its saved isovalue and Auto-iso off.
